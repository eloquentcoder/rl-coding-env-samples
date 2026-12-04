# Agent environment for task-003. The module has no third-party dependencies,
# so the task builds and runs with networking disabled.
# For production delivery, pin the base image by digest (golang:1.24-bookworm@sha256:...).
FROM golang:1.24-bookworm

ENV GOTOOLCHAIN=local GOFLAGS=-mod=mod GOPROXY=off
RUN useradd --create-home agent

WORKDIR /workspace
COPY repo/ /workspace/
RUN chown -R agent:agent /workspace

# The grader is not in the image. At grading time mount:
#   tests/ -> /grader/tests (read-only)
# and run: bash /grader/tests/verify.sh
USER agent
RUN go build ./... && go vet ./...
CMD ["bash"]
