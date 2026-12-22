"""Run in-game test scenarios end to end: settings -> launch -> rooms -> inputs -> screenshots -> restore.

usage:
  ingame_test.py --list                         list scenarios (tests/scenarios.toml)
  ingame_test.py --dry-run [NAME ...]           check scenarios, rooms and key bindings; touches nothing
  ingame_test.py [NAME ...] | --all             run them (the game must be closed)
      --install zip|sync|none                   install the build first (default none: test what is installed)
      --update-golden                           accept this run's screenshots as the new references
      --keep-open                               leave the game running; restore later with --restore
      --player-skin NAME                        select this player skin instead of [setup]'s for the run
      --silhouette-skin NAME                    select this Silhouette skin instead of [setup]'s (Default = vanilla ghost)
      --general-skins A,B                       turn on these general skins instead of [setup]'s ('' = none)
      --scenarios FILE                          read scenarios from FILE instead of tests/scenarios.toml
      --no-launch                               do not start the game: wait up to 10 min for you to start it
                                                (when Steam is offline and asks "Play anyway")
  ingame_test.py --restore build/test/<run>     put settings back after --keep-open or a crash

What a run does (docs/TESTING.md has the manual version):
  1. backs up the settings it changes and every save slot file into build/test/<run>/backup/
  2. turns on Everest debug mode (DebugRC) and selects the skins named in [setup]
  3. starts Celeste, waits for DebugRC, then for each scenario: loads the room with the console
     `load` command (a debug save: save slots are not used), optionally moves the player with /tp,
     presses keys from your own bindings (settings.celeste), and screenshots the game window
  4. compares each screenshot with tests/golden/<scenario>/<shot>.png when one exists
  5. quits the game, restores the settings, checks that no save slot changed (restores it if one did),
     scans log.txt for errors, and writes build/test/<run>/report.md and summary.png
Needs: Accessibility + Screen Recording permission for the terminal (key events, window capture).
"""
import os, sys, re, time, json, shutil, hashlib, subprocess, tomllib, urllib.request, urllib.parse
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from celeste_data import ROOT, MOD, read_yaml, read_map  # noqa: E402
MOD_NAMES = os.path.join(ROOT, 'mod_names')
MOD_STORY = os.path.join(ROOT, 'mod_story')
OUR_MODS = ('DeepSeekChanMaidSkin', 'ClaudeChanNames', 'DeepSeekChanStoryArt')

RES = os.environ.get('CELESTE', os.path.expanduser(
    '~/Library/Application Support/Steam/steamapps/common/Celeste/Celeste.app/Contents/Resources'))
APPID = os.path.join(RES, 'steam_appid.txt')
APP = os.path.normpath(os.path.join(RES, '..', '..'))
SAVES = os.environ.get('CELESTE_SAVES', os.path.expanduser('~/Library/Application Support/Celeste/Saves'))
MODS = os.path.join(RES, 'Mods')
SCENARIOS = os.path.join(ROOT, 'tests', 'scenarios.toml')
GOLDEN = os.path.join(ROOT, 'tests', 'golden')
PROC = 'Resources/Celeste$'
SLOT_RE = re.compile(r'^(\d+)(-.*)?\.celeste$')
CHANGED_SETTINGS = ('modsettings-Everest.celeste', 'modsettings-SkinModHelperPlus.celeste')
AREA_ID = {'0-Intro': 0, '1-ForsakenCity': 1, '2-OldSite': 2, '3-CelestialResort': 3, '4-GoldenRidge': 4,
           '5-MirrorTemple': 5, '6-Reflection': 6, '7-Summit': 7, '8-Epilogue': 8, '9-Core': 9, 'LostLevels': 10}
SIDE_CMD = {'A': 'load', 'B': 'hard', 'C': 'rmx2'}
MAP_SUFFIX = {'A': '', 'B': 'H', 'C': 'X'}

