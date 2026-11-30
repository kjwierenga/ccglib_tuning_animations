"""Scene 2: what the tuning parameters mean, physically.

C = A x B is cut into thread-block tiles (M_PER_BLOCK x N_PER_BLOCK), each
block is split across warps (block_size_y x block_size_z, each owning
M_PER_WARP x N_PER_WARP), warps compute 16x16 tensor-core fragments, and
NBUFFER sets how many K-chunks are staged at once.

    uv run manim -ql scene2_kernel_anatomy.py KernelAnatomy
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
    grid_lines,
    label,
    load_problem,
)
from manim import (
    DOWN,
    LEFT,
    RIGHT,
    UP,
    Create,
    FadeIn,
    FadeOut,
    Indicate,
    LaggedStart,
    ManimColor,
    Rectangle,
    ReplacementTransform,
    Scene,
    VGroup,
    Write,
    config,
)

config.background_color = BG

WARP_COLORS = ["#4cc9f0", "#f72585", "#b5e48c", "#ffb703"]


def box(w, h, color=GREY, fill=None, opacity=0.0, sw=2.0):
    r = Rectangle(width=w, height=h, stroke_color=color, stroke_width=sw)
    if fill is not None:
        r.set_fill(ManimColor(fill), opacity=opacity)
    return r


class KernelAnatomy(Paced, Scene):
    def construct(self):
        d = load_problem()
        best = d.sort("TFLOPS", descending=True).row(0, named=True)
        M, N = 256, 256
        mb, nb = best["M_PER_BLOCK"], best["N_PER_BLOCK"]
        mw, nw = best["M_PER_WARP"], best["N_PER_WARP"]
        wy, wz = best["block_size_y"], best["block_size_z"]
        nbuf = best["NBUFFER"]
        rows, cols = M // mb, N // nb

        def caption(text, size=26):
            return label(text, size, TEXT).to_edge(DOWN, buff=0.5)

        # ---- 1. C = A x B --------------------------------------------------
        title = label("Anatomy of the GEMM kernel", 36, TEXT).to_corner(UP + LEFT, buff=0.35)
        S = 2.2
        A = box(S, S, "#4cc9f0").move_to([-3.5, 0.3, 0])
        B = box(S, S, "#f72585").move_to([-0.5, 0.3, 0])
        C = box(S, S, "#b5e48c").move_to([2.5, 0.3, 0])
        times = label("x", 36).move_to([-2.0, 0.3, 0])
        eq = label("=", 36).move_to([1.0, 0.3, 0])
        la = label("A  (M x K)", 20).next_to(A, DOWN, buff=0.2)
        lb = label("B  (K x N)", 20).next_to(B, DOWN, buff=0.2)
        lc = label("C  (M x N)", 20).next_to(C, DOWN, buff=0.2)
        self.play(Write(title))
        self.play(LaggedStart(Create(A), Create(B), Create(C), lag_ratio=0.3),
                  FadeIn(times), FadeIn(eq), FadeIn(la), FadeIn(lb), FadeIn(lc))
        cap = caption("Complex half-precision GEMM:  C = A x B")
        self.play(FadeIn(cap))
        self.wait(2)

        # ---- 2. Thread blocks ---------------------------------------------
        glines = grid_lines(C, rows, cols)
        self.play(FadeOut(cap), Create(glines))
        r0, c0 = 1, 0
        bw, bh = C.width / cols, C.height / rows
        block = box(bw, bh, ACCENT, ACCENT, 0.45, 3).move_to(
            C.get_corner(UP + LEFT) + np.array([(c0 + 0.5) * bw, -(r0 + 0.5) * bh, 0])
        )
        a_strip = box(A.width, bh, ACCENT, ACCENT, 0.25, 2).move_to(
            [A.get_center()[0], block.get_center()[1], 0]
        )
        b_strip = box(bw, B.height, ACCENT, ACCENT, 0.25, 2).move_to(
            [B.get_left()[0] + (c0 + 0.5) * bw, B.get_center()[1], 0]
        )
        cap = caption(f"One thread block computes a {mb} x {nb} tile of C  "
                      f"(M_PER_BLOCK x N_PER_BLOCK)")
        self.play(FadeIn(block), FadeIn(a_strip), FadeIn(b_strip), FadeIn(cap))
        self.wait(2.5)

        # ---- 3. Warps -------------------------------------------------------
        big_w, big_h = 7.0, 7.0 * mb / nb
        big = box(big_w, big_h, ACCENT, ACCENT, 0.12, 3).move_to([0, 0.3, 0])
        self.play(
            FadeOut(VGroup(A, B, C, glines, a_strip, b_strip, times, eq, la, lb, lc, cap)),
            ReplacementTransform(block, big),
        )
        wr, wc = mb // mw, nb // nw
        ww, wh = big_w / wc, big_h / wr
        warps = VGroup()
        for i in range(wr):
            for j in range(wc):
                col = WARP_COLORS[(i * wc + j) % len(WARP_COLORS)]
                w = box(ww, wh, col, col, 0.35, 3).move_to(
                    big.get_corner(UP + LEFT)
                    + np.array([(j + 0.5) * ww, -(i + 0.5) * wh, 0])
                )
                t = label(f"warp ({i},{j})", 20).move_to(w)
                warps.add(VGroup(w, t))
        cap = caption(
            f"block_size_y x block_size_z = {wy} x {wz} warps, "
            f"each owning {mw} x {nw}  (M_PER_WARP x N_PER_WARP)", 24
        )
        self.play(LaggedStart(*[FadeIn(w) for w in warps], lag_ratio=0.25), FadeIn(cap))
        self.wait(2.5)

        # ---- 4. Tensor-core fragments ---------------------------------------
        target = warps[0]
        frag_w = 7.0
        frag_h = frag_w * mw / nw
        big_warp = box(frag_w, frag_h, WARP_COLORS[0], WARP_COLORS[0], 0.15, 3).move_to([0, 0.3, 0])
        self.play(
            FadeOut(VGroup(*[w for w in warps[1:]], big, cap, target[1])),
            ReplacementTransform(target[0], big_warp),
        )
        fr, fc = mw // 16, nw // 16
        fw, fh = frag_w / fc, frag_h / fr
        frags = VGroup()
        for i in range(fr):
            for j in range(fc):
                frags.add(
                    box(fw, fh, TEXT, WARP_COLORS[0], 0.0, 1.5).move_to(
                        big_warp.get_corner(UP + LEFT)
                        + np.array([(j + 0.5) * fw, -(i + 0.5) * fh, 0])
                    )
                )
        cap = caption("Each warp issues 16 x 16 tensor-core (WMMA) fragment multiplies", 24)
        self.play(Create(frags), FadeIn(cap))
        self.play(
            LaggedStart(
                *[f.animate.set_fill(ManimColor(WARP_COLORS[0]), opacity=0.8) for f in frags],
                lag_ratio=0.15,
            )
        )
        self.wait(2)

        # ---- 5. The K loop and NBUFFER ----------------------------------------
        self.play(FadeOut(VGroup(big_warp, frags, cap)))
        n_chunks = 6
        cw = 1.1
        chunk_row = VGroup(
            *[box(cw, 0.7, "#4cc9f0", "#4cc9f0", 0.3, 2) for _ in range(n_chunks)]
        ).arrange(RIGHT, buff=0.15).move_to([0, 2.1, 0])
        chunk_lbl = VGroup(
            *[label(f"k{i}", 20).move_to(c) for i, c in enumerate(chunk_row)]
        )
        k_title = label("The K dimension is consumed in chunks", 24).next_to(chunk_row, UP, buff=0.3)
        slot_w = 1.6
        slots = VGroup(
            *[box(slot_w, 1.0, TEXT, None, 0, 2) for _ in range(nbuf)]
        ).arrange(RIGHT, buff=0.3).move_to([-2.2, -0.6, 0])
        slot_lbl = VGroup(
            *[label(f"buffer {i}", 16, GREY).next_to(s, DOWN, buff=0.1) for i, s in enumerate(slots)]
        )
        smem = label(f"shared memory:  NBUFFER = {nbuf}", 22, ACCENT).next_to(slots, UP, buff=0.3)
        comp = box(2.4, 1.0, "#b5e48c", "#b5e48c", 0.15, 2).move_to([3.0, -0.6, 0])
        comp_lbl = label("tensor-core compute", 20).move_to(comp)
        self.play(Write(k_title), FadeIn(chunk_row), FadeIn(chunk_lbl))
        self.play(Create(slots), FadeIn(slot_lbl), Write(smem), Create(comp), FadeIn(comp_lbl))

        occupant = {}
        for i in range(n_chunks):
            src = VGroup(chunk_row[i], chunk_lbl[i]).copy()
            slot = i % nbuf
            anims = [src.animate.scale(slot_w / cw * 0.9).move_to(slots[slot])]
            if slot in occupant:
                anims.append(FadeOut(occupant[slot]))
            if i >= 1:
                anims.append(Indicate(comp, color="#b5e48c", scale_factor=1.08))
            self.play(*anims, run_time=0.9)
            occupant[slot] = src
        cap = caption("With NBUFFER > 1, the next chunk loads while the current one computes", 22)
        self.play(FadeIn(cap))
        self.wait(3)

        # ---- 6. Recap -----------------------------------------------------------
        self.play(FadeOut(VGroup(chunk_row, chunk_lbl, k_title, slots, slot_lbl, smem,
                                 comp, comp_lbl, cap, *occupant.values())))
        recap = VGroup(
            *[
                VGroup(label(k, 24, ACCENT), label(v, 24, TEXT)).arrange(RIGHT, buff=0.4)
                for k, v in [
                    ("M_PER_BLOCK, N_PER_BLOCK", "tile of C per thread block"),
                    ("block_size_y, block_size_z", "warps per block, along M and N"),
                    ("M_PER_WARP, N_PER_WARP", "tile of C per warp"),
                    ("NBUFFER", "K-chunks staged in shared memory"),
                ]
            ]
        )
        recap.arrange(DOWN, aligned_edge=LEFT, buff=0.45).move_to([0, 0.3, 0])
        for r in recap:
            r[0].set_x(-6.3, LEFT)
            r[1].set_x(-0.6, LEFT)
        self.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.3) for r in recap], lag_ratio=0.4))
        end = label("Every combination changes the speed, so we measure them all", 26, TEXT)
        end.to_edge(DOWN, buff=0.6)
        self.play(Write(end))
        self.wait(4)
