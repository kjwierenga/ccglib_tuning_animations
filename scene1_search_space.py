"""Scene 1: the search-space journey.

Build the 7-parameter grid cell by cell, then colour every point by the best
TFLOPS reached and reveal the winning configuration.

    uv run manim -ql scene1_search_space.py SearchSpace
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
    PROBLEM,
    TEXT,
    VALUES,
    colorbar,
    label,
    load_problem,
    ramp,
)
from manim import (
    DOWN,
    LEFT,
    RIGHT,
    UP,
    Circle,
    Create,
    Dot,
    FadeIn,
    FadeOut,
    Indicate,
    LaggedStart,
    Scene,
    Square,
    Transform,
    VGroup,
    Write,
    config,
)

config.background_color = BG

CELL = 1.05
INNER = 0.19
ORIGIN = np.array([-3.4, -0.45, 0])
PANEL_X = 1.7  # left edge of the right-hand text column
BAR_X = 0.5  # colour bar sits between the grid and the text column


def cell_center(mi, ni):
    # M_PER_BLOCK grows upward, N_PER_BLOCK grows to the right.
    return ORIGIN + np.array([(ni - 2) * CELL, (mi - 2) * CELL, 0])


def dot_pos(mi, ni, yi, zi):
    return cell_center(mi, ni) + np.array(
        [(zi - 2) * INNER, (yi - 2) * INNER, 0]
    )


class SearchSpace(Paced, Scene):
    def construct(self):
        d = load_problem()
        vmax = d["TFLOPS"].max()
        best = d.sort("TFLOPS", descending=True).row(0, named=True)

        # ---- 1. The parameters -------------------------------------------
        title = label("Tuning a GEMM kernel", 44, TEXT)
        sub = label("Seven knobs, one RTX A4000", 26, GREY).next_to(title, DOWN)
        self.play(Write(title), FadeIn(sub, shift=UP * 0.2))
        self.wait(0.5)
        self.play(
            title.animate.scale(0.55).to_corner(UP + LEFT, buff=0.35),
            FadeOut(sub),
        )

        rows = VGroup()
        for name, vals in VALUES.items():
            rows.add(
                VGroup(
                    label(name, 24, ACCENT),
                    label("  ".join(str(v) for v in vals), 24, TEXT),
                ).arrange(RIGHT, buff=0.5)
            )
        # align the value column
        for r in rows:
            r[0].set_x(-3.4, LEFT)
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.35)
        for r in rows:
            r[1].set_x(0.2, LEFT)
        rows.set_y(0.2)
        self.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.3) for r in rows],
                              lag_ratio=0.25))
        raw = label("5 x 5 x 5 x 5 x 5 x 5 x 4  =  62,500 combinations", 30, TEXT)
        raw.to_edge(DOWN, buff=0.8)
        self.play(Write(raw))
        self.wait(2)
        self.play(FadeOut(rows), FadeOut(raw))

        # ---- 2. Outer grid: M_PER_BLOCK x N_PER_BLOCK ---------------------
        cells = VGroup()
        for mi in range(5):
            for ni in range(5):
                cells.add(
                    Square(CELL, stroke_color=GREY, stroke_width=1.5).move_to(
                        cell_center(mi, ni)
                    )
                )
        n_labels = VGroup(
            *[
                label(str(v), 18, GREY).next_to(cell_center(0, i), DOWN,
                                                buff=CELL / 2 + 0.1)
                for i, v in enumerate(VALUES["N_PER_BLOCK"])
            ]
        )
        m_labels = VGroup(
            *[
                label(str(v), 18, GREY).next_to(cell_center(i, 0), LEFT,
                                                buff=CELL / 2 + 0.1)
                for i, v in enumerate(VALUES["M_PER_BLOCK"])
            ]
        )
        n_title = label("N_PER_BLOCK", 22, ACCENT).next_to(n_labels, DOWN, buff=0.15)
        m_title = label("M_PER_BLOCK", 22, ACCENT).rotate(np.pi / 2)
        m_title.next_to(m_labels, LEFT, buff=0.15)
        self.play(
            LaggedStart(*[Create(c) for c in cells], lag_ratio=0.03),
            run_time=1.5,
        )
        self.play(FadeIn(n_labels), FadeIn(m_labels), Write(n_title), Write(m_title))

        # ---- 3. Inner grid: block_size_y x block_size_z -------------------
        note = VGroup(
            label("Inside each cell:", 24, TEXT),
            label("block_size_z  →", 22, ACCENT),
            label("block_size_y  ↑", 22, ACCENT),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        note.set_x(PANEL_X, LEFT).set_y(1.9)
        self.play(FadeIn(note))

        dots = {}
        for mi in range(5):
            for ni in range(5):
                for yi in range(5):
                    for zi in range(5):
                        dots[(mi, ni, yi, zi)] = Dot(
                            dot_pos(mi, ni, yi, zi), radius=0.038, color=GREY
                        )
        self.play(
            LaggedStart(*[FadeIn(x, scale=0.2) for x in dots.values()],
                        lag_ratio=0.004),
            run_time=3,
        )

        rest = VGroup(
            label("Each dot hides", 18, TEXT),
            label("M_PER_WARP x N_PER_WARP x NBUFFER:", 18, TEXT),
            label("5 x 5 x 4 = 100 more variants", 18, TEXT),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.12)
        rest.set_x(PANEL_X, LEFT).set_y(0.3)
        self.play(FadeIn(rest))
        self.wait(2)

        # ---- 4. Most combinations are impossible --------------------------
        # Key: (mi, ni, yi, zi) -> best TFLOPS and how many variants survived.
        best_per = {}
        count_per = {}
        idx = lambda p, v: VALUES[p].index(v)  # noqa: E731
        for r in d.iter_rows(named=True):
            key = (
                idx("M_PER_BLOCK", r["M_PER_BLOCK"]),
                idx("N_PER_BLOCK", r["N_PER_BLOCK"]),
                idx("block_size_y", r["block_size_y"]),
                idx("block_size_z", r["block_size_z"]),
            )
            best_per[key] = max(best_per.get(key, 0.0), r["TFLOPS"])
            count_per[key] = count_per.get(key, 0) + 1

        valid_note = VGroup(
            label(f"Only {d.height} of 62,500", 24, ACCENT),
            label("are valid for this problem:", 20, TEXT),
            label("batch=%d  M=%d  N=%d  K=%d" % PROBLEM, 16, GREY),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.12)
        valid_note.set_x(PANEL_X, LEFT).set_y(-1.2)
        size_note = VGroup()
        gone = [dots[k] for k in dots if k not in best_per]
        self.play(Write(valid_note), FadeIn(size_note))
        self.wait(1.5)
        self.play(
            LaggedStart(*[FadeOut(x, scale=0.2) for x in gone], lag_ratio=0.003),
            run_time=2,
        )
        self.wait(1.5)

        # ---- 5. Colour by performance -------------------------------------
        bar = colorbar(vmax).move_to(np.array([BAR_X, -1.6, 0]))
        self.play(FadeOut(note), FadeOut(rest))
        anims = []
        for k, tf in best_per.items():
            frac = tf / vmax
            new = Dot(
                dots[k].get_center(),
                radius=0.03 + 0.045 * frac,
                color=ramp(frac),
            )
            anims.append(Transform(dots[k], new))
        self.play(FadeIn(bar), LaggedStart(*anims, lag_ratio=0.004), run_time=3)
        self.wait(2)

        # ---- 6. The winner ------------------------------------------------
        bk = (
            VALUES["M_PER_BLOCK"].index(best["M_PER_BLOCK"]),
            VALUES["N_PER_BLOCK"].index(best["N_PER_BLOCK"]),
            VALUES["block_size_y"].index(best["block_size_y"]),
            VALUES["block_size_z"].index(best["block_size_z"]),
        )
        winner = dots[bk]
        ring = Circle(radius=0.16, color=ACCENT, stroke_width=4).move_to(
            winner.get_center()
        )
        result = VGroup(
            label(f"Best: {best['TFLOPS']:.1f} TFLOPS", 30, ACCENT),
            label(f"block {best['M_PER_BLOCK']}x{best['N_PER_BLOCK']}", 20, TEXT),
            label(f"warp {best['M_PER_WARP']}x{best['N_PER_WARP']}", 20, TEXT),
            label(f"threads y={best['block_size_y']} z={best['block_size_z']}", 20, TEXT),
            label(f"NBUFFER={best['NBUFFER']}", 20, TEXT),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
        result.set_x(PANEL_X + 0.6, LEFT).set_y(1.1)
        self.play(
            FadeOut(valid_note),
            FadeOut(size_note),
            Create(ring),
            Indicate(winner, scale_factor=2.5, color=ACCENT),
        )
        self.play(FadeIn(result, shift=LEFT * 0.3))
        self.wait(4)
