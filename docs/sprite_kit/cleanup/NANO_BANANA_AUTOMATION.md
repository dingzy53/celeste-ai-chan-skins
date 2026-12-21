# Nano Banana clean-up — computer-use operating manual

**For:** a DeepSeek Harness agent driving the already-open Google Chrome with the `cua` tool.
**No DevTools, no remote debugging, no extensions, no API keys.** Screenshots, clicks, keystrokes only.
**Date of this revision:** 2026-12-04.

---

## 1. Mission

Clean up four existing Claude-chan sprite sheets in Gemini (Nano Banana), one result per chat, in this order:

| # | Sheet | Animation | Cells |
|---|-------|-----------|-------|
| 1 | `sheet_01` | idle | 8 |
| 2 | `sheet_12` | selfie | 8 |
| 3 | `sheet_05` | walk | 10 |
| 4 | `sheet_03` | think | 12 |

For each: **new chat → image mode → attach 3 (or 4) images in order → paste prompt → send → wait → download one → save as `clean_NN.jpg`** plus keep `result_NN.jpg` → rebuild the game sprites.

Inputs live in `~/Downloads/nano-banana-claude-cleanup/sheet_NN/`:

```
1_clean_NN.png          # image 1 — current noisy Claude-chan frames (the thing to clean)
2_claude_concept.jpg    # image 2 — approved concept sheet (style reference)
3_theo_pose_sheet_NN.png# image 3 — Theo's frames, POSE GUIDE ONLY
prompt.txt              # the exact prompt for this sheet, already filled in
```

**Image 4** — for sheets **12, 05, 03** only — is the approved `clean_01.jpg` (the idle result).
The `prompt.txt` for those sheets already contains the extra line:
*"Image 4 is her cleaned idle: match that face, flower and dress exactly."*

Repo: `~/GitHub/celeste-deepseek-chan-skin`
Results dir: `docs/sprite_kit/anim/results/` (already contains `result_01.jpg` …).

---

## 2. Outputs & definition of done

For each sheet NN:

1. `~/Downloads/nano-banana-claude-cleanup/clean_NN.jpg` (working copy, same number as sheet)
2. `~/GitHub/celeste-deepseek-chan-skin/docs/sprite_kit/anim/results/clean_NN.jpg`
3. Keep `result_NN.jpg` untouched (fallback the builder uses when `clean_NN` is absent).

Done when all four `clean_NN.jpg` exist, are valid JPGs, keep the exact cell grid/labels of the source, and this succeeds:

```bash
cd ~/GitHub/celeste-deepseek-chan-skin
python tools/build_theo_sprites.py vanilla/characters docs/sprite_kit/anim mod
```

(The builder at `tools/build_theo_sprites.py` prefers `results/clean_NN.{jpg,png}`, falls back to `results/result_NN.jpg`.)

---

## 3. Account, model, quota

- Chrome window **1474** (1440×875; screenshots come back **1652×1004**, click coordinates are
  screenshot pixels 1:1).
