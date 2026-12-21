# In-game sprite redraw: DeepSeek-chan (Madeline) and, from the same frames, Harness-chan (Badeline)

Branch `sprite-redraw`. The current in-game sprites are recolours of Madeline (`tools/build_skin.py`), and the Harness-chan recolour (`tools/build_badeline_sprites.py`, tested 2026-12-05) looked too weak at 16 px. So both get a Nano Banana redraw, the way Theo became Claude-chan (`docs/sprite_kit/`), with one difference: **DeepSeek-chan is drawn once, and Harness-chan is derived from her by recolouring.** Badeline's frames are Madeline's poses with her own palette (checked pixel by pixel), so a redrawn DeepSeek-chan frame becomes a Harness-chan frame with the palette map in `build_badeline_sprites.py`. Only Badeline's own animations (laugh, angry, boost, front edge) get extra sheets, drawn as DeepSeek-chan too.

The for-fun Badeline, 奶鲸, is not Madeline-shaped and has her own kit: `docs/naijing_sprite_kit/README.md`.

## The kit

`tools/make_player_sprite_kit.py` writes it here (committed). Prompts come from `step1_concept.txt` and `step2_sheets.txt`.

```bash
.venv/bin/python -I tools/make_player_sprite_kit.py vanilla/characters vanilla/Sprites.xml docs/player_sprite_kit
```

| Step | Folder | Attach in this order | Save the result as |
|---|---|---|---|
| 1. Concept (1 chat) | `step1_concept/` | 1. `1_madeline_poses.png`: 12 Madeline poses at 8×, red size box<br>2. `2_ds_master.png`: DeepSeek-chan's portrait **master**<br>3. `3_ds_normal.png`: her portrait **normal** sheet<br>4. `4_current_skin.png`: the current sprite (the one to beat) | `portrait_kit/sprites/ds_sprite_concept.png` |
| 2. Sheets (44 chats) | `step2_sheets/NN_<anim>/` | 1. `1_guide.png`: that sheet's frames<br>2. `2_ds_concept.png`: the approved concept (the sprite "master")<br>3. `3_ds_idle.png`: the approved sheet 01 (the sprite "normal"), from sheet 02 on | `portrait_kit/sprites/results/NN.png` |

Images 2 and 3 of step 2 are copied in by the kit script once the approved files exist in `portrait_kit/sprites/` (gitignored): approve the concept, re-run the script, do sheet 01, save it as `ds_sprite_idle.png` too, re-run the script, then do sheets 02-44. The same "master + normal" pair that locks the portraits locks the sprites.

`plan.json` maps every cell to its frame name, lists the 64 exact repeats (filled in by the builder) and the animations that are not redrawn.

## Why the hair is magenta

In Celeste the player's hair is not part of the sprite. The game draws bangs plus a trail of circles at a per-frame anchor and recolours them on every dash. The guides show that hair as a flat **#FF00FF** shape: DeepSeek-chan's own bangs (fins and ahoge) with an approximate trail. The redraw keeps it magenta, so the builder can cut it out and the game hair drops into exactly that spot. It also keeps the head where Madeline's head is, which the game hair needs. The concept is judged with magenta hair. The builder's preview puts the blue (DeepSeek-chan) and black (Harness-chan) hair back.

## Sheets

44 sheets, 412 unique frames, 4×3 cells at most:

- 01 idle, 02-03 idle fidgets, 04 look up, 05 walk, 06-07 push, 08-09 run, 10-11 run stumble + wind
- 12 dash + slide, 13-14 dream dash, 15-16 jump + fall, 17-18 big fall, 19-20 climb (+ tired + duck)
- 21-22 edge, 23-24 edge back, 25-26 flip + spin, 27 dangling, 28-29 swim, 30 faint + dead
- 31-32 sleep, 33 wake up, 34-35 sit down (+ hug + shaking), 36-38 launch + roll, 39-41 carry
- Badeline only: 42 laugh + angry, 43 boost, 44 front edge

