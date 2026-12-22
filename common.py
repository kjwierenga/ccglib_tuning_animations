"""Shared data loading and drawing helpers for the tuning animations.

Run the scenes from this directory, for example:

    uv run manim -ql scene1_search_space.py SearchSpace

The tuning data is read from a ccglib_tuning checkout next to this directory.
Set CCGLIB_TUNING_DIR to use a checkout somewhere else, in the environment or
in a .env file in this directory (see .env.example). The environment wins.

No LaTeX is required: every label is a plain ``Text`` mobject.
"""

import os
from pathlib import Path

import numpy as np
import polars as pl
from dotenv import load_dotenv
from manim.animation.animation import prepare_animation
from manim import (
    DOWN,
    LEFT,
    RIGHT,
    UP,
    Line,
    ManimColor,
    Rectangle,
    Text,
    VGroup,
    interpolate_color,
)

HERE = Path(__file__).resolve().parent
load_dotenv(HERE / ".env")

TUNING_DIR = Path(
    os.environ.get("CCGLIB_TUNING_DIR", HERE.parent / "ccglib_tuning")
).expanduser()
PARQUET = (
    TUNING_DIR
    / "cache"
    / "nvidia_rtx_a4000_wmma_complex_gemm_opt_float16_to_float32.parquet"
)

# The problem size used wherever a single size is shown: batch, M, N, K.
PROBLEM = (1024, 256, 256, 2048)
SIZE_COLS = ["batch_size", "m_global", "n_global", "k_global"]
PARAMS = [
    "M_PER_BLOCK",
    "N_PER_BLOCK",
    "block_size_y",
    "block_size_z",
    "M_PER_WARP",
    "N_PER_WARP",
    "NBUFFER",
]
VALUES = {
    "M_PER_BLOCK": [16, 32, 64, 128, 256],
    "N_PER_BLOCK": [16, 32, 64, 128, 256],
    "block_size_y": [1, 2, 4, 8, 16],
    "block_size_z": [1, 2, 4, 8, 16],
    "M_PER_WARP": [16, 32, 64, 128, 256],
    "N_PER_WARP": [16, 32, 64, 128, 256],
    "NBUFFER": [1, 2, 4, 8],
}

# Global speed knob: every run_time and wait is multiplied by this.
# 1.0 = original speed, 1.6 = comfortable explainer pace.
PACE = 1.6


class Paced:
    """Scene mixin that stretches all animations and waits by PACE.

    Scene.wait() is implemented via play(), so scaling play() covers waits too.

    List it before the Scene class: ``class MyScene(Paced, Scene)``.
    """

    def play(self, *args, run_time=None, **kwargs):
        anims = [prepare_animation(a) for a in args]
        if run_time is None:
            for a in anims:
                a.run_time *= PACE
        else:
            kwargs["run_time"] = run_time * PACE
        super().play(*anims, **kwargs)


BG = "#0f1419"
GREY = "#5c6370"
TEXT = "#e6e6e6"
ACCENT = "#ffd166"

# Sequential colour ramp (dark blue -> teal -> yellow), roughly viridis-like.
_RAMP = ["#440154", "#3b528b", "#21918c", "#5ec962", "#fde725"]


def ramp(t):
    """Map t in [0, 1] to a colour on the ramp."""
    t = float(np.clip(t, 0.0, 1.0)) * (len(_RAMP) - 1)
    i = min(int(t), len(_RAMP) - 2)
    return interpolate_color(
        ManimColor(_RAMP[i]), ManimColor(_RAMP[i + 1]), t - i
    )


def load_all():
    return pl.read_parquet(PARQUET)


def load_problem(size=PROBLEM, df=None):
    """All measured configurations for one (batch, M, N, K)."""
    df = load_all() if df is None else df
    cond = pl.lit(True)
    for col, val in zip(SIZE_COLS, size):
        cond &= pl.col(col) == val
    return df.filter(cond)


def config_text(row):
    """One-line description of a configuration (a dict-like row)."""
    return (
        f"block {row['M_PER_BLOCK']}x{row['N_PER_BLOCK']}, "
        f"warp {row['M_PER_WARP']}x{row['N_PER_WARP']}, "
        f"threads y={row['block_size_y']} z={row['block_size_z']}, "
        f"NBUFFER={row['NBUFFER']}"
    )


def label(text, size=24, color=TEXT, **kw):
    return Text(text, font_size=size, color=color, **kw)


def colorbar(vmax, height=3.0, title="TFLOPS", n=40):
    """A vertical colour bar with three tick labels, built from rectangles."""
    cell_h = height / n
    cells = VGroup(
        *[
            Rectangle(
                width=0.25,
                height=cell_h + 0.005,
                stroke_width=0,
                fill_opacity=1,
                fill_color=ramp(i / (n - 1)),
            ).move_to(DOWN * (height / 2) + UP * (i + 0.5) * cell_h)
            for i in range(n)
        ]
    )
    ticks = VGroup()
    for frac in (0, 0.5, 1):
        t = label(f"{vmax * frac:.0f}", size=16)
        t.next_to(cells, RIGHT, buff=0.12)
        t.set_y(cells.get_bottom()[1] + frac * height)
        ticks.add(t)
    cap = label(title, size=18).next_to(cells, UP, buff=0.15)
    return VGroup(cells, ticks, cap)


def tick_labels(axes, xs, ys, fmt_x=str, fmt_y=str, size=16):
    """Text tick labels for an Axes (avoids the LaTeX-based add_numbers)."""
    out = VGroup()
    for x in xs:
        t = label(fmt_x(x), size=size, color=GREY)
        t.next_to(axes.c2p(x, axes.y_range[0]), DOWN, buff=0.12)
        out.add(t)
    for y in ys:
        t = label(fmt_y(y), size=size, color=GREY)
        t.next_to(axes.c2p(axes.x_range[0], y), LEFT, buff=0.12)
        out.add(t)
    return out


def grid_lines(rect, n_rows, n_cols, color=GREY, width=1.5):
    """Lines subdividing a rectangle into n_rows x n_cols cells."""
    lines = VGroup()
    for r in range(1, n_rows):
        y = rect.get_top()[1] - r * rect.height / n_rows
        lines.add(
            Line(
                [rect.get_left()[0], y, 0],
                [rect.get_right()[0], y, 0],
                color=color,
                stroke_width=width,
            )
        )
    for c in range(1, n_cols):
        x = rect.get_left()[0] + c * rect.width / n_cols
        lines.add(
            Line(
                [x, rect.get_top()[1], 0],
                [x, rect.get_bottom()[1], 0],
                color=color,
                stroke_width=width,
            )
        )
    return lines


def pareto_front(xs, ys):
    """Indices of points not dominated in (x, y), both to be maximised."""
    order = np.argsort(-np.asarray(xs))
    best_y = -np.inf
    keep = []
    for i in order:
        if ys[i] > best_y:
            keep.append(int(i))
            best_y = ys[i]
    return sorted(keep, key=lambda i: xs[i])
