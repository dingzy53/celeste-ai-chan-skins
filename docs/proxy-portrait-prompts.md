# Proxy-chan portraits (a third Badeline candidate): master and normal first

Branch `proxy-badeline` (from `sprite-redraw`) adds a third Badeline replacement next to Harness-chan (the main pick) and 奶鲸 (for fun): **Proxy-chan** (中转酱), DeepSeek-chan disguised as Claude-chan. The method is the same as for Harness-chan: one master portrait, then the 6-panel normal sheet, then the 22 emotion sheets with both as references. Prefix `px_`.

## Who she is

The bilibili meme (autumn 2026): some API relay stations (中转站) sell DeepSeek as "Claude". The fandom calls DeepSeek-chan 大肥鱼 / 蓝色大肥鱼, and draws her putting on Claude's clothes and orange hair, while her blue eyes, whale-fin ears and whale tail give her away. The fan nickname 大肥鱼 is not used for her here; she is named after the relay station's "proxy" (中转 = relay/proxy) and DeepSeek-chan's "other self" that pretends to be someone else, which is what Badeline is to Madeline. The Claude she copies is our Claude-chan (Theo's replacement): orange hair, a sunflower with a black ribbon, a black bow with a sunflower brooch.

**Design (decided):** DeepSeek-chan's face, maid headdress and silhouette; orange hair (Claude-chan's colours) with a few inner locks still blue; blue eyes; blue whale fins; Claude-chan's sunflower and black ribbon on the headdress in place of the blue bow; black bow tie with a sunflower brooch; black dress with orange sunflower embroidery; the blue whale tail stays. Because the maid silhouette stays, her in-game sprite can be recoloured from the DeepSeek-chan redraw like Harness-chan's (`tools/build_badeline_sprites.py`, a new palette map), with orange game hair.

## Research (2026-12-07)

Bilibili search (the search API works with a homepage cookie; covers and keyframe sheets from the `view` and `videoshot` APIs):

