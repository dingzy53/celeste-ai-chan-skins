# Try: a better DeepSeek-chan player sprite (replacing Madeline)

This is a test run. If the result beats the current skin, we redo the player frames the same way as Claude-chan: one sheet per animation, then snap to 32×32. If it doesn't, we keep the current skin.

## Files in this folder

| Order | File | What it is |
|---|---|---|
| Image 1 | `01_madeline_poses.png` | 12 vanilla Madeline poses at 8× on the pixel grid. The red box is her size (16×15 px including hair). |
| Image 2 | `02_current_deepseek_skin.png` | Our current DeepSeek-chan skin, same frames (the one to beat). |
| Image 3 | `03_deepseek_chan_master.png` | DeepSeek-chan's design (the portrait master; not in the repo: `portrait_kit/` is gitignored). |

## How to run it

1. Open a **new** Nano Banana chat.
2. Attach images 1, 2 and 3 in that order.
3. Paste the prompt below.
4. Save the result as `result_try.jpg` in this folder, then snap it to 32×32 frames and compare it with the current skin (`02_current_deepseek_skin.png`).

## One thing to know

In Celeste the hair is **not part of the sprite**. The game draws it in code, as bangs plus a chain of circles trailing behind, and recolours it every dash (light blue = no dash left, blue = 1 dash, pink = 2). So:

- the hair has to stay a compact mass on the head and back, like Madeline's, and not long flowing hair;
- the prompt asks for the hair in the 1-dash blue only;
- if we use the result, I split her hair off into the game's hair parts (bangs + hair circle) and keep the body frames hair-free.

## Prompt

```
Redraw the pixel-art sprite sheet in image 1 with a different character: DeepSeek-chan,
a maid whale girl. Image 2 is our current attempt at her in the same frames; make a
clearly better, cuter and more readable version. Image 3 is her design.

Character (from image 3): navy-blue hair with lighter blue wavy tips, a small ahoge, small
blue fin-like ears on the sides of her head, a white maid headdress (frilled headband) on
top, blue eyes, light skin. A navy maid dress with a white apron and white frills, a small
blue bow at the collar, and a short navy whale tail with a lighter blue belly that sticks
out behind her (like image 2).

Keep EXACTLY from image 1:
- The same 4x3 grid, the same 12 labels, and the same light grey pixel-grid background.
- Every cell is one 32x32-pixel sprite frame drawn at 8x, so each sprite pixel is a crisp
  8x8 square aligned to the grid lines. No anti-aliasing, no gradients, no blur.
- The same pose, facing direction (right), position in the cell and size as Madeline in that
  cell. Standing, she fits the red box in cell 1 (16 pixels wide, 15 pixels tall, hair
  included), feet on the same bottom row. She is tiny: the head is about 7 pixels tall.
- Her hair stays a compact mass on her head and the back of her head, shaped like Madeline's
  hair in each cell (no long flowing hair), drawn in blue #3E5CC8 with lighter tips #7FA9F2.

Pixel style (match Celeste and image 1):
- A 1-pixel pure black outline around the whole character.
- Flat colours, at most 2-3 shades per material, about 12 colours in total:
  hair #3E5CC8 / #7FA9F2, dress #2A2F63 / #1C1F45, apron and headdress #F6F7FF / #C3C9EA,
  skin #F2C9A0 / #D9A27A, tail #30428F / #8FB4FF, eyes #1A1B2E.
- The eye is 1 dark pixel (2 tall at most). The headdress is a clear white band on top of the
  hair. The white apron must read clearly against the navy dress.

Do not add text, shadows, borders or extra characters. Output one image.
```

## If it drifts

- **Too detailed:** "Each sprite pixel must be one 8x8 block. She is only 16x15 pixels; use fewer, bigger pixels."
- **Too big:** "Keep her inside the red box from cell 1, the same size as Madeline in every cell."
- **Long hair:** "Keep the hair a compact mass shaped like Madeline's hair; the game adds the trailing hair itself."