Not redrawn (recoloured as now, the rest of the frames keep their recolour too): `death_h`, the feather (`startStarFly`, `starFly`, `starMorph`), `bubble`, `tentacle/`, `sweat/`, `levelUp/`, `walk_carry_theo` and `carrytheo_collapse` (Claude-chan on her back, `recolor_carry_theo.py`), Badeline's `orb` and `spawn` (a red burst and silhouettes).

`player` (with backpack) and `player_NB` share the redraw: DeepSeek-chan has no backpack, so every `player/<frame>` uses the `player_no_backpack` frame of the same name when there is one.

## Rules (from the Claude-chan run, `docs/sprite_kit/GENERATION_NOTES.md`)

- One new chat per sheet. Corrections in the same chat failed, so add a fix line at the end of the prompt and start a new chat.
- Keep the grid, labels and 8× scale. The builder fits Gemini's grid pitch and offset per cell, as `build_theo_sprites.py` does.
- Save the original download (JPEG is fine). The builder snaps it to the palette.

## Fix lines

- **Too big / too detailed:** "Keep her inside the red box from cell 1, the same size as Madeline in every cell. Each sprite pixel is one 8x8 block."
- **Hair drawn blue or long:** "Her hair is ONLY the magenta shape from image 1, unchanged. Do not draw any other hair."
- **Head moved:** "Her head must be exactly where the head is in image 1 in every cell; only her body pose changes."
- **Design drifts between cells:** "Her design changed between cells. Keep it identical; only the moving body part changes."
- **Badeline drawn instead:** "Draw DeepSeek-chan from image 2, not the character in image 1; image 1 is only the pose."

## Checklist before approving the concept

- Reads as DeepSeek-chan at 1×: white headdress on the hair, navy dress, white apron, whale tail.
- Inside the red box (only the tail may stick out); feet on Madeline's row; head where Madeline's is.
- Hair is the unchanged magenta shape, nowhere else; black 1 px outline; flat colours.

## Builder (written 2026-12-06)

All 44 results are in `portrait_kit/sprites/results/NN.png`.

```bash
.venv/bin/python -I tools/build_player_sprites.py vanilla/characters vanilla/Sprites.xml portrait_kit/sprites/results mod /tmp/player_preview.png
```

- Cells are found per sheet. Empty extra boxes are dropped, and each frame takes the cell that best overlaps its guide pose, with a bonus for its own position: Gemini sometimes adds cells or swaps labels (sheets 26, 27, 31, 41).
- Pixels come from the fitted grid (`build_theo_sprites.grid_fit`). Magenta is the game hair: it is cut where the game draws hair and baked in as navy elsewhere. Enclosed holes become white (the sampler reads white as grid background).
- A frame with IoU < 0.45 against its guide is not used. An animation is replaced only when at least 70% of its frames are usable; its gaps take the nearest usable frame. Otherwise the whole animation keeps the `build_skin.py` recolour, so no animation mixes two styles.
- Writes into `DeepSeekChan/player_NB/` and `player/` in place (run `build_skin.py` + `recolor_carry_theo.py` first for a clean base). Badeline's own animations (sheets 42-44) go to `portrait_kit/sprites/built/badeline/` for Harness-chan.

First build: 338 of 404 frames drawn. Kept as recolour: `climb` (9/15), `swim` (2/10), `Swim` (0/6), `faint` (5/8), `deadside` (0/2), `sitDown` (10/16), `hug` (0/1), `roll` (9/16), and sheet 28 (swim 1/2, wrong style and grid) is unreadable. Re-roll those sheets (13, 20, 28-30, 35, 38) to replace them. Those seven sheets now carry a fourth image, `4_ds_fullbody.png`: full-body DeepSeek-chan frames in matching poses (lying, rolling, side view, crouching, sitting) from hunmer/aboutme-pets, made by `tools/make_aboutme_refs.py` into `portrait_kit/refs/aboutme/NN.png` and added by the kit script with the `REFS` prompt lines. Reference only: those frames are gitignored and never shipped. 

