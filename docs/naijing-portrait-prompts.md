# 奶鲸 portraits (replacing Badeline): master and normal first

Same method as the DeepSeek-chan and Claude-chan portraits (`docs/portrait-prompts.md`):

1. Generate one **master sheet** until it is right: two panels, the neutral master and a laugh (from the bilibili laugh animation). It fixes the design, art style, crop and colours, and how the open mouth and the closed eye look.
2. Generate the **normal sheet** (6 panels) from the master. It fixes how the eye blinks and the mouth talks.
3. Only then make the other expressions. Each later sheet attaches the master and the normal sheet as references.

Badeline has 15 emotion sets, 167 frames in all (TODO.md §2). The master and normal were approved on 2026-12-04 (round 2); the other 14 sets are drawn from 22 sheets (step 3 below).

## The kit

`tools/make_naijing_kit.py` builds the kit locally into `portrait_kit/naijing/kit/` (gitignored), and a copy of steps 1-2 goes to `~/Downloads/nano-banana-naijing-master/`. It contains:

| Folder | Attach in this order | Prompt |
|---|---|---|
| `step1_master/` | 1. `1_naijing_reference.png`: the 奶鲸 design (3D mascot; design only)<br>2. `2_style_ds_master.png`: our DeepSeek-chan master (art style, outline, framing)<br>3. `3_style_ds_normal_sheet.png`: our DeepSeek-chan normal sheet (style) | [`naijing_kit/step1_master.txt`](naijing_kit/step1_master.txt) |
| `step2_normal/` | 1. your approved `nj_master.png` (two panels)<br>2. `2_style_ds_normal_sheet.png`: layout and style<br>3. `3_guide_badeline_normal.png`: Badeline's vanilla normal frames, numbered (expression and order only) | [`naijing_kit/step2_normal.txt`](naijing_kit/step2_normal.txt) |

| `docs/naijing_kit/step3_emotions/NN_<sheet>/` (22 folders, one chat each) | 1. `1_nj_master.png`<br>2. `2_nj_normal.png`<br>3. `3_guide.png`: Badeline's vanilla frames for that sheet, numbered (expression, pose and order only) | `prompt.txt`, built from [`naijing_kit/step3_emotions.txt`](naijing_kit/step3_emotions.txt) |

Step 3 is written only once `nj_master.png` and `nj_normal.png` exist. Unlike steps 1-2 it goes into the repo, in `docs/naijing_kit/step3_emotions/`, and is synced to `~/Downloads/nano-banana-naijing-emotions/` (`rsync -a --delete --exclude .DS_Store docs/naijing_kit/step3_emotions/ ~/Downloads/nano-banana-naijing-emotions/`). Save each result as `portrait_kit/sheets/<sheet>.png` (for example `nj_upset.png`).

Rebuild it with:

```bash
.venv/bin/python -I tools/make_naijing_kit.py "<Celeste>/Content/Graphics/Atlases/Portraits" portrait_kit/naijing/refs/naijing_bilibili_BV1BrGw6KEnJ.png portrait_kit/naijing/kit
```

Save the approved images as `portrait_kit/generated/nj_master.png` (the two-panel sheet) and `portrait_kit/generated/nj_normal.png`.

## Step 3: sheets and frames

Without eyebrows or eyelids, 奶鲸's expressions come from the **shape of the navy eye** (round, small, cut flat, cut sloping down = angry, cut sloping up = worried, "^" = happy closed, a down-curved line = sad closed) plus the mouth, the head tilt and the blush. The white marking never changes. Badeline's "freak" poses become 奶鲸 leaning in from the left edge (freakB) and crawling in low from the left (freakC), with her black mitten hands on the panel edge.

| Sheet | Badeline frames drawn | Frames the builder derives |
|---|---|---|
| `nj_upset`, `nj_angry`, `nj_angryAlt`, `nj_yell`, `nj_worried`, `nj_worriedAlt`, `nj_concerned`, `nj_scoff`, `nj_sigh`, `nj_freakA`, `nj_freakB` | 0, 1, 2, 4, 5, 6 | 3 ← 1 |
| `nj_sad` (5 panels) | 0–4 | — |
| `nj_scoff_laugh` | scoff 7–12 | 13 ← 0 |
| `nj_sigh_close` | sigh 7–12 | 13 ← 7 |
| `nj_freakA_giggle`, `nj_freakB_giggle` (4 panels) | 7–10 | — |
| `nj_freakB_begin` | freakB 11–16 | 17 ← 16, 18 ← 0 |
| `nj_freakC` | freakC 0, 1, 2, 6, 7, 10 | 3 ← 2, 4 ← 1, 5 ← 0, 8 ← 6, 9 ← 7 |
| `nj_freakC_begin` | freakC 11–16 | 17 ← 0 |
| `nj_serious` | serious 13, 28, 29, 14, 15, 16 | — |
| `nj_serious_alt` | serious 21, 25, 26, 22, 23, 24 | 27 ← 25 |
| `nj_serious_begin` | serious 0, 3, 5, 7, 11, 12 | 1, 2 ← 0; 4 ← 3; 6 ← 5; 8–10 ← 7; 17 ← 7; 18–20 ← 21 |

