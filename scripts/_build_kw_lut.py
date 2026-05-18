"""一次性：从维基转储解析上下卦二进制，校验 64 条（开发用，非运行依赖）。"""
import re

GLY_BITS = dict(zip("☰☱☲☳☴☵☶☷", [0b111, 0b110, 0b101, 0b100, 0b011, 0b010, 0b001, 0b000]))


def extract(path: str) -> list[tuple[int, int, int]]:
    text = open(path, encoding="utf-8").read()
    chunks = re.split(r"^## Hexagram ", text, flags=re.M)[1:]
    rows: list[tuple[int, int, int]] = []
    for ch in chunks:
        num_m = re.match(r"^(\d+)", ch.strip())
        if not num_m:
            continue
        n = int(num_m.group(1))
        inner = re.search(r"Its inner \(lower\) .*? is ([☰☱☲☳☴☵☶☷])", ch, flags=re.DOTALL)
        if not inner:
            continue
        outer = re.search(
            r"its outer \(upper\) .*? is (?:identical|([☰☱☲☳☴☵☶☷]))",
            ch,
            flags=re.DOTALL | re.I,
        )
        if not outer:
            continue
        lw = GLY_BITS[inner.group(1)]
        uw = lw if outer.group(1) is None else GLY_BITS[outer.group(1)]
        rows.append((n, lw, uw))
    rows.sort(key=lambda x: x[0])
    return rows
