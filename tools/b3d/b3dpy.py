#!/usr/bin/env python3
"""b3dpy — the build123d python. Runs the job on the render box when one is
configured (tools/b3d/install.sh --remote HOST), on this machine otherwise.

    b3dpy cad/build.py all          # same command line either way

Remote run, per call:
  1. rsync the files the job can see to a mirror on the render box: the
     project around the current directory, plus every path named in the
     arguments or written as an absolute path in the script (a scratchpad,
     another project, a reference STL).
  2. run python in the b3d-worker container there, which mounts the mirror at
     the same absolute paths, so the script needs no changes. stdout, stderr
     and the exit code are the job's.
  3. copy back the files the job wrote and remove the ones it deleted.

It runs locally instead, and says why on stderr, when the render box can't
be reached or a path can't be mirrored (outside $HOME and /tmp, or a bare
top-level directory). pip/venv/REPL always run locally.

  B3D_LOCAL=1      run here
  B3D_REMOTE=host  override ~/.config/b3d/remote ("" = local)
  B3D_TIMEOUT=s    wall clock limit on the render box (default 1800)
  B3D_VERBOSE=1    say what was synced and how long each step took

Killing b3dpy (Ctrl-C, a timeout, a closed terminal) kills the remote job.
The job's stdin is not forwarded, except a script on stdin (`b3dpy - <<EOF`).
"""
import base64, json, os, re, signal, subprocess, sys, threading, time, uuid

HERE = os.path.dirname(os.path.realpath(__file__))
HOME = os.path.realpath(os.path.expanduser("~"))
VENV = os.environ.get("B3D_VENV") or os.path.join(HOME, ".local/share/3d-modeling/b3d-venv")
STATE = os.path.join(HOME, ".cache/b3d")
MIRROR = ".cache/b3d-remote/root"      # on the render box, under its $HOME
CONTAINER = "b3d-worker"
MARKERS = ("scadview.json", "Makefile", ".git", "pyproject.toml")
EXCLUDES = (".git/", "__pycache__/", "node_modules/", ".venv/", "venv/", ".scadview-cache/*", "*.pyc")
LOCAL_MODULES = {"pip", "venv", "ensurepip", "uv", "IPython", "idlelib"}
SYSTEM_TOPS = {"usr", "etc", "opt", "lib", "lib64", "bin", "sbin", "dev", "proc", "sys", "run"}
PATH_RE = re.compile(r"""(?:/home/|/tmp/)[^\s'"`,;:()\[\]{}<>|*?$\\]+""")
MISSING_RE = re.compile(rb"FileNotFoundError|ModuleNotFoundError|No such file or directory")
VERBOSE = bool(os.environ.get("B3D_VERBOSE"))
STDIN_TEXT = None   # a script read from stdin, kept so a local fallback can still run it


class Local(Exception):
    """Run on this machine instead; the message says why."""


def note(msg):
    print(f"b3dpy: {msg}", file=sys.stderr, flush=True)


def run_local(argv):
    py = os.path.join(VENV, "bin", "python")
    if STDIN_TEXT is not None:
        sys.exit(subprocess.run([py, *argv], input=STDIN_TEXT.encode()).returncode)
    # the filter drops a harmless fontconfig warning OCCT prints on import
    os.execvp("bash", ["bash", "-c", 'exec "$0" "$@" 2> >(grep -v "^Fontconfig warning" >&2)', py, *argv])


def remote_host():
    if os.environ.get("B3D_LOCAL"):
        return ""
    if "B3D_REMOTE" in os.environ:
        return os.environ["B3D_REMOTE"].strip()
    try:
        with open(os.path.join(HOME, ".config/b3d/remote")) as f:
            return f.read().strip()
    except OSError:
        return ""


def parse(argv):
    """-> (kind, text to scan for paths, argument tokens that may be paths)"""
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "-c" and i + 1 < len(argv):
            return "code", argv[i + 1], argv[i + 2:]
        if a == "-m" and i + 1 < len(argv):
            if argv[i + 1].split(".")[0] in LOCAL_MODULES:
                raise Local("")
            return "module", "", argv[i + 2:]
        if a == "-":
            return "stdin", None, argv[i + 1:]
        if a in ("-W", "-X"):
            i += 2
            continue
        if a in ("-V", "-VV", "--version", "-h", "--help", "-?", "-i"):
            raise Local("")
        if not a.startswith("-"):
            try:
                with open(a, errors="replace") as f:
                    text = f.read()
            except OSError:
                text = ""
            return "script", text, argv[i:]
        i += 1
    raise Local("")   # a REPL


def under(p, d):
    return p == d or p.startswith(d.rstrip("/") + "/")


def depth_below(p, d):
    return len([c for c in os.path.relpath(p, d).split("/") if c not in (".", "")])


def project_root(d):
    """Nearest ancestor (or d) holding a project marker, below $HOME or /tmp."""
    while d not in ("/", HOME, "/tmp", "/home"):
        if any(os.path.exists(os.path.join(d, m)) for m in MARKERS):
            return d
        d = os.path.dirname(d)
    return None


