"""What a broken-off run of LibreOffice leaves behind is not taken for its result."""

from __future__ import annotations

from pathlib import Path

import pytest

from fritillaria import ConversionError, libreoffice


def test_leftovers_are_not_a_result(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def broken_off(command: list[str], timeout: float, settings: dict[str, str]) -> str:
        folder = Path(command[command.index("--outdir") + 1])
        (folder / ".~lock.a.pdf#").write_text("lock")
        (folder / "lu1.tmp").write_text("half")

        return "the last words"

    monkeypatch.setattr(libreoffice, "find_binary", lambda: "soffice")
    monkeypatch.setattr(libreoffice, "_run", broken_off)

    with pytest.raises(ConversionError, match="wrote nothing: the last words"):
        libreoffice.convert(tmp_path / "a.docx", "pdf", tmp_path / "out")
