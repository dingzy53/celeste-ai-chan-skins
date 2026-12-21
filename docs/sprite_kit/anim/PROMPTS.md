# Nano Banana prompts: Claude-chan animation sheets (replacing Theo)

For each sheet, start a **new chat**, attach the images listed for it in order, and paste its prompt.

- **Image 1:** that `sheet_NN.png`.
- **Image 2:** `00_claude_concept.jpg` (the approved 12-pose concept).
- **Image 3 (sheets 2–20):** your approved result for sheet 1 (idle), saved as `result_01`. It keeps her looking the same across sheets.

Save each result as `results/result_NN.jpg` (same number as the sheet), then run `tools/build_theo_sprites.py`: it snaps each sheet to 32×32, aligns the frames so they don't jitter, and fills in the 53 repeated frames.

If a result drifts, start a new chat and add one of these to the end of the prompt (follow-up messages in the same chat tended to fail):

- "Each sprite pixel must be one 8x8 block; fewer, bigger pixels."
- "Keep her the same size and position as Theo in every cell."
- "Her design changed between cells. Keep it identical; only the moving body part changes."

## Sheet 01: idle (8 frames)

Attach: sheet_01.png, 00_claude_concept.jpg

```
Redraw the pixel-art sprite frames in image 1 with Claude-chan, the character in image 2
(our approved concept sheet: copy her design, colours, proportions and pixel style exactly).

This sheet: idle.
Animation "idle": standing idle, gentle breathing / weight shift.

Keep EXACTLY from image 1:
- The same grid of 8 cells, the same labels, and the same light grey pixel-grid background.
- Every cell is one 32x32-pixel sprite frame drawn at 8x, so each sprite pixel is a crisp 8x8
  square on the grid lines. No anti-aliasing, gradients or blur.
- The same pose, facing direction, position in the cell and size as Theo in that cell. Feet stay
  on the same grid row as Theo's. Standing, she is about 14 pixels wide and 22 pixels tall.
- The cells are consecutive animation frames. Her design must be identical in every cell; change
  only what changes between Theo's cells (if only his arm moves, only her arm moves).
- Props stay as drawn (phone, vent cover). Theo's backpack and bedroll are removed; her long hair
  fills that space.

Pixel style as in image 2: a 1-pixel pure black outline; flat colours, about 12 in total
(hair #F2A05A / #D97A35 / #A5501F, skin #F8D6BD / #DCA58A, dress #2A2222 / #EADCB8 / #D97757,
flower #FFF0D0, eyes #3B1D10). Keep it simple: at 32 pixels the eye is one dark pixel and the
flower ornament is 2-3 pixels.

Do not add text, shadows, borders or extra characters. Output one image.
```

## Sheet 02: yolo (6 frames)

Attach: sheet_02.png, 00_claude_concept.jpg, result_01

```
Redraw the pixel-art sprite frames in image 1 with Claude-chan, the character in image 2
(our approved concept sheet: copy her design, colours, proportions and pixel style exactly).
Image 3 is her approved idle animation: keep her looking exactly like that.

This sheet: yolo.
Animation "yolo": raises one arm high in excitement ("YOLO!"), then lowers it.

Keep EXACTLY from image 1:
- The same grid of 6 cells, the same labels, and the same light grey pixel-grid background.
- Every cell is one 32x32-pixel sprite frame drawn at 8x, so each sprite pixel is a crisp 8x8
  square on the grid lines. No anti-aliasing, gradients or blur.
- The same pose, facing direction, position in the cell and size as Theo in that cell. Feet stay
  on the same grid row as Theo's. Standing, she is about 14 pixels wide and 22 pixels tall.
- The cells are consecutive animation frames. Her design must be identical in every cell; change
  only what changes between Theo's cells (if only his arm moves, only her arm moves).
- Props stay as drawn (phone, vent cover). Theo's backpack and bedroll are removed; her long hair
  fills that space.

Pixel style as in image 2: a 1-pixel pure black outline; flat colours, about 12 in total
(hair #F2A05A / #D97A35 / #A5501F, skin #F8D6BD / #DCA58A, dress #2A2222 / #EADCB8 / #D97757,
flower #FFF0D0, eyes #3B1D10). Keep it simple: at 32 pixels the eye is one dark pixel and the
flower ornament is 2-3 pixels.

Do not add text, shadows, borders or extra characters. Output one image.
```

## Sheet 03: think (12 frames)

