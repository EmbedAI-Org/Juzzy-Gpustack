#!/usr/bin/env bash

set -o errexit
set -o nounset
set -o pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
source "${REPO_ROOT}/backend/hack/lib/init.sh"

function check_prerequisites() {
  if ! command -v docker >/dev/null 2>&1; then
    gpustack::log::fatal "Docker is required to build and start GPUStack."
  fi
  if ! docker info >/dev/null 2>&1; then
    gpustack::log::fatal "The Docker daemon is not running or is not accessible."
  fi
  if ! docker compose version >/dev/null 2>&1; then
    gpustack::log::fatal "The Docker Compose plugin is required."
  fi
  if ! command -v curl >/dev/null 2>&1; then
    gpustack::log::fatal "curl is required to check the GPUStack health endpoint."
  fi
}

function wait_until_ready() {
  local timeout="${STARTUP_TIMEOUT:-600}"
  local deadline=$((SECONDS + timeout))
  local health_url="http://127.0.0.1:${HOST_PORT}/healthz"

  gpustack::log::info "Waiting for GPUStack at ${health_url}"
  while ((SECONDS < deadline)); do
    if curl --fail --silent --output /dev/null "${health_url}"; then
      gpustack::log::info "GPUStack is ready at http://127.0.0.1:${HOST_PORT}"
      return 0
    fi
    sleep 5
  done

  docker compose --file "${REPO_ROOT}/docker-compose.yml" logs --tail=100 gpustack-server
  gpustack::log::fatal "GPUStack did not become healthy within ${timeout} seconds."
}

check_prerequisites

if [[ -z "${GIT_COMMIT:-}" || "${GIT_COMMIT}" == "unknown" ]]; then
  GIT_COMMIT="local"
fi
if [[ -z "${GIT_VERSION:-}" || "${GIT_VERSION}" == "unknown" ]]; then
  GIT_VERSION="v0.0.0"
fi

export GIT_COMMIT
export GIT_VERSION
export GPUSTACK_UI_VERSION="${GPUSTACK_UI_VERSION:-${GIT_VERSION}}"
export GPUSTACK_TAG="${GPUSTACK_TAG:-local}"
export HOST_PORT="${HOST_PORT:-3001}"

gpustack::log::info "Building the frontend and backend into juzzy-gpustack:${GPUSTACK_TAG}"
docker compose --file "${REPO_ROOT}/docker-compose.yml" build gpustack-server

gpustack::log::info "Starting GPUStack"
docker compose --file "${REPO_ROOT}/docker-compose.yml" up -d gpustack-server

wait_until_ready
docker compose --file "${REPO_ROOT}/docker-compose.yml" ps gpustack-server
