# Context: reviewed frozen FAUST source/assets/schema, native wheels and hash lock.
# No credentials or generated deployment configuration belong in this context.
ARG BASE=python@sha256:fdc02ec63f6f10b14a31159fbccb15b7b85a990ec27d7bf120e725a70fb256d7
FROM ${BASE}
ARG SOURCE_REVISION
ARG SUDO_VERSION
LABEL org.opencontainers.image.source="https://github.com/fausecteam/ctf-gameserver"
LABEL org.opencontainers.image.revision="${SOURCE_REVISION}"
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update \
    && apt-get install -y --no-install-recommends --no-upgrade "sudo=${SUDO_VERSION}" \
    && rm -rf /var/lib/apt/lists/*
COPY wheels/ /opt/silverhill-build/wheels/
COPY requirements.lock /opt/silverhill-build/requirements.lock
RUN python -m pip install --no-cache-dir --no-compile --no-index --no-deps --require-hashes \
      --find-links=/opt/silverhill-build/wheels -r /opt/silverhill-build/requirements.lock \
    && python -m pip check \
    && rm -rf /opt/silverhill-build
COPY faust/ /opt/faust/
WORKDIR /opt/faust
COPY verify_game_image.py /tmp/verify_game_image.py
RUN chmod 0755 /opt/faust/examples/checker/example_checker.py \
    && python -I -B /tmp/verify_game_image.py && rm /tmp/verify_game_image.py
CMD ["python3"]
