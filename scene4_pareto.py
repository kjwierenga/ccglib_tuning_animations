"""Scene 4: speed versus energy efficiency.

Every measured configuration of one problem is a dot at (TFLOPS, TFLOPS/J).
The Pareto front marks the configurations nothing else beats on both axes.

    uv run manim -ql scene4_pareto.py Pareto
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
from common import (
    Paced,
    ACCENT,
    BG,
    GREY,
    TEXT,
    label,
    load_problem,
    pareto_front,
    tick_labels,
)
from manim import (
    DOWN,
    LEFT,
    RIGHT,
    UP,
    Axes,
    Create,
    Dot,
    FadeIn,
    FadeOut,
    LaggedStart,
    ManimColor,
    Scene,
    VGroup,
    VMobject,
    Write,
    config,
)

config.background_color = BG

# Batch, M, N, K. Large enough to be interesting, small enough that the
# fastest and the most efficient configuration differ.
SIZE = (32, 256, 256, 128)
NBUF_COLORS = {1: "#4cc9f0", 2: "#ffd166", 4: "#f72585", 8: "#b5e48c"}


def nice_ceil(v):
    mag = 10 ** np.floor(np.log10(v))
    for m in (1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if v <= m * mag:
            return m * mag
    return 10 * mag


class Pareto(Paced, Scene):
    def construct(self):
        d = load_problem(SIZE)
        x = d["TFLOPS"].to_numpy()
        y = d["TFLOPS/J"].to_numpy()
        rows = list(d.iter_rows(named=True))
        xmax, ymax = nice_ceil(x.max() * 1.05), nice_ceil(y.max() * 1.05)

        title = label("Fast or frugal?", 36, TEXT).to_corner(UP + LEFT, buff=0.35)
        sub = label("batch=%d  M=%d  N=%d  K=%d" % SIZE, 18, GREY)
        sub.next_to(title, DOWN, buff=0.15, aligned_edge=LEFT)

        axes = Axes(
            x_range=[0, xmax, xmax / 5],
            y_range=[0, ymax, ymax / 5],
            x_length=7.6,
            y_length=4.7,
            axis_config={"include_numbers": False, "include_tip": False,
                         "color": GREY, "stroke_width": 2},
        ).move_to([-2.0, -0.4, 0])
        xt = tick_labels(axes, [xmax * i / 5 for i in range(6)], [],
                         fmt_x=lambda v: f"{v:.3g}")
        yt = tick_labels(axes, [], [ymax * i / 5 for i in range(6)],
                         fmt_y=lambda v: f"{v:.2g}")
        xl = label("TFLOPS  (speed)", 22, ACCENT).next_to(axes, DOWN, buff=0.55)
        yl = label("TFLOPS / J  (efficiency)", 22, ACCENT).rotate(np.pi / 2)
        yl.next_to(axes, LEFT, buff=0.75)

        self.play(Write(title), FadeIn(sub))
        self.play(Create(axes), FadeIn(xt), FadeIn(yt), FadeIn(xl), FadeIn(yl))

        # ---- 1. every configuration is a dot ------------------------------------
        rng = np.random.default_rng(0)
        order = rng.permutation(len(rows))
        dots = [None] * len(rows)
        for i, r in enumerate(rows):
            dots[i] = Dot(axes.c2p(x[i], y[i]), radius=0.045, color=ManimColor(GREY))
        n_note = label(f"{len(rows)} configurations", 24, TEXT)
        n_note.set_x(3.2, LEFT).set_y(2.6)
        self.play(
            LaggedStart(*[FadeIn(dots[i], scale=0.3) for i in order], lag_ratio=0.005),
            FadeIn(n_note),
            run_time=3,
        )
        self.wait(0.5)

        # colour by NBUFFER
        legend = VGroup(
            *[
                VGroup(Dot(radius=0.07, color=ManimColor(c)), label(f"NBUFFER = {k}", 20))
                .arrange(RIGHT, buff=0.2)
                for k, c in NBUF_COLORS.items()
            ]
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        legend.set_x(3.2, LEFT).set_y(1.3)
        self.play(
            *[
                dots[i].animate.set_color(ManimColor(NBUF_COLORS[rows[i]["NBUFFER"]]))
                for i in range(len(rows))
            ],
            FadeIn(legend),
            run_time=1.5,
        )
        self.wait(2)

        # ---- 2. the Pareto front --------------------------------------------------
        front = pareto_front(x, y)
        fset = set(front)
        dim = [dots[i].animate.set_opacity(0.18) for i in range(len(rows)) if i not in fset]
        line_pts = [axes.c2p(x[i], y[i]) for i in front]
        step = VMobject(color=ManimColor(ACCENT), stroke_width=3)
        step.set_points_as_corners(line_pts)
        ring_dots = VGroup(
            *[Dot(axes.c2p(x[i], y[i]), radius=0.09, color=ManimColor(ACCENT)) for i in front]
        )
        pf = label("Pareto front", 26, ACCENT).set_x(3.2, LEFT).set_y(-0.4)
        pf2 = label("nothing beats these on both axes", 18, TEXT).next_to(
            pf, DOWN, buff=0.12, aligned_edge=LEFT
        )
        self.play(FadeOut(n_note), *dim, run_time=1.2)
        self.play(Create(step), FadeIn(ring_dots), FadeIn(pf), FadeIn(pf2), run_time=2)
        self.wait(2.5)

        # ---- 3. the two extremes ----------------------------------------------------
        i_fast = int(np.argmax(x))
        i_eff = int(np.argmax(y))
        rf, re = rows[i_fast], rows[i_eff]
        speed_kept = x[i_eff] / x[i_fast]
        energy_saved = 1 - (y[i_fast] / y[i_eff])

        def tag(text, i, color, shift):
            t = label(text, 20, color)
            t.move_to(axes.c2p(x[i], y[i]) + shift)
            return t

        t_fast = tag("fastest", i_fast, "#ffffff", RIGHT * 0.65 + DOWN * 0.1)
        t_eff = tag("most efficient", i_eff, "#ffffff", UP * 0.4 + LEFT * 0.7)
        summary = VGroup(
            label("Most efficient config:", 20, TEXT),
            label(f"{speed_kept * 100:.0f}% of the top speed", 22, ACCENT),
            label(f"{energy_saved * 100:.0f}% less energy per FLOP", 22, ACCENT),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
        summary.set_x(3.2, LEFT).set_y(-1.9)
        self.play(FadeOut(legend), FadeIn(t_fast), FadeIn(t_eff))
        self.play(FadeIn(summary))
        self.wait(4)

        # ---- 4. but not always -----------------------------------------------------------
        self.play(FadeOut(VGroup(*dots, step, ring_dots, t_fast, t_eff, pf, pf2, summary,
                                 axes, xt, yt, xl, yl, sub)))
        end = VGroup(
            label("Which config is best depends on what you optimise.", 30, TEXT),
            label("At batch=1024, M=N=256, K=2048 the two goals nearly coincide.", 24, GREY),
        ).arrange(DOWN, buff=0.35)
        self.play(Write(end[0]))
        self.play(FadeIn(end[1]))
        self.wait(4)
