"""Static checks for the mod: everything that can be wrong without starting the game.

usage: check_mod.py [--json] [--quiet] [--no-vanilla] [--mod DIR] [--names DIR] [--story DIR]
Needs vanilla/ (tools/fetch_vanilla.sh). Exit code 1 when there is any ERROR.
--no-vanilla: only config, hair, dialog, package and dist (CI, where the game files are not available).

Checks (the rules in TODO.md, made automatic):
  config    everest.yaml / SkinModHelperConfig.yaml parse; Mod names, Character_IDs and xml paths exist;
            OtherSprite xmls use <Sprites> as root and hold no <player…> ids; menu names in English.txt
  sprites   every sprite and portrait: copy targets resolve; same anim ids as vanilla; every anim's frames
            exist in the mod; frame counts and canvas sizes equal vanilla; hair metadata fits the frames
  hair      HairConfig.yaml parses; colours are hex; bangs frames cover the metadata
  textbox   each textbox= exists with vanilla's size; _ask / _mini variants where vanilla has them
  dialog    dialog files parse without duplicate keys; ClaudeChanNames keys exist in vanilla
  package   every mod folder: everest.yaml (semver, unique names, dependency versions met by the sibling
            mods), only the files a mod needs (R-CELESTE.157), no hidden or misplaced files
  dist      dist/ zips are not older than their folders (stale release); everest.yaml at the zip root
  unused    pngs in the mod that no sprite references (typos in path= show up here)
"""
import os, sys, json, re, stat, zipfile, zlib
import xml.etree.ElementTree as ET
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from celeste_data import (ROOT, MOD, VANILLA, GAMEPLAY, PORTRAITS, Atlas, load_bank, resolve,
                          read_yaml, read_dialog, find_dialog)

MOD_NAMES = os.path.join(ROOT, 'mod_names')
MOD_STORY = os.path.join(ROOT, 'mod_story')
SEMVER = re.compile(r'^\d+\.\d+\.\d+$')
# what a texture/dialog mod may ship (docs/RELEASE_REQUIREMENTS.md): the rest stays in the repository
PACKAGE_TOP = {'everest.yaml', 'SkinModHelperConfig.yaml', 'Graphics', 'Dialog'}
PACKAGE_EXT = {'.png', '.xml', '.yaml', '.txt'}
PLAYER_IDS = {'player', 'player_no_backpack', 'player_badeline', 'player_playback'}
msgs = []


def say(level, area, text):
    msgs.append({'level': level, 'area': area, 'text': text})


def rel(p):
    return os.path.relpath(p, ROOT)


_size = {}


def size(p):
    if p not in _size:
        with Image.open(p) as im:
            _size[p] = im.size
    return _size[p]


# ---------------------------------------------------------------- config

def sprite_path(base, value):
    if not isinstance(value, str) or os.path.isabs(value) or '\\' in value or ':' in value or '..' in value.split('/'):
        raise ValueError(f'expected a relative sprite path under {rel(base)}, got {value!r}')
    return os.path.join(base, value)


