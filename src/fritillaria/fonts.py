"""Tell LibreOffice where the fonts of macOS are."""

from __future__ import annotations

import os
import sys
from pathlib import Path

# LibreOffice for macOS can run without finding the fonts of the system. The PDF it makes then lacks every letter
# that its own fonts do not have, such as all Japanese ones. The MobileAsset folders hold fonts macOS downloads.
MAC_FONTS = """<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "fonts.dtd">
<fontconfig>
<dir>/System/Library/Fonts</dir>
<dir>/Library/Fonts</dir>
<dir>~/Library/Fonts</dir>
<dir>/System/Library/AssetsV2/com_apple_MobileAsset_Font7</dir>
<dir>/System/Library/AssetsV2/com_apple_MobileAsset_Font8</dir>
<cachedir prefix="xdg">fontconfig</cachedir>
</fontconfig>
"""


def font_settings(folder: Path) -> dict[str, str]:
    """Return the environment variables that let LibreOffice find fonts, and write the file they name.

    Nothing is changed on other systems, or where the caller has already set ``FONTCONFIG_FILE``.

    Args:
        folder: Folder for the file. It must exist while LibreOffice runs.
    """
    if sys.platform != "darwin" or "FONTCONFIG_FILE" in os.environ:
        return {}

    path = folder / "fonts.conf"
    path.write_text(MAC_FONTS, encoding="utf-8")

    return {"FONTCONFIG_FILE": str(path)}
