"""pyproject version and package __version__ must stay in sync."""
import re
from pathlib import Path

import pytest

import compoundops

REPO = Path(__file__).resolve().parents[1]


def test_version_sync():
    pyproject = (REPO / "pyproject.toml").read_text(encoding="utf-8")
    m = re.search(r'^version = "(.+)"$', pyproject, flags=re.M)
    assert m, "pyproject version line missing"
    assert m.group(1) == compoundops.__version__


def test_cli_version_flag(capsys):
    from compoundops.cli.main import main

    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert compoundops.__version__ in capsys.readouterr().out


def test_chinese_manual_declares_the_package_version():
    """#18: the cover, chapter 1 and chapter 2 each state the release the
    manual describes, and a missed edit used to pass every check."""
    manual = (REPO / "docs" / "manual-zh.md").read_text(encoding="utf-8")
    declared = re.findall(r"本手册对应[^\n]*?\*\*v(\d+\.\d+\.\d+)\*\*", manual)
    assert len(declared) >= 3, f"only {len(declared)} version declarations found"
    stale = [v for v in declared if v != compoundops.__version__]
    assert not stale, f"manual declares {stale}; the package is {compoundops.__version__}"
