from __future__ import annotations

import logging
from pathlib import Path

import pytest
from contributors_txt.extract_comment import extract_comment, main
from pytest_remaster import CaseData, GoldenMaster, discover_test_cases

CASES_DIR = Path(__file__).parent / "extract_cases"


@pytest.mark.parametrize("case", discover_test_cases(CASES_DIR))
def test_extract(
    case: CaseData,
    tmp_path: Path,
    golden_master: GoldenMaster,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    output = tmp_path / "out.json"
    main(
        [
            str(case.input / "contributors.txt"),
            "-a",
            str(case.input / "aliases.json"),
            "-o",
            str(output),
        ]
    )
    golden_master.check(output.read_text(encoding="utf8"), case.input / "expected.json")


def test_extract_conflicting_comments_raises(tmp_path: Path) -> None:
    contributors_path = tmp_path / "contributors.txt"
    contributors_path.write_text(
        "Contributors\n------------\n- Apple <apple@example.com>: likes dogs\n",
        encoding="utf8",
    )
    aliases_path = tmp_path / "aliases.json"
    aliases_path.write_text(
        '{"apple@example.com": {"mails": ["apple@example.com"], "name": "Apple",'
        ' "comment": ": loves cats"}}',
        encoding="utf8",
    )
    with pytest.raises(ValueError, match="Choose between : loves cats and"):
        extract_comment(contributors_path, aliases_path, tmp_path / "out.json")