# XNA Keys names (as in settings.celeste) -> macOS virtual key codes
MAC_KEYS = {
    'A': 0, 'S': 1, 'D': 2, 'F': 3, 'H': 4, 'G': 5, 'Z': 6, 'X': 7, 'C': 8, 'V': 9, 'B': 11, 'Q': 12, 'W': 13,
    'E': 14, 'R': 15, 'Y': 16, 'T': 17, 'O': 31, 'U': 32, 'I': 34, 'P': 35, 'L': 37, 'J': 38, 'K': 40,
    'N': 45, 'M': 46,
    'D1': 18, 'D2': 19, 'D3': 20, 'D4': 21, 'D6': 22, 'D5': 23, 'D9': 25, 'D7': 26, 'D8': 28, 'D0': 29,
    'OemPlus': 24, 'OemMinus': 27, 'OemCloseBrackets': 30, 'OemOpenBrackets': 33, 'OemQuotes': 39,
    'OemSemicolon': 41, 'OemPipe': 42, 'OemComma': 43, 'OemQuestion': 44, 'OemPeriod': 47, 'OemTilde': 50,
    'Enter': 36, 'Tab': 48, 'Space': 49, 'Back': 51, 'Escape': 53, 'LeftWindows': 55, 'LeftShift': 56,
    'LeftAlt': 58, 'LeftControl': 59, 'RightShift': 60, 'RightAlt': 61, 'RightControl': 62,
    'Home': 115, 'Delete': 117, 'End': 119, 'Left': 123, 'Right': 124, 'Down': 125, 'Up': 126}


def read(p):
    with open(p, encoding='utf-8-sig', errors='replace') as f:
        return f.read()


def write(p, s):
    with open(p, 'w', encoding='utf-8') as f:
        f.write(s)


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


# ---------------------------------------------------------------- scenarios and bindings

def load_scenarios(path=None):
    with open(path or SCENARIOS, 'rb') as f:
        data = tomllib.load(f)
    return data.get('setup', {}), data.get('scenario', [])


def read_bindings():
    """{action: [XNA key names]} from settings.celeste (Jump, Dash, Talk, Confirm, Left, …)."""
    p = os.path.join(SAVES, 'settings.celeste')
    out = {}
    if not os.path.exists(p):
        return out
    import xml.etree.ElementTree as ET
    root = ET.parse(p).getroot()
    for el in root:
        kb = el.find('Keyboard')
        if kb is not None:
            keys = [k.text for k in kb.findall('Keys') if k.text]
            if keys:
                out[el.tag] = keys
    return out


def key_codes(spec, bindings):
    """'Up+Dash' -> mac key codes; each part is a binding name or key:<XNA name>."""
    codes = []
    for part in spec.split('+'):
        name = part[4:] if part.startswith('key:') else None
        if name is None:
            keys = bindings.get(part)
            if not keys:
                raise ValueError(f'no keyboard binding for "{part}" in settings.celeste')
            name = keys[0]
        if name not in MAC_KEYS:
            raise ValueError(f'key "{name}" ({part}) has no macOS key code in MAC_KEYS')
        codes.append(MAC_KEYS[name])
    return codes


def validate(scen, bindings):
    """Problems with one scenario: unknown area, missing room, bad steps, unbound keys."""
    errs = []
    sid = scen.get('area', '')
    side = scen.get('side', 'A')
    short = sid.split('/', 1)[-1]
    if short not in AREA_ID:
        errs.append(f'unknown area "{sid}" (vanilla maps only: {", ".join(AREA_ID)})')
    elif side not in SIDE_CMD:
        errs.append(f'side must be A, B or C, not "{side}"')
    else:
        mp = os.path.join(RES, 'Content', 'Maps', short.split('-')[0] + MAP_SUFFIX[side] + '-' + short.split('-', 1)[1] + '.bin'
                          if '-' in short else short + '.bin')
        if scen.get('level') and os.path.exists(mp) and scen['level'] not in read_map(mp):
            errs.append(f'room "{scen["level"]}" is not in {os.path.basename(mp)}')
    for st in scen.get('steps', []):
        verb, *args = st.split()
        try:
            if verb == 'wait':
                float(args[0])
            elif verb in ('down', 'up'):
                if len(args) != 1:
                    raise ValueError(f'{verb} ACTION[+ACTION]')
                key_codes(args[0], bindings)
            elif verb == 'press':
                key_codes(args[0], bindings)
                if len(args) > 1:
                    float(args[1])
            elif verb == 'shot':
                if len(args) != 1 or not re.fullmatch(r'[\w-]+', args[0]):
                    raise ValueError('shot needs a name of letters, digits, _ or -')
            elif verb == 'record':
                if len(args) != 2 or not re.fullmatch(r'[\w-]+', args[0]):
                    raise ValueError('record NAME SECONDS')
                float(args[1])
            elif verb == 'tp':
                if len(args) not in (1, 3):
                    raise ValueError('tp LEVEL [x y]')
            elif verb == 'console':
                # these leave the level for the title screen, where the next key press opens the file
                # select with save slot 1 highlighted: a Confirm there would load the player's own save
                if args and args[0].lower() in ('overworld', 'mainmenu', 'titlescreen', 'returntomap'):
                    raise ValueError(f'console {args[0]} leads to the file select (save slot 1): not allowed')
            elif verb != 'respawn':
                raise ValueError(f'unknown step "{verb}"')
        except (ValueError, IndexError) as e:
            errs.append(f'step "{st}": {e}')
    return errs


