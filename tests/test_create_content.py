from __future__ import annotations

import json
from pathlib import Path

import pytest
from contributors_txt.aliases import get_aliases
from contributors_txt.create_content import create_content
from pytest_remaster import CaseData, GoldenMaster, discover_test_cases

CASES_DIR = Path(__file__).parent / "create_content_cases"


@pytest.mark.parametrize("case", discover_test_cases(CASES_DIR))
def test_create_content(
    case: CaseData,
    golden_master: GoldenMaster,
    caplog: pytest.LogCaptureFixture,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 'foo.conf' must not exist, merged aliases are then not saved
    monkeypatch.chdir(tmp_path)
    shortlog = (case.input / "shortlog").read_text(encoding="utf8")
    flags_path = case.input / "flags.json"
    flags = json.loads(flags_path.read_text()) if flags_path.exists() else {}
    aliases_path = case.input / "aliases.json"
    result = create_content(
        aliases=get_aliases(aliases_path) if aliases_path.exists() else [],
        shortlog_output=shortlog,
        configuration_file="foo.conf",
        no_bots=flags.get("no_bots", False),
    )
    if flags.get("expect_no_warning"):
        assert not caplog.records
    if expected_warning := flags.get("expect_warning"):
        assert any(expected_warning in r.getMessage() for r in caplog.records)
    golden_master.check(result, case.input / "expected.txt")