Attach: sheet_03.png, 00_claude_concept.jpg, result_01

```
Redraw the pixel-art sprite frames in image 1 with Claude-chan, the character in image 2
(our approved concept sheet: copy her design, colours, proportions and pixel style exactly).
Image 3 is her approved idle animation: keep her looking exactly like that.

This sheet: think.
Animation "think": hand to chin, thinking, then back to idle.

Keep EXACTLY from image 1:
- The same grid of 12 cells, the same labels, and the same light grey pixel-grid background.
- Every cell is one 32x32-pixel sprite frame drawn at 8x, so each sprite pixel is a crisp 8x8
  square on the grid lines. No anti-aliasing, gradients or blur.
- The same pose, facing direction, position in the cell and size as Theo in that cell. Feet stay
  on the same grid row as Theo's. Standing, she is about 14 pixels wide and 22 pixels tall.
- The cells are consecutive animation frames. Her design must be identical in every cell; change
  only what changes between Theo's cells (if only his arm moves, only her arm moves).
- Props stay as drawn (phone, vent cover). Theo's backpack and bedroll are removed; her long hair
  fills that space.

Pixel style as in image 2: a 1-pixel pure black outline; flat colours, about 12 in total
(hair #F2A05A / #D97A35 / #A5501F, skin #F8D6BD / #DCA58A, dress #2A2222 / #EADCB8 / #D97757,
flower #FFF0D0, eyes #3B1D10). Keep it simple: at 32 pixels the eye is one dark pixel and the
flower ornament is 2-3 pixels.

Do not add text, shadows, borders or extra characters. Output one image.
```

## Sheet 04: lookBack (5 frames)

Attach: sheet_04.png, 00_claude_concept.jpg, result_01

```
Redraw the pixel-art sprite frames in image 1 with Claude-chan, the character in image 2
(our approved concept sheet: copy her design, colours, proportions and pixel style exactly).
Image 3 is her approved idle animation: keep her looking exactly like that.

This sheet: lookBack.
Animation "lookBack": turns her head to look back over her shoulder, then turns back.

Keep EXACTLY from image 1:
- The same grid of 5 cells, the same labels, and the same light grey pixel-grid background.
- Every cell is one 32x32-pixel sprite frame drawn at 8x, so each sprite pixel is a crisp 8x8
  square on the grid lines. No anti-aliasing, gradients or blur.
- The same pose, facing direction, position in the cell and size as Theo in that cell. Feet stay
  on the same grid row as Theo's. Standing, she is about 14 pixels wide and 22 pixels tall.
- The cells are consecutive animation frames. Her design must be identical in every cell; change
  only what changes between Theo's cells (if only his arm moves, only her arm moves).
- Props stay as drawn (phone, vent cover). Theo's backpack and bedroll are removed; her long hair
  fills that space.

Pixel style as in image 2: a 1-pixel pure black outline; flat colours, about 12 in total
(hair #F2A05A / #D97A35 / #A5501F, skin #F8D6BD / #DCA58A, dress #2A2222 / #EADCB8 / #D97757,
flower #FFF0D0, eyes #3B1D10). Keep it simple: at 32 pixels the eye is one dark pixel and the
flower ornament is 2-3 pixels.

Do not add text, shadows, borders or extra characters. Output one image.
```

## Sheet 05: walk (10 frames)

Attach: sheet_05.png, 00_claude_concept.jpg, result_01

```
Redraw the pixel-art sprite frames in image 1 with Claude-chan, the character in image 2
(our approved concept sheet: copy her design, colours, proportions and pixel style exactly).
Image 3 is her approved idle animation: keep her looking exactly like that.

This sheet: walk.
Animation "walk": walking cycle to the right.

Keep EXACTLY from image 1:
- The same grid of 10 cells, the same labels, and the same light grey pixel-grid background.
- Every cell is one 32x32-pixel sprite frame drawn at 8x, so each sprite pixel is a crisp 8x8
  square on the grid lines. No anti-aliasing, gradients or blur.
- The same pose, facing direction, position in the cell and size as Theo in that cell. Feet stay
  on the same grid row as Theo's. Standing, she is about 14 pixels wide and 22 pixels tall.
- The cells are consecutive animation frames. Her design must be identical in every cell; change
  only what changes between Theo's cells (if only his arm moves, only her arm moves).
- Props stay as drawn (phone, vent cover). Theo's backpack and bedroll are removed; her long hair
  fills that space.

Pixel style as in image 2: a 1-pixel pure black outline; flat colours, about 12 in total
(hair #F2A05A / #D97A35 / #A5501F, skin #F8D6BD / #DCA58A, dress #2A2222 / #EADCB8 / #D97757,
flower #FFF0D0, eyes #3B1D10). Keep it simple: at 32 pixels the eye is one dark pixel and the
flower ornament is 2-3 pixels.

Do not add text, shadows, borders or extra characters. Output one image.
```

