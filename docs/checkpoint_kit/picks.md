# Checkpoint picks

Built with `tools/build_checkpoints.py` from the Nano Banana results in
`tools/nano_banana/jobs/nano-banana-checkpoints/results/`:

- sheets 01, 03-05, 07, 08, 10-12: first result;
- sheets 02, 09, 13: `_v2` (redone after the hair-colour rule was added to the prompt);
- sheet 06: `_v2`, except `4_b-00` from the first result;
- `4H_c-00` stays vanilla: all three results drew Proxy-chan or GPT-chan instead of DeepSeek-chan.
- `5_b-00`: redrawn 2026-12-16 (job `nano-banana-claude-fix`, sheet 08 first result) so the middle figure is Proxy-chan; only that picture was taken from the sheet. `5` and `6` were redrawn too but kept: at 120x80 they match the in-game sprite either way.
- 2026-12-17, after Claude-chan's sprite was redrawn in her white dress (job `nano-banana-claude-sprite-checkpoints`, sheets 04, 07, 08): `5`, `5_b-00` and `6` from `_v3`, `5_d-00` from the first result. `2_3`, `5H_d-00` and `5_e-00` keep the earlier picks: the new tries broke the campfire or emptied the crystal.
- 2026-12-17, later: those three redone one picture per sheet (`tools/make_checkpoint_fix_kit.py`, notes and character boxes in `fix.json`, job `nano-banana-checkpoint-fix`) and built with `build_checkpoints.py <picks> --plan plan_fix.json`, which keeps changes only inside the boxes: `2_3` from `_v2` (Proxy-chan in her black dress; the stove and sleeping bag stay vanilla, the earlier pick had turned them into Claude-chan and a fire), `5H_d-00` from `_v2`, `5_e-00` from `_v3` (Claude-chan in her white dress inside the crystal). No checkpoint shows the brown Claude-chan any more.
