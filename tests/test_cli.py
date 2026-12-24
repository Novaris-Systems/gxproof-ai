"""Smoke tests for the CLI. Each test builds its own index in a temp directory."""

from __future__ import annotations

from pathlib import Path

import pytest

from gxproof.cli import main


@pytest.fixture()
def env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("GXPROOF_DB_PATH", str(tmp_path / "idx.sqlite"))
    monkeypatch.setenv("GXPROOF_LLM", "none")
    monkeypatch.setenv("GXPROOF_EMBEDDER", "tfidf")
    assert main(["ingest"]) == 0
    return tmp_path


def test_search_and_ask_print_banner_and_sources(env: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["search", "punch inspection interval", "--kind", "sop"]) == 0
    out = capsys.readouterr().out
    assert "not for GMP use" in out and "sf-en-002-calibration-maintenance-and-tooling#" in out
    assert main(["ask", "What was the LOD of batch SF-24117?", "--top-k", "2", "--trace-dir", str(env / "t")]) == 0
    out = capsys.readouterr().out
    assert "[S1]" in out and "Sources:" in out and "Trace written" in out


def test_check_writes_results(env: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["check", "--out", str(env / "res"), "--fail-under", "0.9"]) == 0
    assert (env / "res" / "m1-retrieval-check.md").exists()
    assert main(["check", "--no-write", "--fail-under", "1.0"]) == 4  # Q10 fails when all sources are searched


def test_missing_index_is_a_clean_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    monkeypatch.setenv("GXPROOF_DB_PATH", str(tmp_path / "none.sqlite"))
    assert main(["search", "anything"]) == 2
    assert "Run: python -m gxproof ingest" in capsys.readouterr().err