## Sheet 06: duck + crawl (part 1/2) (7 frames)

Attach: sheet_06.png, 00_claude_concept.jpg, result_01

```
Redraw the pixel-art sprite frames in image 1 with Claude-chan, the character in image 2
(our approved concept sheet: copy her design, colours, proportions and pixel style exactly).
Image 3 is her approved idle animation: keep her looking exactly like that.

This sheet: duck + crawl (part 1/2).
Animation "duck + crawl": crouches down, then crawls forward on hands and knees (crawl loop).

Keep EXACTLY from image 1:
- The same grid of 7 cells, the same labels, and the same light grey pixel-grid background.
- Every cell is one 32x32-pixel sprite frame drawn at 8x, so each sprite pixel is a crisp 8x8
  square on the grid lines. No anti-aliasing, gradients or blur.
- The same pose, facing direction, position in the cell and size as Theo in that cell. Feet stay
  on the same grid row as Theo's. Standing, she is about 14 pixels wide and 22 pixels tall.
- The cells are consecutive animation frames. Her design must be identical in every cell; change
  only what changes between Theo's cells (if only his arm moves, only her arm moves).
- Props stay as drawn (phone, vent cover). Theo's backpack and bedroll are removed; her long hair
  fills that space.

Pixel style as in image 2: a 1-pixel pure black outline; flat colours, about 12 in total
(hair #F2A05A / #D97A35 / #A5501F, skin #F8D6BD / #DCA58A, dress #2A2222 / #EADCB8 / #D97757,
flower #FFF0D0, eyes #3B1D10). Keep it simple: at 32 pixels the eye is one dark pixel and the
flower ornament is 2-3 pixels.

Do not add text, shadows, borders or extra characters. Output one image.
```

## Sheet 07: duck + crawl (part 2/2) (7 frames)

Attach: sheet_07.png, 00_claude_concept.jpg, result_01

```
Redraw the pixel-art sprite frames in image 1 with Claude-chan, the character in image 2
(our approved concept sheet: copy her design, colours, proportions and pixel style exactly).
Image 3 is her approved idle animation: keep her looking exactly like that.

This sheet: duck + crawl (part 2/2).
Animation "duck + crawl": crouches down, then crawls forward on hands and knees (crawl loop).

Keep EXACTLY from image 1:
- The same grid of 7 cells, the same labels, and the same light grey pixel-grid background.
- Every cell is one 32x32-pixel sprite frame drawn at 8x, so each sprite pixel is a crisp 8x8
  square on the grid lines. No anti-aliasing, gradients or blur.
- The same pose, facing direction, position in the cell and size as Theo in that cell. Feet stay
  on the same grid row as Theo's. Standing, she is about 14 pixels wide and 22 pixels tall.
- The cells are consecutive animation frames. Her design must be identical in every cell; change
  only what changes between Theo's cells (if only his arm moves, only her arm moves).
- Props stay as drawn (phone, vent cover). Theo's backpack and bedroll are removed; her long hair
  fills that space.

Pixel style as in image 2: a 1-pixel pure black outline; flat colours, about 12 in total
(hair #F2A05A / #D97A35 / #A5501F, skin #F8D6BD / #DCA58A, dress #2A2222 / #EADCB8 / #D97757,
flower #FFF0D0, eyes #3B1D10). Keep it simple: at 32 pixels the eye is one dark pixel and the
flower ornament is 2-3 pixels.

Do not add text, shadows, borders or extra characters. Output one image.
```

## Sheet 08: givePhone (9 frames)

Attach: sheet_08.png, 00_claude_concept.jpg, result_01

