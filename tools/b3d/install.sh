#!/usr/bin/env bash
# Shared build123d toolchain for every STEP project on this machine:
#   ~/.local/share/3d-modeling/b3d-venv   build123d (OCCT), manifold3d, numpy
#   ~/.local/bin/b3dpy                     that python, via tools/b3d/b3dpy.py (scadview finds it on PATH)
#   ~/.local/bin/stldiff                   mesh-boolean diff of two STLs (tools/b3d/stldiff.py)
# Python 3.13: OCP (OCCT's bindings) ships wheels for it; 3.14 lags.
# Re-run to upgrade. Needs uv.
#
#   install.sh                  this machine only
#   install.sh --remote HOST    also make HOST the render box: b3dpy and stldiff then run
#                               there (see b3dpy.py). HOST needs ssh access and docker, and
#                               the same uid as here. Builds the b3d-worker image from this
#                               venv's exact versions and (re)starts the container.
#                               It gets one thread per physical core (as fast as all of
#                               them for OCCT, and cooler); B3D_REMOTE_CPUSET=0-3 overrides.
#   install.sh --no-remote      back to running here
# A plain re-run keeps the render box and rebuilds its image to match the upgraded venv.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
venv=${B3D_VENV:-$HOME/.local/share/3d-modeling/b3d-venv}
conf=$HOME/.config/b3d/remote
remote=$(cat "$conf" 2>/dev/null || true)
case "${1:-}" in
  --remote)    remote=${2:?--remote HOST} ;;
  --no-remote) remote=; rm -f "$conf" ;;
  "") ;;
  *) echo "usage: install.sh [--remote HOST | --no-remote]" >&2; exit 2 ;;
esac

mkdir -p "$(dirname "$venv")" "$HOME/.local/bin"
[ -x "$venv/bin/python" ] || uv venv -q -p 3.13 "$venv"
uv pip install -q -p "$venv/bin/python" -U "build123d>=0.13" manifold3d numpy
cat > "$HOME/.local/bin/b3dpy" <<W
#!/usr/bin/env bash
# build123d python (tools/b3d/install.sh): on the render box if one is set, else here.
B3D_VENV="$venv" exec python3 "$here/b3dpy.py" "\$@"
W
cat > "$HOME/.local/bin/stldiff" <<W
#!/usr/bin/env bash
B3D_VENV="$venv" exec python3 "$here/b3dpy.py" "$here/stldiff.py" "\$@"
W
chmod +x "$HOME/.local/bin/b3dpy" "$HOME/.local/bin/stldiff"
"$venv/bin/python" -c "import build123d, manifold3d; print('build123d', build123d.__version__, '| manifold3d ok')"

if [ -n "$remote" ]; then
  echo "render box: $remote"
  ssh "$remote" 'mkdir -p ~/.cache/b3d-remote/image ~/.cache/b3d-remote/root/home ~/.cache/b3d-remote/root/tmp'
  uv pip freeze -q -p "$venv/bin/python" | ssh "$remote" 'cat > ~/.cache/b3d-remote/image/requirements.txt'
  scp -q "$here/remote/Dockerfile" "$remote:.cache/b3d-remote/image/Dockerfile"
  ssh "$remote" "set -e
    cd ~/.cache/b3d-remote
    docker build -q -t b3d-worker image
    docker rm -f b3d-worker >/dev/null 2>&1 || true
    cpus=${B3D_REMOTE_CPUSET:-}
    [ -n \"\$cpus\" ] || cpus=\$(cut -d, -f1 /sys/devices/system/cpu/cpu[0-9]*/topology/thread_siblings_list | cut -d- -f1 | sort -un | paste -sd,)
    docker run -d --name b3d-worker --init --restart unless-stopped --user \$(id -u):\$(id -g) \
      --cpuset-cpus \$cpus --cpu-shares 256 -e HOME='$HOME' -e TMPDIR=/var/tmp \
      -v \$PWD/root/home:/home -v \$PWD/root/tmp:/tmp b3d-worker >/dev/null
    docker exec b3d-worker python -c \"import build123d, manifold3d; print('b3d-worker on', '$remote', '| build123d', build123d.__version__, '| cpus \$cpus')\""
  mkdir -p "$(dirname "$conf")"; echo "$remote" > "$conf"
fi
