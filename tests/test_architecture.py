"""AC-US-OPS-09.1 — قراردادهای import-linter باید در CI سبز باشند.

چرا تست و نه فقط hook: قراردادها بخشی از پذیرش معماری‌اند (BR-45)؛ اگر فقط در pre-commit
باشند، با `--no-verify` دور زده می‌شوند و مرز ماژول‌ها بی‌صدا می‌شکند.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def _lint_imports_executable() -> str:
    candidate = Path(sys.executable).with_name("lint-imports")
    if candidate.exists():
        return str(candidate)
    from_path = shutil.which("lint-imports")
    assert from_path, "lint-imports نصب نیست؛ dev extras را نصب کنید"
    return from_path


def test_import_contracts_are_kept() -> None:
    result = subprocess.run(
        [_lint_imports_executable()],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, (
        f"نقض قرارداد معماری:\n--- stdout ---\n{result.stdout}\n--- stderr ---\n{result.stderr}"
    )