```
Redraw the pixel-art sprite frames in image 1 with Claude-chan, the character in image 2
(our approved concept sheet: copy her design, colours, proportions and pixel style exactly).
Image 3 is her approved idle animation: keep her looking exactly like that.

This sheet: givePhone.
Animation "givePhone": hands her phone forward to someone, then back to idle.

Keep EXACTLY from image 1:
- The same grid of 9 cells, the same labels, and the same light grey pixel-grid background.
- Every cell is one 32x32-pixel sprite frame drawn at 8x, so each sprite pixel is a crisp 8x8
  square on the grid lines. No anti-aliasing, gradients or blur.
- The same pose, facing direction, position in the cell and size as Theo in that cell. Feet stay
  on the same grid row as Theo's. Standing, she is about 14 pixels wide and 22 pixels tall.
- The cells are consecutive animation frames. Her design must be identical in every cell; change
  only what changes between Theo's cells (if only his arm moves, only her arm moves).
- Props stay as drawn (phone, vent cover). Theo's backpack and bedroll are removed; her long hair
  fills that space.

Pixel style as in image 2: a 1-pixel pure black outline; flat colours, about 12 in total
(hair #F2A05A / #D97A35 / #A5501F, skin #F8D6BD / #DCA58A, dress #2A2222 / #EADCB8 / #D97757,
flower #FFF0D0, eyes #3B1D10). Keep it simple: at 32 pixels the eye is one dark pixel and the
flower ornament is 2-3 pixels.

Do not add text, shadows, borders or extra characters. Output one image.
```

## Sheet 09: getPhone + usePhone (10 frames)

Attach: sheet_09.png, 00_claude_concept.jpg, result_01

```
Redraw the pixel-art sprite frames in image 1 with Claude-chan, the character in image 2
(our approved concept sheet: copy her design, colours, proportions and pixel style exactly).
Image 3 is her approved idle animation: keep her looking exactly like that.

This sheet: getPhone + usePhone.
Animation "getPhone + usePhone": takes out the phone, then looks at it and taps it (loop).

Keep EXACTLY from image 1:
- The same grid of 10 cells, the same labels, and the same light grey pixel-grid background.
- Every cell is one 32x32-pixel sprite frame drawn at 8x, so each sprite pixel is a crisp 8x8
  square on the grid lines. No anti-aliasing, gradients or blur.
- The same pose, facing direction, position in the cell and size as Theo in that cell. Feet stay
  on the same grid row as Theo's. Standing, she is about 14 pixels wide and 22 pixels tall.
- The cells are consecutive animation frames. Her design must be identical in every cell; change
  only what changes between Theo's cells (if only his arm moves, only her arm moves).
- Props stay as drawn (phone, vent cover). Theo's backpack and bedroll are removed; her long hair
  fills that space.

Pixel style as in image 2: a 1-pixel pure black outline; flat colours, about 12 in total
(hair #F2A05A / #D97A35 / #A5501F, skin #F8D6BD / #DCA58A, dress #2A2222 / #EADCB8 / #D97757,
flower #FFF0D0, eyes #3B1D10). Keep it simple: at 32 pixels the eye is one dark pixel and the
flower ornament is 2-3 pixels.

Do not add text, shadows, borders or extra characters. Output one image.
```

## Sheet 10: vent (part 1/2) (10 frames)

Attach: sheet_10.png, 00_claude_concept.jpg, result_01

```
Redraw the pixel-art sprite frames in image 1 with Claude-chan, the character in image 2
(our approved concept sheet: copy her design, colours, proportions and pixel style exactly).
Image 3 is her approved idle animation: keep her looking exactly like that.

This sheet: vent (part 1/2).
Animation "vent": walks to a wall vent, pulls hard on the vent cover, it pops off and she falls on her back, then gets up.

Keep EXACTLY from image 1:
- The same grid of 10 cells, the same labels, and the same light grey pixel-grid background.
- Every cell is one 32x32-pixel sprite frame drawn at 8x, so each sprite pixel is a crisp 8x8
  square on the grid lines. No anti-aliasing, gradients or blur.
- The same pose, facing direction, position in the cell and size as Theo in that cell. Feet stay
  on the same grid row as Theo's. Standing, she is about 14 pixels wide and 22 pixels tall.
- The cells are consecutive animation frames. Her design must be identical in every cell; change
  only what changes between Theo's cells (if only his arm moves, only her arm moves).
- Props stay as drawn (phone, vent cover). Theo's backpack and bedroll are removed; her long hair
  fills that space.

Pixel style as in image 2: a 1-pixel pure black outline; flat colours, about 12 in total
(hair #F2A05A / #D97A35 / #A5501F, skin #F8D6BD / #DCA58A, dress #2A2222 / #EADCB8 / #D97757,
flower #FFF0D0, eyes #3B1D10). Keep it simple: at 32 pixels the eye is one dark pixel and the
flower ornament is 2-3 pixels.

Do not add text, shadows, borders or extra characters. Output one image.
```