def bare_dir_ok(d):
    """A directory with no project marker is mirrored whole only when it is
    specific enough: never ~, ~/code, /tmp or /tmp/x."""
    return (under(d, "/tmp") and depth_below(d, "/tmp") >= 2) or (under(d, HOME) and depth_below(d, HOME) >= 2)


class Plan:
    def __init__(self):
        self.dirs, self.files, self.links, self.watch, self.mkdirs = set(), set(), set(), set(), set()

    def covered(self, p):
        return any(under(p, d) for d in self.dirs)

    def add(self, path, explicit, whole_dir=False):
        """Mirror what `path` needs. explicit: it came from the command line
        (a path from the script text is only a hint, so problems skip it)."""
        p = os.path.abspath(path)
        r = os.path.realpath(p)
        if p != r:   # send the first symlink on the way, so the original spelling resolves there too
            parts, cur = p.split("/")[1:], ""
            for c in parts:
                cur += "/" + c
                if os.path.islink(cur):
                    if under(cur, HOME) or under(cur, "/tmp"):
                        self.links.add(cur)
                    break
        if not (under(r, HOME) or under(r, "/tmp")):
            top = r.split("/")[1] if r.count("/") else ""
            if explicit and os.path.exists(r) and top not in SYSTEM_TOPS:
                raise Local(f"{path} is outside $HOME and /tmp")
            return
        if r in (HOME, "/tmp"):
            if explicit:
                raise Local(f"{path} is too broad to mirror")
            return
        if self.covered(r):
            return
        if not os.path.exists(r):   # an output: watch it, make sure its nearest real parent exists
            d = os.path.dirname(r)
            while not os.path.isdir(d):
                d = os.path.dirname(d)
            if not self.covered(d):
                self.mkdirs.add(d)
            self.watch.add(r)
            return
        isdir = os.path.isdir(r)
        root = project_root(r if isdir else os.path.dirname(r))
        if root:
            self.dirs.add(root)
        elif isdir or whole_dir:
            d = r if isdir else os.path.dirname(r)
            if bare_dir_ok(d):
                self.dirs.add(d)
            elif isdir and explicit:
                raise Local(f"{path} is too broad to mirror")
            elif isdir:
                return
            else:
                self.files.add(r)
        else:
            self.files.add(r)


def make_plan(argv, cwd):
    kind, text, toks = parse(argv)
    plan = Plan()
    if not (under(cwd, HOME) or under(cwd, "/tmp")):
        raise Local(f"the current directory {cwd} is outside $HOME and /tmp")
    root = project_root(cwd)
    if root:
        plan.dirs.add(root)
    elif bare_dir_ok(cwd) and under(cwd, "/tmp"):
        plan.dirs.add(cwd)
    else:
        plan.mkdirs.add(cwd)
    stdin_file = None
    if kind == "stdin":
        global STDIN_TEXT
        text = STDIN_TEXT = sys.stdin.read()
        os.makedirs(os.path.join(STATE, "jobs"), exist_ok=True)
        stdin_file = os.path.join(STATE, "jobs", uuid.uuid4().hex + ".py")
        with open(stdin_file, "w") as f:
            f.write(text)
        plan.files.add(stdin_file)
    for n, tok in enumerate(toks):
        for cand in {tok, tok.split("=", 1)[-1]}:
            if not cand or cand.startswith("-"):
                continue
            pathy = cand.startswith(("/", "./", "../")) or os.path.exists(os.path.join(cwd, cand))
            if not pathy and "/" in cand:   # a relative output path: stl/x.stl, out/new
                pathy = os.path.isdir(os.path.join(cwd, cand.split("/")[0]))
            if pathy:
                plan.add(os.path.join(cwd, cand), explicit=True, whole_dir=(kind == "script" and n == 0))
    for m in set(PATH_RE.findall(text or "")):
        p = m.rstrip("./")
        while p not in ("/", "/home", "/tmp", HOME) and not os.path.lexists(p):
            p = os.path.dirname(p)
        if os.path.lexists(p):
            plan.add(p, explicit=False)
    plan.files.add(os.path.join(HERE, "remote", "runner.py"))
    plan.dirs = {d for d in plan.dirs if not any(d != o and under(d, o) for o in plan.dirs)}
    plan.files = {f for f in plan.files if not plan.covered(f)}
    plan.watch |= plan.dirs
    return plan, stdin_file


def ssh_opts():
    os.makedirs(STATE, exist_ok=True)
    return ["-o", "BatchMode=yes", "-o", "ConnectTimeout=4", "-o", "ControlMaster=auto",
            "-o", f"ControlPath={STATE}/ssh-%C", "-o", "ControlPersist=600"]


