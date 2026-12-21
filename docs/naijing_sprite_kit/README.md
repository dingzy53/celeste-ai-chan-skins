# 奶鲸 in-game sprite (the for-fun Badeline option)

Branch `sprite-redraw`. The main plan is Madeline → DeepSeek-chan and Badeline → Harness-chan (`docs/player_sprite_kit/README.md`). 奶鲸 is the second, for-fun Badeline. Her portraits come from `docs/naijing-portrait-prompts.md` (paused on quota). This kit is for her in-game body.

She is a round upright whale with no legs, so nothing can be recoloured from Madeline. Every frame of Badeline's `badeline` sprite (NPC, Ch.2 chasers, cutscenes) is redrawn over Badeline's own frames. The game-drawn hair is switched off: every `hair="…"` becomes `x` in her `badeline` entry, tested in Ch.2 room `3` (`mockups/naijing-hair-test.png`). So the sprite is the whole character.

## The kit

`tools/make_naijing_sprite_kit.py` writes it here (committed). Prompts come from `step1_concept.txt` and `step2_sheets.txt`.

```bash
.venv/bin/python -I tools/make_naijing_sprite_kit.py vanilla/characters vanilla/Sprites.xml docs/naijing_sprite_kit
```

| Step | Folder | Attach in this order | Save the result as |
|---|---|---|---|
| 1. Concept (1 chat) | `step1_concept/` | 1. `1_badeline_poses.png`: 12 Badeline poses at 8× with her hair, red size box<br>2. `2_nj_master.png`: 奶鲸's portrait **master**<br>3. `3_nj_normal.png`: her portrait **normal** sheet<br>4. `4_pixel_style_claude_sprite.jpg`: Claude-chan's approved sprite concept (pixel style only) | `portrait_kit/sprites/nj_sprite_concept.png` |
| 2. Sheets (28 chats) | `step2_sheets/NN_<anim>/` | 1. `1_guide.png`: that sheet's Badeline frames<br>2. `2_nj_concept.png`: the approved concept (the sprite "master")<br>3. `3_nj_idle.png`: the approved sheet 01 (the sprite "normal"), from sheet 02 on | `portrait_kit/sprites/nj_results/NN.png` |

Approve the concept and re-run the script, so every folder gets image 2. Do sheet 01 and save it as `nj_sprite_idle.png` too. Re-run the script again, then do sheets 02-28.

28 sheets cover 251 unique frames. The 23 exact repeats are listed in `plan.json` and filled in by the builder. The sheets are idle, look up + walk, push, run, run stumble, dash + slide + jump, dream dash, climb + duck + tired, edge, edge back, front edge, flip + spin, dangling, faint + hug, sleep, laugh + angry, boost and spawn. The boss orb is left out (attack art is out of scope).

## How she moves

No legs: she waddles and bounces on her round bottom where Badeline walks and runs, her tail fluke swinging, and her black mitten hands do what Badeline's hands do. She has to stay inside Badeline's size including the hair (the red box), with her bottom on Badeline's feet row, so the chasers and cutscenes still line up.

## Fix lines

- **Draws Badeline or human legs:** "Draw 奶鲸 from image 2, a round whale with no legs and no hair; image 1 is only the pose and size."
- **Too big / too detailed:** "Keep her inside the red box from cell 1. Each sprite pixel is one 8x8 block; the eye is one dark pixel."
- **Looks 3D or soft:** "Flat pixel art: a 1-pixel dark navy outline and flat colours only, like image 2. No shading gradients."
- **Design drifts between cells:** "Her design changed between cells. Keep it identical; only the moving part changes."

## Still to write (once results exist)

A builder like `build_theo_sprites.py` (grid fitting, palette snap, alignment to Badeline's silhouette, repeats) writing `DeepSeekChan/badeline/`, plus the `badeline` entry in `DeepSeekChan/xml/Sprites.xml` with every hair value set to `x`. Like the portraits, only one Badeline (Harness-chan or 奶鲸) lives in that folder at a time. `badeline_boss` and `player_badeline` are not planned for 奶鲸.

## Downloads

Copied to `~/Downloads/nano-banana-naijing-sprite-concept/` and `nano-banana-naijing-sprite-sheets/` on 2026-12-05. To refresh after an approval:

```bash
rsync -a --delete --exclude .DS_Store docs/naijing_sprite_kit/step1_concept/ ~/Downloads/nano-banana-naijing-sprite-concept/
```

```bash
rsync -a --delete --exclude .DS_Store docs/naijing_sprite_kit/step2_sheets/ ~/Downloads/nano-banana-naijing-sprite-sheets/
```

Rights: as for her portraits. 丘尔菌's design (bilibili BV1BrGw6KEnJ) needs credit and the user's OK before the repo goes public.
