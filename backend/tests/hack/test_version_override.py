import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
VERSION_SCRIPT = REPO_ROOT / "hack" / "lib" / "version.sh"


def test_explicit_version_override_without_git_metadata(temp_dir):
    command = f'''
        set -o errexit
        set -o nounset
        set -o pipefail
        source "{VERSION_SCRIPT}"
        VERSION="v0.0.0"
        gpustack::version::get_version_vars
        printf '%s' "${{GIT_VERSION}}"
    '''

    result = subprocess.run(
        ["bash", "-c", command],
        cwd=temp_dir,
        check=True,
        capture_output=True,
        text=True,
    )

    assert result.stdout == "v0.0.0"
