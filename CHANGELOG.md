# Changelog

Three mods are released from this repository: `DeepSeekChanMaidSkin` (the skin), `ClaudeChanNames` (optional, Theo is called "Claude") and `DeepSeekChanStoryArt` (optional, the story illustrations).

## DeepSeekChanMaidSkin 1.6.2 (2026-12-22)

The pictures and sprites are the same as in 1.6.1; this release is about testing all of them.

- **Everything is now checked in the game**, in one command (`tools/test_full.sh`): every skin, sprite, portrait and story picture has a scenario, and the offline checks fail when something new comes without one.
- New in the test: the 77 checkpoint pictures on the chapter panels (all A and B sides), the four selfies (Chapter 2 with and without the filter, the Chapter 4 gondola, the Chapter 6 campfire), DeepSeek-chan's and Claude-chan's mirror portraits, Claude-chan in the hotel vents, golden and ghost rice bowls and their seeds. Checkpoints and selfies are compared with the picture files automatically.
- Tests run with a save folder of their own: your save files are not loaded or written.

## DeepSeekChanMaidSkin 1.6.1 (2026-12-22)

- **Oshiro's charge warning is back** (Gemini-chan's boss form): the white flash, the streak and the sparks before the dash had been lost, and one frame had a see-through gap across her face. The stars when she is hurt and the steam of her transformation are back too.
- **Dream blocks:** the shapes the player turns into are complete again (one frame was empty, three had lost their white), for DeepSeek-chan, Proxy-chan and the replay ghost. Proxy-chan as the player has Badeline's own shapes, such as the bat.
- **DeepSeek-chan's `upset` and `surprised` portraits** no longer jump while she talks: `upset` had another pose and hair tone when idle than when talking, and `surprised` had one frame with tiny pupils. Both redrawn, with their Chapter 5 mirror versions.
- Stray 1-2 pixel dots beside DeepSeek-chan's and Proxy-chan's hair are removed.
- Checked in game on 2026-12-22 from the zips: all 40 scenarios, plus Proxy-chan as the player.

## DeepSeekChanMaidSkin 1.6.0 and DeepSeekChanStoryArt 1.0.0 (2026-12-21)

- **New cast**, each a general skin you can turn on in Skin Mod Helper's menu:
  - **GPT-chan replaces Granny** (`GPTChanGranny`): white-haired dragon girl with a dragon staff. In-game sprite (53 frames), dialogue portraits (37 frames) and her own dialogue box.
  - **Gemini-chan replaces Oshiro** (`GeminiChanOshiro`): blue cat-eared ghost maid. Lobby sprite and the Chapter 3 boss form, a shadow cat with red eyes and fangs (194 frames); portraits (74 frames) and dialogue box. The lightning stays vanilla.
  - **Qwen-chan replaces the ex** on the Chapter 2 dream phone call (`QwenChanEx`, 1 portrait frame). The phone frame, static and speaker names stay vanilla. **Mom on the phone** at the end of Chapter 2 becomes a dark silhouette making the "shh" gesture behind two microphones (`LiangMomPhone`, 14 frames, `tools/build_mom_silhouette.py`); an earlier caricature was dropped before release.
- **Rice bowls replace strawberries** (`RiceBowlBerries`): plain, golden, ghost and golden-ghost bowls, winged bowls with blue whale-fin wings, and the seeds. Redrawn from 5 Nano Banana sheets (`tools/build_collectibles.py`). The pop and "wow" effects stay vanilla.
- **Dash crystals become DeepSeek-chan's iron basin (铁盆)** (`IronBasinRefill`): a stainless-steel dog bowl worn upside down, the meme's helmet. The one-dash crystal is one bowl with a green rim; the two-dash crystal is two bowls rim to rim with pink bands. Idle frames redrawn by Nano Banana (`tools/build_refill.py`); the flash and the empty outline stay vanilla-shaped.
- **Chapter 2 payphone cutscene**: DeepSeek-chan replaces Madeline at the payphone (26 frames redrawn by Nano Banana, `tools/build_payphone.py`); the lamp post and phone stay vanilla. In the dream, the phone turns into a round orange mascot with curly hair and glasses that swallows her (69 frames, `tools/build_payphone_monster.py`).
- Claude-chan's in-game sprite (212 frames) is redrawn in her long white dress; the Chapter 5 crystal and the carry frames are recoloured to match.
- **DeepSeekChanStoryArt 1.0.0** (new optional mod, depends on this one):
  - the chapter-end illustrations of Chapters 1 to 9 redrawn with the cast (27 layers);
  - the three Chapter 4-7 selfie photos with DeepSeek-chan and Claude-chan;
  - the Farewell ending cutscene frames, including the old photo `21-picture` (young GPT-chan with Copilot-chan), DeepSeek-chan in the desk photos and Claude-chan on the monitor;
  - Claude-chan in the story art and selfies wears her own long white dress from her turnaround, not Theo's scarf and trousers;
  - 77 of the 78 checkpoint pictures on the chapter select screen, with the cast in Madeline's, Badeline's, Theo's, Granny's and Oshiro's places (`tools/build_checkpoints.py`; picks in `docs/checkpoint_kit/picks.md`). `4H_c-00` stays vanilla. `2_3`, `5H_d-00` and `5_e-00` were redone one at a time so Claude-chan wears her white dress and nothing else changes.
  The selfies and story art take DeepSeek-chan's and Claude-chan's faces from their community turnaround sheets.
  Loose atlas overrides cannot follow the selected skin, so these apply to every player skin; install it only if you want them.
