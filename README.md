# DeepSeek-chan Maid Whale — Celeste Skin Mod

A [Celeste](https://store.steampowered.com/app/504230/Celeste/) skin mod that recasts the game with fan-made AI
personifications. The three leads:

- **Madeline → DeepSeek-chan (DeepSeek娘 / 深海少女)**, the maid whale-chan: long navy hair with lighter tips, white maid
  headdress, ahoge, head fins, navy maid dress with a white apron and back bow, white stockings and a little whale tail.
- **Theo → Claude-chan (Claude娘)**: long orange hair, a sunflower, a long white dress and her phone.
- **Badeline → Proxy-chan (中转酱)**: DeepSeek-chan disguised as Claude-chan. She has the orange hair and the sunflower,
  but her blue eyes, head fins and whale tail give her away.

Since 1.6.0 the side cast joins in: **GPT-chan** (Granny), **Gemini-chan** (Oshiro) and **Qwen-chan** (the ex on the
phone), plus **rice bowls** instead of strawberries and **iron basins** instead of dash crystals. Each
is its own switch in Skin Mod Helper's menu.

Every in-game frame keeps vanilla timing, and the dialogue portraits and dialogue boxes are themed too.
The skin changes no level, no physics and no text. Two optional mods go with it: `ClaudeChanNames` renames Theo to
"Claude" in the dialogue, and `DeepSeekChanStoryArt` redraws the story illustrations, selfies and checkpoint pictures.

> **AI disclosure:** the sprites, portraits and illustrations were drawn by AI image tools (Gemini / Nano Banana,
> ChatGPT) from the fan designs credited below, with Celeste's own frames as pose guides, then cut, cleaned and fitted
> to the game's frames by the scripts in `tools/`. See [Credits and license](#credits-and-license).

![DeepSeek-chan in Chapter 1: a dash (pale hair), a jump onto the pillar, a climb, a dash back (navy hair again on landing)](docs/readme/run.gif)

## Contents

- [Gallery](#gallery)
- [What changes](#what-changes)
- [Install](#install)
- [Settings](#settings)
- [Where each character appears](#where-each-character-appears)
- [Why it feels exactly like vanilla](#why-it-feels-exactly-like-vanilla)
- [Known limits](#known-limits)
- [Troubleshooting](#troubleshooting)
- [Update or uninstall](#update-or-uninstall)
- [Build from source](#build-from-source)
- [Repository layout](#repository-layout)
- [Credits and license](#credits-and-license)

## Gallery

All in-game pictures below are recorded from the game with the mod installed (`tools/ingame_test.py`, scenarios
`readme_*`; `tools/make_readme_media.py` turns them into these files).

### In game

| Proxy-chan as the Chapter 6 boss | Proxy-chan's first appearance (Chapter 2) |
|---|---|
| ![Proxy-chan floating as the Chapter 6 boss](docs/readme/boss.gif) | ![Proxy-chan's portrait and orange-brown dialogue box in Chapter 2](docs/readme/proxy-dialogue.png) |
| **Claude-chan at the Chapter 2 campfire** | **DeepSeek-chan answers** |
| ![Claude-chan's portrait and brown plaid dialogue box at the campfire](docs/readme/campfire-claude.png) | ![DeepSeek-chan's portrait and navy dialogue box at the campfire](docs/readme/campfire-ds.png) |
| **Claude-chan in the Chapter 5 crystal** | **Without the backpack (prologue, epilogue, Farewell)** |
| ![DeepSeek-chan's portrait and navy dialogue box; Claude-chan inside the crystal](docs/readme/crystal.png) | ![DeepSeek-chan without a backpack in the prologue](docs/readme/no-backpack.png) |
| **Proxy-chan as the player (Otherself variant)** | **DeepSeek-chan's replay ghost (Silhouette variant), Farewell** |
| ![Proxy-chan dashing, climbing onto the pillar and dashing back](docs/readme/otherself.gif) | ![the replay ghost demonstrating a wavedash](docs/readme/ghost.gif) |

### New in 1.6: the cast, the phone calls and the story art

Recorded with `tests/scenarios_cast.toml` and `tests/scenarios_story.toml` (game language: Simplified Chinese).

| GPT-chan (Granny, prologue) | Gemini-chan (Oshiro, Chapter 3) |
|---|---|
| ![GPT-chan's portrait and dialogue box outside Granny's house](docs/readme/gpt-granny.png) | ![Gemini-chan welcoming DeepSeek-chan to the Celestial Resort](docs/readme/gemini-oshiro.png) |
| **Qwen-chan on the dream phone (Chapter 2)** | **Mom on the phone: a silhouette (Chapter 2)** |
| ![Qwen-chan's phone portrait in the dream call](docs/readme/qwen-phone.png) | ![Mom's phone portrait, a dark silhouette going "shh" at two microphones](docs/readme/mom-phone.png) |
| **The payphone turns into the orange mascot** | **Chapter 4 complete screen (DeepSeekChanStoryArt)** |
| ![the dream payphone as a round orange mascot with glasses, mouth open](docs/readme/payphone-monster.png) | ![Claude-chan showing DeepSeek-chan her phone by the gondola](docs/readme/complete-gondola.png) |
| **Farewell's old photo (DeepSeekChanStoryArt)** | |
| ![Copilot-chan and GPT-chan in a sepia photo](docs/readme/farewell-photo.png) | |

### Sprites

Every animation below plays at its real speed, straight from the mod's frames (`make_readme_media.py --galleries`).
The hair is drawn the way the game draws it, at rest.

![animated sprite gallery: DeepSeek-chan, Proxy-chan as the player, Claude-chan, Proxy-chan, the boss](docs/readme/sprites.gif)

Hair colour shows how many dashes you have left, exactly like Madeline's red / blue / pink:

![DeepSeek-chan's hair with 2, 1 and 0 dashes: pink, navy, pale blue](docs/readme/hair-colours.png)

### Dialogue portraits

Each character has every emotion the game uses (8 of each shown here), with blink and talk frames.

![DeepSeek-chan, Claude-chan and Proxy-chan portraits, eight emotions each](docs/readme/portraits.png)

## What changes

| Part | What changes | Since |
|---|---|---|
| Player skin `DeepSeekChanMaid` | Madeline's in-game sprite, all ~575 frames, with and without the backpack | 1.0.0 |
| Dialogue portraits | Madeline → DeepSeek-chan (normal, phone, Chapter 5 mirror, Chapter 6 zoom); Theo → Claude-chan (normal, webcam, mirror) | 1.1.0 |
| General skin `ClaudeChanTheo` | Theo's in-game sprite (212 frames), the Chapter 5 crystal (19 frames) and his portraits | 1.3.0 |
| Themed dialogue boxes | navy for DeepSeek-chan, brown plaid with Claude-orange stitching for Claude-chan | 1.3.1 |
| Carry frames | Theo carried on DeepSeek-chan's back (end of Chapter 5) is drawn as Claude-chan | 1.3.1 |
| Player sprite redraw | DeepSeek-chan's frames redrawn as pixel art (395 of the 404 player poses) | 1.4.0 |
| Badeline → Proxy-chan | her in-game sprite (275 frames), dialogue portraits (167 frames) and a brown-orange dialogue box | 1.4.0 |
| Chapter 6 boss | Badeline's floating boss sprite redrawn as Proxy-chan (105 frames) | 1.5.0 |
| Proxy-chan as the player | for "Play as Badeline" and Chapter 9: a new player skin `ProxyChanOtherself` (543 frames) | 1.5.0 |
| Replay ghost | the white silhouette in Farewell's tutorials drawn as DeepSeek-chan: `DeepSeekChanGhost` | 1.5.0 |
| General skins `GPTChanGranny`, `GeminiChanOshiro` | Granny → GPT-chan, Oshiro → Gemini-chan (lobby and boss form): sprites, portraits, dialogue boxes | 1.6.0 |
| General skins `QwenChanEx`, `LiangMomPhone` | the ex on the Chapter 2 dream phone → Qwen-chan; Mom's phone portrait at the end of Chapter 2 → a dark silhouette | 1.6.0 |
| General skins `RiceBowlBerries`, `IronBasinRefill` | strawberries → rice bowls (all kinds and the seeds); dash crystals → iron basins | 1.6.0 |
| Chapter 2 payphone | DeepSeek-chan at the payphone, and the dream monster as an orange mascot | 1.6.0 |
| Separate mod `ClaudeChanNames` (optional) | Theo is called "Claude" in all 10 game languages; all other text and pronouns stay vanilla | 1.0.0 |
| Separate mod `DeepSeekChanStoryArt` (optional) | chapter-end illustrations, selfies in Chapters 2, 4 and 6, Farewell's ending frames and 77 of 78 checkpoint pictures, with the cast. **No menu switch:** it applies to every save and every skin while installed | 1.0.0 |

See [CHANGELOG.md](CHANGELOG.md) for every release.

## Install

You need Celeste (Steam, itch.io, Epic or any other PC version that Everest supports).

1. Install [Everest](https://everestapi.github.io/), the Celeste mod loader. The easiest way is
   [Olympus](https://everestapi.github.io/#installing-everest): install Olympus, point it at your Celeste folder and click
   **Install Everest**. Version 1.4677 or newer is needed.
2. Install [Skin Mod Helper Plus](https://gamebanana.com/mods/473796) (0.17.13 or newer). In Olympus: **Download Mods**,
   search "Skin Mod Helper Plus".
3. Download `DeepSeekChanMaidSkin-x.y.z.zip` from this repository's
   [Releases](https://github.com/dingzy53/celeste-ai-chan-skins/releases/latest). In Olympus pick **Manage Installed Mods →
   Install mod file** and choose the zip, or put it, still zipped, into your Celeste `Mods` folder:
   - Windows (Steam): `C:\Program Files (x86)\Steam\steamapps\common\Celeste\Mods`
   - macOS (Steam): `~/Library/Application Support/Steam/steamapps/common/Celeste/Celeste.app/Contents/Resources/Mods`
   - Linux (Steam): `~/.local/share/Steam/steamapps/common/Celeste/Mods`
4. Optional, the same way:
   - `ClaudeChanNames-x.y.z.zip` calls Theo "Claude" in the dialogue;
   - `DeepSeekChanStoryArt-x.y.z.zip` redraws the story illustrations. It needs `DeepSeekChanMaidSkin` 1.6.0 or newer
     and changes those pictures for every save until you remove or disable it in Olympus.
5. Start Celeste with Everest and choose the skins (next section).

## Settings

All settings are in **Mod Options → Skin Mod Helper**. Only step 1 is needed; the rest are optional.

| Step | Menu | Pick | What you get |
|---|---|---|---|
| 1 | Player Skins → Variant | **DeepSeek-chan (Maid)** | DeepSeek-chan as the player, her portraits and dialogue box, and Badeline as Proxy-chan (her NPC sprite, the Chapter 6 boss, her portraits and box) |
| 2 | General Skins → Claude-chan | **on** | Theo as Claude-chan: in-game sprite, the Chapter 5 crystal, his portraits and box |
| 3 | Advanced Options → Show Otherself variant: **on**; then Player Skins → Otherself variant | **Proxy-chan (Badeline as the player)** | Proxy-chan when you play as Badeline ("Play as Badeline" in Variant Mode, Chapter 9). With this off you play as DeepSeek-chan there |
| 4 | Player Skins → Silhouette variant | **DeepSeek-chan (ghost)** | the replay ghost in Farewell's tutorials drawn as a white DeepSeek-chan. The default is the vanilla ghost |
| 5 | General Skins → GPT-chan, Gemini-chan, Qwen-chan, Mom on the phone | **on** | the side cast, each on its own |
| 6 | General Skins → Rice bowls, Iron basin | **on** | rice bowls instead of strawberries; iron basins instead of dash crystals |

Changes made inside a level apply after the next room or a level reload.
The no-backpack variant (`DeepSeekChanMaid_NB`) is picked automatically wherever Madeline has no backpack; it is not in the
menu. `ClaudeChanNames` has no settings: it works whenever it is enabled.

## Where each character appears

| Character | Replaces | Where you see her |
|---|---|---|
| DeepSeek-chan | Madeline | everywhere you play; her portrait in every conversation, the phone call (Chapter 2), the mirror (Chapter 5) and the "together" zoom (Chapter 6); without the backpack in the prologue, the epilogue and Farewell |
| Claude-chan | Theo | wherever Theo appears: the Chapter 2 campfire and the Chapter 3 vents, the Chapter 4 gondola and selfie, the Chapter 5 mirror temple, the crystal, and on DeepSeek-chan's back at the end of Chapter 5 |
| Proxy-chan | Badeline | the Chapter 2 chase and every cutscene with Badeline; the Chapter 6 boss fight; the boosts at the Summit; her portraits in every conversation |
| GPT-chan | Granny | the prologue and every scene and conversation with Granny |
| Gemini-chan | Oshiro | the Chapter 3 lobby, his conversations and the chasing boss |
| Qwen-chan | the ex | the dream phone call in Chapter 2 (portrait only) |
| a silhouette | Mom | the phone call at the end of Chapter 2 (portrait only) |

## Why it feels exactly like vanilla

High-speed platforming lives or dies on readable, jitter-free animation, so this skin **never changes Madeline's animation
data**. The art is redrawn, the timing is not:

- **Same frames:** every vanilla player frame has a replacement with the same canvas, origin and frame count.
  395 of the 404 player poses are redrawn pixel art; the rest (part of the climb and the side death) are a recolour of
  the vanilla frame.
- **Same timing:** the skin's sprite entries `copy` the vanilla `player` sprite, so every delay, loop and per-frame hair
  offset comes from the game itself.
- **Hair in place:** each redrawn frame keeps the head where Madeline's head is, so the game-drawn hair lands exactly in
  place.
- **Dash colours:** navy = 1 dash, pale = 0 dashes, pink = 2 dashes, and the dash trail uses the same colours.
- **Small motion:** the whale tail's fluke bobs 1 px every 2 frames, matching the animation's own rhythm.
- **Same hitboxes:** the hitbox is the game's and does not depend on the art.

## Known limits

- **Proxy-chan's hair does not show your dashes** when you play as her (Otherself variant): it stays orange with blue tips
  at 0, 1 and 2 dashes. Watch the dash trail and the refill sound instead. DeepSeek-chan's hair works as described above.
- **Badeline as the player and the replay ghost are opt-in** (steps 3 and 4 of [Settings](#settings)). By default Skin Mod
  Helper uses the selected player skin for both, so playing as Badeline shows DeepSeek-chan, not vanilla Badeline.
- **Badeline's boss attacks stay vanilla:** the orbs, the laser and the hit flash.
- **Still vanilla:** effects and particles, the crystal hearts, Oshiro's lightning, the strawberry pop and "wow"
  effects, the phone frame and static of the phone calls. The selfies and story illustrations are vanilla unless
  `DeepSeekChanStoryArt` is installed.
- **`DeepSeekChanStoryArt` has no switch:** loose texture overrides cannot follow the selected skin, so its pictures
  show with any player skin (even vanilla Madeline) while it is installed.
- **A few poses are recoloured** instead of redrawn (part of the climb, the side death).
- **Text:** dialogue text is unchanged unless you add `ClaudeChanNames`, which changes only Theo's name.

## Troubleshooting

| Problem | Fix |
|---|---|
| Madeline is still vanilla | Pick **DeepSeek-chan (Maid)** in Mod Options → Skin Mod Helper → Player Skins → Variant, then enter a new room. Check that both `DeepSeekChanMaidSkin` and `SkinModHelperPlus` are enabled in Olympus (or not listed in `Mods/blacklist.txt`). |
| Theo is still vanilla | Turn on **Claude-chan** under General Skins, then enter a new room. |
| Badeline looks like DeepSeek-chan when I play as her | Turn on Advanced Options → **Show Otherself variant** and pick **Proxy-chan** as the Otherself variant (step 3). |
| Two versions of the mod are installed | Everest loads only one of them. Delete the older zip from `Mods/`. |
| The game log (`log.txt`) mentions `CelesteNet.Shared` or `CelesteNet.Client` | Harmless: Skin Mod Helper Plus looks for CelesteNet and carries on without it. |
| A frame looks wrong or an animation is missing | Open an issue with the chapter, room and what you were doing; `log.txt` lines with "missing animation" help. |

## Update or uninstall

- **Update:** replace the old zip in `Mods/` with the new one. These mods are released on GitHub only, so Olympus'
  update check does not know them: watch this repository's Releases. Your skin choices are kept.
- **Uninstall:** delete `DeepSeekChanMaidSkin-*.zip` (and `ClaudeChanNames-*.zip`, `DeepSeekChanStoryArt-*.zip`) from
  `Mods/`. Skin Mod Helper falls back to vanilla Madeline. Save files are never touched by the skin.

## Build from source

`mod/`, `mod_names/` and `mod_story/` ship prebuilt; everything below only matters if you change a tool or a sheet.

Use Python 3.11 or newer (the scenarios use `tomllib`) and `zip`. The local offline checks also read the
game's keyboard bindings from `settings.celeste`. For the checks you can run without Celeste and the
extra macOS requirements for playing scenarios, see [Testing](docs/TESTING.md).

```sh
python3 -m venv .venv && .venv/bin/pip install pillow numpy
# 1. copy the vanilla files the tools read into vanilla/ (from your own Celeste install; not in this repo)
tools/fetch_vanilla.sh "<Celeste>"
# 2. rebuild the generated files of mod/ and mod_names/
tools/rebuild_all.sh
# 3. check, then package the three mods into dist/
tools/test_offline.sh
tools/build_release.sh
```

On macOS `<Celeste>` is `~/Library/Application Support/Steam/steamapps/common/Celeste/Celeste.app/Contents/Resources`.

`tools/rebuild_all.sh` runs these groups at the same time (a few minutes; logs in `build/rebuild/`), each in order:

1. DeepSeek-chan and Proxy-chan: `build_skin.py` (the vanilla recolour, the base of every frame),
   `recolor_carry_theo.py`, `build_player_sprites.py` (the redraw), `build_boss_sprites.py`, `build_badeline_sprites.py`,
   `build_player_modes.py`, `build_payphone.py`, `build_payphone_monster.py`;
2. Claude-chan: `build_theo_sprites.py`;
3. GPT-chan and Gemini-chan in game: `build_npc_sprites.py`;
4. portraits and dialogue boxes: `build_portraits.py`, `build_textboxes.py`;
5. the small ones: `build_cast_portraits.py`, `build_mom_silhouette.py`, `build_collectibles.py`, `build_refill.py`,
   `build_names.py`.

`mod_story/` has its own builders, run by hand: `build_story_art.py` and `build_checkpoints.py`. Each script's first
lines give its arguments.

The Nano Banana results it reads are **not in the repository** (`portrait_kit/`, `tools/nano_banana/jobs/`), and neither are the guide sheets they were drawn from (Celeste's own frames). The
prompts and plans are in `docs/*_kit/`; the `make_*_kit.py` scripts rebuild the guide sheets from your `vanilla/`.
Without them, change `mod/` directly and use only steps 1 and 3.

Colours, tail shape, headdress and fins are small tables at the top of [`tools/build_skin.py`](tools/build_skin.py);
hair colours and lengths live in `mod/Graphics/Atlases/Gameplay/DeepSeekChan/*/skinConfig/HairConfig.yaml`.

### Testing

| Layer | Command | Time | What it checks |
|---|---|---|---|
| Offline checks | `tools/test_offline.sh` | ~40 s | paths, frames, canvas sizes, animation ids, hair metadata, dialog keys, Everest packaging (everest.yaml versions and dependencies, no stray files), the release zips; unit tests; a dry run of the in-game scenarios, and that everything the mods ship has one |
| Offline renders | `.venv/bin/python -I tools/render_anims.py` | ~1 min | every animation and portrait next to vanilla, in `build/render/` |
| In game | `tools/test_full.sh` (one scenario with `.venv/bin/python -I tools/ingame_test.py NAME`) | ~30 min | every skin, sprite, portrait and story picture in the real game (`tests/scenarios*.toml`). It starts the game with a save folder of its own, loads rooms, presses keys, takes screenshots, and checks the checkpoint pictures and selfies on them |

On GitHub, `.github/workflows/test.yml` checks branch pushes and pull requests without the game. It checks the three
`everest.yaml` files, the Skin Mod Helper config, dialog files and hair configs, what each package may hold, and the
built zips (`.venv/bin/python -I tools/check_mod.py --no-vanilla` plus the unit tests). The checks that compare frames with Celeste's own
files need your game and run locally. Pushing a tag `v<version>` runs `.github/workflows/release.yml`, which builds the
three zips and puts them on the release page with the CHANGELOG notes.

See [docs/TESTING.md](docs/TESTING.md). To regenerate the README pictures, substitute the
timestamped run folders below. Check the dialogue frames for the right speaker before using them.

```sh
.venv/bin/python -I tools/ingame_test.py readme_run readme_boss readme_ghost readme_proxy ch2_campfire no_backpack ch5_crystal
RUN='build/test/<run>'
.venv/bin/python -I tools/make_readme_media.py \
  run="$RUN/readme_run/run.mp4" boss="$RUN/readme_boss/boss.mp4" ghost="$RUN/readme_ghost/ghost.mp4" \
  proxy-dialogue="$RUN/readme_proxy/proxy.png" crystal="$RUN/ch5_crystal/crystal.png" \
  campfire-claude="$RUN/ch2_campfire/dialogue_1.png" campfire-ds="$RUN/ch2_campfire/dialogue_2.png" \
  no-backpack="$RUN/no_backpack/idle.png"
.venv/bin/python -I tools/make_readme_media.py --galleries
# the v1.6 stills, from a run of each of the other two scenario files
.venv/bin/python -I tools/ingame_test.py --all --install zip --scenarios tests/scenarios_cast.toml
.venv/bin/python -I tools/ingame_test.py --all --install zip --scenarios tests/scenarios_story.toml
CAST='build/test/<cast run>'
STORY='build/test/<story run>'
.venv/bin/python -I tools/make_readme_media.py \
  gpt-granny="$CAST/granny_intro/dialogue_4.png" gemini-oshiro="$CAST/oshiro_lobby/dialogue_8.png" \
  qwen-phone="$CAST/phone_dream/call_9.png" mom-phone="$CAST/phone_mom/call_5.png" \
  payphone-monster="$CAST/phone_monster/m_27.png" complete-gondola="$STORY/complete_4/s9.png" \
  farewell-photo="$STORY/farewell_ending/e50.png"
```

## Repository layout

```
mod/                              ← the main Everest mod (zip this folder's contents)
  everest.yaml                    ← mod id + dependencies (Everest, SkinModHelperPlus)
  SkinModHelperConfig.yaml        ← the skins: DeepSeekChanMaid (+ _NB), ProxyChanOtherself, DeepSeekChanGhost, and one
                                    general skin per replaced character or object (ClaudeChanTheo, GPTChanGranny, …)
  Graphics/Sprites.xml            ← the player skins (each copies vanilla `player`)
  Graphics/DeepSeekChan/xml/      ← Madeline's and Badeline's portraits, Badeline's sprites (NPC and boss), the payphone
  Graphics/ClaudeChan/xml/        ← Theo → Claude-chan: sprites (theo, theo_crystal) and portraits
  Graphics/{GPTChan,GeminiChan,QwenChan,LiangMom,RiceBowl,IronBasin}/xml/  ← the 1.6 general skins
  Graphics/Atlases/Gameplay/<Skin>/          ← in-game frames, one folder per skin
  Graphics/Atlases/Portraits/<Skin>/         ← dialogue portraits
  Graphics/Atlases/Portraits/textbox/<Skin>/ ← themed dialogue boxes
  Dialog/English.txt, Dialog/Simplified Chinese.txt              ← menu names only
mod_names/                        ← the optional ClaudeChanNames mod (generated dialog overrides)
mod_story/                        ← the optional DeepSeekChanStoryArt mod (overrides vanilla atlas paths directly)
tools/                            ← build scripts and helpers (table below)
tests/                            ← unit tests and in-game scenarios (scenarios*.toml)
docs/                             ← README media (readme/), image prompts and plans (*_kit/, *-prompts.md), TESTING.md
.github/workflows/                ← test.yml (branch pushes and pull requests), release.yml (zips on the release page)
```

### Tools

| Script | What it does |
|---|---|
| `fetch_vanilla.sh`, `unpack_atlas.py` | copy the vanilla xml, dialog and frames into `vanilla/`; unpack the game's atlases |
| `rebuild_all.sh` | runs every build step of `mod/` and `mod_names/` |
| `build_skin.py` | recolours Madeline's frames into DeepSeek-chan (palette, tail, headdress, fins) |
| `recolor_carry_theo.py` | draws Theo as Claude-chan in the carry-Theo frames |
| `build_player_sprites.py` | snaps the Nano Banana sheets into DeepSeek-chan's redrawn frames |
| `build_theo_sprites.py` | turns the Nano Banana sheets into Claude-chan's frames and the Chapter 5 crystal |
| `build_badeline_sprites.py` | recolours the redraw into Badeline's frames (`--badeline=px`: Proxy-chan) |
| `build_boss_sprites.py` | builds the Chapter 6 boss from its Nano Banana sheets |
| `build_player_modes.py` | builds Proxy-chan as the player, the replay ghost and `Graphics/Sprites.xml` |
| `build_portraits.py` | builds the dialogue portraits from the generated sheets |
| `build_textboxes.py` | recolours the vanilla dialogue boxes |
| `build_names.py` | writes the `ClaudeChanNames` dialog overrides |
| `build_npc_sprites.py`, `build_cast_portraits.py`, `cast_data.py` | GPT-chan's and Gemini-chan's sprites; the 1.6 cast's portraits |
| `build_collectibles.py`, `build_refill.py` | rice bowls; iron basins |
| `build_payphone.py`, `build_payphone_monster.py` | the Chapter 2 payphone and its dream monster |
| `build_mom_silhouette.py` | Mom's phone portrait as a silhouette |
| `build_story_art.py`, `story_data.py`, `build_checkpoints.py`, `complete_screens.py` | `mod_story/`: chapter-end screens, selfies, Farewell, checkpoints |
| `snap_sheets.py`, `vanilla_effects.py` | shared: turn a Nano Banana sheet back into pixel frames; put back the white effects it loses |
| `build_release.sh` | zips `mod/`, `mod_names/` and `mod_story/` into `dist/` |
| `test_offline.sh`, `check_mod.py` | everything that needs no game: static checks of `mod/`, unit tests, a scenario dry run with the coverage check |
| `test_full.sh` | the test before a release: build, offline checks, every in-game scenario on the zips |
| `render_anims.py` | renders every animation and portrait next to vanilla |
| `ingame_test.py`, `find_art.py` | runs `tests/scenarios*.toml` in the game: settings, launch, rooms, keys, screenshots, video, report; finds the story pictures on the screenshots |
| `make_readme_media.py` | turns recordings into the README GIFs; draws the sprite, hair and portrait galleries |
| `dev_sync.sh` | installs `mod/` as a loose `_dev` folder for faster iteration |
| `image_inventory.py` | lists every image in the git history by kind (for publishing) |
| `celeste_data.py` | shared readers: sprite banks, atlases, the small YAML subset, dialog files, map rooms |
| `find_in_map.py`, `play.py`, `preview.py`, `portrait_mockup.py` | manual testing and preview helpers |
| `make_*_kit.py`, `make_sprite_sheets.py`, `make_cleanup_sheets.py`, `make_chatgpt_messages.py`, `agy_batch.py` | make the image-generation kits in `docs/*_kit/` |

## Credits and license

- **DeepSeek-chan:** maid whale-chan by **ZipZipPipe**, based on the whale-girl OC by **上善无形** (CC BY-NC-SA 4.0).
- **Claude-chan:** the community design by **ZipZipPipe**.
- **Proxy-chan:** the "DeepSeek-chan disguised as Claude-chan" idea from **gangban**'s comics and **以尘动画**.
- **GPT-chan, Gemini-chan, Qwen-chan:** designs by **ZipZipPipe**. The story art also follows the turnaround sheets of
  **iphsiibl** (DeepSeek-chan) and **zengas7** (Claude-chan); Copilot-chan is ZipZipPipe's Microsoft Copilot-chan.
- **Art:** portraits and sprite sheets were generated with AI image tools (ChatGPT, Gemini / Nano Banana) from these
  designs, using vanilla frames as pose guides, then snapped to pixel frames by the tools in this repository.

See [CREDITS.md](CREDITS.md) for links and terms.

- Because the source design is CC BY-NC-SA 4.0, this skin's artwork and configs are released under
  **[CC BY-NC-SA 4.0](LICENSE)**: credit the creators above, **no commercial use**, and share adaptations under the same
  license.
- Base sprite shapes come from Celeste (© Maddy Makes Games); they are not relicensed here, and you need the game to use
  them.
- `tools/` scripts: MIT.

Unofficial, non-commercial fan work; not affiliated with DeepSeek, Anthropic, OpenAI, Google, Alibaba, Maddy Makes Games
or Extremely OK Games.
If you are a rights holder and want something changed or removed, please open an issue.