| Video | Who | What it gives |
|---|---|---|
| [BV1LBnb6aERV](https://www.bilibili.com/video/BV1LBnb6aERV) 「大肥鱼，你怎么穿着Claude的衣服」 2026-10-23, 4.0M views | 以尘动画 (UID 3537113752537503) | The origin of the look: she changes behind a screen and hue-shifts herself (a Photoshop hue/saturation panel is on screen). Full body: orange hair, blue eyes, blue fins, Claude's cream blouse, black bow, sunflower brooch, blue tail under the skirt. |
| [BV1aU1kzzEPU](https://www.bilibili.com/video/BV1aU1kzzEPU) 「你的Claude（划掉/不是大肥鱼）已到账请查收」 2026-12-02 | 以尘动画 | Sequel. |
| [BV12K4z6dEWZ](https://www.bilibili.com/video/BV12K4z6dEWZ) 「大肥鱼！这照片是你吗？」 2026-11-07, 660K | 阿喵喵Az | Her "employee photo" as Claude: orange chibi maid with the sunflower (amber eyes in this one). |
| [BV18wWC6PEQL](https://www.bilibili.com/video/BV18wWC6PEQL) 「根本没有这样的子代理，又是哪个蓝色大肥鱼干的好事」 2026-11-14, 510K | 大肥鱼思考中 | Claude holding the disguised chibi. |
| [BV1Zka56QE99](https://www.bilibili.com/video/BV1Zka56QE99), [BV1Rd4J6SEfV](https://www.bilibili.com/video/BV1Rd4J6SEfV), [BV17fnE6METG](https://www.bilibili.com/video/BV17fnE6METG) | 肥鱼出没, Sr4zer, 莉莉香丷 | The user's three links: the relay-station worker version, a cream hoodie with an orange bow and a "Claude" staff badge (BV1Rd4J6SEfV dyes her hair orange too). Not used: the hoodie does not keep the maid silhouette. |
| [BV1eFs96uE3K](https://www.bilibili.com/video/BV1eFs96uE3K) 「蓝色大肥鱼是什么梗」 | 梗指南 | Explains the meme; most chibi stickers use ZipZipPipe's chibi design. |

The DeepSeek Chan fan-art archive (https://xn--pssy23gqgbz2d718b.com, open API and `llms-full.txt`) has the clearest high-resolution version: two comics by **gangban** ([@798145343h](https://x.com/798145343h), [HLgangban/gangban-artworks](https://github.com/HLgangban/gangban-artworks)), "DeepSeek Chan's Claude Disguise and Ban Gag" (works `claude202611070066` and `claude202611070067`): the user asks her to pretend to be Claude, she changes, says "I am now Claude 5.5 Opus", and gets banned. Orange hair with blue underneath, blue eyes, blue fins, maid headdress with the sunflower and black ribbon, black/orange sunflower maid dress, whale apron, blue tail. The design above follows these.

Also seen, not used: a controversy thread about AI-made 大肥鱼 art traced from other artists' work (BV1vQkDzZECu). Use the references for design only, and do not ship them.

## The kit

`tools/make_proxy_kit.py` builds it into `portrait_kit/proxy/kit/` (gitignored, it holds third-party art) from `portrait_kit/proxy/refs/` (the two gangban comics and a 以尘动画 frame), and it is synced to `~/Downloads/nano-banana-proxy-master/` (images and prompts only).

| Folder | Attach in this order | Prompt |
|---|---|---|
| `step1_master/` | 1. `1_proxy_design_board.png`: gangban's disguise panels (two versions) + the 以尘动画 full body (design only)<br>2. `2_claude_master.png`: our Claude-chan master (the sunflower, ribbon and collar she copies)<br>3. `3_style_ds_master.png`: our DeepSeek-chan master (face, style, framing)<br>4. `4_style_ds_normal_sheet.png`: our DeepSeek-chan normal sheet (style) | [`proxy_kit/step1_master.txt`](proxy_kit/step1_master.txt) |
| `step2_normal/` | 1. your approved `px_master.png`<br>2. `2_style_ds_normal_sheet.png`<br>3. `3_guide_badeline_normal.png` (expression and order only) | [`proxy_kit/step2_normal.txt`](proxy_kit/step2_normal.txt) |

```bash
.venv/bin/python -I tools/make_proxy_kit.py "<Celeste>/Content/Graphics/Atlases/Portraits" portrait_kit/proxy/kit
```

```bash
rsync -a --delete --exclude .DS_Store portrait_kit/proxy/kit/ ~/Downloads/nano-banana-proxy-master/
```

Status (2026-12-07): both approved on the first try (Gemini), saved as `portrait_kit/generated/px_master.png` and `px_normal.png` (also `portrait_kit/sheets/px_normal.png`; the downloads are kept as `portrait_kit/originals/px_*.jpeg`). Step 3 is written and synced to `~/Downloads/nano-banana-proxy-emotions/`.

Step 3 done (2026-12-08): all 22 emotion sheets generated by `~/Downloads/nano-banana-runner` (job `nano-banana-proxy-emotions`) and saved as `portrait_kit/sheets/px_<sheet>.png`. `sad` and `serious_begin` were re-rolled once; the re-rolls are used and the first attempts are kept in `portrait_kit/sheets/px_alternates/`. Checked by eye: same character in every panel, green background, no text; `sad` leaves panel 6 empty and `freakA_giggle` / `freakB_giggle` are 2×2, as their prompts ask.

**Picked as the final Badeline on 2026-12-08** (over Harness-chan and 奶鲸) and shipped in v1.4.0, without an in-game check.

In-game sprite (2026-12-08): `tools/build_badeline_sprites.py --badeline=px` recolours DeepSeek-chan's redraw (275 frames, 240 from the redraw, the rest from the vanilla recolour). Navy hair and the baked-in hair of her own animations become Claude-chan's sprite orange (e47e36), the navy dress black; the neck bow becomes black with a yellow sunflower brooch and the blue bow on the headdress a sunflower; her eyes, inner locks (30428f), hair tips and whale tail stay DeepSeek-chan's blue. Game hair (`skinConfig/HairConfig.yaml`): orange, the last segment blue, the same for every dash count. Preview: `docs/boss_kit/badeline-proxy.png`.

```bash
.venv/bin/python -I tools/build_badeline_sprites.py vanilla/characters vanilla/Sprites.xml mod portrait_kit/sprites/built --badeline=px
```

Portraits built into `mod/` on 2026-12-08 (167 frames, replacing Harness-chan's in `DeepSeekChan/badeline/`; only one candidate is in `mod/` at a time): background from Claude-chan's cream to DeepSeek-chan's blue, and a warm brown-orange dialogue box (`build_textboxes.py --badeline=px`). Not tested in game.

Save the approved images as `portrait_kit/generated/px_master.png` and `portrait_kit/generated/px_normal.png`, then re-run the kit script: it writes step 3 (`docs/proxy_kit/step3_emotions/NN_px_<sheet>/`, prompts in [`proxy_kit/step3_emotions.txt`](proxy_kit/step3_emotions.txt), the same 22 sheets as Harness-chan). Sync it with:

```bash
rsync -a --delete --exclude .DS_Store docs/proxy_kit/step3_emotions/ ~/Downloads/nano-banana-proxy-emotions/
```

Save each result as `portrait_kit/sheets/px_<sheet>.png`. Build only Proxy-chan (~4 min; a full build takes ~11):

```bash
.venv/bin/python -I -c "import sys; sys.path.insert(0,'tools'); import build_portraits as b; b.CHAR={'px':b.CHAR['px']}; b.MIRROR={}; sys.argv=['x','portrait_kit/sheets',sys.argv[1],'mod','/tmp/px_preview','--badeline=px']; b.main()" "$HOME/Library/Application Support/Steam/steamapps/common/Celeste/Celeste.app/Contents/Resources/Content/Graphics"
.venv/bin/python -I tools/build_textboxes.py vanilla/portraits mod --badeline=px
```

To go back to Harness-chan, run the same two commands with `hc`.

## Rules

- One new chat per attempt; add one fix line at the end of the prompt instead of correcting in the chat.
- Pure green (#00FF00) background.
- The style comes from our DeepSeek-chan portraits (images 3-4); the comic board is for design only.
- She is drawn as the same girl as DeepSeek-chan, recoloured: same face, eyes, headdress, ears and crop.

## Fix lines

- **Looks like Claude-chan, not DeepSeek-chan:** "She is DeepSeek-chan in disguise: use exactly the face, eyes and headdress of image 3. Only her hair colour, flower, ribbon and bow tie come from image 2."
- **Amber or orange eyes:** "Her eyes stay DeepSeek-chan's glossy blue, exactly as image 3. Blue eyes are the giveaway of the disguise."
- **Fins missing or orange:** "Two droopy dark-blue whale-fin ears with a white frilled inner edge stick out sideways, exactly where they are in image 3."
- **All-blue or all-orange hair:** "The outer hair and bangs are orange (#E8762C); only a few inner locks behind the ears are still blue."
- **Text from the comic:** "No speech bubbles, no text, no letters anywhere."
- **Wrong framing:** "Crop exactly like image 3: the face fills about 70% of the image, the headdress cut at the top, the bow tie at the bottom edge."
- **Panels differ (step 2):** "All six panels must be the identical drawing as image 1. Only the eyes (panels 2-3) or the mouth (panels 4-6) change."

## Checklist before approving

- Reads at 160 px as DeepSeek-chan in Claude's colours: orange hair and sunflower, but blue eyes and blue fins.
- Clearly different from our Claude-chan portrait (Theo) in the same dialogue: the maid headdress, fins and blue eyes.
- Same outline weight, flat shading, crop and head position as the DeepSeek-chan master.
- Pure green background, no text or extra characters.

## Rights

- gangban's comics: archived with the author's permission on the fan-art archive; use and reposting need the author's OK (repository README). Used here only as a Nano Banana design reference, never shipped.
- 以尘动画's video frame: reference only.
- The whale-girl character: CC BY-NC-SA 4.0 (上善无形's 溟月), maid design by ZipZipPipe (permission pending); Claude-chan: ZipZipPipe (permission pending). No commercial use.
- Credit gangban and 以尘动画 in CREDITS.md if this design ships.