def check_config():
    ev = read_yaml(os.path.join(MOD, 'everest.yaml'))
    name = ev[0]['Name']
    deps = {d['Name']: d['Version'] for d in ev[0].get('Dependencies') or []}
    for need in ('Everest', 'SkinModHelperPlus'):
        if need not in deps:
            say('ERROR', 'config', f'everest.yaml: missing dependency {need}')
    smh = read_yaml(os.path.join(MOD, 'SkinModHelperConfig.yaml'))
    if not isinstance(smh, list) or not smh or not all(isinstance(s, dict) for s in smh):
        raise ValueError('SkinModHelperConfig.yaml must contain a nonempty list of skins')
    main_root, main_bank = load_bank(os.path.join(MOD, 'Graphics/Sprites.xml'))
    if main_root.tag != 'Sprites':
        say('ERROR', 'config', 'Graphics/Sprites.xml needs a <Sprites> root')
    eng_path = find_dialog(os.path.join(MOD, 'Dialog'), 'English.txt')
    eng = read_dialog(eng_path)[0] if eng_path else {}
    xml_dirs = set()
    for s in smh:
        sn = s.get('SkinName')
        if s.get('Mod') != name:
            say('ERROR', 'config', f'{sn}: Mod "{s.get("Mod")}" is not the everest.yaml name "{name}"')
        cid = s.get('Character_ID')
        if cid and cid not in main_bank:
            say('ERROR', 'config', f'{sn}: Character_ID {cid} has no entry in Graphics/Sprites.xml')
        for k in ('OtherSprite_Path', 'OtherSprite_ExPath'):
            if s.get(k):
                d = sprite_path(os.path.join(MOD, 'Graphics'), s[k])
                if not os.path.isdir(d):
                    say('ERROR', 'config', f'{sn}: {k} {s[k]} -> {rel(d)} does not exist')
                else:
                    xml_dirs.add(s[k])
        if s.get('Player_List') and f'SkinModHelper_Player__{sn}' not in eng:
            say('WARN', 'config', f'{sn}: no menu name SkinModHelper_Player__{sn} in Dialog/English.txt')
        if s.get('General_List') and f'SkinModHelper_ExSprite__{sn}' not in eng:
            say('WARN', 'config', f'{sn}: no menu name SkinModHelper_ExSprite__{sn} in Dialog/English.txt')
    for d in sorted(xml_dirs):
        for f in ('Sprites.xml', 'Portraits.xml'):
            p = os.path.join(MOD, 'Graphics', d, f)
            if not os.path.exists(p):
                continue
            root, bank = load_bank(p)
            if root.tag != 'Sprites':
                say('ERROR', 'config', f'{rel(p)}: root is <{root.tag}>; SMH+ needs <Sprites> (NullReference otherwise)')
            for sid in PLAYER_IDS & set(bank):
                say('ERROR', 'config', f'{rel(p)}: <{sid}> belongs in Graphics/Sprites.xml under a Character_ID')
    return smh, main_bank, sorted(xml_dirs), name


# ---------------------------------------------------------------- sprites

