"""金钱卦（三硬币六次）：本卦 / 变卦编码（文王序同 Unicode U+4DC0 易学符号序）。"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from random import Random
from typing import Iterable, List, Tuple


class LineKind(IntEnum):
    OLD_YIN = 6    # 老阴，三背，静爻为阴，动
    YOUNG_YIN = 8  # 少阴，字面一、花背二
    YOUNG_YANG = 7  # 少阳，字面二、花背一
    OLD_YANG = 9    # 老阳，三字面，静爻为阳，动


# 下卦、上卦三爻二进制（由下至上为阳=1 阴=0）对应八卦符码；与维基「卦象列表」条目逐条核对，
# （下卦二进制,上卦二进制）→文王序索引 0〜63。（来源：维基“List of hexagrams of the I Ching”。）
_KW_LUT: dict[Tuple[int, int], int] = {
    (7, 7): 0,
    (0, 0): 1,
    (4, 2): 2,
    (2, 1): 3,
    (7, 2): 4,
    (2, 7): 5,
    (2, 0): 6,
    (0, 2): 7,
    (7, 3): 8,
    (6, 7): 9,
    (7, 0): 10,
    (0, 7): 11,
    (5, 7): 12,
    (7, 5): 13,
    (1, 0): 14,
    (0, 4): 15,
    (4, 6): 16,
    (3, 1): 17,
    (6, 0): 18,
    (0, 3): 19,
    (4, 5): 20,
    (5, 1): 21,
    (0, 1): 22,
    (4, 0): 23,
    (4, 7): 24,
    (7, 1): 25,
    (4, 1): 26,
    (3, 6): 27,
    (2, 2): 28,
    (5, 5): 29,
    (1, 6): 30,
    (3, 4): 31,
    (1, 7): 32,
    (7, 4): 33,
    (0, 5): 34,
    (5, 0): 35,
    (5, 3): 36,
    (6, 5): 37,
    (1, 2): 38,
    (2, 4): 39,
    (6, 1): 40,
    (4, 3): 41,
    (7, 6): 42,
    (3, 7): 43,
    (0, 6): 44,
    (3, 0): 45,
    (2, 6): 46,
    (3, 2): 47,
    (5, 6): 48,
    (3, 5): 49,
    (4, 4): 50,
    (1, 1): 51,
    (1, 3): 52,
    (6, 4): 53,
    (5, 4): 54,
    (1, 5): 55,
    (3, 3): 56,
    (6, 6): 57,
    (2, 3): 58,
    (6, 2): 59,
    (6, 3): 60,
    (1, 4): 61,
    (5, 2): 62,
    (2, 5): 63,
}

_HEX_NAMES_KW = (
    "乾",
    "坤",
    "屯",
    "蒙",
    "需",
    "讼",
    "师",
    "比",
    "小畜",
    "履",
    "泰",
    "否",
    "同人",
    "大有",
    "谦",
    "豫",
    "随",
    "蛊",
    "临",
    "观",
    "噬嗑",
    "贲",
    "剥",
    "复",
    "无妄",
    "大畜",
    "颐",
    "大过",
    "坎",
    "离",
    "咸",
    "恒",
    "遯",
    "大壮",
    "晋",
    "明夷",
    "家人",
    "睽",
    "蹇",
    "解",
    "损",
    "益",
    "夬",
    "姤",
    "萃",
    "升",
    "困",
    "井",
    "革",
    "鼎",
    "震",
    "艮",
    "渐",
    "归妹",
    "丰",
    "旅",
    "巽",
    "兑",
    "涣",
    "节",
    "中孚",
    "小过",
    "既济",
    "未济",
)


def trigram_bits(lines: Tuple[int, int, int]) -> int:
    """由下至上三爻，阳爻=1 阴爻=0，编成 3 比特（与同维基八卦符 ☰⋯☷ 一致）。"""
    a, b, c = lines
    return (c << 2) | (b << 1) | a


@dataclass(frozen=True)
class ThrowOutcome:
    yang_count: int  # 「字面」（阳）朝上枚数 0〜3


def classify_line_rng(rng: Random) -> ThrowOutcome:
    cnt = sum(1 for _ in range(3) if rng.random() < 0.5)
    return ThrowOutcome(cnt)


def outcome_to_kind(o: ThrowOutcome) -> LineKind:
    return {
        0: LineKind.OLD_YIN,
        1: LineKind.YOUNG_YIN,
        2: LineKind.YOUNG_YANG,
        3: LineKind.OLD_YANG,
    }[o.yang_count]


def kinds_to_lines(line_kinds: Iterable[LineKind]) -> Tuple[Tuple[int, int, int], Tuple[int, int, int]]:
    lk = list(line_kinds)
    assert len(lk) == 6
    bits: List[int] = []
    for k in lk:
        if k in (LineKind.OLD_YIN, LineKind.YOUNG_YIN):
            bits.append(0)
        else:
            bits.append(1)
    return tuple(bits[0:3]), tuple(bits[3:6])


def changed_lines(line_kinds: Iterable[LineKind]) -> Tuple[Tuple[int, int, int], Tuple[int, int, int]]:
    lk = list(line_kinds)
    assert len(lk) == 6
    cb: List[int] = []
    for k in lk:
        if k == LineKind.OLD_YIN:
            cb.append(1)
        elif k == LineKind.OLD_YANG:
            cb.append(0)
        elif k == LineKind.YOUNG_YANG:
            cb.append(1)
        else:
            cb.append(0)
    return tuple(cb[0:3]), tuple(cb[3:6])


def encode_kw(lower_yang_bits: Tuple[int, int, int], upper_yang_bits: Tuple[int, int, int]) -> Tuple[int, str, str]:
    """(文王索引 0-63，卦名，易学符号 U+4DC0 起)。"""
    lw = trigram_bits(lower_yang_bits)
    uw = trigram_bits(upper_yang_bits)
    try:
        idx = _KW_LUT[(lw, uw)]
    except KeyError as exc:  # pragma: no cover
        raise ValueError(f"无效的上下卦组合 {(lw):03b} / {(uw):03b}") from exc
    return idx, _HEX_NAMES_KW[idx], chr(0x4DC0 + idx)


def describe_line(kind: LineKind) -> str:
    return {
        LineKind.OLD_YIN: "老阴 ○○○（三花背／三阴，× 动）",
        LineKind.YOUNG_YIN: "少阴 ⚊（一字面二花背，静阴）",
        LineKind.YOUNG_YANG: "少阳 ⚋（二字面一花背，静阳）",
        LineKind.OLD_YANG: "老阳 ◉◉◉（三字面／三阳，〇 动）",
    }[kind]


def moving_line_indices(line_kinds: List[LineKind]) -> List[int]:
    """动爻自下而上为第 1〜6 爻。"""
    return [i + 1 for i, k in enumerate(line_kinds) if k in (LineKind.OLD_YIN, LineKind.OLD_YANG)]
