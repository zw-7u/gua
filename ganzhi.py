"""公历四柱：日干日支（JDN）、年柱立春换岁、月柱节气近似、时辰五鼠遁。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import math

STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"


@dataclass(frozen=True)
class FourPillars:
    """每项（天干，地支）。"""
    year: tuple[str, str]
    month: tuple[str, str]
    day: tuple[str, str]
    hour: tuple[str, str]
    caveat: str


def _julian_day_number(y: int, m: int, d: int) -> int:
    a = (14 - m) // 12
    yy = y + 4800 - a
    mm = m + 12 * a - 3
    return d + (153 * mm + 2) // 5 + 365 * yy + yy // 4 - yy // 100 + yy // 400 - 32045


def _day_ganzhi(dt: datetime) -> tuple[str, str]:
    """日干支与日界按公历日（专业界以夜半子正有不同口径）。"""
    jdn = _julian_day_number(dt.year, dt.month, dt.day)
    ix = (jdn + 10) % 60
    return STEMS[ix % 10], BRANCHES[ix % 12]


def _chinese_year_number(dt: datetime) -> int:
    y, m, d = dt.year, dt.month, dt.day
    if (m > 2) or (m == 2 and d >= 4):
        return y
    return y - 1


def _year_ganzhi(cy: int) -> tuple[str, str]:
    offset = (cy - 4) % 60
    return STEMS[offset % 10], BRANCHES[offset % 12]


def _yin_month_heaven_start(year_hs: str) -> int:
    yi = STEMS.index(year_hs) % 10
    return [2, 4, 6, 8, 0][yi % 5]


def _jie_anchor_year(y: int) -> list[tuple[datetime, int]]:
    """
    公历近似「十二节」（交节日时简化到日）。
    返回 (分界时刻, 月支序号)。正月寅〜十二月丑的顺序链。
    """
    return [
        (datetime(y, 2, 4), BRANCHES.index("寅")),
        (datetime(y, 3, 6), BRANCHES.index("卯")),
        (datetime(y, 4, 5), BRANCHES.index("辰")),
        (datetime(y, 5, 5), BRANCHES.index("巳")),
        (datetime(y, 6, 6), BRANCHES.index("午")),
        (datetime(y, 7, 7), BRANCHES.index("未")),
        (datetime(y, 8, 8), BRANCHES.index("申")),
        (datetime(y, 9, 8), BRANCHES.index("酉")),
        (datetime(y, 10, 8), BRANCHES.index("戌")),
        (datetime(y, 11, 7), BRANCHES.index("亥")),
        (datetime(y, 12, 7), BRANCHES.index("子")),
        (datetime(y + 1, 1, 6), BRANCHES.index("丑")),
        (datetime(y + 1, 2, 4), BRANCHES.index("寅")),
    ]


def _month_earth_branch_index(dt: datetime) -> int:
    y = dt.year
    line = sorted(_jie_anchor_year(y - 1) + _jie_anchor_year(y), key=lambda x: x[0])
    pick = BRANCHES.index("丑")
    for when, eb in line:
        if dt >= when.replace(hour=0, minute=0, second=0):
            pick = eb
    return pick


def month_heaven_earth(year_hs: str, dt: datetime) -> tuple[str, str]:
    eb_idx = _month_earth_branch_index(dt)
    yin_idx = BRANCHES.index("寅")
    stem_i = (_yin_month_heaven_start(year_hs) + (eb_idx + 12 - yin_idx) % 12) % 10
    return STEMS[stem_i], BRANCHES[eb_idx]


def _branch_hour_index(hour: int, minute: int = 0) -> int:
    """十二时辰序号 0=子⋯11=亥。23:00〜01:00 为子。」"""
    t = hour + minute / 60.0
    if t >= 23 or t < 1:
        return 0
    return min(11, int(math.floor((t - 1.0) / 2.0)) + 1)


def zi_heaven_idx_for_day(day_heaven: str) -> int:
    yi = STEMS.index(day_heaven) % 10
    return [0, 2, 4, 6, 8, 0, 2, 4, 6, 8][yi]


def hour_heaven_branch(day_heaven: str, branch_slot: int) -> tuple[str, str]:
    zi = zi_heaven_idx_for_day(day_heaven)
    s = branch_slot % 12
    return STEMS[(zi + s) % 10], BRANCHES[s]


def pillars_at(dt: datetime) -> FourPillars:
    dh, db = _day_ganzhi(dt)
    cyn = _chinese_year_number(dt)
    ys, yb = _year_ganzhi(cyn)
    mh, mb = month_heaven_earth(ys, dt)
    hi = _branch_hour_index(dt.hour, dt.minute)
    hh, hb = hour_heaven_branch(dh, hi)
    cap = (
        "年干支以立春换岁；月令依十二「节」的公历近似日切换，闰年与交节气时刻未完全建模；"
        "日干支以公历日界；子时含 23:00—01:00。"
    )
    return FourPillars(
        year=(ys, yb),
        month=(mh, mb),
        day=(dh, db),
        hour=(hh, hb),
        caveat=cap,
    )


def format_four_pillars(fp: FourPillars) -> str:
    return f"年{''.join(fp.year)}　月{''.join(fp.month)}　日{''.join(fp.day)}　时{''.join(fp.hour)}"