class SpriteChecker:
    def __init__(self, atlas, vatlas, vbank, label):
        self.atlas, self.vatlas, self.vbank, self.label = atlas, vatlas, vbank, label
        self.used = set()
        self.pairs = set()  # (mod sprite folder, vanilla sprite folder) for the unused check

    def check(self, sid, bank, vanilla_id, xml_name, smh_hair=None):
        where = f'{xml_name} <{sid}>'
        try:
            sd = resolve(sid, bank, self.vbank, xml_name)
        except KeyError as e:
            say('ERROR', 'sprites', f'{where}: {e}')
            return None
        vd = resolve(vanilla_id, self.vbank) if vanilla_id in self.vbank else None
        if vd is not None:
            el = self.vbank.get(vanilla_id)
            while el is not None:  # every folder in vanilla's copy chain (player_no_backpack -> player)
                self.pairs.add((sd.path.lower(), (el.get('path') or vd.path).lower()))
                el = self.vbank.get(el.get('copy') or '')
        if vd is None:
            say('INFO', 'sprites', f'{where}: no vanilla sprite "{vanilla_id}" to compare with (new sprite)')
        else:
            miss = sorted(set(vd.anims) - set(sd.anims))
            if miss:
                say('ERROR', 'sprites', f'{where}: anims missing vs vanilla <{vanilla_id}>: {", ".join(miss[:12])}'
                    + (f' (+{len(miss) - 12})' if len(miss) > 12 else ''))
            extra = sorted(set(sd.anims) - set(vd.anims))
            if extra:
                say('INFO', 'sprites', f'{where}: anims not in vanilla: {", ".join(extra[:12])}')
        bad_frames = []
        for aid, a in sorted(sd.anims.items()):
            va = vd.anims[aid] if vd and aid in vd.anims else None
            files = self.atlas.frames(a.key)
            vfiles = self.atlas_v_frames(va.key) if va else []
            if a.frames:
                # Monocle Sprite.GetFrames: listed frames are looked up by number (GetAtlasSubtexturesAt),
                # so gaps such as vanilla granny/creepA 00, 04-08 are fine; only the listed numbers must exist
                idx = sorted(set(a.frames))
                pairs = [(i, self.atlas.at(a.key, i), self.vatlas.at(va.key, i) if va else None) for i in idx]
                for _, f, _ in pairs:
                    if f:
                        self.used.add(f)
                missing = [i for i, f, _ in pairs if f is None]
                if len(missing) == len(idx):
                    vany = va and any(vf for _, _, vf in pairs)
                    say('ERROR' if vany else 'INFO', 'sprites', f'{where} anim {aid}: no frames at {a.key}'
                        + (f' (vanilla has {len(vfiles)})' if vany else ' (vanilla has none either)'))
                    continue
                if missing:
                    say('ERROR', 'sprites', f'{where} anim {aid}: uses frame {missing[-1]} but {a.key}'
                        + f'{missing[-1]:02d} does not exist')
                checked = [(f, vf) for _, f, vf in pairs if f and vf]
            else:
                for f in files:
                    self.used.add(f)
                if not files:
                    if vfiles:
                        say('ERROR', 'sprites', f'{where} anim {aid}: no frames at {a.key}00 (vanilla has {len(vfiles)})')
                    else:
                        say('INFO', 'sprites', f'{where} anim {aid}: no frames at {a.key} (vanilla has none either)')
                    continue
                if vfiles and len(vfiles) != len(files):
                    say('ERROR', 'sprites', f'{where} anim {aid}: {len(files)} frames at {a.key}, vanilla has {len(vfiles)}')
                checked = list(zip(files, vfiles))
            for f, vf in checked:
                if size(f) != size(vf) and not (smh_hair and '/bangs' in a.key.lower()) \
                        and not any(b.startswith(os.path.basename(f) + ' ') for b in bad_frames):
                    bad_frames.append(f'{os.path.basename(f)} {size(f)} vs {size(vf)}')
        if bad_frames:
            # gameplay frames must keep vanilla canvases (origins, hitboxes); portraits are centred art.
            # A <Center/> sprite has no fixed origin, so a canvas a few pixels off only shifts it by half that.
            centred = sd.origin == ('justify', 0.5, 0.5)
            say('ERROR' if self.label == 'Gameplay' and not centred else 'WARN', 'sprites',
                f'{where}: {len(bad_frames)} frames differ from vanilla canvas size'
                + (' (centred sprite)' if centred and self.label == 'Gameplay' else '') + ', e.g. ' + '; '.join(bad_frames[:4]))
        self.check_hair(sd, where, smh_hair)
        return sd

    def atlas_v_frames(self, key):
        return self.vatlas.frames(key)

    def check_hair(self, sd, where, smh_hair):
        if not sd.hair:
            return
        maxbang = -1
        for key, vals in sd.hair.items():
            n = len(self.atlas.frames(key))
            if n and len(vals) < n and not sd.hair_src.get(key, '').startswith('copy:'):
                # too few entries leaves frames hairless (vanilla's own metadata is not our concern)
                say('WARN', 'hair', f'{where}: hair metadata for {key} has {len(vals)} entries, {n} frames')
            for v in vals:
                if v:
                    maxbang = max(maxbang, v[2])
        bangs = self.atlas.frames(sd.path + 'bangs')
        hair = self.atlas.get(sd.path + 'hair00')
        for f in bangs + ([hair] if hair else []):
            self.used.add(f)
        if maxbang >= 0 and len(bangs) <= maxbang:
            say('ERROR', 'hair', f'{where}: metadata uses bangs frame {maxbang}, {sd.path}bangs has {len(bangs)}')
        if maxbang >= 0 and not hair:
            say('ERROR', 'hair', f'{where}: no {sd.path}hair00')


