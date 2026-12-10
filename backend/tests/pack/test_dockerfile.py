import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCKERFILE = REPO_ROOT / "pack" / "Dockerfile"


def test_the_image_excludes_mig_declarations_from_mirroring():
    # Mirrored deployment copies the worker container's env into every model
    # pod it deploys. NVIDIA_MIG_CONFIG_DEVICES and NVIDIA_MIG_MONITOR_DEVICES
    # (declared for the worker's MIG visibility) are only legal in a
    # privileged container: the NVIDIA runtime's CDI modifier rejects a
    # non-privileged model pod carrying them. The image must name both in the
    # mirrored-environment ignore list, with ";" — the separator the runtime
    # parses this variable with.
    content = DOCKERFILE.read_text(encoding="utf-8")
    match = re.search(
        r'GPUSTACK_RUNTIME_DEPLOY_MIRRORED_DEPLOYMENT_IGNORE_ENVIRONMENTS="([^"]*)"',
        content,
    )
    assert match is not None
    ignored = match.group(1).split(";")
    assert "NVIDIA_MIG_CONFIG_DEVICES" in ignored
    assert "NVIDIA_MIG_MONITOR_DEVICES" in ignored


def test_the_image_packages_the_frontend_built_from_the_same_source_tree():
    content = DOCKERFILE.read_text(encoding="utf-8")

    assert "FROM node:22-bookworm-slim AS frontend-build" in content
    assert "pnpm install --frozen-lockfile" in content
    assert "ARG UI_DOWNLOAD=false" in content
    assert (
        "--mount=type=bind,from=frontend-build,source=/frontend/dist,"
        "target=/mnt/gpustack-ui" in content
    )
    assert content.index("cp -a /mnt/gpustack-ui/.") < content.index(
        "UV_NO_DEV=1 make build"
    )


def test_system_python_bootstraps_pip_for_the_buildkit_stage():
    content = DOCKERFILE.read_text(encoding="utf-8")
    system_python_branch = content[
        content.index("Skipping Python upgrade") : content.index(
            "# Add deadsnakes PPA"
        )
    ]

    assert "get-pip.py" in system_python_branch
    assert system_python_branch.index("get-pip.py") < system_python_branch.index(
        "exit 0"
    )


def test_the_dedicated_build_image_allows_system_python_package_installs():
    content = DOCKERFILE.read_text(encoding="utf-8")

    assert "PIP_BREAK_SYSTEM_PACKAGES=1" in content
    assert "UV_BREAK_SYSTEM_PACKAGES=1" in content


def test_the_backend_package_uses_a_valid_version_without_git_metadata():
    content = DOCKERFILE.read_text(encoding="utf-8")

    assert "ARG GIT_VERSION=v0.0.0" in content
    assert "export VERSION=${GIT_VERSION}" in content
    assert content.index("export VERSION=${GIT_VERSION}") < content.index(
        "UV_NO_DEV=1 make build"
    )

    build_script = (REPO_ROOT / "hack" / "build.sh").read_text(encoding="utf-8")
    assert 'git -C "${ROOT_DIR}" rev-parse --is-inside-work-tree' in build_script


def test_the_final_image_verifies_gosu_for_embedded_postgresql():
    content = DOCKERFILE.read_text(encoding="utf-8")

    assert "rm -f /etc/apt/sources.list.d/pgdg.list" in content
    assert "command -v gosu" in content
    assert "gosu --version" in content
    assert content.index("rm -f /etc/apt/sources.list.d/pgdg.list") < content.index(
        "command -v gosu"
    )
    assert content.index("gosu --version") > content.index(
        "## Install the user documentation"
    )
    assert content.index("gosu --version") < content.index(
        "ENTRYPOINT [ \"/usr/bin/entrypoint.sh\" ]"
    )
