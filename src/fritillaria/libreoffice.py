"""Run LibreOffice once per conversion, in a throwaway profile."""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

from fritillaria.fonts import font_settings

AS_SHOWN_CSV = "csv:Text - txt - csv (StarCalc):44,34,76,1,,0,false,true,true,false,false,-1"
"""Every sheet as UTF-8 CSV. The third ``true`` writes values as displayed; ``-1`` exports all sheets."""

MAC_BINARY = "/Applications/LibreOffice.app/Contents/MacOS/soffice"

# Never run macros and never refresh links to other files: the input may come from anyone.
PROFILE_SETTINGS = """<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema">
<item oor:path="/org.openoffice.Office.Common/Security/Scripting">
<prop oor:name="DisableMacrosExecution" oor:op="fuse"><value>true</value></prop></item>
<item oor:path="/org.openoffice.Office.Calc/Content/Update">
<prop oor:name="Link" oor:op="fuse"><value>2</value></prop></item>
<item oor:path="/org.openoffice.Office.Writer/Content/Update">
<prop oor:name="Link" oor:op="fuse"><value>0</value></prop></item>
</oor:items>
"""


class ConversionError(RuntimeError):
    """LibreOffice is missing, failed, or took too long."""


def find_binary() -> str:
    """Return the path of ``soffice``.

    Raises:
        ConversionError: LibreOffice is not installed.
    """
    found = shutil.which("soffice") or (MAC_BINARY if Path(MAC_BINARY).exists() else None)

    if found is None:
        raise ConversionError("LibreOffice (soffice) was not found")

    return found


def _run(command: list[str], timeout: float, settings: dict[str, str]) -> str:
    """Run a command and stop the whole process group on timeout; ``soffice`` starts a child of its own."""
    env = {**os.environ, **settings}

    # In the C locale LibreOffice cannot write file names with non-ASCII sheet names.
    if sys.platform != "darwin":
        env["LC_ALL"] = "C.UTF-8"

    process = subprocess.Popen(
        command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, start_new_session=True
    )

    try:
        return process.communicate(timeout=timeout)[0]
    except subprocess.TimeoutExpired as error:
        os.killpg(process.pid, signal.SIGKILL)
        process.communicate()

        raise ConversionError(f"LibreOffice did not finish within {timeout:g} seconds") from error


def convert(source: Path, target: str, folder: Path, timeout: float = 180) -> list[Path]:
    """Convert ``source`` into ``folder`` and return the new files.

    Args:
        source: File to convert.
        target: Value for ``--convert-to``, such as ``pdf`` or ``AS_SHOWN_CSV``.
        folder: Empty folder for the output.
        timeout: Limit in seconds.

    Raises:
        ConversionError: Nothing was written, or the limit was reached.
    """
    folder.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="fritillaria-") as profile:
        user = Path(profile, "user")
        user.mkdir()
        (user / "registrymodifications.xcu").write_text(PROFILE_SETTINGS, encoding="utf-8")
        command = [find_binary(), f"-env:UserInstallation={Path(profile).as_uri()}", "--headless", "--norestore"]

        # Only a PDF is drawn with fonts, and looking through all of them takes time.
        settings = font_settings(Path(profile)) if target == "pdf" else {}
        log = _run([*command, "--convert-to", target, "--outdir", str(folder), str(source)], timeout, settings)

    # A run that breaks off leaves a lock file and a half-written file with other endings.
    files = sorted(p for p in folder.iterdir() if p.suffix == "." + target.split(":")[0])

    if not files:
        raise ConversionError(f"LibreOffice wrote nothing: {log.strip()[-300:]}")

    return files
