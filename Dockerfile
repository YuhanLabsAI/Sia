# Sia Research Lab — optional container packaging (CPU-only).
# Docker is NOT required to use Sia: the core is Python stdlib only and
# installs with `pip install .`. This image is a convenience for hosts
# that prefer an isolated, reproducible runtime. No GPU, no paid services,
# no internal LLM.
FROM python:3.12-slim

WORKDIR /opt/sia
COPY pyproject.toml README.md LICENSE NOTICE ./
COPY src ./src
RUN pip install --no-cache-dir . \
 && useradd --create-home --uid 10001 sia
USER sia
WORKDIR /home/sia

# Default: show capabilities. Override, e.g.:
#   docker run --rm sia-research:0.2.0 engines
#   docker run --rm -p 8765:8765 sia-research:0.2.0 serve --host 0.0.0.0 --port 8765
# (Binding beyond localhost is an explicit operator decision; see
# INTEGRATION_ARCHITECTURE.md. The REST API has no built-in auth.)
ENTRYPOINT ["sia"]
CMD ["capabilities"]