# ---------------------------------------------------------------- game process and DebugRC

def game_pid():
    # newest: with steam_appid.txt the first process starts a second one, which owns the window
    r = subprocess.run(['pgrep', '-n', '-f', PROC], capture_output=True, text=True)
    return int(r.stdout.split()[0]) if r.stdout.strip() else None


def debug_port():
    p = os.path.join(SAVES, 'modsettings-Everest.celeste')
    m = re.search(r'^DebugRCPort:\s*(\d+)', read(p), re.M) if os.path.exists(p) else None
    return int(m.group(1)) if m else 32270


def rc(port, path, **q):
    url = f'http://localhost:{port}/{path}' + ('?' + urllib.parse.urlencode(q) if q else '')
    with urllib.request.urlopen(url, timeout=10) as r:
        return r.read().decode('utf-8', 'replace')


def wait_rc(port, timeout=180):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            rc(port, '')
            return True
        except OSError:
            time.sleep(2)
    return False


def focus(pid, port):
    pid = game_pid() or pid
    try:
        rc(port, 'focus')
    except OSError:
        pass
    subprocess.run(['osascript', '-e', f'tell application "System Events" to set frontmost of '
                    f'(first process whose unix id is {pid}) to true'], capture_output=True)
    time.sleep(0.4)


def front_pid():
    from AppKit import NSWorkspace
    app = NSWorkspace.sharedWorkspace().frontmostApplication()
    return app.processIdentifier() if app else None


def key_event(codes, down):
    import Quartz
    if front_pid() != game_pid():   # keys go to the frontmost app: never type into someone else's window
        raise RuntimeError('Celeste is not the frontmost app; key presses skipped')
    for c in (codes if down else reversed(codes)):
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, Quartz.CGEventCreateKeyboardEvent(None, c, down))
        time.sleep(0.01)


def press(codes, hold):
    import Quartz
    if front_pid() != game_pid():   # keys go to the frontmost app: never type into someone else's window
        raise RuntimeError('Celeste is not the frontmost app; key presses skipped')
    for c in codes:
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, Quartz.CGEventCreateKeyboardEvent(None, c, True))
        time.sleep(0.01)
    time.sleep(hold)
    for c in reversed(codes):
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, Quartz.CGEventCreateKeyboardEvent(None, c, False))
    time.sleep(0.05)


def window_id(pid):
    import Quartz
    best = None
    for w in Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionAll, Quartz.kCGNullWindowID):   # any Space
        if w.get('kCGWindowOwnerPID') == pid and w.get('kCGWindowLayer') == 0:
            b = w['kCGWindowBounds']
            area = b['Width'] * b['Height']
            if not best or area > best[0]:
                best = (area, w['kCGWindowNumber'])
    return best[1] if best else None


def window_bounds(pid):
    """(x, y, w, h) in screen points of the game window's content (below the title bar)."""
    import Quartz
    best = None
    for w in Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionOnScreenOnly, Quartz.kCGNullWindowID):
        if w.get('kCGWindowOwnerPID') == pid and w.get('kCGWindowLayer') == 0:
            b = w['kCGWindowBounds']
            if not best or b['Width'] * b['Height'] > best[2] * best[3]:
                best = (b['X'], b['Y'], b['Width'], b['Height'])
    if not best:
        return None
    x, y, w, h = best
    title = h - round(w * 9 / 16)   # the game draws 16:9; the rest is the title bar
    return x, y + title, w, h - title


