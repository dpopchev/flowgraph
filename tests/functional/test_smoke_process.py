"""The smoke test of fgraph as a process: the installed script runs and exits with zero.

Every other test drives fgraph in process; this one starts the console script the wheel installs,
once, in an empty record, and checks its exit status (F-0047#1, U-0091#2).
"""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.functional


def test_the_installed_fgraph_script_runs_status_in_an_empty_record(tmp_path: Path) -> None:
    script = shutil.which("fgraph", path=str(Path(sys.executable).parent))
    assert script is not None, "the fgraph script is not installed beside the interpreter"
    (tmp_path / ".fgraph").mkdir()
    done = subprocess.run(
        [script, "status"], cwd=tmp_path, capture_output=True, text=True, timeout=60, check=False
    )
    assert done.returncode == 0
