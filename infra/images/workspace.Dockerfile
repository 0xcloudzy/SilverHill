ARG BASE_IMAGE
ARG TOOLS_IMAGE
FROM ${TOOLS_IMAGE} AS tools
FROM ${BASE_IMAGE}
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp
COPY --chmod=0555 workspace_client.py /usr/local/bin/silverhill
COPY --from=tools --chmod=0555 /bin/busybox /usr/local/bin/vi
WORKDIR /workspace/challenges
USER 1000:1000
CMD ["python", "-I", "-B", "-c", "import time; time.sleep(2147483647)"]