## Sheet 11: vent (part 2/2) (9 frames)

Attach: sheet_11.png, 00_claude_concept.jpg, result_01

```
Redraw the pixel-art sprite frames in image 1 with Claude-chan, the character in image 2
(our approved concept sheet: copy her design, colours, proportions and pixel style exactly).
Image 3 is her approved idle animation: keep her looking exactly like that.

This sheet: vent (part 2/2).
Animation "vent": walks to a wall vent, pulls hard on the vent cover, it pops off and she falls on her back, then gets up.

Keep EXACTLY from image 1:
- The same grid of 9 cells, the same labels, and the same light grey pixel-grid background.
- Every cell is one 32x32-pixel sprite frame drawn at 8x, so each sprite pixel is a crisp 8x8
  square on the grid lines. No anti-aliasing, gradients or blur.
- The same pose, facing direction, position in the cell and size as Theo in that cell. Feet stay
  on the same grid row as Theo's. Standing, she is about 14 pixels wide and 22 pixels tall.
- The cells are consecutive animation frames. Her design must be identical in every cell; change
  only what changes between Theo's cells (if only his arm moves, only her arm moves).
- Props stay as drawn (phone, vent cover). Theo's backpack and bedroll are removed; her long hair
  fills that space.

Pixel style as in image 2: a 1-pixel pure black outline; flat colours, about 12 in total
(hair #F2A05A / #D97A35 / #A5501F, skin #F8D6BD / #DCA58A, dress #2A2222 / #EADCB8 / #D97757,
flower #FFF0D0, eyes #3B1D10). Keep it simple: at 32 pixels the eye is one dark pixel and the
flower ornament is 2-3 pixels.

Do not add text, shadows, borders or extra characters. Output one image.
```

## Sheet 12: selfie (8 frames)

Attach: sheet_12.png, 00_claude_concept.jpg, result_01

```
Redraw the pixel-art sprite frames in image 1 with Claude-chan, the character in image 2
(our approved concept sheet: copy her design, colours, proportions and pixel style exactly).
Image 3 is her approved idle animation: keep her looking exactly like that.

This sheet: selfie.
Animation "selfie": holds the phone out at arm's length and takes a selfie.

Keep EXACTLY from image 1:
- The same grid of 8 cells, the same labels, and the same light grey pixel-grid background.
- Every cell is one 32x32-pixel sprite frame drawn at 8x, so each sprite pixel is a crisp 8x8
  square on the grid lines. No anti-aliasing, gradients or blur.
- The same pose, facing direction, position in the cell and size as Theo in that cell. Feet stay
  on the same grid row as Theo's. Standing, she is about 14 pixels wide and 22 pixels tall.
- The cells are consecutive animation frames. Her design must be identical in every cell; change
  only what changes between Theo's cells (if only his arm moves, only her arm moves).
- Props stay as drawn (phone, vent cover). Theo's backpack and bedroll are removed; her long hair
  fills that space.

Pixel style as in image 2: a 1-pixel pure black outline; flat colours, about 12 in total
(hair #F2A05A / #D97A35 / #A5501F, skin #F8D6BD / #DCA58A, dress #2A2222 / #EADCB8 / #D97757,
flower #FFF0D0, eyes #3B1D10). Keep it simple: at 32 pixels the eye is one dark pixel and the
flower ornament is 2-3 pixels.

Do not add text, shadows, borders or extra characters. Output one image.
```

## Sheet 13: idleEdge + falling (8 frames)

Attach: sheet_13.png, 00_claude_concept.jpg, result_01