def check_hairconfig(path):
    try:
        y = read_yaml(path) or {}
    except Exception as e:  # noqa: BLE001 - report any parse failure
        say('ERROR', 'hair', f'{rel(path)}: does not parse ({e})')
        return None
    seen = set()
    if not isinstance(y, dict):
        raise ValueError(f'{rel(path)}: expected a hair configuration mapping')
    for h in y.get('HairAttrWithDashes') or []:
        if not isinstance(h, dict) or not all(isinstance(s, dict) for s in h.get('SegmentAttrs') or []):
            raise ValueError(f'{rel(path)}: invalid hair attributes')
        d = h.get('Dashes')
        if d in seen:
            say('ERROR', 'hair', f'{rel(path)}: Dashes {d} listed twice')
        seen.add(d)
        cols = [h.get('Color')] + [s.get('Color') for s in h.get('SegmentAttrs') or []]
        for c in cols:
            if c is not None and not re.fullmatch(r'[0-9A-Fa-f]{6}', str(c)):
                say('ERROR', 'hair', f'{rel(path)}: Dashes {d}: colour "{c}" is not RRGGBB')
        if not isinstance(h.get('Length', 4), int) or not 1 <= h.get('Length', 4) <= 20:
            say('WARN', 'hair', f'{rel(path)}: Dashes {d}: odd Length {h.get("Length")}')
    if y.get('BangsOrigin') and not re.fullmatch(r'\s*-?\d+\s*,\s*-?\d+\s*', str(y['BangsOrigin'])):
        say('ERROR', 'hair', f'{rel(path)}: BangsOrigin "{y["BangsOrigin"]}" is not "x, y"')
    elif y.get('BangsOrigin'):
        bx, by = (int(v) for v in str(y['BangsOrigin']).split(','))
        bangs = os.path.join(os.path.dirname(os.path.dirname(path)), 'bangs00.png')
        if os.path.exists(bangs):
            w, h = size(bangs)
            if not (0 <= bx < w and 0 <= by < h):
                say('WARN', 'hair', f'{rel(path)}: BangsOrigin {bx},{by} lies outside bangs00.png ({w}x{h})')
    checked_hair.add(os.path.abspath(path))
    return y


checked_hair = set()


def check_all_hairconfigs():
    """Every skinConfig/HairConfig.yaml, also those of OtherSprite sprites (Proxy-chan's badeline)."""
    for dp, _, fn in os.walk(os.path.join(MOD, GAMEPLAY)):
        if os.path.basename(dp) == 'skinConfig' and 'HairConfig.yaml' in fn:
            p = os.path.join(dp, 'HairConfig.yaml')
            if os.path.abspath(p) not in checked_hair:
                check_hairconfig(p)


# ---------------------------------------------------------------- textboxes

def check_textboxes(sd, vd, patlas, vpatlas, where):
    tb = sd.attrs.get('textbox')
    if not tb:
        return
    f = patlas.get('textbox/' + tb)
    if not f:
        say('ERROR', 'textbox', f'{where}: textbox "{tb}" -> textbox/{tb}.png not found')
        return
    patlas_used.add(f)
    vtb = vd.attrs.get('textbox') if vd else None
    if not vtb:
        return
    vf = vpatlas.get('textbox/' + vtb)
    if vf and size(f) != size(vf):
        say('ERROR', 'textbox', f'{where}: textbox/{tb} is {size(f)}, vanilla textbox/{vtb} is {size(vf)}')
    for suf in ('_ask', '_mini'):
        vv = vpatlas.get(f'textbox/{vtb}{suf}')
        mv = patlas.get(f'textbox/{tb}{suf}')
        if mv:
            patlas_used.add(mv)
        if vv and not mv:
            say('WARN', 'textbox', f'{where}: vanilla has textbox/{vtb}{suf}, the mod has no textbox/{tb}{suf}')
        if vv and mv and size(vv) != size(mv):
            say('ERROR', 'textbox', f'{where}: textbox/{tb}{suf} is {size(mv)}, vanilla is {size(vv)}')


patlas_used = set()


# ---------------------------------------------------------------- dialog, dist, unused

