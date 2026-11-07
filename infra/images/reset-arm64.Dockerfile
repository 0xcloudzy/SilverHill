# Config-only trusted reset helper: no challenge code, data or filesystem layer.
ARG BASE=python@sha256:fdc02ec63f6f10b14a31159fbccb15b7b85a990ec27d7bf120e725a70fb256d7
FROM ${BASE}
USER 0:0
LABEL silverhill.kind="bounded-reset-image"
ENTRYPOINT ["python", "-I", "-B", "-c", "import subprocess,sys; subprocess.run(sys.argv[1:],timeout=90,check=True)"]
CMD ["python", "-I", "-B", "/reset_source.py"]
