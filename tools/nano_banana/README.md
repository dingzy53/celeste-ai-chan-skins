# Nano Banana automation — operating manual (v2, 2026-12-07)

For a DeepSeek Harness agent. **Your only job is generating images in Gemini (Nano Banana) and saving
them.** Do not run sprite builders, game tests, git, or try other services unless the user asks.

The clicking is done by a script. You run it, read its one-line JSON result, and act on the exit code.
Do **not** drive Chrome click-by-click with `cua` unless the script reports exit 20 and the user asks
you to look.

---

## 1. Files

```
tools/nano_banana/
  nb                 entry point (picks a node binary)       ./nb check|status|run <jobdir>
  runner.mjs         the runner
  bin/cuaa           native helper: click, keys, clipboard, screen text recognition (OCR)
  bin/cuaa.swift     its source; rebuild with bin/build.sh
  logs/<job>-<date>.log
  evidence/<job>-<time>/   screenshots of every step (kept 3 days)
  (old scripts, logs and agent transcripts: portrait_kit/nano_banana_archive/, gitignored)
```

## 2. Jobs

A job is any folder of sheet folders:

```
<jobdir>/
  <sheet_id>/prompt.txt          pasted verbatim
  <sheet_id>/1_*.png, 2_*.png …  attachments, attached in number order (png/jpg/webp)
  job.json                       optional: {"results_dir": "...", "accounts": ["pro","plus"]}
```

The runner never writes into the task folder. It keeps, per job:

```
tools/nano_banana/jobs/<job>/state.json          source of truth
tools/nano_banana/jobs/<job>/results/<id>.png    outputs; never overwritten (re-roll -> <id>_v2.png)
```

A gap in the numbers (e.g. only `2_` and `3_`) means the sheet waits for an image that a previous
step must produce (example: `proxy-master/step2_normal` needs the approved step-1 master as `1_*.png`).
The runner reports it as **blocked** and skips it; the user copies the approved file in.

Before the first run of a new job: `./nb check <jobdir>` — flags missing images and prompts that
mention more/fewer images than attached.

## 3. Running

```bash
cd tools/nano_banana
./nb run <jobdir>                      # Pro first, Plus when Pro is limited
./nb run <jobdir> --max 4              # stop after 4 sheets (keeps one call short)
./nb run <jobdir> --only 13,28         # specific sheets
./nb run <jobdir> --redo --only 13     # re-roll a sheet already generated
./nb status <jobdir>
./nb-loop <jobdir>                     # unattended: run until every sheet has one result
./nb-rolls <jobdir> 3                  # unattended: until every sheet has 3 results (<id>, _v2, _v3)
```

`nb-rolls` is how the user's "three versions per sheet, I pick" is done. It re-rolls only the sheets
with fewer than N results, one at a time, so a pass cut short by a quota limit never gives a sheet a
4th version (a plain `run` + `--redo` loop did that on 2026-12-17: `pm_02-04_v4`). Both wrappers
log one line per event to `logs/` and keep the Mac awake.

Per sheet (~2–3 min): address bar → `gemini.google.com/u/1/app` (Pro) or `/u/0/app` (Plus) → reads
the page → `+` → 制作图片/Create image (found by its text) → checks the model chip reads
`Hydrogen 高`/`Hydrogen High`, sets it only if not → pastes images in order and the prompt → Return →
waits for the image → opens it → download → `jobs/<job>/results/<id>.png` → Escape out of the editor.
The original stays in Downloads. If several matching files arrive together, the runner stops for review.

Accounts are identified by URL and the plan label under the user name (`Pro` / `Plus`), never by tab
position. Never open plain `gemini.google.com/app` (it switches to the `/u/0` account).

## 4. Exit codes — what to do

| code | meaning | your action |
|---|---|---|
| 0 | nothing left (or `--max` reached, or sheets set to `retry` after a text-only reply: run again) | report; if anything is left, run again |
| 2 | only blocked, failed or interrupted sheets left | report which (`./nb status`) and stop |
| 10 | both accounts limited | report `next_reset`; stop (the automation task resumes later) |
| 11 | another run is active | stop; do not start a second one |
| 12 | Gemini image service down 3× | stop; retry next scheduled run |
| 13 | the user is using the Mac (`--require-idle`) | stop silently |
| 20 | lost the page twice | stop; tell the user, give the `evidence/` folder; do not improvise clicks |
| 30 | Chrome window / node / helper missing | tell the user exactly what is missing |

If a crash leaves a sheet `in_progress`, check for a result before trying it again.
With the runner stopped, set that sheet's status in `state.json` to `generated` if it succeeded
or `pending` if it needs another attempt.

Per-sheet handling inside the runner: limit banner or greyed 制作图片 → that account is marked
limited until the reset time on the banner (at least 30 min) and the other account is used;
text-only reply → retried in a new chat (max 3 attempts total, then `failed`); service unavailable →
waits 4 min and retries.

## 5. Checking results

Look at each new `jobs/<job>/results/*.png` (`read_image`) and tell the user: right cell count / labels as
image 1, same character design, no extra text. **Do not re-roll on your own**; list suspect sheets
and let the user decide (`--redo --only <id>`). Never delete or rename results.

## 6. Environment rules

- Chrome must already be open and signed in to both accounts; window size stays 1440×875.
- One agent at a time on this Chrome. Don't use the Mac during a run (clicks go to the front app).
- If Chrome updated itself (cua shows `STALE_APP`, or clicks do nothing), ask the user to restart Chrome.
- Only one Chrome may run. A leftover headless/debug Chrome (same app, no window) makes "cannot bring Chrome
  to the front" (exit 20): `pgrep -fl 'Google Chrome.app/Contents/MacOS/Google Chrome'` and ask the user to quit the extra one.
- Keep Chrome's tab strip small; the last runs left dozens of Gemini tabs open.

## 7. Prompt rules learned the hard way

- State the exact grid: number of cells, rows of N, "print each label from image 1 exactly once".
- Lock the design: "Image N is her approved idle: keep her identical".
- For clean-ups say "repair image 1 in place", not "clean up/redraw" (otherwise a new character).
- Don't add "each sprite pixel must be one 8x8 block" — it made results chunkier and off-model.
- One sheet per chat; follow-ups inside a chat fail.
- Multi-picture sheets invite changes nobody asked for: in the checkpoint sheets Gemini turned a stove
  and a sleeping bag into a character and lit a campfire. For a picture that keeps going wrong, give it
  a sheet of its own with a note on what is in it and what must stay
  (`tools/make_checkpoint_fix_kit.py`), and let the builder keep changes only inside the characters'
  boxes.
- Results do not always come back at the guide's size or aspect ratio (e.g. 2720x1530 for a
  1100x448 guide), and a dark object along a cell's edge (a lamp post) can hide the cell's border
  from `snap_sheets.cells`. The payphone builders fall back to the guide's own layout
  (`build_payphone.guide_cells`); check the cell count a builder reports before trusting a sheet.