def check_dialog():
    for folder, vanilla_keys in ((os.path.join(MOD, 'Dialog'), False), (os.path.join(MOD_NAMES, 'Dialog'), True)):
        if not os.path.isdir(folder):
            continue
        for f in sorted(os.listdir(folder)):
            if not f.endswith('.txt'):
                continue
            p = os.path.join(folder, f)
            keys, dups = read_dialog(p)
            for k, n in dups:
                if vanilla_keys:
                    continue  # ClaudeChanNames re-ships blocks on purpose (Celeste expands {+KEY} while parsing)
                say('ERROR', 'dialog', f'{rel(p)}:{n}: key {k} defined twice')
            if not keys:
                say('ERROR', 'dialog', f'{rel(p)}: no KEY= lines')
            if vanilla_keys and os.path.isdir(os.path.join(VANILLA, 'dialog')):
                vp = find_dialog(os.path.join(VANILLA, 'dialog'), f)
                if not vp:
                    say('WARN', 'dialog', f'{rel(p)}: no vanilla dialog file "{f}" (language name typo?)')
                    continue
                vk = read_dialog(vp)[0]
                new = [k for k in keys if k not in vk and not k.startswith('modname_')]
                if new:
                    say('WARN', 'dialog', f'{rel(p)}: keys not in vanilla (override does nothing): {", ".join(new[:8])}')
    # the skin's own menu text: every translation key must exist in English (Everest's fallback)
    d = os.path.join(MOD, 'Dialog')
    en = find_dialog(d, 'English.txt') if os.path.isdir(d) else None
    if en:
        ek = read_dialog(en)[0]
        for f in sorted(os.listdir(d)):
            p = os.path.join(d, f)
            if f.endswith('.txt') and p != en:
                extra = [k for k in read_dialog(p)[0] if k not in ek]
                if extra:
                    say('WARN', 'dialog', f'{rel(p)}: keys missing from English.txt: {", ".join(extra[:8])}')
                missing = [k for k in ek if k not in read_dialog(p)[0]]
                if missing:
                    say('INFO', 'dialog', f'{rel(p)}: falls back to English for {", ".join(missing[:8])}')


def check_backpack_variants():
    """DeepSeek-chan has no backpack: her `player` and `player_NB` frames should be the same picture."""
    g = os.path.join(MOD, GAMEPLAY, 'DeepSeekChan')
    a, b = os.path.join(g, 'player'), os.path.join(g, 'player_NB')
    if not (os.path.isdir(a) and os.path.isdir(b)):
        return
    diff = []
    for root, _, files in os.walk(a):
        for f in files:
            if not f.endswith('.png'):
                continue
            pa = os.path.join(root, f)
            pb = os.path.join(b, os.path.relpath(pa, a))
            if os.path.exists(pb):
                ia, ib = Image.open(pa).convert('RGBA'), Image.open(pb).convert('RGBA')
                if ia.size != ib.size or ia.tobytes() != ib.tobytes():
                    diff.append(os.path.relpath(pa, a))
    if diff:
        say('WARN', 'sprites', f'player and player_NB differ in {len(diff)} frames (e.g. {", ".join(sorted(diff)[:5])})')


def mod_dirs():
    return MOD, MOD_NAMES, MOD_STORY