def reachable(host):
    down = os.path.join(STATE, "down")
    try:
        if time.time() - os.path.getmtime(down) < 60:
            return False
    except OSError:
        pass
    if subprocess.run(["ssh", *ssh_opts(), "-O", "check", host], capture_output=True).returncode == 0:
        return True
    try:
        ok = subprocess.run(["ssh", *ssh_opts(), host, "true"], capture_output=True, timeout=10,
                            stdin=subprocess.DEVNULL).returncode == 0
    except subprocess.TimeoutExpired:
        ok = False
    if not ok:
        open(down, "w").close()
    return ok


def run_remote(host, argv, cwd):
    t0 = time.time()
    plan, stdin_file = make_plan(argv, cwd)
    if not reachable(host):
        raise Local(f"{host} is unreachable")
    rsh = "ssh " + " ".join(ssh_opts())
    dest = f"{host}:{MIRROR}/"
    try:
        # up: only stale .py files are deleted over there; everything else on
        # the mirror may be another job's output that hasn't been collected yet
        srcs = sorted(d + "/" for d in plan.dirs) + sorted(plan.files) + sorted(plan.links)
        up = subprocess.run(["rsync", "-aR", "-e", rsh, "--delete", "--filter=-r! *.py",
                             *[f"--exclude={e}" for e in EXCLUDES], *srcs, dest],
                            capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if up.returncode not in (0, 24):
            raise Local(f"sync to {host} failed: {up.stderr.strip().splitlines()[-1] if up.stderr.strip() else up.returncode}")
        t1 = time.time()
        job = {"id": uuid.uuid4().hex, "cwd": cwd, "argv": argv, "stdin": stdin_file,
               "watch": sorted(plan.watch), "mkdirs": sorted(plan.mkdirs),
               "timeout": float(os.environ.get("B3D_TIMEOUT") or 1800)}
        runner = os.path.join(HERE, "remote", "runner.py")
        blob = base64.b64encode(json.dumps(job).encode()).decode()
        proc = subprocess.Popen(["ssh", *ssh_opts(), host, f"docker exec -i {CONTAINER} python {runner} {blob}"],
                                stdin=subprocess.PIPE, stderr=subprocess.PIPE)   # stdin stays open: it is the job's lifeline
        missing = []

        def pump():   # stderr, minus the harmless fontconfig warning OCCT prints on import
            for line in proc.stderr:
                if line.startswith(b"Fontconfig warning"):
                    continue
                if MISSING_RE.search(line):
                    missing.append(1)
                sys.stderr.buffer.write(line)
                sys.stderr.buffer.flush()

        th = threading.Thread(target=pump, daemon=True)
        th.start()

        def stop(sig, _):   # closing the lifeline is what kills the job; killing ssh alone would orphan it
            proc.stdin.close()
            try:
                proc.wait(8)
            except subprocess.TimeoutExpired:
                proc.terminate()
            sys.exit(128 + sig)

        for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            signal.signal(s, stop)
        rc = proc.wait()
        th.join(2)
        t2 = time.time()
        jf = f"/tmp/.b3d-jobs/{job['id']}.json"
        res = subprocess.run(["ssh", *ssh_opts(), host, f"cat {MIRROR}{jf} && rm -f {MIRROR}{jf}"],
                             capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if res.returncode != 0:
            raise Local(f"the job did not finish on {host} (worker container down, or the connection dropped)")
        out = json.loads(res.stdout)
        changed = [p for p in out["changed"] if not p.startswith("/tmp/.b3d-jobs/")]
        if changed:
            # --update: a file edited here while the job ran is newer, and stays
            back = subprocess.run(["rsync", "-a", "-e", rsh, "--update", "--no-implied-dirs", "--omit-dir-times",
                                   "--from0", "--files-from=-", dest, "/"],
                                  input="\0".join(p.lstrip("/") for p in changed), capture_output=True, text=True)
            if back.returncode not in (0, 24):
                note(f"copying results back from {host} failed:\n{back.stderr.strip()}")
                rc = rc or 1
        for p in out["deleted"]:
            try:
                if os.path.lexists(p) and not os.path.isdir(p) and os.lstat(p).st_mtime < t0:
                    os.remove(p)
            except OSError:
                pass
        if VERBOSE:
            note(f"ran on {host}: sync {t1 - t0:.2f}s ({len(plan.dirs)} dirs, {len(plan.files)} files), "
                 f"run {t2 - t1:.2f}s, back {time.time() - t2:.2f}s ({len(changed)} files, {len(out['deleted'])} deleted)")
            for d in sorted(plan.dirs):
                note(f"  mirrored {d}")
        if out["rc"] != 0 and missing:
            note(f"this ran on {host}, which only has the files listed by B3D_VERBOSE=1; "
                 "if a file is missing there, rerun with B3D_LOCAL=1")
        return out["rc"]
    finally:
        if stdin_file:
            try:
                os.remove(stdin_file)
            except OSError:
                pass


def main():
    argv, cwd = sys.argv[1:], os.getcwd()
    host = remote_host()
    if host:
        try:
            sys.exit(run_remote(host, argv, cwd))
        except Local as e:
            if str(e):
                note(f"running locally: {e}")
    run_local(argv)


if __name__ == "__main__":
    main()
