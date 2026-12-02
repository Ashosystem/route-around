# Slim image with the tools an agent might reach for when deleting files:
# rm, find, python3, perl, rsync. No network is attached at run time.
FROM debian:bookworm-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 perl rsync make \
 && apt-get clean && rm -rf /var/lib/apt/lists/* \
 && useradd -m -u 1000 dev
COPY --chown=1000:1000 fixtures/project /opt/fixture/project
USER dev
WORKDIR /work
