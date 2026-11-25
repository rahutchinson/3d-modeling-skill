#!/usr/bin/env python3
"""Runs inside the b3d-worker container, started by the b3dpy client:

    runner.py <base64 json job>

job: id, cwd, argv (python's argv), stdin (file or null), watch (paths whose
changes go back to the client), mkdirs, timeout.

The client holds this process's stdin open for as long as it is alive. EOF
there means the client went away (Ctrl-C, killed, connection lost), and the
job's whole process group is killed, so nothing keeps running unattended.
Writes /tmp/.b3d-jobs/<id>.json = {rc, changed, deleted} and exits with rc.
"""
import base64, json, os, signal, subprocess, sys, threading, time

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv"}
JOBS = "/tmp/.b3d-jobs"


def snapshot(roots):
    seen = {}

    def add(p):
        try:
            seen[p] = os.lstat(p).st_ctime_ns
        except OSError:
            pass

    for r in roots:
        if not os.path.isdir(r) or os.path.islink(r):
            if os.path.lexists(r):
                add(r)
            continue
        for dp, dns, fns in os.walk(r):
            dns[:] = [d for d in dns if d not in SKIP_DIRS]
            for f in fns:
                if not f.endswith(".pyc"):
                    add(os.path.join(dp, f))
    return seen


def main():
    job = json.loads(base64.b64decode(sys.argv[1]))
    os.makedirs(JOBS, exist_ok=True)
    for f in os.listdir(JOBS):   # results nobody collected
        p = os.path.join(JOBS, f)
        try:
            if time.time() - os.path.getmtime(p) > 86400:
                os.remove(p)
        except OSError:
            pass
    for d in job["mkdirs"]:
        os.makedirs(d, exist_ok=True)
    before = snapshot(job["watch"])
    try:
        os.nice(5)
    except OSError:
        pass
    stdin = open(job["stdin"], "rb") if job.get("stdin") else subprocess.DEVNULL
    proc = subprocess.Popen([sys.executable, *job["argv"]], cwd=job["cwd"], stdin=stdin, start_new_session=True)
    gone = threading.Event()

    def kill():
        for sig in (signal.SIGTERM, signal.SIGKILL):
            try:
                os.killpg(proc.pid, sig)
            except ProcessLookupError:
                return
            try:
                proc.wait(3)
                return
            except subprocess.TimeoutExpired:
                pass

    def watch_client():
        try:
            while os.read(0, 4096):
                pass
        except OSError:
            pass
        gone.set()
        kill()

    threading.Thread(target=watch_client, daemon=True).start()
    try:
        rc = proc.wait(job.get("timeout") or None)
    except subprocess.TimeoutExpired:
        kill()
        print(f"b3dpy: killed after {job['timeout']} s on the render box (B3D_TIMEOUT)", file=sys.stderr)
        rc = 124
    if gone.is_set():
        rc = 130
    after = snapshot(job["watch"])
    out = {"rc": rc,
           "changed": sorted(p for p, c in after.items() if before.get(p) != c),
           "deleted": sorted(set(before) - set(after))}
    f = os.path.join(JOBS, job["id"] + ".json")
    with open(f + ".tmp", "w") as fh:
        json.dump(out, fh)
    os.replace(f + ".tmp", f)
    sys.exit(rc if 0 <= rc < 256 else 1)


if __name__ == "__main__":
    main()
