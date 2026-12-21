> **On hold (2026-12-04).** The first tries redrew her as a different chibi, because image 1 (our noisy frames) was too degraded to clean. The builder's downscale was fixed instead, and that removed most of the noise. If a v2 is needed, use Gemini's own `anim/results/result_NN.jpg` as image 1, plus the master portrait and `result_01` as a style lock.

# Nano Banana prompts: clean up Claude-chan's key animations

These are the animations players see most: idle, think, walk and the selfie. The built frames read as Claude-chan, but they are noisy:
- stray beige and brown pixels on the dress;
- a smudged flower ornament;
- a face that changes a little from frame to frame;
- a few odd pixels, such as a navy pixel at the right edge of theo07.

Each `clean_NN.png` has exactly the same layout as `anim/sheet_NN.png`, but shows our current frames instead of Theo's.

For each sheet:
1. Start a **new chat**.
2. Attach the images in this order:
   - **Image 1:** `clean_NN.png`.
   - **Image 2:** `../anim/00_claude_concept.jpg`.
   - **Image 3:** `../anim/sheet_NN.png`, Theo's frames, used only as the pose guide.
3. Paste the prompt below, with the sheet number and animation filled in.
4. Save the result as `docs/sprite_kit/anim/results/clean_NN.jpg`, using the same number. Keep `result_NN.jpg`.
5. Rebuild:

   ```bash
   python tools/build_theo_sprites.py vanilla/characters docs/sprite_kit/anim mod
   ```

   The builder uses `clean_NN` when it exists and falls back to `result_NN`. To undo a clean-up, delete its `clean_NN.jpg` and rebuild.

Do the sheets in this order: 01 idle, 12 selfie, 05 walk, 03 think. For sheets 12, 05 and 03, also attach your approved `clean_01.jpg` as **image 4**, and add this line after the first paragraph of the prompt: "Image 4 is her cleaned idle: match that face, flower and dress exactly."

| Sheet | Animation | Cells | What to watch for |
|---|---|---|---|
| clean_01 | idle | 8 | the face and flower must be identical in all 8 cells; only breathing moves |
| clean_03 | think | 12 | hand to chin; keep the hand readable against her hair |
| clean_05 | walk | 10 | the legs must alternate cleanly; the hair sways a little |
| clean_12 | selfie | 8 | phone prop in her hand; cell 4 (theo132) is the camera flash, so its phone screen is pure white |

If a result still drifts, start a new chat and add one of these lines to the end of the prompt (follow-up messages in the same chat failed before):
- "Do not redraw her: copy every block she already has in image 1; change only the noise."
- "Her silhouette came out bigger: shrink her back to image 1's outline, body 14x22, feet on the same row."
- "Her design changed between cells: keep one design, change only the moving body part."

## Prompt (same for every sheet; fill in NN and the animation)

The wording below is a repair instruction on purpose. "Clean up" was read as "restyle": the
model re-drew her as a shorter-haired girl instead of editing blocks. The prompt now says
repair, names the identity anchors (hair length, headband, flower, hand-on-chest pose, 14x22
body), and limits the edit to stray pixels.

```
Repair image 1 in place. It is the 32x32 pixel-art sheet of Claude-chan, the character in
image 2 (our approved concept sheet). The frames were converted automatically and picked up
wrong blocks, so parts of her are noisy. This is a repair, not a redraw: edit image 1, do not
re-draw her.

This sheet: NN, <animation>.

Image 3 shows the same poses on another character (Theo). Use it only to read what each limb
is doing; never copy Theo's hairstyle, proportions, colours or silhouette.

Change NOTHING except the stray pixels:
- Keep the same grid of cells, the same labels, and the same light grey pixel-grid background.
- Every cell stays one 32x32 frame at 8x: each sprite pixel is a crisp 8x8 square, no
  anti-aliasing, gradients or blur, and it stays in the same square image 1 has it in.
- Keep her identity block for block: the same hair length and shape, the black headband, the
  cream flower ornament on the left side of her head, the hand-on-chest pose, the dress
  silhouette, her body size (14 pixels wide, 22 tall) and her feet on the same grid row. She
  must still read as the girl in image 1, not as a new drawing of her.
- Only the body part that actually moves between the cells of image 1 may differ between them.

Fix only:
- Stray single pixels: one beige or brown block with no neighbour of its own colour is noise.
  Replace it with the colour of the area around it, or with the grid background if it stands
  alone on the grid.
- Smudged edges: where the automatic conversion blended two colours into a block, snap it back
  to the flat colour its neighbours use.
- A block that already matches the palette below is already correct; leave it untouched.

Colours, exactly as image 2:
- Dress: dark #2A2222, cream apron/front #EADCB8, orange accent #D97757, flat with simple
  shading.
- Face: the same face in every cell, skin #F8D6BD with shadow #DCA58A, each eye one dark pixel
  (#3B1D10), bangs over the forehead.
- Flower: the same 2-3 pixel cream flower (#FFF0D0) in the same spot in every cell.
- Hair: only #F2A05A / #D97A35 / #A5501F, with clean strands.
- A 1-pixel pure black outline all around, as in image 2.

Do not resize, re-centre, re-pose or restyle her, do not enlarge her to fill the cell, do not
add text, shadows, borders or extra characters, and do not crop or pad the sheet. Output one
image.

Before answering, check: same cell count and labels, her face, flower and headband identical
in every cell, her silhouette matching image 1, and no stray pixels left.
```