def record(pid, path, secs):
    """Screen video of the game window for SECS seconds, in the background (ffmpeg, avfoundation).
    It films the screen, so anything on top of the window (overlays, notifications) is filmed too."""
    from AppKit import NSScreen
    b = window_bounds(game_pid() or pid)
    if b is None:
        raise RuntimeError('no on-screen Celeste window to record')
    s = int(NSScreen.mainScreen().backingScaleFactor())
    x, y, w, h = (round(v * s) for v in b)
    return subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'avfoundation', '-capture_cursor', '0',
                             '-framerate', '60', '-i', 'Capture screen 0:none', '-t', str(secs),
                             '-vf', f'crop={w - w % 2}:{h - h % 2}:{x}:{y}', '-c:v', 'libx264', '-crf', '12',
                             '-pix_fmt', 'yuv420p', path], stdin=subprocess.DEVNULL)


def screenshot(pid, path, crop=None):
    wid = window_id(game_pid() or pid)   # the first process can relaunch itself: always ask for the live one
    if wid is None:
        raise RuntimeError('no Celeste window to capture')
    subprocess.run(['screencapture', '-x', '-o', f'-l{wid}', path], check=True)
    if crop:  # fractions of the window: [x, y, w, h]
        from PIL import Image
        im = Image.open(path)
        W, H = im.size
        x, y, w, h = crop
        im.crop((round(x * W), round(y * H), round((x + w) * W), round((y + h) * H))).save(path)


def quit_game(pid, port=None):
    """Close the game. First the console `exit` command (Engine.Exit on the game's own thread, a clean
    shutdown); a signal is only the fallback: on SIGTERM Celeste tears SDL down off the main thread,
    AppKit aborts, and macOS shows a "quit unexpectedly" dialog that someone has to click away."""
    if not pid:
        return
    if port:
        try:
            rc(port, 'console', command='exit')
        except Exception:  # noqa: BLE001 - the game may close before it answers
            pass
        for _ in range(40):
            if not game_pid():
                return
            time.sleep(0.5)
        log('console exit did not close the game; sending SIGTERM')
    subprocess.run(['kill', '-TERM', str(pid)])
    for _ in range(40):
        if not game_pid():
            return
        time.sleep(0.5)
    subprocess.run(['kill', '-KILL', str(pid)])
    time.sleep(1)


# ---------------------------------------------------------------- settings, saves, install

