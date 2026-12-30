# Testing (macOS)

Test in three layers, cheapest first. Most changes never need the game.

| Layer | Command | Time | Catches |
|---|---|---|---|
| 1. Offline checks | `tools/test_offline.sh` | ~25 s | broken paths, missing or extra frames, canvas sizes, anim ids, hair metadata, HairConfig, textboxes, dialog keys, a stale `dist/` zip, unused pngs; plus the scenario files (rooms exist, keys are bound, everything the mods ship has a scenario) |
| 2. Offline renders | `.venv/bin/python -I tools/render_anims.py [--only ID] [--anim SUBSTR]` | ~1 min for all | how every animation and portrait looks, next to vanilla |
| 3. In-game scenarios | `.venv/bin/python -I tools/ingame_test.py NAME …`, everything: `tools/test_full.sh` | ~30 min for everything | anything that needs the real game: SMH+ loading, cutscenes, the dialogue box in place |

**Before a release run `tools/test_full.sh`**: it builds the zips, runs layer 1, then every scenario of every `tests/scenarios*.toml` on the zips. Keep your hands off keyboard and mouse while the game is in front.

`tools/fetch_vanilla.sh` copies the vanilla xml, dialog and frames the tools compare against into `vanilla/` without starting the game. `tools/test_offline.sh` runs it when needed. The scenario dry run also needs `settings.celeste` with keyboard bindings from the game's Controls menu.

## 1. Offline checks

On branch pushes and pull requests the `Test` workflow (`.github/workflows/test.yml`) runs the checks that need no game files. To repeat them with `zip`, `unzip`, `rsync` and the Python 3.11+ venv from the README, run

```sh
sh tools/build_release.sh
.venv/bin/python -I tools/check_mod.py --no-vanilla --quiet
.venv/bin/python -I -m unittest discover -s tests -v
```

Tests that need the game or `vanilla/` skip themselves when those files are missing. Install Node.js to include the browser runner tests, which use a fake browser.

`tools/check_mod.py` turns the mod's packaging and sprite rules into checks (`--json` for agents, `--quiet` hides INFO lines). It exits 1 on any ERROR. `tests/test_check_mod.py` breaks a copy of `mod/` in several ways to prove the checker notices each one.

## 2. Offline renders

