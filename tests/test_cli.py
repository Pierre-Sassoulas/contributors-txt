from __future__ import annotations

import runpy
import subprocess
import sys
from typing import TYPE_CHECKING

import pytest
from contributors_txt.__main__ import main
from contributors_txt.git import get_shortlog_output

if TYPE_CHECKING:
    from pathlib import Path


def _commit(repo: Path, name: str, mail: str, filename: str) -> None:
    (repo / filename).write_text(filename, encoding="utf8")
    subprocess.run(["git", "add", filename], cwd=repo, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            f"user.name={name}",
            "-c",
            f"user.email={mail}",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "--quiet",
            "-m",
            f"Add {filename}",
        ],
        cwd=repo,
        check=True,
    )


@pytest.fixture(name="repo")
def fixture_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    subprocess.run(["git", "init", "--quiet"], cwd=tmp_path, check=True)
    _commit(tmp_path, "Apple", "apple@example.com", "apple.txt")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_main_creates_then_updates(repo: Path) -> None:
    output = repo / "CONTRIBUTORS.txt"
    main(["-o", str(output)])
    assert "- Apple <apple@example.com>\n" in output.read_text(encoding="utf8")
    _commit(repo, "Banana", "banana@example.com", "banana.txt")
    main(["-o", str(output), "-v"])
    content = output.read_text(encoding="utf8")
    assert "autocompleted" in content
    assert "- Banana <banana@example.com>\n" in content


def test_main_with_aliases(repo: Path) -> None:
    aliases = repo / "aliases.json"
    aliases.write_text(
        '{"apple@example.com": {"mails": ["apple@example.com"], "name": "Red Apple"}}',
        encoding="utf8",
    )
    main(["-a", str(aliases)])
    content = (repo / "CONTRIBUTORS.txt").read_text(encoding="utf8")
    assert f"configuration in '{aliases}'" in content
    assert "- Red Apple <apple@example.com>\n" in content


def test_run_as_module(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["contributors-txt", "--no-bots"])
    # Already imported by this file, runpy warns if it is not re-imported
    monkeypatch.delitem(sys.modules, "contributors_txt.__main__")
    runpy.run_module("contributors_txt", run_name="__main__")
    assert (repo / "CONTRIBUTORS.txt").is_file()


def test_shortlog_failure_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_run(
        *_args: object, **_kwargs: object
    ) -> subprocess.CompletedProcess[bytes]:
        return subprocess.CompletedProcess([], 128, b"", b"not a git repository\n")

    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(RuntimeError, match="failed with code 128: not a git"):
        get_shortlog_output()


def test_shortlog_without_contributors_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_run(
        *_args: object, **_kwargs: object
    ) -> subprocess.CompletedProcess[bytes]:
        return subprocess.CompletedProcess([], 0, b"\n", b"")

    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(RuntimeError, match="returned no contributors"):
        get_shortlog_output()
