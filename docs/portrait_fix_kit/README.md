# Portrait fixes (2026-12-22)

Two of DeepSeek-chan's portrait sheets were inconsistent between their panels, which showed as a jump when she talks:

- `01_ds_upset`: the top row (idle and blink) was drawn in another pose and hair tone than the bottom row (talking).
- `02_ds_surprised`: panel 4 had pin-point pupils, the other panels normal eyes.

Each folder is one Nano Banana chat: `prompt.txt` and the numbered attachments (the current sheet and the approved
`ds_normal` sheet). The picked result replaces `portrait_kit/sheets/<id>.png`; then run `tools/build_portraits.py`.

Picked on 2026-12-22: `ds_upset` version 3, `ds_surprised` version 2 (three versions each, job `nano-banana-portrait-fix`).
