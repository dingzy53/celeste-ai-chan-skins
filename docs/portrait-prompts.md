# ChatGPT prompts for the dialogue portraits

These prompts produce every portrait image the game shows when DeepSeek-chan replaces **Madeline** and Claude-chan replaces **Theo**. The dialogue text stays the same.

- **Target look:** the comic you picked, where maid DeepSeek-chan and Claude-chan argue.
- **Character details:** taken from several community sheets so the designs stay consistent (see §1).
- **Result:** you run **2 master prompts + 28 sheet prompts** in ChatGPT. I turn the images into about 390 game frames with a script (§7).

---

## 1. Community art found (used as references)

| Character | Source | What it is | License |
|---|---|---|---|
| both | Your comic (top panel), from the Moegirl "DeepSeek娘" page; artist not confirmed | **Style target** | not stated: ask the creator |
| DeepSeek-chan | [deepseek-whale-girl-gallery](https://iphsiibl.github.io/deepseek-whale-girl-gallery/), sheets maintained by TreapGoGo | Mature maid turnaround with face close-ups; chibi turnaround with eye, ear-fin, bow, headdress and apron details; 5 maid outfit variants | CC BY-NC-SA 4.0 (per gallery) |
| DeepSeek-chan | Same gallery, `moegirl/02-nvpu-whale-girl` | ZipZipPipe's original maid art | CC BY-NC-SA 4.0 (design) |
| DeepSeek-chan | [Meme pack](https://github.com/the-beating-light-of-the-nail/deepseek-chan-meme-pack) you gave me (`src/deepseek-chan-meme-pack`), 1,400+ images; [aigengtu.com](https://aigengtu.com/en/tag/deepseek-chan) | Expressions | see each item |
| DeepSeek-chan / Claude-chan | [蓝色大肥鱼 archive](https://xn--pssy23gqgbz2d718b.com/en/) (2,444 works; 268 of them Claude-chan, including a maid Claude three-view by Ninon) | Collects bilibili, X and Pixiv fan art with credits | per item, often "not stated" |
| Claude-chan | [zengas7/claude-chan-gallery](https://github.com/zengas7/claude-chan-gallery) | **Canonical three-view sheet** plus 853 ChatGPT images that all follow it | **CC0** |
| Claude-chan | [Kmaj1st/claude-chan](https://github.com/Kmaj1st/claude-chan) `assets/chars` (from Chaosnap/Claude_Overdose) | 21 bust expressions: idle, blink, happy, pout, sad, surprised, think and more | **MIT** |
| Claude-chan | [xeabie/claude-pixel-fanart](https://github.com/xeabie/claude-pixel-fanart) | 18 pixel chibi stickers | not stated |
| Claude-chan | Moegirl "Claude娘" page; IonicCrystal Pixiv 151093935 | Design origin (ZipZipPipe, 2026-05-03) | — |

Bilibili's own search asks for a CAPTCHA, so I didn't search it directly. The 蓝色大肥鱼 archive and the galleries above already collect the bilibili posts, with credits. A popular bilibili creator of Claude-chan and whale-chan art is "一颗佩佩"; there is also a "Claude大小姐 200 images" compilation (BV1WK4c6GEF7).

Every source agrees on the designs below; only the art style varies. The local kit is built by `tools/make_portrait_kit.py` and is gitignored:

- `portrait_kit/refs/deepseek_board.png`: comic crop + TreapGoGo mature sheet + chibi sheet.
- `portrait_kit/refs/claude_board.png`: comic crop + zengas7 three-view + Kmaj1st idle bust.
- `portrait_kit/guides/<sheet>.png`: the vanilla frames laid out in the **same grid** that ChatGPT must draw. They are an expression and layout guide only; ChatGPT must never copy their style.

---

## 2. How to run it in ChatGPT (consistency is the whole game)

1. Use **one chat per character**: one for DeepSeek-chan (19 sheets), one for Claude-chan (9 sheets). Don't mix them.
2. **Message 1:** upload the character's board and paste the **Style lock** (§3) and the **Character lock** (§4), then the **Master prompt** (§5). Regenerate until the master looks right. This one image defines the face, crop and colours for every later image.
3. **Each later message:** attach the master image and that sheet's `guides/*.png`, then paste the **Sheet template** (§6) with the sheet's row from §6.1 or §6.2 filled in.
4. Save each result as `portrait_kit/generated/<sheet id>.png`, for example `ds_angry.png`.
5. If a result drifts (different face, hair, crop or colours), don't fix it with edits. Regenerate and add: *"Compare with the master image: same face shape, same eye size, same crop. Only the expression changes."*
6. Panels inside one sheet don't have to be pixel-perfect. My script uses panel 1 as the base and copies only the **eye area** from panels 2–3 and the **mouth area** from panels 4–6, so blinking and talking can't jitter. The face itself must match the master.

---

## 3. Style lock (paste at the top of message 1 in both chats)

```
STYLE LOCK — apply to every image in this conversation.

Purpose: dialogue-box portraits for a 2D platformer. Every image will be shrunk to 160×160 px,
so it must read clearly when small.

Art style: match the attached comic panel exactly — cute modern anime/chibi-leaning style,
slightly large head, big glossy eyes with two white highlights and a soft gradient iris,
small nose (a tiny line or none), small mouth, soft pink blush ovals under the eyes.
Clean, BOLD, uniform dark outline (dark navy for DeepSeek-chan, dark brown for Claude-chan),
about 1.5% of the image width thick. Flat cel shading: base colour + 1 shadow tone + 1 highlight,
crisp edges, no painterly texture, no grain, no rim-light glow, no lens effects.
Saturated, bright colours.

Framing (very important): extreme close-up "visual novel talk sprite" crop of the head.
The face fills about 70% of each panel. The top edge of the panel cuts through the top of the head
accessory; the bottom edge cuts at the collar / neck bow. The head is in 3/4 view turned toward the
RIGHT side of the image (the character looks to the right) unless a prompt says "front view".
The eyes sit slightly above the vertical centre. Same head size and position in every image.

Background: one flat solid pure green (#00FF00) fill. No gradient, shadow, floor, pattern or
scenery.
No text, no letters, no numbers, no speech bubbles, no panel borders, no watermark, no signature,
no manga effect symbols (no anger veins, no sparkles, no lightning) unless a prompt asks for one.
```

---

## 4. Character locks

### DeepSeek-chan (paste in the DeepSeek chat)

```
CHARACTER LOCK — DeepSeek-chan, maid whale girl (use the attached board; the comic panel on the
left is the main reference, the sheets show details).

- Hair: very long, thick, softly wavy. Deep royal / navy blue at the roots (#2A3C9A) shading
  smoothly into bright sky blue (#6BB4F0) toward the wavy tips. Full messy bangs that fall between
  the eyes with a few strands crossing the face; long side locks framing both cheeks.
- One springy curled AHOGE loop sticking up from the top of the head.
- White frilly MAID HEADDRESS (lace-edged katyusha) on top of the head, in front of the ahoge.
- WHALE-FIN EARS: one dark navy whale flipper on each side of the head at ear height, pointing
  outward and slightly down, with fluffy white fur along the underside. Both must always be visible.
- Small light-blue ribbon bow on the side of the head, near the fin, same side as in the board.
- Eyes: large, round, bright sapphire blue (#2F6BD8) with lighter cyan lower half and white
  highlights; dark navy upper lash line. Expressive eyebrows, navy coloured.
- Skin: fair with warm pink blush. When the mouth is open a tiny cute fang may show.
- Visible clothing: navy-blue maid dress with a white frilled collar / shirt front, a black ribbon
  bow tie with a round blue gemstone in its centre, puffed navy shoulders with white frill trim.
- Personality: energetic, tsundere, cheeky genius who loves rice. Expressions are big and readable.
Never change: hair colours, fins, ahoge, headdress, bow, eye colour, outfit colours.
```

### Claude-chan (paste in the Claude chat)

```
CHARACTER LOCK — Claude-chan (use the attached board; the comic panel on the left is the main
style reference, the three-view sheet is the exact design).

- Hair: very long, straight, silky, vivid ochre-orange (#E8762C) with lighter amber highlights
  (#F6A25A) and darker rust shading (#B4501E). Side-swept bangs falling between the eyes with a
  couple of thin strands crossing the face; long locks down both sides.
- HAIR ORNAMENT (signature, always visible): a large orange layered chrysanthemum / sunburst
  flower with many radiating pointed petals and a round amber centre, worn high on the side of the
  head; under it a black satin ribbon bow with cream-white trailing ribbon tails and small
  cream-gold tassels. Same side as in the board.
- Earrings: small gold drop earrings with a short orange tassel.
- Eyes: warm amber-orange (#D9741E) with golden lower half and white highlights, calm and gentle
  by default; dark brown lashes; soft orange-brown eyebrows.
- Skin: fair with light blush.
- Visible clothing: ivory high frilled collar, a short ivory capelet embroidered with small orange
  sunburst flowers, a black jabot / cravat pinned with a small orange flower brooch at the throat.
- Personality: calm, polite, elegant "ojou-sama" bookworm; reserved, kind, a little prim.
  Even strong expressions stay graceful.
Never change: hair colour, flower ornament, ribbon, earrings, eye colour, outfit colours.
```

---

## 5. Master prompt (message 1, after the two locks)

DeepSeek chat:

```
Make the MASTER portrait: a single 1024×1024 image of DeepSeek-chan following the STYLE LOCK and
CHARACTER LOCK. Expression: neutral-friendly — eyes open looking right, small relaxed closed-mouth
smile. This image is the identity and framing reference for every later image, so make the
framing exactly as specified.
```

Claude chat: the same text with "Claude-chan" and *"calm, gentle closed-mouth smile, eyes half-relaxed, looking right"*.

---

## 6. Sheet template (every later message)

Attach **the master image** and **`guides/<id>.png`**, then paste this with the row filled in:

```
Same character, same STYLE LOCK and CHARACTER LOCK, same framing, head size, angle, hair and
lighting as the attached MASTER image.

Make one {SIZE} image: a {GRID} grid of equal square panels with no gaps, borders or numbers.
The attached numbered guide shows the layout and expression only — do NOT copy its art style,
character or colours.

Emotion: {EMOTION}. View: {VIEW}.
{PANELS}

All panels show the identical drawing: same head pose, hair strands, accessories and position.
Only the parts named for each panel change. Pure green #00FF00 background in every panel.
```

- **6 panels:** `SIZE = 1536×1024`, `GRID = 3-column × 2-row`. Panel order is left→right, top→bottom.
- **4 panels:** `SIZE = 1024×1024`, `GRID = 2 × 2`.

The **standard 6-panel** `{PANELS}` text, used unless a row says otherwise:

```
Panel 1: base expression, eyes open, mouth closed.
Panel 2: same, eyes HALF closed (blink in progress). Mouth unchanged.
Panel 3: same, eyes fully CLOSED (curved lash lines). Mouth unchanged.
Panel 4: same as panel 1 but talking — mouth open wide ("ah").
Panel 5: same as panel 1 but talking — small round mouth ("oh").
Panel 6: same as panel 1 but talking — mouth slightly open showing the top teeth ("ee").
```

### 6.1 DeepSeek-chan sheets (replace Madeline)

| id | Emotion and what it should read as | View | Panel notes |
|---|---|---|---|
| `ds_normal` | **Normal.** Friendly and at ease, small smile, eyes looking right. | 3/4 right | standard |
| `ds_distracted` | **Distracted.** Wide, slightly worried eyes glancing up and away, small uncertain mouth. | 3/4 right | standard; talk mouths stay small and unsure |
| `ds_sad` | **Sad.** Inner brows raised, eyes looking down-right, slight frown. | 3/4 right | standard |
| `ds_sadder` | **Sadder.** Head tilted down, bangs shading the eyes, eyes downcast and glossy, trembling frown. Use a subdued colour mood but the same palette. | 3/4 right, head lowered | standard |
| `ds_deadpan` | **Deadpan.** Flat unimpressed stare, heavy lids, tiny flat mouth. Also used for dozing off. | **front view**, looking at the viewer | Panel 6: "talking, mouth slightly open, flat and bored" (not teeth) |
| `ds_determined` | **Determined.** Brows lowered and set, narrowed focused eyes, firm small frown. | 3/4 right | standard; talk mouths firm |
| `ds_determinedclosed` | **Determined, eyes closed.** Calm focus, breathing in before a hard climb. | 3/4 right | 4 panels. 1: eyes closed, mouth closed firm. 2: eyes closed, mouth open "ah". 3: eyes closed, small "oh". 4: eyes closed, teeth "ee" |
| `ds_surprised` | **Surprised.** Eyes very wide with small pupils, brows high, mouth a small "o" when idle. | 3/4 right | standard |
| `ds_upset` | **Upset / annoyed.** Half-lidded glare, brows pulled down, sulky pout, cheek slightly puffed (tsundere). | **front view** | standard |
| `ds_angry` | **Angry.** Sharp V brows, glaring eyes, frown; the comic's angry face is the reference, but no pointing hand and no anger symbol. | 3/4 right | standard; talk panels shouting, fang visible in panel 4 |
| `ds_panic` | **Panic attack.** Eyes squeezed shut (tight curved lines), wobbly zig-zag mouth, a sweat drop allowed, fins drooping. | 3/4 right | **5 panels in a 3×2 grid, the 6th panel plain green.** 1: base. 2: wobbly mouth open. 3: small "oh". 4: teeth clenched. 5: same as 1 but whole head shaken a few pixels left and eyes squeezed even tighter |
| `ds_peaceful` | **Peaceful.** Eyes gently closed, soft content smile, relaxed brows (calm breathing). | 3/4 right | 4 panels, all with eyes closed. 1: smile, closed mouth. 2: open "ah". 3: small "oh". 4: soft "ee" |
| `ds_together` | **Together / reconciled.** Warm, confident, slightly teary-proud smile, a little blush. | 3/4 right | standard; talk mouths happy |

**Phone sheets (Ch.2 phone call):** the same template, plus this extra line in the prompt: *"She holds a navy smartphone with a small white whale sticker to her ear on the LEFT side of the image; her hand and fingers are visible at the lower-left edge, partly covering her hair."*

| id | Emotion |
|---|---|
| `dsph_normal` | Normal, as `ds_normal` |
| `dsph_distracted` | Distracted, as `ds_distracted` |
| `dsph_sad` | Sad, as `ds_sad` |
| `dsph_surprised` | Surprised, as `ds_surprised` |
| `dsph_upset` | Upset, as `ds_upset` (front view) |
| `dsph_angry` | Angry, as `ds_angry` |

### 6.2 Claude-chan sheets (replace Theo)

Theo's lines are chatty, playful and photo-obsessed. Keep each emotion's **mood**, in Claude-chan's elegant style.

| id | Emotion and what it should read as | View | Panel notes |
|---|---|---|---|
| `cl_normal` | **Normal.** Relaxed, gentle closed smile, eyes half-relaxed looking right. | 3/4 right | standard |
| `cl_normal_glance` | **Side glance.** The blink variant where the eyes slide sideways. | 3/4 right | 4 panels. 1: eyes half-closed. 2: eyes open but glancing sideways to the LEFT edge. 3: eyes half-closed. 4: identical to `cl_normal` panel 1 |
| `cl_excited` | **Excited.** Bright sparkling eyes, big open smile, slight blush, leaning in. | 3/4 right | standard; talk mouths big and happy |
| `cl_thinking` | **Thinking.** One eyebrow raised, eyes rolled up and to the side, lips pursed; a fingertip touching the chin is allowed. | 3/4 right | standard |
| `cl_worried` | **Worried.** Brows tilted up, eyes wide and darting aside, small uneasy frown. | 3/4 right | standard |
| `cl_wtf` | **Confused / "what?!"** One brow shot up, the other down, eyes squinting in disbelief, mouth skewed. Prim but baffled. | 3/4 right | standard |
| `cl_serious` | **Serious.** Level eyes, straight brows, neutral closed mouth, composed. | 3/4 right | standard; talk mouths small and controlled |
| `cl_nailedit` | **Nailed it.** Eyes closed, smug satisfied smile, chin slightly up; may hold a closed book against the cheek. | 3/4 right | 4 panels, eyes closed in all. 1: smug closed smile. 2: smile open "ah". 3: small "oh". 4: wide smile showing teeth |
| `cl_yolo` | **YOLO (selfie bravado).** Eyes closed, huge confident grin, peace sign beside the face. | 3/4 right | 4 panels, eyes closed. 1: closed grin. 2: grin slightly open. 3: grin a bit wider. 4: **widest** toothy grin (held longest in game) |

---

## 7. What I do after you hand me the images (no more prompts needed)

`tools/build_portraits.py` (to be written once the images exist) does the following:

1. **Background.** Key out the `#00FF00` background and despill the green edges. Then fill each frame with a themed backdrop: deep-sea navy gradient for DeepSeek-chan, warm library amber for Claude-chan. Vanilla portraits are full squares, not cut-outs.
2. **Panels and alignment.** Split the grid into panels and align every panel to panel 1 (feature registration). Composite only the eye region (panels 2–3) or the mouth region (panels 4–6) onto panel 1, so there is no jitter.
3. **Downscale and name.** Downscale 512 → 160 with Lanczos plus a light sharpen. Write the frames with vanilla names, for example `angry00`–`angry06`. The half-blink frame is written twice, as 01 and 03, like vanilla.
4. **Mirror sets (Ch.5)** for both characters: darken and desaturate each image toward the vanilla mirror tint, then add the 4-frame diagonal light sweep (`*_shine` frames 7–10, and the offsets each emotion needs). No new art.
5. **`togetherZoom`** (17 frames): built from `ds_together` with a slow push-in and the dark top vignette (frames 0–9), then the idle, talk and blink frames.
6. **Webcam Theo:** no art. The game adds the glitch effect itself.
7. Generate `Portraits.xml` (copying vanilla, changing only `path=`) and a side-by-side contact sheet against vanilla for you to approve, then test in game.

Out of scope unless you want it: Badeline's portraits (Madeline's dark reflection) stay vanilla.

## 8. Quick checklist per image

- The same face as the master, at the same size, crop and angle.
- Fins, ahoge and headdress visible, or the flower, ribbon and earrings for Claude-chan.
- Pure green background, no text or symbols.
- The expression reads clearly in a 160 px thumbnail. Check by zooming out.
- Panels 2, 3 and 4–6 change only the eyes or the mouth.

## 9. Rights

The comic and both character designs come from the community: ZipZipPipe and others. The repo stays **private** until permission is granted.

The CC0 (zengas7) and MIT (Kmaj1st) Claude-chan sources are safe to use as references. CC BY-NC-SA works need credit in `CREDITS.md` and a non-commercial release. AI output that is closely guided by a reference keeps that reference's obligations, so credit the boards' sources.