## Rules (from the earlier rounds)

- **One new chat per attempt.** In-chat corrections failed with errors before; when a result drifts, start a fresh chat and add one fix line at the end of the prompt.
- **Generate on pure green (#00FF00).** `build_portraits.py` keys it out and adds the themed backdrop.
- **The style comes from our portraits, not from the 3D reference.** The reference image only gives the design.
- **Faces right, like DeepSeek-chan's portraits.** `build_portraits.py` can mirror the set if Badeline's lines need the other side.

## Design decisions in the prompts

- **Colours:** classic DeepSeek blue (#4D6BFE) with a creamy white belly, as in the reference. The "other self" feeling comes from the expressions (cheeky, smug, teasing), not from a dark palette.
- **Eye:** one white comma-shaped marking (like an orca's eye patch) with a small solid navy dot eye at its front end, as in the video. No eyelids, lashes, iris or eyebrow: round 1 drew a human anime eye with heavy lids inside the patch, which looked wrong. Blinks squash the dot; closed or happy eyes are a "^" arc.
- **Mouth:** a soft dolphin smile; open, it is a rounded "D" with a maroon inside and a big pink tongue. At most a smooth white gum-line strip on the upper jaw: round 1 drew sharp shark teeth.
- **No accessories:** no maid headdress, no clothes, no hair. (The game's hair is switched off for her sprites, see TODO.md.)

To try a variation, add one of these lines to the end of the master prompt:

- **Darker "other self":** "Make her colours darker and moodier: deep navy blue (#2B3A8C, shadow #1A2260) instead of cobalt, a slightly grey belly (#E4E6F0), and a red pupil (#E5373F) in the white eye patch."
- **Maid link to DeepSeek-chan:** "Add a small white frilly maid headdress on top of her head, like the one in image 2."

## Fix lines (add one to the end of the prompt in a new chat)

- **Looks 3D or plush:** "This must be a flat 2D anime illustration with bold dark navy outlines and cel shading exactly like image 2. No 3D shading, no soft gradients, no fabric or plastic texture."
- **Wrong framing:** "Crop much closer: the head fills about 70% of each panel, the top edge just above the head, the bottom edge across the upper belly, exactly like the crop of image 2."
- **Only one panel:** "Make ONE wide 2048x1024 image with two square panels side by side: left neutral with the mouth closed, right laughing with the mouth open."
- **Human or anime eye again:** "The eye is ONLY a small solid dark navy oval dot inside the white marking, like a plush toy's button eye. Remove all eyelids, eyelashes, iris detail and the eyebrow."
- **Sharp or separate teeth again:** "Remove all teeth. The open mouth shows only the dark maroon inside and the pink tongue, with a smooth rounded edge, like the laughing mascot in the video."
- **Two eyes, human face:** "3/4 view: only ONE white comma-shaped eye patch is visible on the side of the head. No human face, no nose, no hair."
- **Mouth too small or missing:** "The mouth is a long, wide, soft smile line from the snout tip back toward the eye, like the reference image."
- **Panels differ (step 2):** "All six panels must be the identical drawing as image 1. Only the eye (panels 2-3) or the mouth (panels 4-6) changes."

## Checklist before approving

- Reads as 奶鲸 at 160 px: round blue whale, white belly, white comma eye patch, big mouth.
- The eye is a simple dot in the white marking (no lids, lashes or eyebrow); no individual or sharp teeth.
- The laugh panel matches the video: mouth wide open, maroon inside, pink tongue, eye a "^" arc.
- Same outline weight, flat shading and brightness as the DeepSeek-chan portraits.
- 3/4 view looking right, head about 70% of the image, centred, pure green background.
- No text, symbols, hair, clothes or extra characters.
- Step 2: the six panels match the master; only the eye or the mouth changes.

## Rights

The 奶鲸 reference is from bilibili BV1BrGw6KEnJ by 丘尔菌, marked as containing AI-generated content. The page shows both "use freely" and "no reposting without permission". Credit them in CREDITS.md and ask before the repo goes public. The reference image itself is kept out of git (`portrait_kit/` is gitignored).