```
Redraw the pixel-art sprite frames in image 1 with Claude-chan, the character in image 2
(our approved concept sheet: copy her design, colours, proportions and pixel style exactly).
Image 3 is her approved idle animation: keep her looking exactly like that.

This sheet: idleEdge + falling.
Animation "idleEdge + falling": standing at a ledge edge (balancing), then falling through the air.

Keep EXACTLY from image 1:
- The same grid of 8 cells, the same labels, and the same light grey pixel-grid background.
- Every cell is one 32x32-pixel sprite frame drawn at 8x, so each sprite pixel is a crisp 8x8
  square on the grid lines. No anti-aliasing, gradients or blur.
- The same pose, facing direction, position in the cell and size as Theo in that cell. Feet stay
  on the same grid row as Theo's. Standing, she is about 14 pixels wide and 22 pixels tall.
- The cells are consecutive animation frames. Her design must be identical in every cell; change
  only what changes between Theo's cells (if only his arm moves, only her arm moves).
- Props stay as drawn (phone, vent cover). Theo's backpack and bedroll are removed; her long hair
  fills that space.

Pixel style as in image 2: a 1-pixel pure black outline; flat colours, about 12 in total
(hair #F2A05A / #D97A35 / #A5501F, skin #F8D6BD / #DCA58A, dress #2A2222 / #EADCB8 / #D97757,
flower #FFF0D0, eyes #3B1D10). Keep it simple: at 32 pixels the eye is one dark pixel and the
flower ornament is 2-3 pixels.

Do not add text, shadows, borders or extra characters. Output one image.
```

## Sheet 14: hitGround + ground (part 1/2) (7 frames)

Attach: sheet_14.png, 00_claude_concept.jpg, result_01

```
Redraw the pixel-art sprite frames in image 1 with Claude-chan, the character in image 2
(our approved concept sheet: copy her design, colours, proportions and pixel style exactly).
Image 3 is her approved idle animation: keep her looking exactly like that.

This sheet: hitGround + ground (part 1/2).
Animation "hitGround + ground": lands hard on the ground, lies there (talking while lying), then recovers and stands up.

Keep EXACTLY from image 1:
- The same grid of 7 cells, the same labels, and the same light grey pixel-grid background.
- Every cell is one 32x32-pixel sprite frame drawn at 8x, so each sprite pixel is a crisp 8x8
  square on the grid lines. No anti-aliasing, gradients or blur.
- The same pose, facing direction, position in the cell and size as Theo in that cell. Feet stay
  on the same grid row as Theo's. Standing, she is about 14 pixels wide and 22 pixels tall.
- The cells are consecutive animation frames. Her design must be identical in every cell; change
  only what changes between Theo's cells (if only his arm moves, only her arm moves).
- Props stay as drawn (phone, vent cover). Theo's backpack and bedroll are removed; her long hair
  fills that space.

Pixel style as in image 2: a 1-pixel pure black outline; flat colours, about 12 in total
(hair #F2A05A / #D97A35 / #A5501F, skin #F8D6BD / #DCA58A, dress #2A2222 / #EADCB8 / #D97757,
flower #FFF0D0, eyes #3B1D10). Keep it simple: at 32 pixels the eye is one dark pixel and the
flower ornament is 2-3 pixels.

Do not add text, shadows, borders or extra characters. Output one image.
```

## Sheet 15: hitGround + ground (part 2/2) (7 frames)

Attach: sheet_15.png, 00_claude_concept.jpg, result_01

```
Redraw the pixel-art sprite frames in image 1 with Claude-chan, the character in image 2
(our approved concept sheet: copy her design, colours, proportions and pixel style exactly).
Image 3 is her approved idle animation: keep her looking exactly like that.

This sheet: hitGround + ground (part 2/2).
Animation "hitGround + ground": lands hard on the ground, lies there (talking while lying), then recovers and stands up.

Keep EXACTLY from image 1:
- The same grid of 7 cells, the same labels, and the same light grey pixel-grid background.
- Every cell is one 32x32-pixel sprite frame drawn at 8x, so each sprite pixel is a crisp 8x8
  square on the grid lines. No anti-aliasing, gradients or blur.
- The same pose, facing direction, position in the cell and size as Theo in that cell. Feet stay
  on the same grid row as Theo's. Standing, she is about 14 pixels wide and 22 pixels tall.
- The cells are consecutive animation frames. Her design must be identical in every cell; change
  only what changes between Theo's cells (if only his arm moves, only her arm moves).
- Props stay as drawn (phone, vent cover). Theo's backpack and bedroll are removed; her long hair
  fills that space.

Pixel style as in image 2: a 1-pixel pure black outline; flat colours, about 12 in total
(hair #F2A05A / #D97A35 / #A5501F, skin #F8D6BD / #DCA58A, dress #2A2222 / #EADCB8 / #D97757,
flower #FFF0D0, eyes #3B1D10). Keep it simple: at 32 pixels the eye is one dark pixel and the
flower ornament is 2-3 pixels.

Do not add text, shadows, borders or extra characters. Output one image.
```

