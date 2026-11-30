# How the animations were made

We made the animations with [Claude Code](https://claude.com/claude-code) (version 2.1.332, model Claude Sonnet 5.5) on 27 and 28 November 2026. Claude Code wrote the Manim code. It also rendered the scenes and examined frames to find layout problems. A person gave the prompts and examined the videos.

Claude Code worked in the `ccglib_tuning` repository. It examined the code and the tuning data in that repository. The animations are based on this code and data.

These are the prompts, in sequence. The text is the same as the original text.

1. Examine the data:

   > check whats in the parquet file

2. Ask for the animation:

   > create a 3b1b animation showing the tuning parameter space, grill-me if you need  more info to create a good animation

   Claude Code then asked four questions. The first question was about the story of the animation. It gave four options: "Search-space journey", "Kernel anatomy", "Performance landscape" and "Energy vs speed tradeoff". The answer was:

   > create all 4 of these animations

   There was no answer to the other three questions (the data, the length of the video and the Manim dependency). Thus, Claude Code used its recommended options: one problem size, short 1080p videos, and `uv run --with manim`. One scene (`Landscape`) also shows a sweep over K.

3. Make the videos slower:

   > nice videos, but they look a little fast and therefor harder to follow, is this the recommended speed?

   > what do you recommend?

   Claude Code recommended two changes. The first change was one speed factor (`PACE` in `common.py`) for all the scenes. The second change was longer pauses after each new idea, so that the viewer has time to read the text. The answer was:

   > yes do both 1 and 2

4. Correct the layout:

   > on slide 3 of the first scene the tflop scale (0-66) overlaps with the text (only 461...), move all text blocks in the right column further to the right and a bit down to ensure it doesn't overlap with scale

   > In scene 3 at the end the M_PER_BLOCK axis is sometime not obscured when it should, fix that. Also the M_PER_BLOCK text is obscured, move it to the left a bit.

After these prompts, other sessions added `render.sh`, the website in `site/`, `pyproject.toml` and the README. These changes did not change the animations.
