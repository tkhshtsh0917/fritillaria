"""Tell labels, units and headings apart by their text."""

from __future__ import annotations

import re
import unicodedata

from fritillaria.model import Cell

LONGEST_LABEL = 60
SHORTEST_HEADING = 4
LETTERS = re.compile(r"[^\W\d_]")
FIELD_CODE = re.compile(r"[A-Za-z]{1,2}\d{1,3}")
CHOICE = re.compile(r"\w{1,3}([・/／]\w{1,3})+")
SHORT_LABELS = frozenset("計新旧額量")
NOTES = ("※", "(注", "注)", "←", "→")
UNITS = frozenset(
    "円 千円 万円 百万円 銭 % ％ kg g t トン m cm mm km m2 m3 a ha l ml kl kw kwh ℃ 人 名 台 両 個 枚 本 件 回 冊 部 社 "
    "箇所 か所 ヶ所 戸 棟 室 床 頭 羽 袋 箱 式 点 歳 才 日 年 月 時 分 秒 時間 分間 日間 か月 ヶ月 年間 年度 号 条 項 "
    "殿 様 御中 まで から 迄 県 市 区 町 村".split()
)
PLACES = frozenset("営業所 支店 出張所 工場 事業所 店 課 部".split())


def key(text: str) -> str:
    """Text for comparing: one width, no spaces."""
    return "".join(unicodedata.normalize("NFKC", text).split())


def is_unit(cell: Cell) -> bool:
    return key(cell.text).strip("()").lower() in UNITS | PLACES


def with_unit(text: str, after: Cell | None) -> str:
    """Add the printed text right after a value when it completes it: ``12`` and ``kg``, or a name and ``Branch``."""
    if after is None or not is_unit(after):
        return text

    return text + key(after.text) if text[-1:].isdigit() or key(after.text) in PLACES else text


def _is_code(text: str) -> bool:
    return CHOICE.fullmatch(text) is not None or FIELD_CODE.fullmatch(text) is not None


def is_label(cell: Cell) -> bool:
    text = key(cell.text)

    if text in SHORT_LABELS:
        return True

    wordy = 2 <= len(text) <= LONGEST_LABEL and LETTERS.search(text) is not None

    return wordy and not is_unit(cell) and not _is_code(text) and not text.startswith(NOTES)


def is_heading(cell: Cell) -> bool:
    text = key(cell.text)
    plain = not text.startswith("(") and not text.endswith((".", "。", "、"))

    return is_label(cell) and len(text) >= SHORTEST_HEADING and plain