## Sheet 16: comfort (7 frames)

Attach: sheet_16.png, 00_claude_concept.jpg, result_01

```
Redraw the pixel-art sprite frames in image 1 with Claude-chan, the character in image 2
(our approved concept sheet: copy her design, colours, proportions and pixel style exactly).
Image 3 is her approved idle animation: keep her looking exactly like that.

This sheet: comfort.
Animation "comfort": sitting and comforting / hugging someone beside her (loop).

Keep EXACTLY from image 1:
- The same grid of 7 cells, the same labels, and the same light grey pixel-grid background.
- Every cell is one 32x32-pixel sprite frame drawn at 8x, so each sprite pixel is a crisp 8x8
  square on the grid lines. No anti-aliasing, gradients or blur.
- The same pose, facing direction, position in the cell and size as Theo in that cell. Feet stay
  on the same grid row as Theo's. Standing, she is about 14 pixels wide and 22 pixels tall.
- The cells are consecutive animation frames. Her design must be identical in every cell; change
  only what changes between Theo's cells (if only his arm moves, only her arm moves).
- Props stay as drawn (phone, vent cover). Theo's backpack and bedroll are removed; her long hair
  fills that space.

Pixel style as in image 2: a 1-pixel pure black outline; flat colours, about 12 in total
(hair #F2A05A / #D97A35 / #A5501F, skin #F8D6BD / #DCA58A, dress #2A2222 / #EADCB8 / #D97757,
flower #FFF0D0, eyes #3B1D10). Keep it simple: at 32 pixels the eye is one dark pixel and the
flower ornament is 2-3 pixels.

Do not add text, shadows, borders or extra characters. Output one image.
```

## Sheet 17: sitDown + sleep (9 frames)

Attach: sheet_17.png, 00_claude_concept.jpg, result_01

```
Redraw the pixel-art sprite frames in image 1 with Claude-chan, the character in image 2
(our approved concept sheet: copy her design, colours, proportions and pixel style exactly).
Image 3 is her approved idle animation: keep her looking exactly like that.

This sheet: sitDown + sleep.
Animation "sitDown + sleep": sits down against something, falls asleep; reversed for waking up.

Keep EXACTLY from image 1:
- The same grid of 9 cells, the same labels, and the same light grey pixel-grid background.
- Every cell is one 32x32-pixel sprite frame drawn at 8x, so each sprite pixel is a crisp 8x8
  square on the grid lines. No anti-aliasing, gradients or blur.
- The same pose, facing direction, position in the cell and size as Theo in that cell. Feet stay
  on the same grid row as Theo's. Standing, she is about 14 pixels wide and 22 pixels tall.
- The cells are consecutive animation frames. Her design must be identical in every cell; change
  only what changes between Theo's cells (if only his arm moves, only her arm moves).
- Props stay as drawn (phone, vent cover). Theo's backpack and bedroll are removed; her long hair
  fills that space.

Pixel style as in image 2: a 1-pixel pure black outline; flat colours, about 12 in total
(hair #F2A05A / #D97A35 / #A5501F, skin #F8D6BD / #DCA58A, dress #2A2222 / #EADCB8 / #D97757,
flower #FFF0D0, eyes #3B1D10). Keep it simple: at 32 pixels the eye is one dark pixel and the
flower ornament is 2-3 pixels.

Do not add text, shadows, borders or extra characters. Output one image.
```

## Sheet 18: run (8 frames)

Attach: sheet_18.png, 00_claude_concept.jpg, result_01

```
Redraw the pixel-art sprite frames in image 1 with Claude-chan, the character in image 2
(our approved concept sheet: copy her design, colours, proportions and pixel style exactly).
Image 3 is her approved idle animation: keep her looking exactly like that.

This sheet: run.
Animation "run": running cycle to the right.

Keep EXACTLY from image 1:
- The same grid of 8 cells, the same labels, and the same light grey pixel-grid background.
- Every cell is one 32x32-pixel sprite frame drawn at 8x, so each sprite pixel is a crisp 8x8
  square on the grid lines. No anti-aliasing, gradients or blur.
- The same pose, facing direction, position in the cell and size as Theo in that cell. Feet stay
  on the same grid row as Theo's. Standing, she is about 14 pixels wide and 22 pixels tall.
- The cells are consecutive animation frames. Her design must be identical in every cell; change
  only what changes between Theo's cells (if only his arm moves, only her arm moves).
- Props stay as drawn (phone, vent cover). Theo's backpack and bedroll are removed; her long hair
  fills that space.

Pixel style as in image 2: a 1-pixel pure black outline; flat colours, about 12 in total
(hair #F2A05A / #D97A35 / #A5501F, skin #F8D6BD / #DCA58A, dress #2A2222 / #EADCB8 / #D97757,
flower #FFF0D0, eyes #3B1D10). Keep it simple: at 32 pixels the eye is one dark pixel and the
flower ornament is 2-3 pixels.

Do not add text, shadows, borders or extra characters. Output one image.
```