- **Tab 1 = Pro account**, **Tab 2 = Plus account**. Keep them; never navigate either tab away.
- Model: **Hydrogen High** for both accounts — model chip → 日常帮助 (4 Hydrogen) → 思考等级 → 高.
  Chip must read `Hydrogen 高`. (4 Neon is not available on Plus; the user's rule is Hydrogen High.)
- Quota policy: start on **Pro (tab 1)**; when Gemini says images are unavailable / limit resets, switch
  to **tab 2 (Plus)**; when both are out, read the reset time, wait, resume on Pro.
- As of 2026-12-03 19:52 the **Pro** account answered *"I can create more images as soon as your limit
  resets"* — check before starting, don't assume.

---

## 4. The one rule that decides success: focus

Every `run_code` program is a new process and Chrome is almost never the key window at its start
(traffic-light dots grey). **The first click after reactivation gets swallowed by macOS.**

Use this prologue in **every** program that touches the browser:

```ts
const APP = "<appHandle from getApp('com.google.Chrome')>";
const W = 1474;
await tools.cua({ method: "activate", params: { appHandle: APP } });
await new Promise(r => setTimeout(r, 1800));
await tools.cua({ method: "click", params: { appHandle: APP, windowId: W, x: 500, y: 500 } }); // may be eaten
await new Promise(r => setTimeout(r, 400));
// now the real click / typing — same program, no run_code boundary in between
```

- Confirm with a screenshot that the traffic lights are **coloured**, not grey.
- Do a whole logical step in one program (click + paste + paste + send), then screenshot and verify.
- Never split "click A → type B" across two tool calls.
- Stray text in the address bar? `Cmd+A`, `Backspace`, `Escape` in one program after activation.
- The page is invisible to the AX tree (`getState` shows only Chrome). Work from screenshots.

---

## 5. Per-sheet procedure

Preconditions: right tab/account, model = Hydrogen 高, composer empty.

1. **New chat** — click 发起新对话 in the left sidebar (≈ `(170, 230)` in the 1652×1004 screenshot).
2. **Image mode** — click `+` at the left edge of the composer (landing ≈ `(650, 565)`, in-chat ≈
   `(650, 899)`), then **制作图片** in the popover (≈ 5th row; in-chat it sat at `(700, 796)`).
   Success = placeholder **"描述你的图片"**, a **图片** chip, and **宽高比 / 格式** selectors.
   If you don't see those, image mode is OFF — do not send.
3. **Attach image 1** — copy to clipboard, focus composer, `Cmd+V`, wait 2–3 s, screenshot:
   ```bash
   osascript -e 'set the clipboard to (read (POSIX file "~/Downloads/nano-banana-claude-cleanup/sheet_01/1_clean_01.png") as «class PNGf»)'
   ```
4. **Attach image 2** — same with `2_claude_concept.jpg` (convert to PNG first:
   `sips -s format png 2_claude_concept.jpg --out /tmp/concept.png`).
5. **Attach image 3** — `3_theo_pose_sheet_NN.png`.
6. **Sheets 12 / 05 / 03 — attach image 4** — the approved `clean_01.jpg` (convert to PNG first).
7. **Paste the prompt** — read the sheet's `prompt.txt` verbatim and paste it:
   ```ts
   await tools.cua({ method: "paste", params: { appHandle: APP, text: promptText } });
   ```
   Do not retype; do not edit. Order of thumbnails = order of pastes; check them in the screenshot.
8. **Send** — press Return (or click ↑ ≈ `(1330, 565)` landing / `(1330, 899)` chat).
   Confirm: your bubble with thumbnails appears, send button becomes a stop square.
9. **Wait** — screenshot every 20–30 s, up to ~5 min. Gemini returns **up to 4 variants**; completion =
   stop square turns back into ↑ and image tiles render. If the reply is text only, or tiles show ⚠ /
   limit text → §7.
10. **Download ONE variant** (§6) → `clean_NN.jpg` → verify visually (§6).
11. **Copy** to `celeste-deepseek-chan-skin/docs/sprite_kit/anim/results/clean_NN.jpg`.
12. **Record** in `nanobanana_state.json` (§8) and next sheet.

**One result per chat.** Never put two sheets in one chat. **Order matters:** 01 first (it defines the
face/flower), then 12, 05, 03.

---

## 6. Download, save, verify

Target names: `clean_NN.jpg` (and keep `result_NN.jpg` as-is).

### Method A — right-click → Save image as… (deterministic)

1. Right-click the chosen variant:
   `tools.cua({ method: "click", params: { appHandle: APP, windowId: W, x: IMG_X, y: IMG_Y, mouseButton: "right" } })`
2. Screenshot → click **存储图像为… / Save image as…**.
3. In the save panel: `Cmd+Shift+G` → `~/Downloads/nano-banana-claude-cleanup` → Return,
   filename `clean_NN.jpg` → **存储**.

### Method B — overlay download button

Click/hover the image, click the ↓ button at its top-right. Chrome saves
`~/Downloads/Gemini_Generated_Image_*.png`; rename:

```bash
cd ~/Downloads
NEW=$(ls -t Gemini_Generated_Image_* 2>/dev/null | head -1)
[ -n "$NEW" ] && mv "$NEW" nano-banana-claude-cleanup/clean_NN.jpg
```

### Normalise + verify (always)

```bash
cd ~/Downloads/nano-banana-claude-cleanup
sips -s format jpeg -s formatOptions 95 clean_NN.jpg --out clean_NN.jpg
sips -g pixelWidth -g pixelHeight -g format clean_NN.jpg
```

Then open it with the `read_image` tool and check:
- same cell count / labels / grey pixel-grid background as `1_clean_NN.png`;
- identical face and flower in every cell; only the animated part changes;
- flat palette, 1-pixel black outline, no speckles on the dress, no extra text/characters;
- for `sheet_12`: phone in hand, cell 4 is the flash (pure white phone screen).

---

## 7. Drift & failure handling

- **Drift / wrong design:** start a **new chat** (not a follow-up — follow-ups in the same chat failed
  before) with the same attachments, the full `prompt.txt`, and append ONE of:
  - "Each sprite pixel must be one 8x8 block; fewer, bigger pixels."
  - "Do not move or resize her; trace her silhouette from image 1."
  - "Her design changed between cells. Keep it identical; only the moving body part changes."
- **Text-only reply:** same chat is not usable for images; new chat, image mode on, retry.
- **Quota / limit message:** mark `quota_wait`, switch to tab 2 (Plus), retry that sheet in a new chat.
- **Two failed attempts** on both accounts: mark `failed`, keep going, report at the end.
- Never overwrite an existing good `clean_NN.jpg` with a worse retry — compare with `read_image` first.

---

## 8. State file

`~/Downloads/nano-banana-claude-cleanup/nanobanana_state.json`:

```json
{
  "sheet_01": { "status": "done", "account": "pro", "file": "clean_01.jpg", "attempts": 1, "at": "2026-12-04T12:30:00+08:00" },
  "sheet_12": { "status": "pending", "account": null },
  "sheet_05": { "status": "quota_wait", "account": "pro", "note": "reset 2026-12-04 18:00" },
  "sheet_03": { "status": "pending", "account": null }
}
```

Statuses: `pending | in_progress | downloaded | verified | done | failed | quota_wait`.
Write the whole file after every sheet. On start, skip `done/verified`, redo `failed`, defer `quota_wait`.

---

## 9. Rebuild command

```bash
cd ~/GitHub/celeste-deepseek-chan-skin
python tools/build_theo_sprites.py vanilla/characters docs/sprite_kit/anim mod
```

Run once after all four `clean_NN.jpg` are in `docs/sprite_kit/anim/results/`. Report any builder error
verbatim (missing cell, palette failure, etc.) — it usually means a crop/grid problem in that sheet.

---

## 10. Snippets

### 10.1 Focus prologue (every program)

```ts
const APP = "<appHandle>";
const W = 1474;
await tools.cua({ method: "activate", params: { appHandle: APP } });
await new Promise(r => setTimeout(r, 1800));
await tools.cua({ method: "click", params: { appHandle: APP, windowId: W, x: 500, y: 500 } });
await new Promise(r => setTimeout(r, 400));
```

### 10.2 Paste one image

```ts
async function pasteImage(path: string) {
  await tools.bash({
    description: "put image on clipboard",
    command: `osascript -e 'set the clipboard to (read (POSIX file "${path}") as «class PNGf»)'`,
  });
  await tools.cua({ method: "pressKey", params: { appHandle: APP, key: "v", modifiers: ["command"] } });
  await new Promise(r => setTimeout(r, 2500));
}
```

### 10.3 Read a sheet prompt

```ts
const promptText = (await tools.read({
  file_path: `~/Downloads/nano-banana-claude-cleanup/sheet_${nn}/prompt.txt`,
  limit: 200,
})).lines.map(l => l.text).join("\n");
```

---

## 11. Pitfalls

1. **No debug mode** — never DevTools / `--remote-debugging-port` / `chrome://inspect` / puppeteer.
2. **First click eaten** — always the focus prologue (§4).
3. **New chat resets image mode** — re-enable 制作图片 every single chat.
4. **Image order is semantic** (1 noisy frames, 2 concept, 3 Theo pose guide, 4 clean idle). Verify
   thumbnails before sending; re-paste in order if wrong.
5. **4 variants per request** — pick one, don't download all.
6. **Keep `result_NN.jpg`** — the builder falls back to it; never delete/rename it.
7. **The prompt is per-sheet** in `prompt.txt` — sheets 12/05/03 have the extra "Image 4" line; don't
   use sheet 01's text for them.
8. **Don't touch tab 1/2 URLs** — one wrong navigation costs an account tab.
9. **JPEG conversion** — download may be PNG/WebP; `sips -s format jpeg` before saving as `.jpg`.
10. **Quota messages are in-chat prose**, not modals — read the reply text.
11. **Sheet 01 is the face/flower anchor** — do it first and inspect it before the other three.

---

## 12. First run checklist

1. Read this manual + `nano-banana-claude-cleanup/README.txt`.
2. Check quota on tab 1 (Pro) and tab 2 (Plus); pick the one with images left.
3. Sheet 01: new chat → 制作图片 → attach `1_clean_01.png`, `2_claude_concept.jpg`,
   `3_theo_pose_sheet_01.png` → paste `sheet_01/prompt.txt` → send → wait → download one →
   `clean_NN.jpg` → `read_image` verify → copy into the repo results dir → update state.
4. If sheet 01 is clean, continue 12 → 05 → 03 (each with `clean_01.jpg` as image 4).
5. Rebuild, then report: files produced, account used per sheet, anything `quota_wait`/`failed`.
