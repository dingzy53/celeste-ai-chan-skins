# Generation notes: Claude-chan sprite sheets and the DeepSeek-chan try

How the sheets in this folder were made, and what to know when re-rolling one.

## Method

- Tool: Gemini image generation (Nano Banana), one **new chat per sheet**, image mode.
- Inputs per sheet (see `anim/PROMPTS.md`): `anim/sheet_NN.png` (Theo's frames as the pose guide), `anim/00_claude_concept.jpg`, and from sheet 02 on the approved `anim/results/result_01.jpg`.
- Output: one image per chat, kept as the original JPEG in `anim/results/result_NN.jpg`.
- `tools/build_theo_sprites.py` turns these into game frames (see TODO.md §3).

## Claude-chan sheets (20 / 20)

| Sheet | Frames | Cells | Notes |
|---|---|---|---|
| 01 idle | theo00–09 | 8 | a little larger and lower than Theo |
| 02 yolo | theo10–17 | 6 | |
| 03 think | theo18–32 | 12 | |
| 04 lookBack | theo36–40 | 5 | |
| 05 walk | theo50–59 | 10 | some JPEG artefacts |
| 06 duck + crawl 1/2 | theo61–67 | 7 | crawl frames sit low, like the source |
| 07 duck + crawl 2/2 | theo68–74 | 7 | came back with 32×29 grid cells; the builder anchors the grid to the cell floor |
| 08 givePhone | theo76–84 | 9 | phone prop present |
| 09 getPhone + usePhone | theo87–98 | 10 | |
| 10 vent 1/2 | theo102–112 | 10 | |
| 11 vent 2/2 | theo113–122 | 9 | low frames touch the cell bottom |
| 12 selfie | theo127–138 | 8 | theo132 is the camera flash: its white phone screen is filled in by the builder |
| 13 idleEdge + falling | theo140–147 | 8 | |
| 14 hitGround + ground 1/2 | theo148–154 | 7 | |
| 15 hitGround + ground 2/2 | theo155–162 | 7 | |
| 16 comfort | theo169–175 | 7 | |
| 17 sitDown + sleep | theo179–188 | 9 | |
| 18 run | run00–07 | 8 | |
| 19 tired + alert | tired00–alert08 | 12 | |
| 20 crystal | theoCrystal idle / shatter | 2 | off-scale; not used (the crystal frames are recoloured instead) |

Quality notes:
- Gemini draws its sprite pixels on a grid ~1% larger than cell/32, offset up to half a square from the grey background grid, with some detail finer than one sprite pixel. `build_theo_sprites.py` fits the pitch and offset per cell (see TODO.md §3); fixed cell/32 sampling garbles eyes and the flower.
- Grid, header and cell labels were kept on every sheet, so the cells map straight to frame names via `anim/plan.json`.
- In-chat corrections ("keep her the same size…") failed with errors, so every fix needs a fresh chat. All delivered sheets are first-pass results.
- The image service was intermittently overloaded; retrying in a new chat later worked.

## DeepSeek-chan player try

File: `player_try/result_try.jpg` (12 cells, 4×3), made from `player_try/GUIDE.md` with images 01 → 02 → 03 in that order.

- She reads clearly as DeepSeek-chan (navy hair with lighter tips, ahoge, fin ears, white headdress, navy dress with a white apron, whale tail), and every pose is distinguishable: clearly better than the current skin.
- Not usable as is: she is about 25 px tall instead of Madeline's 16×15 box, the cells are not square, and the scale is about 18–19× instead of 8×.

## Re-rolling

1. Tighter DeepSeek-chan: new chat, the same 3 images, and add "Keep her inside the red box from cell 1, the same size as Madeline in every cell." as the **last line of the prompt** (not as a follow-up message).
2. A Claude-chan sheet: new chat, its prompt from `anim/PROMPTS.md`, with `anim/results/result_01.jpg` as image 3. Save it as `anim/results/result_NN.jpg` and re-run `tools/build_theo_sprites.py`.