`tools/render_anims.py` builds every sprite the way the game does (the mod's `Sprites.xml` / `Portraits.xml`, `copy=`, frame lists, delays, origins, per-frame hair offsets, `HairConfig.yaml`) and writes to `build/render/`:

- `<sprite>/sheet.png`: the first frame of every anim, vanilla on the left and the mod on the right. Start here.
- `<sprite>/<anim>.png`: all frames, vanilla above the mod. Agents can read this one.
- `<sprite>/<anim>.gif`: the anim playing at its real speed (`--no-gif` skips them).
- `<portrait>/dialogue.png`: every emotion on the mod's textbox.
- `index.html`: everything on one page.

Hair is drawn at rest, facing right (no physics), and the dialogue layout is approximate. Use `--dashes 0|2` for the other hair colours.

## 3. In-game scenarios

`tests/scenarios*.toml` list the test rooms below as scenarios. Each one names the room, an optional `x`/`y` position, key presses (by binding name, read from your own Controls) and screenshots. Then:

```sh
.venv/bin/python -I tools/ingame_test.py --dry-run          # validate only; touches nothing
.venv/bin/python -I tools/ingame_test.py ch2_campfire       # one scenario
.venv/bin/python -I tools/ingame_test.py --all --install zip   # build, install, run all of tests/scenarios.toml
.venv/bin/python -I tools/ingame_test.py --full --install zip  # every scenario file (what tools/test_full.sh runs)
```

**Close the game before starting a run.** By default, the runner

1. backs up your slots and the settings it may change under `build/test/<run>/backup/`. It points Everest's `EVEREST_SAVEPATH` at `build/test/<run>/save/`. The `Saves/` directory there has a copy of your settings, **no player slots** and a small debug save (`[setup]` `completed` / `collected`, for golden and ghost strawberries). Cleanup reports changes to your own slots and leaves those files in place.
2. turns on debug mode and selects the skins from `[setup]` in that copy;
3. starts Celeste and waits for DebugRC, then loads each room with the console `load` command. It moves the player with `/tp`, presses the keys and screenshots the game window;
4. checks that the picture a step names is really on the screen (`tools/find_art.py`: our version, not Celeste's, not another one), compares each screenshot with `tests/golden/<scenario>/<shot>.png` if one exists and writes a red-marked `.diff.png`;
5. quits the game with the console `exit` command (a signal makes macOS show a "quit unexpectedly" dialog) and checks every real save slot by hash. It scans `log.txt` for errors and writes `build/test/<run>/report.md` and `summary.png` (all shots on one image).

**`--no-launch` uses your real save folder.** The runner changes your live mod settings and waits for you to start Celeste yourself. After you quit, cleanup restores changed or missing backed-up files and removes settings it created. This can undo progress. New slots stay in place. Back up your saves separately first and finish cleanup before playing again. Keep the run folder intact and use only your own run for recovery.

- `--install zip` (also used by `tools/test_full.sh`) rebuilds and installs all three zips, including optional mods. It replaces recognised older zip copies, even disabled ones. These changes persist. It refuses unrelated files at the target paths and rolls back if it finds duplicate active copies or a blocked new zip. It temporarily removes managed `_dev` folders and syncs them from the current source after the run. `--install sync` uses the dev folders below. The default tests whatever is installed and warns if the main skin version differs from the repo.
- `--update-golden` saves shots from passing scenarios as the new reference images. Check them before committing. Timing in real time is not exact, so leave each scenario a `tolerance` (default 3 % of pixels) or a `crop`.
- `--general-skins A,B` turns on these general skins instead of `[setup]`'s (`''` = none); `--scenarios FILE` reads another scenario file (for throwaway probes).
- `--keep-open` leaves the game running. Quit Celeste, then run `.venv/bin/python -I tools/ingame_test.py --restore 'build/test/<run>'` with the run folder printed by the tool. Use the same command if cleanup was interrupted.
- The terminal needs Accessibility (key events) and Screen Recording (window capture) permission.

**v1.6 cast:** `tests/scenarios_cast.toml` (`--scenarios tests/scenarios_cast.toml --install sync`) turns on the new general skins and visits:

| Scenario | Room | Checks |
|---|---|---|
| `rice_berry`, `rice_winged` | 1-ForsakenCity `2`, `3b` | rice bowl and winged bowl |
| `granny_intro` | 0-Intro `2` (tp 140,112) | GPT-chan's sprite (the dialogue shots show only DeepSeek-chan's first line) |
| `oshiro_lobby` | 3-CelestialResort `0x-a` | Gemini-chan's sprite, portraits and textbox |
| `oshiro_boss` | 3-CelestialResort `roof01` | the shadow-cat boss; she enters from the left once you run right |
| `basin_one` | 2-OldSite `10` (tp 200,520) | the one-dash iron basins |
| `basin_two` | Farewell (LostLevels) `a-00` | the two-dash iron basin |
| `phone_dream`, `phone_mom` | 2-OldSite `13`, `end_6` (spawn, hop the mound) | DeepSeek-chan at the payphone, Qwen-chan's and Mom's phone portraits; `phone_mom` goes on to the Chapter 2 complete screen |
| `phone_monster` | 2-OldSite `13` | after the dream call: the payphone turning into the orange mascot and eating DeepSeek-chan (the camera zooms in) |

**Story art:** `tests/scenarios_story.toml` (`--scenarios tests/scenarios_story.toml --install zip`) shows DeepSeekChanStoryArt in game:

| Scenario | How | Checks |
|---|---|---|
| `complete_1` … `complete_9` | console `complete N` (a debug preview of the chapter-complete screen; no save is touched) | the redrawn complete-screen art of Chapters 1-7 and 9 (Farewell has no complete screen) |
| `farewell_ending` | loads Farewell's `end-cinematic`, whose `ch9_ending` event starts on spawn | Farewell frames 00-20 and the old photo `21-picture`; it stops at the photo, because the cinematic then goes to the overworld |

| `selfie_oldsite`, `selfie_gondola`, `selfie_campfire` | play the cutscene until the photo is on the screen (`seek`), the breathing game of Chapter 4 included (`breathe`) | the four selfies |

**Checkpoint pictures:** `tests/scenarios_checkpoints.toml` has one scenario per chapter side (`cp_1A` … `cp_10A`, `cp_1B` … `cp_9B`). The `checkpoints` step leaves the level for its chapter panel ("return to map" in the pause menu) and pages through the pictures, one checked shot each. All sides are open because it is a debug save. This step only runs in a game the tool started itself, with its own save folder. The console commands that go through the title screen (`overworld`, `mainmenu`, `titlescreen`, `returntomap`) stay forbidden, because a scenario must also be harmless with `--no-launch`, where the game has your real saves.

### Coverage

`.venv/bin/python -I tools/ingame_test.py --dry-run --full` (part of `tools/test_offline.sh`) counts the skins, sprite and portrait ids, names and story pictures. It lists missing coverage and fails when one of them has no scenario. Checkpoints and selfies count only when a step names that very picture. The rest is claimed with `covers = ["sprite:GPTChan/granny", "art:Farewell/*"]` in the scenario that shows it. So a new character or picture needs a scenario before the tests pass. The one thing the game never shows is listed in `NOT_IN_GAME` with the reason.

What a run checks by itself: that each scene loads, the checkpoint pictures and the selfies, and errors in the log. Sprites, portraits and complete screens still need a look at `summary.png`.

Don't run a Nano Banana job (`tools/nano_banana/nb`) at the same time: it takes the focus, the game pauses, and the shots show the pause menu.

### Faster iteration: loose dev folder

`tools/dev_sync.sh` copies `mod/`, `mod_names/` and `mod_story/` into `Mods/<Name>_dev/` and puts the installed zips of the same mods on Everest's `blacklist.txt`. Everest watches loose mod folders, so after you re-run `tools/dev_sync.sh` a changed texture should reload without restarting the game. This is Everest's documented behaviour but hasn't been tried with this mod yet. Changes to the xml/yaml files still need a restart. `tools/dev_sync.sh off` removes the dev folders and takes the zips off the blacklist.

## Manual steps (what ingame_test.py automates)

How to check a change in the actual game by hand: install the build, jump straight to the room that shows it, take a screenshot, and put the game back the way it was.

## Requirements

- Celeste from Steam, with [Everest](https://everestapi.github.io/) installed (for example via Olympus).
- [Skin Mod Helper Plus](https://gamebanana.com/mods/473796) in the Mods folder.
- The Python venv from the README (`pillow`, `numpy`). For real in-game scenarios and `tools/play.py`, run `.venv/bin/pip install pyobjc-framework-Cocoa pyobjc-framework-Quartz` on macOS.
- Install FFmpeg for scenarios that record video and for generating README clips. The dev folder sync also needs `rsync` and `unzip`.

Paths used below (Steam's default library):

| What | Path |
|---|---|
| Game resources (`<Celeste>`) | `~/Library/Application Support/Steam/steamapps/common/Celeste/Celeste.app/Contents/Resources` |
| Mods folder | `<Celeste>/Mods` |
| Everest log | `<Celeste>/log.txt` (older runs in `<Celeste>/LogHistory/`) |
| Settings and saves | `~/Library/Application Support/Celeste/Saves` |

## 1. Build and install

```sh
tools/build_release.sh
```

The command prints three filenames in `dist/` for DeepSeekChanMaidSkin, ClaudeChanNames and DeepSeekChanStoryArt. Older builds can still be there. With Celeste closed, choose the exact file just printed for the mod you changed. Move its previous installed zip to a backup folder outside `Mods/`, then copy the new file into `Mods/`. Keep only one active copy of each mod.

The first time, turn the skins on in game: **Mod Options → Skin Mod Helper → Player Skins → DeepSeek-chan (Maid)**, and **General Skins → Claude-chan**. Skin Mod Helper remembers this in the saves folder.

## 2. Turn on debug mode (temporarily)

Debug mode starts Everest's DebugRC server, which can teleport the player to any room. With the game **closed**, note the original setting in `modsettings-Everest.celeste` in the saves folder. If debug mode is off, enable it for the test.

```sh
SAVES="$HOME/Library/Application Support/Celeste/Saves"
sed -i '' 's/^DebugModeInEverest: false/DebugModeInEverest: true/' "$SAVES/modsettings-Everest.celeste"
grep -E "DebugModeInEverest|DebugRCPort" "$SAVES/modsettings-Everest.celeste"   # port is 32270 by default
```

Then start the game from Steam (or `open` the `Celeste.app`) and wait until the server answers. The automated launcher requires the Steam client to be running (offline is fine). It creates `<Celeste>/steam_appid.txt` (504230) only if missing to avoid Steam's "Play anyway" dialog. It removes its temporary file only if it still matches the one it created.

```sh
until curl -s -m 2 http://localhost:32270/ >/dev/null; do sleep 2; done
```

## 3. Jump to a test room

Load a save file once (any file that has the chapter unlocked works best), then teleport:

```sh
curl "http://localhost:32270/tp?area=Celeste/2-OldSite&side=A&level=end_2"
```

- `area` is `Celeste/<map name>`, as in `<Celeste>/Content/Maps/*.bin`: `0-Intro`, `1-ForsakenCity`, `2-OldSite`, `3-CelestialResort`, `4-GoldenRidge`, `5-MirrorTemple`, `6-Reflection`, `7-Summit`, `8-Epilogue`, `9-Core`, `LostLevels`.
- `level` is the room name without the `lvl_` prefix.
- Optional `&x=…&y=…` places the player at room-relative pixels, for example to walk into a trigger or to frame the camera.
- To find which room has an NPC, entity or trigger:

  ```sh
  .venv/bin/python -I tools/find_in_map.py "<Celeste>/Content/Maps/5-MirrorTemple.bin" theo crystal
  ```

Rooms that show this mod's parts:

| What to check | Teleport | Notes |
|---|---|---|
| Player skin, hair colours by dash count | any room | dash and look at the hair: navy = 1, pale = 0, pink = 2 |
| No-backpack variant | `0-Intro`, or `8-Epilogue` | picked automatically |
| Claude-chan sprite, portraits, name | `2-OldSite`, `end_2`, `x=120&y=-20` | campfire; talk to her for the portraits and the "Claude" name |
| Claude-chan, first conversation | `1-ForsakenCity`, `6zb` | Chapter 1 campfire (`theo_01_campfire`) |
| Vents (walk, pull, fall) | `3-CelestialResort`, `09-d`; escape: `11-b` | |
| Gondola, selfie | `4-GoldenRidge`, `d-10` | she stands far down in the room (`y` ≈ 690) |
| Mirror portraits | `5-MirrorTemple`, `a-00b`, `b-00` | |
| Chapter 5 crystal | `5-MirrorTemple`, `e-00`, `x=264&y=40` | starts the "found Theo" scene: she is inside the crystal on the pedestal |
| Phone portraits | `2-OldSite`, `13` or `end_6` (payphone) | |
| Themed dialogue boxes | `2-OldSite`, `end_2`, `x=120&y=-20` | talk to Claude-chan: navy box for DeepSeek-chan, brown plaid for Claude-chan; a choice prompt shows the `_ask` box |
| Claude-chan's mini textbox | `5-MirrorTemple`, `e-01` | the line at room start (`ch5_theo_saving_a`) uses the `theo_mini` box |
| Carrying Claude-chan | `5-MirrorTemple`, `e-11` | at the end of the chapter the crystal shatters and DeepSeek-chan carries her (`walk_carry_theo`); exact trigger not confirmed yet |

Talking and confirming use your own key bindings from the game's Controls menu.

## 4. Look at it

- **Screenshot:** `screencapture -x shot.png` (or `-R x,y,w,h` for the game window only). The first time, macOS asks to allow Screen Recording for your terminal.
- **Scripted input.** Set `PID` to the game's process id (check `pgrep -f "Resources/Celeste$"`). Run `.venv/bin/python -I tools/play.py "$PID" shot key:q wait:1 shot` to bring the game to the front, press Q, wait and take a screenshot. Edit the key table at the top of the script to match your bindings. It needs Accessibility permission for your terminal (System Settings → Privacy & Security → Accessibility).
- **Errors:** check the Everest log for this mod's messages:

  ```sh
  grep -n -i -E "DeepSeekChan|ClaudeChan|SkinModHelper" "<Celeste>/log.txt" | grep -i -E "error|exception|warn"
  ```

  "Conflict" warnings from `ClaudeChanNames` are expected: the mod overrides those dialog keys on purpose.

## 5. Put things back

Quit Celeste from the game menu and wait for it to close. Only if you enabled debug mode for this test, turn it off again with

```sh
sed -i '' 's/^DebugModeInEverest: true/DebugModeInEverest: false/' "$SAVES/modsettings-Everest.celeste"
```

Change the setting only while the game is closed; the game writes its settings back when it quits.
