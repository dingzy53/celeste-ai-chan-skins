# Harness-chan portraits (replacing Badeline): master and normal first

Branch `harness-badeline` tries a second Badeline replacement, next to 奶鲸 on `naijing-badeline`: **Harness-chan**, the black whale maid. The method is the same as for DeepSeek-chan, Claude-chan and 奶鲸: one master portrait, then the 6-panel normal sheet, then the other emotions with both as references.

## Who she is

DeepSeek Harness (DSH), DeepSeek's agent harness (developer preview, August 2026), uses a **black** version of the whale logo, to tell it apart from the blue model logo. The community personifies the black icon as a black-haired whale girl, called API-chan / Harness-chan (aigengtu "Whale-chan" wiki; the Moegirl DeepSeek娘 page has a "DeepSeek Harness 娘" picture). No single canonical design exists yet: the Moegirl picture shows her in a grey capelet, not a maid outfit.

For a maid who reads as DeepSeek-chan's dark twin, we use the **"07 Black Red Maid"** three-view from the AI 萌图 三视图设定集 (aigengtu.com/refs, mirrored in the deepseek-whale-girl-gallery as `refs/07-black-red-maid.webp`): black wavy hair fading to grey, black whale-fin ears, red eyes, white maid headdress with a red bow, black maid dress with a red bow tie, black whale tail.

Why this one:

- **Red eyes:** like Badeline's, so her lines and her mirror scenes still feel right.
- **Same silhouette as DeepSeek-chan:** headdress, fin ears, ahoge and wavy long hair match our DeepSeek-chan portraits, so she looks like the reflection, not a new character.
- **Black:** matches the DSH logo.

Rejected: "06 Black Green Maid" (teal eyes, weaker link to Badeline), "01 Black Gown" (blue hair, not a maid), the Moegirl Harness-chan (not a maid, plain black eyes).

## The kit

`tools/make_harness_kit.py` builds it into `portrait_kit/harness/kit/` (gitignored, it holds third-party art), and it is synced to `~/Downloads/nano-banana-harness-master/` (images and prompts only).

| Folder | Attach in this order | Prompt |
|---|---|---|
| `step1_master/` | 1. `1_harness_design_sheet.png`: the 07 Black Red Maid three-view (design only)<br>2. `2_harness_face_closeup.png`: its front-view head, enlarged<br>3. `3_style_ds_master.png`: our DeepSeek-chan master (style, framing)<br>4. `4_style_ds_normal_sheet.png`: our DeepSeek-chan normal sheet (style) | [`harness_kit/step1_master.txt`](harness_kit/step1_master.txt) |
| `step2_normal/` | 1. your approved `hc_master.png`<br>2. `2_style_ds_normal_sheet.png`<br>3. `3_guide_badeline_normal.png` (expression and order only) | [`harness_kit/step2_normal.txt`](harness_kit/step2_normal.txt) |

```bash
.venv/bin/python -I tools/make_harness_kit.py "<Celeste>/Content/Graphics/Atlases/Portraits" portrait_kit/harness/refs/aigengtu_07_black_red_maid.webp portrait_kit/harness/kit
```

```bash
rsync -a --delete --exclude .DS_Store portrait_kit/harness/kit/ ~/Downloads/nano-banana-harness-master/
```

Save the approved images as `portrait_kit/generated/hc_master.png` and `portrait_kit/generated/hc_normal.png`.

Status (2026-12-04): both approved on the first try (Gemini). The normal sheet is drawn a little wider and more frontal than the master; that is fine, because every later sheet copies the normal sheet's crop, and the builder aligns everything to its panel 1.

## Step 3: the other 14 emotion sets

Same 22 sheets and frame plan as 奶鲸 (`docs/naijing-portrait-prompts.md`, "Step 3"), from the shared `tools/badeline_emotion_kit.py`. The prompts are in [`harness_kit/step3_emotions.txt`](harness_kit/step3_emotions.txt). She is a human-shaped girl, so expressions use her eyebrows and eyelids like Badeline's, and the freak poses (leaning in from the left, crawling in low) work as in the game.

`make_harness_kit.py` writes step 3 into the repo, `docs/harness_kit/step3_emotions/NN_hc_<sheet>/` (`1_hc_master.png`, `2_hc_normal.png`, `3_guide.png`, `prompt.txt`), once both approved images exist. Sync it to Downloads with:

```bash
rsync -a --delete --exclude .DS_Store docs/harness_kit/step3_emotions/ ~/Downloads/nano-banana-harness-emotions/
```

One chat per folder: attach the 3 images in order, paste `prompt.txt`. Save each result as `portrait_kit/sheets/hc_<sheet>.png`.

## Rules

- One new chat per attempt; add one fix line at the end of the prompt instead of correcting in the chat.
- Pure green (#00FF00) background.
- The style comes from our DeepSeek-chan portraits (images 3-4); the design sheet is soft and watercolour-like, use it for design only.
- She is drawn as the same girl as DeepSeek-chan, recoloured: same face, eyes, headdress, ears and crop.

## Fix lines

- **Different face from DeepSeek-chan:** "Use exactly the face of image 3: the same face shape, eye shape, eye size and position. Only the colours change."
- **Soft or watercolour look:** "Flat 2D cel shading with bold dark outlines exactly like image 3. No watercolour, no soft gradients."
- **Blue or purple hair:** "Her hair is pure glossy black with grey-violet highlights, fading to ash grey only at the very ends. No blue, no purple."
- **Ears missing or wrong:** "Two droopy black whale-fin ears with a pale grey frilled inner edge stick out sideways from her head, exactly where the dark fins are in image 3."
- **Wrong framing:** "Crop exactly like image 3: the face fills about 70% of the image, the headdress cut at the top, the bow tie at the bottom edge."
- **Panels differ (step 2):** "All six panels must be the identical drawing as image 1. Only the eyes (panels 2-3) or the mouth (panels 4-6) change."

## Checklist before approving

- Reads as DeepSeek-chan's dark twin at 160 px: black hair, red eyes, fin ears, white headdress.
- Same outline weight, flat shading, crop and head position as the DeepSeek-chan master.
- Pure green background, no text or extra characters.
- Step 2: the six panels match the master; only the eyes or the mouth change.

## Rights

- 07 Black Red Maid: AI 萌图 三视图设定集 (aigengtu.com/refs), an AI-generated character sheet with no individual artist; licence as marked on aigengtu. The whale-girl character as a whole is CC BY-NC-SA 4.0 (上善无形's 溟月, maid design by ZipZipPipe); no commercial use.
- The reference images stay out of git (`portrait_kit/` is gitignored). Credit them in CREDITS.md if this design ships.

Sources: [aigengtu Whale-chan wiki](https://aigengtu.com/whale-chan), [deepseek-whale-girl-gallery](https://iphsiibl.github.io/deepseek-whale-girl-gallery/), [钛媒体 on the black whale](https://www.tmtpost.com/8110298.html), [Moegirl DeepSeek娘](https://mzh.moegirl.org.cn/DeepSeek%E5%A8%98).