def check_package():
    """Everest's packaging rules for each mod folder (docs/RELEASE_REQUIREMENTS.md §1)."""
    mods = {}
    for d in mod_dirs():
        where = rel(os.path.join(d, 'everest.yaml'))
        if os.path.islink(d) or os.path.islink(os.path.join(d, 'everest.yaml')) or not os.path.isfile(os.path.join(d, 'everest.yaml')):
            say('ERROR', 'package', f'{where}: expected a regular manifest in a local mod directory')
            continue
        try:
            ev = read_yaml(os.path.join(d, 'everest.yaml'))
        except Exception as e:  # noqa: BLE001 - any parse error is the finding
            say('ERROR', 'package', f'{where}: does not parse ({e})')
            continue
        if not isinstance(ev, list) or len(ev) != 1 or not isinstance(ev[0], dict):
            say('ERROR', 'package', f'{where}: must be a list with one entry (one mod per zip, no DLL)')
            continue
        e = ev[0]
        name, ver = str(e.get('Name') or ''), str(e.get('Version') or '')
        if not re.match(r'^[A-Za-z0-9_]+$', name):
            say('ERROR', 'package', f'{where}: Name "{name}" must be letters, digits or _')
        if not SEMVER.match(ver):
            say('ERROR', 'package', f'{where}: Version "{ver}" is not MAJOR.MINOR.PATCH')
        if e.get('DLL'):
            say('ERROR', 'package', f'{where}: DLL set, but these mods have no code')
        if name in mods:
            say('ERROR', 'package', f'{where}: Name "{name}" also used by {rel(mods[name][0])}')
        deps = e.get('Dependencies') or []
        if not isinstance(deps, list) or not all(isinstance(x, dict) and isinstance(x.get('Name'), str)
                                                 and x['Name'] for x in deps):
            say('ERROR', 'package', f'{where}: Dependencies must list named mods')
            continue
        if not any(x.get('Name') == 'Everest' for x in deps):
            say('ERROR', 'package', f'{where}: no Everest dependency')
        for x in deps:
            if not SEMVER.match(str(x.get('Version') or '')):
                say('ERROR', 'package', f'{where}: dependency {x.get("Name")} version "{x.get("Version")}" is not semver')
        mods[name] = (d, ver, deps)
        # only what the mod needs; nothing hidden
        for f in sorted(os.listdir(d)):
            if f == '.DS_Store':
                continue      # build_release.sh leaves it out
            if f not in PACKAGE_TOP:
                say('ERROR', 'package', f'{rel(os.path.join(d, f))}: not part of a mod (allowed at the root: '
                    f'{", ".join(sorted(PACKAGE_TOP))})')
        odd = []
        for dp, dn, fn in os.walk(d):
            odd += [os.path.join(dp, x) for x in dn if x.startswith('.') or os.path.islink(os.path.join(dp, x))]
            dn[:] = [x for x in dn if not x.startswith('.')]
            for f in fn:
                p = os.path.join(dp, f)
                if os.path.islink(p) or not os.path.isfile(p):
                    odd.append(p)
                    continue
                if f == '.DS_Store':
                    continue
                if f.startswith('.') or os.path.splitext(f)[1].lower() not in PACKAGE_EXT:
                    odd.append(os.path.join(dp, f))
        if odd:
            say('ERROR', 'package', f'{len(odd)} files a mod does not need in {rel(d)}/, e.g. '
                + ', '.join(rel(p) for p in odd[:3]))
    # dependencies between the mods of this repository: same MAJOR, installed >= required (Everest's rule)
    for name, (d, _, deps) in mods.items():
        for x in deps:
            if (x['Name'] not in mods or not SEMVER.fullmatch(mods[x['Name']][1])
                    or not SEMVER.fullmatch(str(x.get('Version') or ''))):
                continue
            have = [int(n) for n in mods[x['Name']][1].split('.')]
            need = [int(n) for n in str(x['Version']).split('.')]
            if have[0] != need[0] or have < need:
                say('ERROR', 'package', f'{name} needs {x["Name"]} {x["Version"]}, the repository has '
                    f'{mods[x["Name"]][1]}: Everest will not load it')


def archive_files(zf):
    names, seen = {}, set()
    for item in zf.infolist():
        name = item.filename.removesuffix('/')
        if ('\\' in name or ':' in name or stat.S_ISLNK(item.external_attr >> 16) or
                any(not p or p.startswith('.') or p.lower() == '__macosx' for p in name.split('/'))):
            raise ValueError(f'unsafe archive entry {name!r}')
        if name.casefold() in seen:
            raise ValueError(f'duplicate archive entry {name!r}')
        seen.add(name.casefold())
        if not item.is_dir():
            names[name] = item
    bad = zf.testzip()
    if bad is not None:
        raise ValueError(f'bad checksum or header for {bad!r}')
    return names