- Shared pixel-art reader for Nano Banana sheets (`tools/snap_sheets.py`): grid phase search, outline-aware background removal, a shared palette per character.
- Checked in game on 2026-12-21 from the release zips (`tests/scenarios.toml`, `scenarios_cast.toml`, `scenarios_story.toml`): every v1.0-1.5 scenario, the new cast (rice bowls, GPT-chan, Gemini-chan in the lobby and as the boss, the iron basins, both phone calls, the payphone and its monster), the chapter-complete screens of Chapters 1-7 and 9, and Farewell's ending up to the photo. No missing-texture errors in the log. Not seen in game: the checkpoint pictures and the selfies (they need a real save file).

## DeepSeekChanMaidSkin 1.5.0 and ClaudeChanNames 1.0.1 (2026-12-10)

- **Badeline's Chapter 6 boss → Proxy-chan:** her floating boss sprite redrawn (105 frames from 15 Nano Banana sheets, `tools/build_boss_sprites.py`): orange tentacle hair with blue tips, the maid headdress with a sunflower, the black dress. The attack effects (orbs, laser) and the hit flash stay vanilla.
- **Proxy-chan as the player** (`player_badeline`, used when you play as Badeline): 543 frames, 403 from the DeepSeek-chan redraw. A new player skin, `ProxyChanOtherself`; pick it as the "Otherself variant" in Skin Mod Helper's menu.
- **DeepSeek-chan replay ghost** (`player_playback`): white with a black outline like vanilla, from her redrawn poses. A new skin, `DeepSeekChanGhost`; pick it as the "Silhouette variant".
- **Fix: no-backpack levels** (prologue, epilogue, Farewell) showed vanilla Madeline: Everest follows `copy=` one level only, so `DeepSeekChanMaid_NB` (copying `player_no_backpack`, itself a copy of `player`) had almost no animations. Every skin now copies `player` and repeats its own few animations (`tools/build_player_modes.py` writes `Graphics/Sprites.xml`).
- **Fixes from the engineering review:**
  - DeepSeek-chan's idle no longer flashes the old v1.0 frame once per loop (`idle08`, `idleB15-23`, `launchRecover10` are redrawn);
  - no backpack while climbing;
  - navy hair in the no-backpack bubble;
  - swim08's stray line is gone;
  - Proxy-chan's shoes and skirt edges are black instead of DeepSeek-chan's navy.
- DeepSeek-chan is no longer offered in the Silhouette (ghost) menu; the Claude-chan menu entry has a description line; the ClaudeChanNames title is translated (ClaudeChanNames 1.0.1).
- Checked in game 2026-12-09 (`tools/ingame_test.py`): the Ch.6 boss, Proxy-chan as the player (Ch.1), DeepSeek-chan without backpack (prologue), the ghost in Farewell's wavedash tutorial; no "missing animation" in the log. The ghost gets the same red dash tint as vanilla.

## DeepSeekChanMaidSkin 1.4.0 (2026-12-08)

- **Badeline → Proxy-chan (中转酱):** DeepSeek-chan disguised as Claude-chan, with orange hair and a sunflower but blue eyes, fins and whale tail.
  - In-game sprite: 275 frames, 240 of them recoloured from the DeepSeek-chan redraw. Orange game hair with blue tips.
  - Dialogue portraits: 167 frames, every emotion. Brown-orange dialogue box.
  - She follows the player skin, so she changes only while DeepSeek-chan is selected.
- **DeepSeek-chan sprite redraw:** 395 of the 404 player poses are now redrawn pixel art instead of a recolour of Madeline. Timing, canvases, origins and hair offsets stay vanilla.
- Menu description mentions Proxy-chan (English, Simplified Chinese).
- Not checked in game yet.

## DeepSeekChanMaidSkin 1.3.1 (2026-12-04)

- Themed dialogue boxes: navy for DeepSeek-chan, brown plaid with Claude-orange stitching for Claude-chan.
- Sharper Claude-chan frames (eyes, flower, phone screen), the selfie flash, and Theo carried on DeepSeek-chan's back drawn as Claude-chan.

## DeepSeekChanMaidSkin 1.3.0 (2026-12-04)

- Claude-chan in-game sprite replacing Theo (212 frames) and the Chapter 5 crystal (19 frames), in the `ClaudeChanTheo` general skin.

## ClaudeChanNames 1.0.0 (2026-12-03)

- Theo is called "Claude" in all 10 game languages. Other text and pronouns stay vanilla.

## DeepSeekChanMaidSkin 1.1.0 (2026-12-03)

- Dialogue portraits: Madeline → DeepSeek-chan (normal, phone, Chapter 5 mirror, Chapter 6 zoom), Theo → Claude-chan (normal, webcam, mirror) through the new `ClaudeChanTheo` general skin.

## DeepSeekChanMaidSkin 1.0.0 (2026-12-02)

- Player skin `DeepSeekChanMaid`: Madeline's ~575 frames as maid whale-chan, with a no-backpack variant. Hair colours keep dash readability (navy = 1, pale = 0, pink = 2).
