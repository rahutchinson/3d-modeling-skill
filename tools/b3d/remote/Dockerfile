# b3d-worker: the same build123d environment as the client's venv, on the
# render box. Built by tools/b3d/install.sh --remote HOST from the venv's
# `pip freeze` (requirements.txt), so both sides run identical versions.
FROM python:3.13-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends libgl1 libx11-6 libxext6 libxrender1 libfontconfig1 fonts-liberation \
 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt /opt/b3d/requirements.txt
RUN pip install --no-cache-dir --root-user-action=ignore -r /opt/b3d/requirements.txt
CMD ["sleep", "infinity"]