def check_dist():
    for d in mod_dirs():
        ev = read_yaml(os.path.join(d, 'everest.yaml'))[0]
        z = os.path.join(ROOT, 'dist', f'{ev["Name"]}-{ev["Version"]}.zip')
        if not os.path.exists(z):
            say('INFO', 'dist', f'{rel(z)} not built yet (tools/build_release.sh)')
            continue
        try:
            with zipfile.ZipFile(z) as zf:
                names = archive_files(zf)
        except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, zlib.error, EOFError) as e:
            say('ERROR', 'dist', f'{rel(z)}: {e}')
            continue
        if 'everest.yaml' not in names:
            say('ERROR', 'dist', f'{rel(z)}: everest.yaml is not at the zip root')
        files = {}
        for dp, _, fn in os.walk(d):
            for f in fn:
                if f != '.DS_Store':
                    files[os.path.relpath(os.path.join(dp, f), d).replace(os.sep, '/')] = os.path.join(dp, f)
        diff = sorted(set(files) ^ set(names))
        def crc(p):
            with open(p, 'rb') as fh:
                return zlib.crc32(fh.read()) & 0xffffffff
        changed = [n for n in set(files) & set(names)
                   if os.path.getsize(files[n]) != names[n].file_size or crc(files[n]) != names[n].CRC]
        if diff or changed:
            say('WARN', 'dist', f'{rel(z)} is stale: {len(diff)} files added/removed, {len(changed)} changed '
                f'(e.g. {", ".join((diff + changed)[:3])}); run tools/build_release.sh')


def check_unused(used, checkers):
    """pngs no sprite anim references. A png that replaces a vanilla texture of the same name is fine:
    the game code loads some directly (deadside, pedestal, …) and SMH+ redirects them to the skin."""
    unused = []
    for r, ck in ((os.path.join(MOD, GAMEPLAY), checkers[0]), (os.path.join(MOD, PORTRAITS), checkers[1])):
        for dp, _, fn in os.walk(r):
            for f in fn:
                p = os.path.join(dp, f)
                if not f.lower().endswith('.png') or p in used:
                    continue
                key = os.path.relpath(p, r)[:-4].replace(os.sep, '/').lower()
                if any(key.startswith(m) and ck.vatlas.get(v + key[len(m):]) for m, v in ck.pairs):
                    continue
                unused.append(rel(p))
    if unused:
        say('WARN', 'unused', f'{len(unused)} pngs not used by any sprite, e.g. {", ".join(sorted(unused)[:5])}')


# ---------------------------------------------------------------- main

def main(argv=None):
    global MOD, MOD_NAMES, MOD_STORY
    saved = MOD, MOD_NAMES, MOD_STORY
    argv = sys.argv[1:] if argv is None else argv
    try:
        return run(argv)
    except (OSError, ET.ParseError, ValueError, TypeError, KeyError) as e:
        say('ERROR', 'config', f'invalid mod input: {e}')
        return report('--json' in argv, '--quiet' in argv)
    finally:
        MOD, MOD_NAMES, MOD_STORY = saved   # --mod / --names / --story only for this call (the tests run several)


