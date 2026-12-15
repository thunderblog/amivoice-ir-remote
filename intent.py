"""AmiVoice の認識結果（文字）から、Pico に送るコマンド名を決める.

ハードウェアにも API にも触らないので、PC の pytest だけで確かめられる。
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    """all_of の語をすべて含み、any_of の語をどれか1つ含めば一致."""

    cmd: str
    all_of: tuple[str, ...]
    any_of: tuple[str, ...]


# 上から順に調べる。「音量」を含む文は電源より先に判定する
RULES: tuple[Rule, ...] = (
    Rule("tv_vol_up", ("音量",), ("上げ", "あげ", "大きく", "おおきく", "プラス")),
    Rule("tv_vol_down", ("音量",), ("下げ", "さげ", "小さく", "ちいさく", "マイナス")),
    Rule("tv_power", ("テレビ",), ("つけ", "付け", "消し", "けし", "オン", "オフ", "電源")),
    Rule("recorder", ("レコーダー",), ("つけ", "付け", "消し", "けし", "オン", "オフ", "電源")),
)

_PUNCT = re.compile(r"[\s、。，．,.!?！？「」]")


def normalize(text: str) -> str:
    """全角・半角をそろえて、句読点と空白を消す."""
    return _PUNCT.sub("", unicodedata.normalize("NFKC", text))


def to_command(text: str) -> str | None:
    """認識結果からコマンド名を返す。当てはまらなければ None."""
    t = normalize(text)
    for rule in RULES:
        if all(w in t for w in rule.all_of) and any(w in t for w in rule.any_of):
            return rule.cmd
    return None
