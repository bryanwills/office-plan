# Reuses the buzz-agent-runner image for the buzz binary. Pin the same sha tag the cluster uses.
ARG RUNNER_TAG=sha-FILL
FROM ghcr.io/bryanwills/buzz-agent-runner:${RUNNER_TAG}
USER root
COPY requirements.txt /opt/bridge/requirements.txt
RUN python3 -m venv /opt/bridge-venv && /opt/bridge-venv/bin/pip install --no-cache-dir -r /opt/bridge/requirements.txt
COPY bridge.py /opt/bridge/bridge.py
USER agent
ENTRYPOINT []
CMD ["/opt/bridge-venv/bin/python", "/opt/bridge/bridge.py"]
