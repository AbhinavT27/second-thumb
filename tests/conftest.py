import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
RUNS = ROOT / "tests" / "runs"
FIXTURES = ROOT / "tests" / "fixtures"
SAMPLES = ROOT / "samples"
sys.path.insert(0, str(SCRIPTS))


def run_script(name, *args, cwd=None):
    """Run a script as the user would; returns CompletedProcess (text)."""
    return subprocess.run(
        [sys.executable, str(SCRIPTS / name), *map(str, args)],
        capture_output=True, text=True, cwd=cwd, encoding="utf-8",
    )


@pytest.fixture
def run():
    return run_script
