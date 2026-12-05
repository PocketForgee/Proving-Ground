# Review: Proving Ground walkthrough (199.5 s, 1920x1080, 30 fps)

## Checked
- **Frames** reviewed at 2, 8, 15, 22, 31, 45, 56, 63, 71, 82, 93, 99, 104, 110, 121, 127, 138, 146, 154, 158, 166, 171, 182, 193 and 198 s.
  - The marked line is readable at each frame.
  - Notes no longer cover code, and nothing spills out of its window.
- **Truthfulness:** every terminal and editor line is read from a repo file by `build_video.py`:
  - pipeline_run.log
  - the Harbor job.log and reward.txt files
  - instruction.md, the hidden tests, solution.patch
  - CHANGES.md, run_summary.json, proof json, README

  The browser shows renders of the real deck and report. The log excerpt leaves out the attempt counters and earlier attempts. The mock model is disclosed in the narration (scene "rerun") and on screen (README block).
- **`npx hyperframes check`:**
  - lint 0 errors; runtime ok; audio ok; craft warnings only.
  - Layout `text_occluded` comes from overlapping desktop windows, which is intentional; the windows are marked `data-layout-allow-occlusion`.
  - Contrast failures are mostly text measured against the window behind it. Real low-contrast greys (gutter, tree, breadcrumb, title) were darkened.

## Defaults found and fixed (added to BANNED in SPEC.md)
- A note placed over a heading.
- Notes cropped by the zoom.
- Dead stretches over 3 s, fixed with cursor movement, paced output and one slow push on the closing slide.
- A cropped wordmark on the end card.

## Sound (measured, not heard)
- Kokoro `af_heart` voice per scene; key ticks on typing; clicks on cursor clicks; one whoosh on the final pull-back.
- No music bed: the free HeyGen catalog needs the `heygen` CLI (https://developers.heygen.com/cli). Once it is installed, add a bed with `npx hyperframes media-use resolve --type bgm ...` at volume 0.12.