## Sheet 19: tired + alert (12 frames)

Attach: sheet_19.png, 00_claude_concept.jpg, result_01

```
Redraw the pixel-art sprite frames in image 1 with Claude-chan, the character in image 2
(our approved concept sheet: copy her design, colours, proportions and pixel style exactly).
Image 3 is her approved idle animation: keep her looking exactly like that.

This sheet: tired + alert.
Animation "tired": exhausted, bent over and panting (loop).
Animation "alert": startled: jumps a little in surprise.

Keep EXACTLY from image 1:
- The same grid of 12 cells, the same labels, and the same light grey pixel-grid background.
- Every cell is one 32x32-pixel sprite frame drawn at 8x, so each sprite pixel is a crisp 8x8
  square on the grid lines. No anti-aliasing, gradients or blur.
- The same pose, facing direction, position in the cell and size as Theo in that cell. Feet stay
  on the same grid row as Theo's. Standing, she is about 14 pixels wide and 22 pixels tall.
- The cells are consecutive animation frames. Her design must be identical in every cell; change
  only what changes between Theo's cells (if only his arm moves, only her arm moves).
- Props stay as drawn (phone, vent cover). Theo's backpack and bedroll are removed; her long hair
  fills that space.

Pixel style as in image 2: a 1-pixel pure black outline; flat colours, about 12 in total
(hair #F2A05A / #D97A35 / #A5501F, skin #F8D6BD / #DCA58A, dress #2A2222 / #EADCB8 / #D97757,
flower #FFF0D0, eyes #3B1D10). Keep it simple: at 32 pixels the eye is one dark pixel and the
flower ornament is 2-3 pixels.

Do not add text, shadows, borders or extra characters. Output one image.
```

## Sheet 20: crystal (Ch.5) (2 frames)

Attach: sheet_20.png, 00_claude_concept.jpg, result_01

```
Redraw the pixel-art sprite frames in image 1 with Claude-chan, the character in image 2
(our approved concept sheet: copy her design, colours, proportions and pixel style exactly).
Image 3 is her approved idle animation: keep her looking exactly like that.

This sheet: crystal (Ch.5).
Animation "crystal (Ch.5)": 1: curled up asleep inside a floating crystal (draw only her, small, same size and spot); 2: lying unconscious on the ground after the crystal shatters.

Keep EXACTLY from image 1:
- The same grid of 2 cells, the same labels, and the same light grey pixel-grid background.
- Every cell is one 32x32-pixel sprite frame drawn at 8x, so each sprite pixel is a crisp 8x8
  square on the grid lines. No anti-aliasing, gradients or blur.
- The same pose, facing direction, position in the cell and size as Theo in that cell. Feet stay
  on the same grid row as Theo's. Standing, she is about 14 pixels wide and 22 pixels tall.
- The cells are consecutive animation frames. Her design must be identical in every cell; change
  only what changes between Theo's cells (if only his arm moves, only her arm moves).
- Props stay as drawn (phone, vent cover). Theo's backpack and bedroll are removed; her long hair
  fills that space.
- Cell 1: keep the blue crystal exactly as drawn; replace only the person inside it with
  Claude-chan curled up asleep, the same small size. Cell 2: she lies unconscious, same size and spot.

Pixel style as in image 2: a 1-pixel pure black outline; flat colours, about 12 in total
(hair #F2A05A / #D97A35 / #A5501F, skin #F8D6BD / #DCA58A, dress #2A2222 / #EADCB8 / #D97757,
flower #FFF0D0, eyes #3B1D10). Keep it simple: at 32 pixels the eye is one dark pixel and the
flower ornament is 2-3 pixels.

Do not add text, shadows, borders or extra characters. Output one image.
```
