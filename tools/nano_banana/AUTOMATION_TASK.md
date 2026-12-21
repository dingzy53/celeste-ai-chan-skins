# DeepSeek Harness → Automation tasks → New automation task

**Automation task name:** Nano Banana runner

**Run in:** New session for every run
**Linked workspace:** the repository (`~/GitHub/celeste-deepseek-chan-skin`)
**Repeat:** Every N minutes → 30   (pause the task when the job is finished)
**Time zone:** UTC+08:00 Malaysia Time

**Automation task instruction** (paste as is; change the JOB line per job):

```
NB=~/GitHub/celeste-deepseek-chan-skin/tools/nano_banana
JOB=~/Downloads/nano-banana-ds-sprite-rerolls

You only run the Nano Banana runner. Do not click in Chrome yourself, do not run builders,
git or game tests, do not edit prompts, and do not start anything else.

1. Run this one command with the bash tool (timeout 20 minutes) and wait for it to finish:
   $NB/nb run $JOB --max 4 --require-idle 120
2. The last line of its output is JSON with "exit". Act on it:
   - exit 13 or 11: stop now, reply "skipped".
   - exit 10: reply with next_reset and stop.
   - exit 0 or 2: run `$NB/nb status $JOB`, then look at the
     images generated in this run (newest files in the results_dir) and list any that look wrong
     (cell count or labels differ from the sheet's 1_*.png, different character, extra text).
     Do not re-roll anything. If status shows no pending sheets, say "JOB COMPLETE".
   - exit 12: reply "Gemini unavailable" and stop.
   - exit 20 or 30: reply with the message and the evidence folder, and stop.
3. Keep the reply under 10 lines.
```

Why these settings:
- **New session per run**: the state lives in `tools/nano_banana/jobs/<job>/state.json`, so no context builds up.
- **Every 30 min + `--max 4`**: one run fits in one bash call (~12 min); runs that start while the
  quota is still out exit 10 in under a second without touching Chrome, so they cost almost nothing.
- **`--require-idle 120`**: if you've touched the Mac in the last 2 minutes the run skips (exit 13),
  so it never fights you for the mouse.
- The lock file stops two runs overlapping (exit 11).

For a job with a blocked step (e.g. `nano-banana-proxy-master`): the task generates step 1 and then
reports exit 2. Approve the master, copy it into `step2_normal/` as `1_master.png`, and the next run
picks step 2 up.
