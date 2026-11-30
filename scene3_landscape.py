"""Scene 3: performance landscape over (M_PER_BLOCK, N_PER_BLOCK).

Each bar is the best TFLOPS reachable with those block dimensions (maximised
over all other parameters). The landscape is then swept over K to show how
the best tile shape moves with the problem size.

    uv run manim -ql scene3_landscape.py Landscape
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import polars as pl
from common import (
    Paced,
    ACCENT,
    BG,
    GREY,
    TEXT,
    VALUES,
    label,
    load_all,
    ramp,
)
from manim import (
    DEGREES,
    DOWN,
    LEFT,
    FadeIn,
    FadeOut,
    LaggedStart,
    ManimColor,
    Prism,
    Line,
    ThreeDScene,
    ValueTracker,
    VGroup,
    UL,
    UR,
    Write,
    config,
)

config.background_color = BG

SIDE = 0.95  # spacing between bars
HSCALE = 0.04  # scene units per TFLOPS
BATCH, M, N = 1024, 256, 256
OFF = np.array([2.2, 1.8, 0.0])  # world shift that centres the scene on screen
KS = [16, 32, 64, 128, 256, 512, 1024, 2048, 4096]


class Landscape(Paced, ThreeDScene):
    def construct(self):
        df = load_all().filter(
            (pl.col("batch_size") == BATCH)
            & (pl.col("m_global") == M)
            & (pl.col("n_global") == N)
        )
        vals = VALUES["M_PER_BLOCK"]
        grids, bests = [], []
        for k in KS:
            dk = df.filter(pl.col("k_global") == k)
            g = np.zeros((5, 5))
            for r in dk.iter_rows(named=True):
                i = vals.index(r["M_PER_BLOCK"])
                j = vals.index(r["N_PER_BLOCK"])
                g[i, j] = max(g[i, j], r["TFLOPS"])
            grids.append(g)
            bests.append(dk.sort("TFLOPS", descending=True).row(0, named=True))
        vmax = max(g.max() for g in grids)

        def heights(t):
            lo = int(np.floor(t))
            hi = min(lo + 1, len(KS) - 1)
            f = t - lo
            return grids[lo] * (1 - f) + grids[hi] * f

        def make_bars(t):
            h = heights(t)
            bars = VGroup()
            for i in range(5):
                for j in range(5):
                    hh = max(h[i, j], 0.15) * HSCALE
                    p = Prism(dimensions=[SIDE * 0.8, SIDE * 0.8, hh])
                    p.set_fill(ramp(h[i, j] / vmax), opacity=0.92)
                    p.set_stroke(ManimColor(BG), width=0.6)
                    p.move_to(OFF + [(j - 2) * SIDE, (i - 2) * SIDE, hh / 2])
                    bars.add(p)
            return bars

        # ---- static scene ---------------------------------------------------
        self.set_camera_orientation(
            phi=62 * DEGREES, theta=-50 * DEGREES, zoom=0.8
        )
        e = 2.5 * SIDE + 0.15
        floor = VGroup(
            Line(OFF + [-e, -e, 0], OFF + [e, -e, 0]),  # front edge (N axis)
            Line(OFF + [-e, -e, 0], OFF + [-e, e, 0]),  # left edge (M axis)
        ).set_stroke(ManimColor(GREY), width=2)

        ticks = VGroup()
        m_ticks = []  # M-axis labels, drawn behind the bars
        for idx, v in enumerate(vals):
            tn = label(str(v), 20, GREY)
            tn.move_to(OFF + [(idx - 2) * SIDE, -3.0, 0])
            tm = label(str(v), 20, GREY)
            tm.move_to(OFF + [-3.0, (idx - 2) * SIDE, 0])
            ticks.add(tn, tm)
            m_ticks.append(tm)
        n_title = label("N_PER_BLOCK", 22, ACCENT).move_to(OFF + [0.8, -4.6, 0])
        m_title = label("M_PER_BLOCK", 22, ACCENT).move_to(OFF + [-6.1, 0.6, 0])
        for t in (*ticks, n_title, m_title):
            self.add_fixed_orientation_mobjects(t)

        # Manim's 3D camera sorts by each mobject's centre depth, which flips
        # as bars grow and shrink. Pin the draw order instead: the M axis
        # (far-left edge and its labels) always behind the bars, and the M
        # title always in front of them.
        back = {id(m) for g in (floor[1], *m_ticks) for m in g.get_family()}
        front = {id(m) for m in m_title.get_family()}
        orig = self.camera.get_mobjects_to_display

        def pinned_order(*args, **kwargs):
            ms = list(orig(*args, **kwargs))
            return (
                [m for m in ms if id(m) in back]
                + [m for m in ms if id(m) not in back and id(m) not in front]
                + [m for m in ms if id(m) in front]
            )

        self.camera.get_mobjects_to_display = pinned_order

        title = label("Performance landscape", 34, TEXT).to_corner(UL, buff=0.4)
        zlab = label("bar height = best TFLOPS", 22, GREY).to_corner(UR, buff=0.4)
        self.add_fixed_in_frame_mobjects(title, zlab)

        # ---- 1. one problem: bars grow ---------------------------------------
        t0 = KS.index(2048)
        tracker = ValueTracker(t0)
        bars = make_bars(tracker.get_value())
        # grow from zero by building the bars in order
        self.play(FadeIn(floor), FadeIn(ticks), FadeIn(n_title), FadeIn(m_title),
                  Write(title), FadeIn(zlab))
        cap = label(
            f"batch={BATCH}  M={M}  N={N}  K={KS[t0]}", 22, TEXT
        ).to_edge(DOWN, buff=0.35)
        self.add_fixed_in_frame_mobjects(cap)
        self.play(
            LaggedStart(*[FadeIn(b) for b in bars], lag_ratio=0.04),
            FadeIn(cap),
            run_time=2.5,
        )

        def best_text(idx):
            b = bests[idx]
            return label(
                f"K={KS[idx]}    best {b['TFLOPS']:.1f} TFLOPS    "
                f"block {b['M_PER_BLOCK']}x{b['N_PER_BLOCK']}, "
                f"warp {b['M_PER_WARP']}x{b['N_PER_WARP']}, NBUFFER={b['NBUFFER']}",
                22,
                ACCENT,
            ).to_edge(DOWN, buff=0.35)

        cur = best_text(t0)
        self.add_fixed_in_frame_mobjects(cur)
        self.play(FadeOut(cap), FadeIn(cur))
        self.wait(3)

        # ---- 2. sweep over the problem size ----------------------------------
        bars.add_updater(lambda m: m.become(make_bars(tracker.get_value())))
        self.add(bars)
        sweep_note = label("Now change the problem size (K)...", 24, TEXT).next_to(title, DOWN, buff=0.2, aligned_edge=LEFT)
        self.add_fixed_in_frame_mobjects(sweep_note)
        self.play(FadeIn(sweep_note))
        order = list(range(t0 - 1, -1, -1)) + list(range(1, len(KS)))
        pos = t0
        for idx in order:
            nxt = best_text(idx)
            self.add_fixed_in_frame_mobjects(nxt)
            steps = abs(idx - pos)
            self.play(
                tracker.animate.set_value(idx),
                FadeOut(cur),
                FadeIn(nxt),
                run_time=0.9 + 0.35 * steps,
            )
            cur = nxt
            pos = idx
            self.wait(1.5)
        bars.clear_updaters()
        self.wait(3)
