"""
桌面周易金钱卦挂件：置顶小窗、全流程（戒律 → 静默 → 所问 → 六次掷爻 → 本卦／变卦 + 干支）。
仅需 Python 3.10+ 与标准库 Tkinter（Windows 官方安装包多数已带）。
"""

from __future__ import annotations

import os
import secrets
from datetime import datetime
from pathlib import Path

import tkinter as tk
from tkinter import BOTH, DISABLED, END, LEFT, VERTICAL, W
from tkinter import font as tkfont
from tkinter import messagebox, ttk

from ganzhi import format_four_pillars, pillars_at
from iching_core import (
    LineKind,
    ThrowOutcome,
    changed_lines,
    classify_line_rng,
    describe_line,
    encode_kw,
    kinds_to_lines,
    moving_line_indices,
    outcome_to_kind,
)

POSITION_NAMES = ["初爻", "二爻", "三爻", "四爻", "五爻", "上爻"]

RULES_TEXT = """占卦前应知（礼俗简述）：
• 「一事一问」——占间勿换题、勿三心二意。
• 不疑不占：非真心所问不占；戏谑、逞能、窥探隐私或「不义之事」不占。
• 占前净手、端坐，手机静音，环境尽量清静。
• 金钱卦惯例：字面一面为「阳」、花纹／背面为「阴」（各流派钱币约定若不同可自行统一）。
• 三钱为一掷：三阳为老阳（动），三阴为老阴（动）；一字面两面背为少阴（静阴），二字面一面背为少阳（静阳）。
"""