Re-roll build (2026-12-07): the seven sheets were re-rolled (first-round sheets in `portrait_kit/sprites/results/round1/`, other attempts in `results/reroll_alternates/`; sheet 30 uses the runner's first attempt because its v2 drew the tail too large and lost faint07/08). **395 of 404 frames drawn**: `swim`, `Swim`, `faint`, `sitDown`, `hug`, `shaking`, `tired`, `duck`, `roll` and more `dreamDash` frames now come from the redraw. Still recolour: `climb` (10/15, sheet 20's climb10-14 match poorly) and `deadside` (1/2). Skipped frames filled from neighbours: dreamDash02, bigfall04/06/07, edge12, flip05, spin00, wakeUp 08/11. Check in game: `roll00-04` (curled ball, now drawn with a light-blue swoosh) and an orange line under `swim08`. A rebuild also moves single pixels in a few untouched animations (walk06, edge08/11, runStumble, run/jump_carry): the build is not exactly reproducible across runs.

Badeline `frontedge` (12x16 frames) does not match either.

Tested in game 2026-12-06 (Ch.1 room `1`, slot 2): the redrawn idle and run show, and the game hair sits on her head.

The k-means palette is seeded from fixed colours (`SEED`, the recolour's idle00), so a rebuild gives the same files; `portrait_kit/sprites/built/` is cleared on every run.

### Proxy-chan (2026-12-08, shipped)

The same builder with `--badeline=px` (colour tables `PROXY` in `build_badeline_sprites.py`); see `docs/proxy-portrait-prompts.md`. 240 of 275 frames from the redraw. Not tested in game.

### Harness-chan (2026-12-06)

```bash
.venv/bin/python -I tools/build_badeline_sprites.py vanilla/characters vanilla/Sprites.xml mod portrait_kit/sprites/built
```

Every Badeline frame that has a redrawn DeepSeek-chan frame (`built/player/`, 220 of her Madeline poses) or a redrawn frame of her own (`built/badeline/`: laugh, angry, boost) is taken from there and recoloured with `REDRAW` (navy → black, light blue → grey lavender, skin → fair; dark pixels in the top rows of skin become red eyes). 240 of her 275 frames come from the redraw since the 2026-12-07 re-roll build (231 before; faint, hug, tired, duck and more dreamDash frames joined); the rest (climb, spawn, dreamDash effects, sleep/spin/edge08+ whose player animation was kept as recolour) keep the vanilla recolour. `recolor_redraw` now stops the eye search at the frame's bottom edge (lying poses crashed it). `frontedge` is 12x16 in vanilla, so it keeps the recolour too. Badeline's `lookUp` and `push` hair offsets differ from Madeline's by 1 px in some frames; the hair cut follows Madeline's.

**Not tested in game yet** (Ch.2 room `3`, slot 2): the test was skipped because the Gemini automation was using the screen.

Still to do: `badeline_boss` (276 frames) and `player_badeline`.

## Downloads

Copied to `~/Downloads/nano-banana-ds-sprite-concept/` and `nano-banana-ds-sprite-sheets/` on 2026-12-05, as new folders beside the emotion folders, which another agent drives from `nano-banana-emotions-state.json` (leave those alone). To refresh after an approval:

```bash
rsync -a --delete --exclude .DS_Store docs/player_sprite_kit/step1_concept/ ~/Downloads/nano-banana-ds-sprite-concept/
```

```bash
rsync -a --delete --exclude .DS_Store docs/player_sprite_kit/step2_sheets/ ~/Downloads/nano-banana-ds-sprite-sheets/
```

Re-run both after re-running the kit script (when the approved concept and idle sheet are copied in).