def sha(p):
    with open(p, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def backup(run):
    d = os.path.join(run, 'backup')
    os.makedirs(d, exist_ok=True)
    hashes = {}
    for f in sorted(os.listdir(SAVES)):
        if SLOT_RE.match(f) or f in CHANGED_SETTINGS:
            shutil.copy2(os.path.join(SAVES, f), d)
            hashes[f] = sha(os.path.join(SAVES, f))
    with open(os.path.join(d, 'hashes.json'), 'w') as f:
        json.dump(hashes, f, indent=1)
    with open(os.path.join(d, 'absent.json'), 'w') as f:   # settings files the run will create
        json.dump([f for f in CHANGED_SETTINGS if f not in hashes], f)
    return hashes


def set_line(path, key, value):
    """Replace (or append) a top-level 'Key: value' line in a YAML settings file."""
    s = read(path) if os.path.exists(path) else ''
    line = f'{key}: {value}'
    s, n = re.subn(rf'^{re.escape(key)}:.*$', line, s, count=1, flags=re.M)
    if not n:
        s = s.rstrip('\n') + '\n' + line + '\n'
    write(path, s)


def apply_settings(setup):
    set_line(os.path.join(SAVES, 'modsettings-Everest.celeste'), 'DebugModeInEverest', 'true')
    smh = os.path.join(SAVES, 'modsettings-SkinModHelperPlus.celeste')
    if setup.get('player_skin'):
        set_line(smh, 'SelectedPlayerSkin', setup['player_skin'])
    # SMH+ "Otherself variant" (Badeline as the player) and "Silhouette variant" (replay ghost)
    if setup.get('otherself_skin'):
        set_line(smh, 'ShowOtherSelfVariants', 'true')
        set_line(smh, 'SelectedOtherSelfSkin', setup['otherself_skin'])
    if setup.get('silhouette_skin'):
        set_line(smh, 'SelectedSilhouetteSkin', setup['silhouette_skin'])
    gs = setup.get('general_skins')
    if gs is not None:
        s = read(smh) if os.path.exists(smh) else ''
        block = 'ExtraXmlList:\n' + ''.join(f'  {g}: true\n' for g in gs) if gs else 'ExtraXmlList: {}\n'
        s, n = re.subn(r'^ExtraXmlList:.*?(?=^\S|\Z)', block, s, count=1, flags=re.M | re.S)
        if not n:
            s = s.rstrip('\n') + '\n' + block
        write(smh, s)


def restore(run):
    """Settings back from the backup; slots compared by hash and restored if the run changed them."""
    d = os.path.join(run, 'backup')
    notes = []
    with open(os.path.join(d, 'hashes.json')) as f:
        hashes = json.load(f)
    for f in CHANGED_SETTINGS:
        if os.path.exists(os.path.join(d, f)):
            shutil.copy2(os.path.join(d, f), os.path.join(SAVES, f))
    absent = os.path.join(d, 'absent.json')
    for f in (json.loads(read(absent)) if os.path.exists(absent) else []):
        if os.path.exists(os.path.join(SAVES, f)):     # created by apply_settings(): not there before
            os.remove(os.path.join(SAVES, f))
            notes.append(f'removed {f}: the run created it')
    for f, h in hashes.items():
        if f in CHANGED_SETTINGS:
            continue
        cur = os.path.join(SAVES, f)
        if not os.path.exists(cur) or sha(cur) != h:
            shutil.copy2(os.path.join(d, f), cur)
            notes.append(f'save file {f} changed during the run and was restored from the backup')
    now = {f for f in os.listdir(SAVES) if SLOT_RE.match(f)}
    for f in sorted(now - set(hashes)):
        notes.append(f'new save file {f} appeared during the run (left in place)')
    flag = os.path.join(run, 'dev_was_on')
    if os.path.exists(flag):   # install('zip') took the dev folders out; the game is closed now
        subprocess.run([os.path.join(ROOT, 'tools', 'dev_sync.sh')], check=True)
        os.remove(flag)
        notes.append('dev folders put back with tools/dev_sync.sh (now the current build)')
    return notes


def installed_versions(include_blocked=False):
    """{mod name: [(where, version)]} for our three mods in the Mods folder (blacklisted ones too if asked)."""
    import zipfile
    out = {}
    if not os.path.isdir(MODS):
        return out
    bl = os.path.join(MODS, 'blacklist.txt')
    blocked = {ln.strip() for ln in read(bl).splitlines()} if os.path.exists(bl) else set()
    for f in os.listdir(MODS):
        if f in blocked and not include_blocked:
            continue
        p = os.path.join(MODS, f)
        y = None
        try:
            if f.endswith('.zip'):
                with zipfile.ZipFile(p) as z:
                    if 'everest.yaml' in z.namelist():
                        y = z.read('everest.yaml').decode('utf-8-sig')
            elif os.path.isfile(os.path.join(p, 'everest.yaml')):
                y = read(os.path.join(p, 'everest.yaml'))
        except (OSError, zipfile.BadZipFile):
            continue
        if y:
            n = re.search(r'Name:\s*(\S+)', y)
            v = re.search(r'Version:\s*(\S+)', y)
            if n and n.group(1) in OUR_MODS:
                out.setdefault(n.group(1), []).append((f, v.group(1) if v else '?'))
    return out


def install(mode):
    """Install the build. Returns True when dev folders (tools/dev_sync.sh) were taken out for a zip run,
    so the caller puts them back afterwards."""
    dev_was_on = False
    if mode == 'zip':
        subprocess.run([os.path.join(ROOT, 'tools', 'build_release.sh')], check=True)
        if any(os.path.isdir(os.path.join(MODS, f'{n}_dev')) for n in OUR_MODS):
            # a loose _dev folder would load instead of (or next to) the zip: test the zip alone
            log('dev folders found: tools/dev_sync.sh off for this run (put back afterwards)')
            subprocess.run([os.path.join(ROOT, 'tools', 'dev_sync.sh'), 'off'], check=True)
            dev_was_on = True
        installed = installed_versions(include_blocked=True)
        for root in (MOD, MOD_NAMES, MOD_STORY):
            ev = read_yaml(os.path.join(root, 'everest.yaml'))[0]
            for f, _ in installed.get(ev['Name'], []):   # any file name (Olympus: <Name>.zip), blacklisted too
                if f.endswith('.zip'):
                    os.remove(os.path.join(MODS, f))
            shutil.copy2(os.path.join(ROOT, 'dist', f'{ev["Name"]}-{ev["Version"]}.zip'), MODS)
            log(f'installed {ev["Name"]}-{ev["Version"]}.zip')
        dup = {k: v for k, v in installed_versions().items() if len(v) > 1}
        if dup:
            raise RuntimeError(f'more than one copy installed: {dup}')
    elif mode == 'sync':
        subprocess.run([os.path.join(ROOT, 'tools', 'dev_sync.sh')], check=True)
    return dev_was_on


# ---------------------------------------------------------------- screenshots vs golden

def compare(shot, golden, diff_out, tol):
    """Fraction of pixels that differ clearly (any channel > 40) after scaling to the golden's size."""
    import numpy as np
    from PIL import Image
    g = Image.open(golden).convert('RGB')
    s = Image.open(shot).convert('RGB').resize(g.size, Image.BILINEAR)
    a, b = np.asarray(g, dtype=np.int16), np.asarray(s, dtype=np.int16)
    mask = np.abs(a - b).max(axis=2) > 40
    ratio = float(mask.mean())
    vis = (a * 0.35).astype(np.uint8)
    vis[mask] = (255, 40, 40)
    Image.fromarray(vis).save(diff_out)
    return ratio, ratio <= tol


def summary_sheet(run, rows):
    from PIL import Image, ImageDraw
    tiles = []
    for r in rows:
        for name, path, status in r['shots']:
            im = Image.open(path).convert('RGB')
            im.thumbnail((480, 270))
            t = Image.new('RGB', (480, 290), (16, 16, 22))
            t.paste(im, (0, 20))
            ImageDraw.Draw(t).text((4, 4), f'{r["name"]}/{name}  {status}', fill=(255, 255, 255))
            tiles.append(t)
    if not tiles:
        return None
    cols = min(4, len(tiles))
    sheet = Image.new('RGB', (cols * 484, ((len(tiles) + cols - 1) // cols) * 294), (8, 8, 12))
    for k, t in enumerate(tiles):
        sheet.paste(t, (k % cols * 484, k // cols * 294))
    p = os.path.join(run, 'summary.png')
    sheet.save(p)
    return p


def log_errors():
    p = os.path.join(RES, 'log.txt')
    if not os.path.exists(p):
        return []
    out = []
    for line in read(p).splitlines():
        low = line.lower()
        if ('exception' in low or '[error]' in low or 'failed' in low) or (
                re.search(r'deepseekchan|claudechan|skinmodhelper', low) and re.search(r'error|warn', low)):
            if 'conflict' in low and 'claudechannames' in low:
                continue  # expected: ClaudeChanNames overrides vanilla keys on purpose
            out.append(line.rstrip())
    return out


# ---------------------------------------------------------------- run

def in_room(ses, level, short):
    """DebugRC's /session is YAML (Area: Celeste/1-ForsakenCity, Side: A, Level: 1, ...): compare
    whole values. A substring test would let room "1" match any number in the text."""
    f = dict(re.findall(r'^(Area|Level):[ \t]*(.*?)[ \t]*$', ses, re.M))
    return f.get('Level') == level and f.get('Area', '').split('/')[-1] == short


def run_scenario(sc, pid, port, bindings, run, update_golden):
    name = sc['name']
    res = {'name': name, 'what': sc.get('what', ''), 'shots': [], 'problems': []}
    short = sc['area'].split('/', 1)[-1]
    side = sc.get('side', 'A')
    cmd = f'{SIDE_CMD[side]} {AREA_ID[short]}' + (f' {sc["level"]}' if sc.get('level') else '')
    log(f'[{name}] console {cmd}')
    res['console'] = rc(port, 'console', command=cmd)[:400]
    t0 = time.time()
    seen = False
    while time.time() - t0 < 40:
        time.sleep(1.5)
        try:
            ses = rc(port, 'session')
        except OSError:
            continue
        if in_room(ses, sc.get('level', ''), short):
            seen = True
            break
    if not seen:
        res['problems'].append('could not confirm the room from /session (check the screenshots)')
    if 'x' in sc and 'y' in sc:
        rc(port, 'tp', area=sc['area'], side=side, level=sc.get('level', ''), x=sc['x'], y=sc['y'])
        time.sleep(1.0)
    focus(pid, port)
    d = os.path.join(run, name)
    os.makedirs(d, exist_ok=True)
    recs = []
    held = []
    for st in sc.get('steps', []):
        verb, *args = st.split()
        if verb == 'wait':
            time.sleep(float(args[0]))
        elif verb == 'press':
            press(key_codes(args[0], bindings), float(args[1]) if len(args) > 1 else 0.08)
        elif verb == 'down':   # hold keys across the next steps (released by up, or at the end)
            codes = key_codes(args[0], bindings)
            key_event(codes, True)
            held.extend(codes)
        elif verb == 'up':
            codes = key_codes(args[0], bindings)
            key_event(codes, False)
            held[:] = [c for c in held if c not in codes]
        elif verb == 'console':
            rc(port, 'console', command=' '.join(args))
        elif verb == 'respawn':
            rc(port, 'respawn')
        elif verb == 'record':   # runs alongside the next steps; ffmpeg needs about a second to start
            recs.append((args[0], record(pid, os.path.join(d, args[0] + '.mp4'), float(args[1]))))
            log(f'[{name}] recording {args[0]} for {args[1]} s')
        elif verb == 'tp':
            q = {'area': sc['area'], 'side': side, 'level': args[0]}
            if len(args) == 3:
                q.update(x=args[1], y=args[2])
            rc(port, 'tp', **q)
        elif verb == 'shot':
            p = os.path.join(d, args[0] + '.png')
            screenshot(pid, p, sc.get('crop'))
            g = os.path.join(GOLDEN, name, args[0] + '.png')
            status = 'new'
            if update_golden:
                os.makedirs(os.path.dirname(g), exist_ok=True)
                shutil.copy2(p, g)
                status = 'golden updated'
            elif os.path.exists(g):
                ratio, ok = compare(p, g, os.path.join(d, args[0] + '.diff.png'), sc.get('tolerance', 0.03))
                status = f'{"match" if ok else "DIFFERS"} {ratio:.1%}'
                if not ok:
                    res['problems'].append(f'{args[0]} differs from golden by {ratio:.1%} (see {args[0]}.diff.png)')
            res['shots'].append((args[0], p, status))
            log(f'[{name}] shot {args[0]}: {status}')
    if held:
        key_event(held, False)
    for rec, proc in recs:
        if proc.wait(timeout=120) != 0:
            res['problems'].append(f'recording {rec} failed (ffmpeg exit {proc.returncode})')
    return res


def write_report(run, rows, notes, errors):
    lines = [f'# In-game test run {os.path.basename(run)}', '']
    for n in notes:
        lines.append(f'- **note:** {n}')
    lines += ['', '| scenario | what | result |', '|---|---|---|']
    for r in rows:
        lines.append(f'| {r["name"]} | {r["what"]} | {"; ".join(r["problems"]) or "ok"} |')
    for r in rows:
        lines += ['', f'## {r["name"]}', r['what'], '']
        for name, p, status in r['shots']:
            rp = os.path.relpath(p, run)
            lines.append(f'- `{name}` ({status}): ![{name}]({rp})')
    lines += ['', '## log.txt errors and warnings', '']
    lines += [f'    {e}' for e in errors[:80]] or ['none']
    p = os.path.join(run, 'report.md')
    write(p, '\n'.join(lines) + '\n')
    return p


def main():
    a = sys.argv[1:]
    if {'-h', '--help'} & set(a):   # never fall through to a run: that changes settings and starts the game
        print(__doc__)
        return
    unknown = [x for x in a if x.startswith('-') and x not in (
        '--list', '--dry-run', '--all', '--install', '--update-golden', '--keep-open', '--player-skin',
        '--silhouette-skin', '--no-launch', '--restore', '--general-skins', '--scenarios')]
    if unknown:
        sys.exit(f'unknown option {unknown[0]} (see --help)')

    def opt(name, default=None):
        if name in a:
            i = a.index(name)
            v = a[i + 1]
            del a[i:i + 2]
            return v
        return default
    if '--restore' in a:
        for n in restore(opt('--restore')):
            print(n)
        print('settings restored')
        return 0
    inst = opt('--install', 'none')
    skin = opt('--player-skin')
    sil = opt('--silhouette-skin')   # e.g. Default: compare with the vanilla ghost
    gen = opt('--general-skins')
    scen_file = opt('--scenarios')
    flags = {f for f in a if f.startswith('--')}
    names = [x for x in a if not x.startswith('--')]
    setup, scenarios = load_scenarios(scen_file)
    if gen is not None:
        setup['general_skins'] = [g for g in gen.split(',') if g]
    if skin:
        setup['player_skin'] = skin
    if sil:
        setup['silhouette_skin'] = sil
    if '--list' in flags:
        for s in scenarios:
            print(f'{s["name"]:24} {s["area"]} {s.get("level", "")}  — {s.get("what", "")}')
        return 0
    chosen = scenarios if '--all' in flags or not names else [s for s in scenarios if s['name'] in names]
    missing = set(names) - {s['name'] for s in scenarios}
    if missing:
        sys.exit(f'unknown scenarios: {", ".join(sorted(missing))} (see --list)')
    bindings = read_bindings()
    bad = {s['name']: validate(s, bindings) for s in chosen}
    bad = {k: v for k, v in bad.items() if v}
    for k, v in bad.items():
        for e in v:
            print(f'[{k}] {e}')
    inst_v = installed_versions()
    ev = read_yaml(os.path.join(MOD, 'everest.yaml'))[0]
    have = inst_v.get(ev['Name'], [])
    if len(have) > 1:
        print(f'WARN: {len(have)} copies of {ev["Name"]} in Mods: {have} — Everest loads only one')
    if inst == 'none' and have and all(v != ev['Version'] for _, v in have):
        print(f'WARN: Mods has {have}, the repo is {ev["Version"]}: use --install zip or --install sync')
    if '--dry-run' in flags:
        print(f'{len(chosen)} scenarios, {len(bad)} with problems; bindings: '
              + ', '.join(f'{k}={v[0]}' for k, v in bindings.items() if k in ('Jump', 'Dash', 'Talk', 'Confirm', 'Up')))
        return 1 if bad else 0
    if bad:
        return 1
    if game_pid():
        sys.exit('Celeste is running: quit it first (settings are only safe to change while it is closed)')
    run = os.path.join(ROOT, 'build', 'test', datetime.now().strftime('%Y%m%d-%H%M%S'))
    os.makedirs(run)
    if install(inst):
        write(os.path.join(run, 'dev_was_on'), 'tools/dev_sync.sh off was run for --install zip\n')
    backup(run)
    rows, notes, pid, port = [], [], None, None
    try:
        apply_settings(setup)
        port = debug_port()
        if '--no-launch' in flags:   # e.g. Steam offline: the user starts it and presses "Play anyway"
            log('start Celeste yourself now (Steam); waiting up to 10 min for DebugRC')
            wait = 600
        else:
            # With steam_appid.txt, SteamAPI_Init() needs the Steam client running (offline is fine);
            # without it Celeste prints "SteamAPI_IsSteamRunning() did not locate a running instance"
            # and exits about a second after the splash, which then crashes too (macOS crash dialog).
            if subprocess.run(['pgrep', '-f', 'Steam.AppBundle/Steam/Contents/MacOS/steam_osx'],
                              capture_output=True).returncode:
                raise RuntimeError('the Steam client is not running: start Steam (offline is fine), then run again')
            log(f'starting Celeste ({APP})')
            # steam_appid.txt makes Steamworks skip the relaunch through Steam, so no "Play anyway"
            # dialog when Steam is offline; removed again in the finally block
            with open(APPID, 'w') as f:
                f.write('504230\n')
            subprocess.run(['open', APP], check=True)
            wait = 180
        if not wait_rc(port, wait):
            raise RuntimeError(f'DebugRC did not answer on port {port} within {wait} s')
        pid = game_pid()
        time.sleep(setup.get('boot_wait', 5))
        for sc in chosen:
            try:
                rows.append(run_scenario(sc, pid, port, bindings, run, '--update-golden' in flags))
            except Exception as e:  # noqa: BLE001 - keep going, report it
                rows.append({'name': sc['name'], 'what': sc.get('what', ''), 'shots': [], 'problems': [f'crashed: {e}']})
    finally:
        if '--keep-open' in flags and pid:
            print(f'game left open; afterwards run: tools/ingame_test.py --restore {os.path.relpath(run, ROOT)}')
        else:
            quit_game(pid or game_pid(), port)
            notes += restore(run)
        if os.path.exists(APPID):
            os.remove(APPID)
    errors = log_errors()
    if os.path.exists(os.path.join(RES, 'log.txt')):
        shutil.copy2(os.path.join(RES, 'log.txt'), run)
    summary_sheet(run, rows)
    rep = write_report(run, rows, notes, errors)
    failed = [r['name'] for r in rows if r['problems']]
    print(f'\nreport: {os.path.relpath(rep, ROOT)}   ({len(rows) - len(failed)}/{len(rows)} clean'
          + (f', problems in: {", ".join(failed)}' if failed else '') + f', {len(errors)} log lines flagged)')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