class GuaFloatApp:
    _drag: tuple[int, int] | None
    _timer_after: str | None
    _timer_generation: int

    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("卦 · 金钱卦")
        self.root.geometry("380x620+80+80")
        self.root.minsize(340, 500)
        self.root.attributes("-topmost", True)
        self.root.configure(bg="#1a1714")

        self._drag = None
        self._timer_after = None
        self._timer_generation = 0
        self.rng = secrets.SystemRandom()
        self.seconds_var = tk.StringVar(value="60")
        self.question_var = tk.StringVar(value="")
        self.throws: list[LineKind] = []

        self.big = tkfont.Font(family="Segoe UI Semibold", size=14)
        self.hdr = tkfont.Font(family="Segoe UI Semibold", size=11)

        outer = tk.Frame(self.root, bg="#1a1714", padx=10, pady=8)
        outer.pack(fill=BOTH, expand=True)

        title_bar = tk.Frame(outer, bg="#2e271f", relief="flat")
        title_bar.pack(fill="x", pady=(0, 8))
        title_bar.bind("<ButtonPress-1>", self._drag_start)
        title_bar.bind("<B1-Motion>", self._drag_move)

        tl = tk.Label(
            title_bar,
            text="卦 · 拖拽本栏移动",
            bg="#2e271f",
            fg="#e8dfd0",
            font=self.hdr,
        )
        tl.pack(side=LEFT, padx=8, pady=6)
        tl.bind("<ButtonPress-1>", self._drag_start)
        tl.bind("<B1-Motion>", self._drag_move)

        tk.Button(
            title_bar,
            text="置顶",
            command=self._toggle_top,
            bg="#463b2e",
            fg="#eee",
            activebackground="#5a4b3a",
        ).pack(side=RIGHT, padx=4)

        tk.Button(
            title_bar,
            text="×",
            command=self.root.quit,
            bg="#6b3838",
            fg="#fff",
            activebackground="#8a4747",
            width=2,
        ).pack(side=RIGHT)

        self.notebook = tk.Frame(outer, bg="#1a1714")
        self.notebook.pack(fill=BOTH, expand=True)

        self.step_frames: dict[str, tk.Frame] = {}
        self._build_rule_step()
        self._build_rest_step()
        self._build_question_step()
        self._build_throw_step()
        self._build_result_step()

        self.show_step("rule")

        foot = tk.Frame(outer, bg="#1a1714")
        foot.pack(fill="x")
        tk.Label(
            foot,
            text="仅供文化研习与自省，不构成任何决策担保。",
            bg="#1a1714",
            fg="#887b6f",
            font=("Microsoft YaHei UI", 8),
            wraplength=340,
            justify=W,
        ).pack(anchor=W)

        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")

    def run(self) -> None:
        self.root.mainloop()

    def _toggle_top(self) -> None:
        cur = bool(self.root.attributes("-topmost"))
        self.root.attributes("-topmost", not cur)

    def _drag_start(self, ev: tk.Event) -> None:  # type: ignore[valid-type,name-defined]
        self._drag = (ev.x_root, ev.y_root)

    def _drag_move(self, ev: tk.Event) -> None:  # type: ignore[valid-type,name-defined]
        if self._drag is None:
            return
        ox, oy = self._drag
        dx = ev.x_root - ox
        dy = ev.y_root - oy
        x = self.root.winfo_x() + dx
        y = self.root.winfo_y() + dy
        self._drag = (ev.x_root, ev.y_root)
        self.root.geometry(f"+{max(0, x)}+{max(0, y)}")

    def clear_notebook_children(self) -> None:
        for w in self.notebook.winfo_children():
            w.pack_forget()

    def show_step(self, name: str) -> None:
        self.clear_notebook_children()
        self.step_frames[name].pack(fill=BOTH, expand=True)

    def _mk_scroll(self, parent: tk.Widget, height: int) -> tk.Text:
        wrap = tk.Frame(parent, bg="#252017")
        wrap.pack(fill=BOTH, expand=True, pady=4)
        bar = tk.Scrollbar(wrap, orient=VERTICAL)
        tb = tk.Text(
            wrap,
            height=height,
            fg="#eae2d8",
            bg="#252017",
            insertbackground="#eae2d8",
            wrap="word",
            yscrollcommand=bar.set,
            relief="flat",
            font=("Microsoft YaHei UI", 9),
        )
        bar.config(command=tb.yview)
        bar.pack(side=tk.RIGHT, fill="y")
        tb.pack(side=tk.LEFT, fill=BOTH, expand=True)
        return tb

    def _build_rule_step(self) -> None:
        fr = tk.Frame(self.notebook, bg="#1a1714")
        self.step_frames["rule"] = fr
        tb = self._mk_scroll(fr, 14)
        tb.insert("1.0", RULES_TEXT)
        tb.config(state=DISABLED)
        ttk.Button(fr, text="我已阅读，并开始净心静默", command=lambda: self.show_step("rest")).pack(pady=8)

    def _build_rest_step(self) -> None:
        fr = tk.Frame(self.notebook, bg="#1a1714")
        self.step_frames["rest"] = fr

        tk.Label(
            fr,
            text="净心静默",
            fg="#dcbfa6",
            bg="#1a1714",
            font=self.big,
        ).pack(anchor=W, pady=(0, 4))

        tk.Label(
            fr,
            text=(
                "端坐合目，合掌亦可；心中只念所占一事。\n"
                "计时期间请勿浏览手机、与他人交谈或改换问题。"
            ),
            fg="#c9bfb3",
            bg="#1a1714",
            justify=LEFT,
            wraplength=330,
            font=("Microsoft YaHei UI", 9),
        ).pack(anchor=W, pady=4)

        row = tk.Frame(fr, bg="#1a1714")
        row.pack(anchor=W, pady=6)
        tk.Label(row, text="静默时长（秒）", fg="#c9bfb3", bg="#1a1714").pack(side=LEFT)
        tk.Spinbox(row, from_=10, to=600, increment=10, width=8, textvariable=self.seconds_var).pack(
            side=LEFT, padx=6
        )

        self.rest_label = tk.Label(fr, text="", fg="#dcbfa6", bg="#1a1714", font=("Consolas", 18))
        self.rest_label.pack(pady=16)

        ttk.Button(fr, text="开始计时", command=self._start_rest).pack(pady=4)
        ttk.Button(fr, text="返回戒律", command=lambda: self.show_step("rule")).pack()

    def _start_rest(self) -> None:
        if self._timer_after is not None:
            try:
                self.root.after_cancel(self._timer_after)
            except tk.TclError:
                pass
            self._timer_after = None

        self._timer_generation += 1
        gen = self._timer_generation

        try:
            total = max(5, min(3600, int(self.seconds_var.get())))
        except ValueError:
            messagebox.showerror("输入有误", "请填写合法的秒数。")
            return

        def tick(remain: int) -> None:
            if gen != self._timer_generation:
                return
            self.rest_label.config(text=str(remain))
            if remain <= 0:
                self._timer_after = None
                self.show_step("question")
                return
            self._timer_after = self.root.after(1000, lambda r=remain - 1: tick(r))

        self.rest_label.config(text=str(total))
        tick(total)

    def _build_question_step(self) -> None:
        fr = tk.Frame(self.notebook, bg="#1a1714")
        self.step_frames["question"] = fr
        tk.Label(
            fr,
            text="所问事由（仅存于本轮内存）",
            fg="#dcbfa6",
            bg="#1a1714",
            font=self.big,
        ).pack(anchor=W)

        tk.Label(
            fr,
            text=(
                "可写简短一句。\n"
                "下一步起共掷六次三钱——「初爻为第一掷，由下往上」记爻。"
            ),
            fg="#c9bfb3",
            bg="#1a1714",
            justify=LEFT,
            wraplength=340,
            font=("Microsoft YaHei UI", 9),
        ).pack(anchor=W, pady=6)

        tk.Entry(
            fr,
            width=42,
            textvariable=self.question_var,
            bg="#352c22",
            fg="#eee",
            insertbackground="#fff",
        ).pack(fill="x", pady=6)

        ttk.Button(fr, text="开始六次掷爻", command=self._goto_throw).pack(pady=8)
        ttk.Button(fr, text="退回净心", command=lambda: self.show_step("rest")).pack()

    def _goto_throw(self) -> None:
        self.throws = []
        self.show_step("throw")
        self._refresh_throw_ui()

    def _build_throw_step(self) -> None:
        fr = tk.Frame(self.notebook, bg="#1a1714")
        self.throw_fr = fr
        self.step_frames["throw"] = fr

    def _refresh_throw_ui(self) -> None:
        for w in self.throw_fr.winfo_children():
            w.destroy()

        completed = len(self.throws)
        if completed >= 6:
            self._finish_throw()
            return

        n = completed + 1
        tk.Label(
            self.throw_fr,
            text=f"第 {n} 掷（自下而上 · {POSITION_NAMES[n - 1]}）",
            fg="#dcbfa6",
            bg="#1a1714",
            font=self.big,
        ).pack(anchor=W, pady=4)

        tk.Label(
            self.throw_fr,
            text=(
                "心中仍系于同一问题。\n"
                "实钱占卦时请合掌摇掷后按结果手记；也可用「电脑代掷」（均匀随机三枚二元结果）。"
            ),
            fg="#c9bfb3",
            bg="#1a1714",
            justify=LEFT,
            wraplength=340,
            font=("Microsoft YaHei UI", 9),
        ).pack(anchor=W, pady=6)

        tk.Label(self.throw_fr, text="手记：字面（阳面朝上）的枚数是——", fg="#a89888", bg="#1a1714").pack(
            anchor=W, pady=4
        )

        presets = [
            (0, "三阴面（三阳背）· 老阴"),
            (1, "一阳面 · 少阴"),
            (2, "二阳面 · 少阳"),
            (3, "三阳面 · 老阳"),
        ]

        def record(cnt: int) -> None:
            self.throws.append(outcome_to_kind(ThrowOutcome(cnt)))
            self._refresh_throw_ui()

        grid = tk.Frame(self.throw_fr, bg="#1a1714")
        grid.pack()
        for idx, (val, lbl) in enumerate(presets):
            tk.Button(
                grid,
                text=lbl,
                command=lambda v=val: record(v),
                width=26,
                bg="#3d3428",
                fg="#eee",
                activebackground="#514535",
                font=("Microsoft YaHei UI", 9),
                wraplength=220,
                justify=W,
                anchor=W,
                padx=6,
                pady=8,
            ).grid(row=idx // 2, column=idx % 2, padx=4, pady=4)

        ttk.Button(self.throw_fr, text="本掷由电脑代掷", command=self._auto_throw).pack(pady=10)
        ttk.Button(self.throw_fr, text="撤回上一掷", command=self._undo_throw).pack()

    def _auto_throw(self) -> None:
        if len(self.throws) >= 6:
            return
        self.throws.append(outcome_to_kind(classify_line_rng(self.rng)))
        self._refresh_throw_ui()

    def _undo_throw(self) -> None:
        if self.throws:
            self.throws.pop()
        self._refresh_throw_ui()

    def _finish_throw(self) -> None:
        self.show_step("result")
        self._fill_result_body()

    def _build_result_step(self) -> None:
        fr = tk.Frame(self.notebook, bg="#1a1714")
        self.step_frames["result"] = fr
        self.result_text = self._mk_scroll(fr, 22)
        bar = tk.Frame(fr, bg="#1a1714")
        bar.pack(fill="x", pady=(4, 0))
        ttk.Button(bar, text="新的一卦（自戒律重来）", command=self.restart_flow).pack(side=LEFT, padx=2)
        ttk.Button(bar, text="回看六掷摘要", command=self.open_throw_completed).pack(side=LEFT, padx=2)

    def open_throw_completed(self) -> None:
        if len(self.throws) != 6:
            messagebox.showinfo("尚未完成", "请先完成六次掷爻。")
            return
        for w in self.throw_fr.winfo_children():
            w.destroy()
        tk.Label(
            self.throw_fr,
            text="六次掷爻摘要",
            fg="#dcbfa6",
            bg="#1a1714",
            font=self.big,
        ).pack(anchor=W, pady=4)
        tb = self._mk_scroll(self.throw_fr, 10)
        tb.insert(
            "1.0",
            "\n".join([f"{k + 1} 掷 {POSITION_NAMES[k]}：{describe_line(self.throws[k])}" for k in range(6)]),
        )
        tb.config(state=DISABLED)
        ttk.Button(self.throw_fr, text="返回结果页", command=self._back_to_result).pack(pady=8)
        self.show_step("throw")

    def _back_to_result(self) -> None:
        self.show_step("result")

    def _render_stack(self, low: tuple[int, int, int], up: tuple[int, int, int]) -> str:
        six_yang = [*low, *up]
        out: list[str] = []
        for i in range(5, -1, -1):
            y = six_yang[i]
            if y == 1:
                line = POSITION_NAMES[i] + "：━━━━━━ 阳"
            else:
                line = POSITION_NAMES[i] + "：━━━  ━━━ 阴"
            out.append(line)
        return "\n".join(out)

    def _fill_result_body(self) -> None:
        now = datetime.now()
        pil = pillars_at(now)
        low_o, hi_o = kinds_to_lines(self.throws)
        low_n, hi_n = changed_lines(self.throws)
        i0, nm0, ch0 = encode_kw(low_o, hi_o)
        i1, nm1, ch1 = encode_kw(low_n, hi_n)
        movers = moving_line_indices(self.throws)
        mover_txt = "、".join(map(str, movers)) + "爻" if movers else "无动爻"

        lines_desc = "\n".join(
            [
                f"第{k + 1}掷 {POSITION_NAMES[k]} · {describe_line(self.throws[k])}"
                for k in range(6)
            ]
        )

        q = self.question_var.get().strip() or "（未填）"

        body = (
            f"起卦公历：{now:%Y-%m-%d %H:%M:%S}\n"
            f"{format_four_pillars(pil)}\n"
            f"（历法说明）{pil.caveat}\n\n"
            f"所问：{q}\n\n"
            "──六爻自下而上────────\n"
            f"{lines_desc}\n\n"
            "本卦爻象（由下往上阅览）\n"
            f"{self._render_stack(low_o, hi_o)}\n\n"
            f"本卦：第{i0 + 1}卦 {nm0} {ch0}\n"
            f"动爻：{mover_txt}\n\n"
            "变卦爻象\n"
            f"{self._render_stack(low_n, hi_n)}\n\n"
            f"变卦：第{i1 + 1}卦 {nm1} {ch1}\n\n"
            "可查《周易》经传疏解；若以纳甲、六神等为占，请参阅专业历法与术数学书籍。"
        )
        self.result_text.config(state="normal")
        self.result_text.delete("1.0", END)
        self.result_text.insert("1.0", body)
        self.result_text.config(state=DISABLED)

    def restart_flow(self) -> None:
        self.throws.clear()
        self.question_var.set("")
        self._timer_generation += 1
        if self._timer_after is not None:
            try:
                self.root.after_cancel(self._timer_after)
            except tk.TclError:
                pass
            self._timer_after = None
        self.show_step("rule")


def main() -> None:
    os.chdir(Path(__file__).resolve().parent)
    try:
        GuaFloatApp().run()
    except tk.TclError as e:
        print("无法启动 Tk 界面。\n错误：", e)


if __name__ == "__main__":
    main()
