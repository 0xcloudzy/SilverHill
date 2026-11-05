ARG BASE_IMAGE
FROM ${BASE_IMAGE}
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DATA_DIR=/data PORT=8080 HOST=0.0.0.0
COPY requirements.lock /opt/requirements.lock
COPY --chown=1000:1000 --chmod=0700 data-seed/ /data/
WORKDIR /workspace
COPY --chown=1000:1000 release/ /workspace/
USER 1000:1000
EXPOSE 8080
CMD ["python", "/workspace/server.py"]