def run(argv):
    global MOD, MOD_NAMES, MOD_STORY
    msgs.clear(); patlas_used.clear(); checked_hair.clear(); _size.clear()
    as_json = '--json' in argv
    quiet = '--quiet' in argv
    dirs = {}
    args = iter(argv)
    for arg in args:
        if arg in ('--json', '--quiet', '--no-vanilla'):
            continue
        if arg not in ('--mod', '--names', '--story'):
            raise ValueError(f'unknown option: {arg}')
        if arg in dirs:
            raise ValueError(f'duplicate option: {arg}')
        path = next(args, None)
        if not path or str(path).startswith('--'):
            raise ValueError(f'{arg} needs a directory')
        dirs[arg] = os.path.abspath(path)
    MOD = dirs.get('--mod', MOD)
    MOD_NAMES = dirs.get('--names', MOD_NAMES)
    MOD_STORY = dirs.get('--story', MOD_STORY)
    check_package()
    if any(m['level'] == 'ERROR' for m in msgs):
        return report(as_json, quiet)
    if '--no-vanilla' in argv:
        check_config()
        check_all_hairconfigs()
        check_dialog()
        check_dist()
        return report(as_json, quiet, 'no vanilla: config, hair, dialog, package and dist only')
    if not os.path.exists(os.path.join(VANILLA, 'Sprites.xml')) or not os.path.exists(os.path.join(VANILLA, 'Portraits.xml')):
        print('vanilla/Sprites.xml or vanilla/Portraits.xml missing: run tools/fetch_vanilla.sh first')
        return 2
    smh, main_bank, xml_dirs, _ = check_config()
    _, vsprites = load_bank(os.path.join(VANILLA, 'Sprites.xml'))
    _, vportraits = load_bank(os.path.join(VANILLA, 'Portraits.xml'))
    gatlas = Atlas(os.path.join(MOD, GAMEPLAY), VANILLA)
    patlas = Atlas(os.path.join(MOD, PORTRAITS), os.path.join(VANILLA, 'portraits'))
    vpatlas = Atlas(os.path.join(VANILLA, 'portraits'))
    gc = SpriteChecker(gatlas, Atlas(VANILLA), vsprites, 'Gameplay')
    pc = SpriteChecker(patlas, vpatlas, vportraits, 'Portraits')

    # player skins: Character_ID entries copy a vanilla <player…> sprite
    for s in smh:
        cid = s.get('Character_ID')
        if not cid or cid not in main_bank:
            continue
        el = main_bank[cid]
        vid = el.get('copy') or cid
        # Everest resolves copy= one level only, so a skin based on player_no_backpack / player_badeline
        # copies `player` and repeats that element's own anims inline (tools/build_player_modes.py):
        # compare it with the vanilla sprite whose anims it repeats.
        own = sorted(c.get('id') for c in el if c.get('id'))
        for vname, vel in vsprites.items():
            if own and vel.get('copy') == vid and sorted(c.get('id') for c in vel if c.get('id')) == own:
                vid = vname
                break
        sd = resolve(cid, main_bank, vsprites)
        hc_path = os.path.join(sprite_path(os.path.join(MOD, GAMEPLAY), sd.path), 'skinConfig', 'HairConfig.yaml')
        hc = check_hairconfig(hc_path) if os.path.exists(hc_path) else None
        if hc is None and sd.hair:
            say('INFO', 'hair', f'<{cid}>: no skinConfig/HairConfig.yaml (vanilla hair colours)')
        gc.check(cid, main_bank, vid, 'Graphics/Sprites.xml', smh_hair=bool(hc and hc.get('BangsOrigin')))

    # OtherSprite xmls: sprite ids replace the vanilla ones with the same id
    for d in xml_dirs:
        for f, checker, vbank in (('Sprites.xml', gc, vsprites), ('Portraits.xml', pc, vportraits)):
            p = os.path.join(MOD, 'Graphics', d, f)
            if not os.path.exists(p):
                continue
            _, bank = load_bank(p)
            for sid in bank:
                name = f'{d}/{f}'
                sd = checker.check(sid, bank, sid, name)
                if sd and f == 'Portraits.xml':
                    vd = resolve(sid, vbank) if sid in vbank else None
                    check_textboxes(sd, vd, patlas, vpatlas, f'{name} <{sid}>')

    check_all_hairconfigs()
    check_dialog()
    check_backpack_variants()
    check_dist()
    check_unused(gc.used | pc.used | patlas_used, (gc, pc))
    return report(as_json, quiet)


def report(as_json, quiet, note=''):
    errors = sum(m['level'] == 'ERROR' for m in msgs)
    warns = sum(m['level'] == 'WARN' for m in msgs)
    if as_json:
        print(json.dumps({'errors': errors, 'warnings': warns, 'messages': msgs}, indent=1, ensure_ascii=False))
    else:
        for m in msgs:
            if quiet and m['level'] == 'INFO':
                continue
            print(f'{m["level"]:5} [{m["area"]}] {m["text"]}')
        print(f'\n{errors} errors, {warns} warnings' + ('' if errors else ' — OK') + (f' ({note})' if note else ''))
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
