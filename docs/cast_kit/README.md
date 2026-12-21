# Cast kit (v1.6): GPT-chan, Gemini-chan, Qwen-chan, the Mom caricature, rice bowls

Step 1 = the masters and the rice-bowl design. Each needs the user's approval before step 2
(the emotion sheets and the sprite frames).

| Sheet | Replaces | Attachments (in attach order) |
|---|---|---|
| `01_gpt_master` | Granny's portrait | GPT-chan turnaround (G1), DeepSeek-chan and Claude-chan masters (style), vanilla `granny/normal00` (crop and angle) |
| `02_gemini_master` | Oshiro's portrait | Gemini-chan turnaround (M1), the two style masters, vanilla `oshiro/normal00` |
| `03_qwen_phone` | Ex's phone portrait (`exph/`, 1 frame) | Qwen-chan turnaround (Q1), chibi face (Q3), DeepSeek-chan master, vanilla `exph/normal00` |
| `04_liang_phone` | Mom's phone portrait (`momph/`) | L1 comic (traits only: suit, glasses, hair), DeepSeek-chan master, vanilla `momph/normal00` |
| `05_rice_design` | strawberry and variants | R1 rice-bowl fan art, vanilla collectibles at 8x, our player sprite at 8x |

Reference ids and credits: PLAN.md "Approved references". The references are third-party images
in `ref/community/` (gitignored), so the job folders are not committed.

Build and run:

```sh
.venv/bin/python -I tools/make_cast_kit.py            # -> ~/Downloads/nano-banana-cast-step1/ and portrait_kit/cast/step1/
cd tools/nano_banana && ./nb check ~/Downloads/nano-banana-cast-step1 && ./nb run ~/Downloads/nano-banana-cast-step1
```

Results land in `tools/nano_banana/jobs/nano-banana-cast-step1/results/<sheet>.png`.
The prompts are in `prompts.txt` (one `=== <sheet>` block per Gemini chat).
