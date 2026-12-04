# Agent environment for task-002. Everything is installed at build time,
# so the task runs with networking disabled.
# For production delivery, pin the base image by digest (python:3.12-slim@sha256:...).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN pip install "pytest==8.3.4" && useradd --create-home agent

WORKDIR /workspace
COPY repo/ /workspace/
RUN chown -R agent:agent /workspace

# The grader is not in the image. At grading time mount:
#   tests/ -> /grader/tests (read-only)
# and run: bash /grader/tests/verify.sh
USER agent
CMD ["bash"]
