# Nano Banana prompt: Claude-chan in-game sprite (replaces Theo)

Attach the four images in this order, then paste the prompt.

1. `01_theo_poses.png`: the 12 Theo poses to redraw (layout, size and pose guide)
2. `02_style_deepseek_sprite.png`: our DeepSeek-chan sprite (pixel style to match)
3. `03_claude_chan_master.jpeg`: Claude-chan's face and colours
4. `04_claude_chan_design_board.png`: Claude-chan's full design

Once the concept is approved, I downscale it to exact 32×32 frames, lock the palette and clean it up by hand.

---

```
Redraw the pixel-art sprite sheet in image 1 with a different character: Claude-chan.

Character (from images 3 and 4): a calm, elegant anime girl. Long, straight, warm orange
hair down to her waist. Orange eyes, light skin. A flower-shaped hair ornament on the side of
her head, with cream and orange petals radiating like a sunburst (the Claude logo). An elegant
dress in orange, black and beige.

Keep EXACTLY from image 1:
- The same 4x3 grid, the same 12 labels, and the same light grey pixel-grid background.
- Every cell is one 32x32-pixel sprite frame drawn at 8x, so each sprite pixel is a crisp
  8x8 square aligned to the grid lines. No anti-aliasing, no gradients, no blur, no sub-pixel
  detail.
- The same pose, facing direction (right), position in the cell and size as Theo in that cell.
  Standing, she fits the red box in cell 1: 14 pixels wide, 22 pixels tall, feet on the bottom
  row of the cell. Her head is about 10 pixels tall, a chibi with a big head like Theo.
- The props: a phone in cells 5 and 6 (bright green screen), held the same way.
- Theo's big backpack and bedroll are removed. Her long hair fills that space on her back.

Pixel style (match image 2, our DeepSeek-chan sprite from the same game, Celeste):
- A 1-pixel pure black outline around the whole character.
- Flat colours, at most 2-3 shades per material, and about 12 colours in total:
  hair #F2A05A / #D97A35 / #A5501F, skin #F8D6BD / #DCA58A, dress #2A2222 (black),
  #EADCB8 (beige), #D97757 (orange accent), flower #FFF0D0, eyes #3B1D10.
- The eye is a single dark pixel (2 pixels tall at most), as in image 2. No mouth unless the pose
  needs one.
- Readable at 1x: a clear silhouette of long orange hair, the flower ornament, and the dress.

Do not add text, shadows, a border, extra characters or a different background. Output one image.
```

## If it drifts

- **Too detailed or smooth:** "Each sprite pixel must be one 8x8 block. Use fewer, bigger pixels, like image 2."
- **Too big or shifted:** "Keep her inside the red box from cell 1, with feet on the bottom row of every cell."
- **Changed the poses:** "Copy Theo's pose in each cell exactly; only the character changes."
- If 12 poses at once is too many, do cells 1–4 first, then 5–8 and 9–12, attaching the approved first result as an extra reference.
