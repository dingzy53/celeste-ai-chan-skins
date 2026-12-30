"""Run in-game test scenarios end to end: settings -> launch -> rooms -> inputs -> screenshots -> restore.

usage:
  ingame_test.py --list                         list scenarios (tests/scenarios.toml)
  ingame_test.py --dry-run [NAME ...]           check scenarios, rooms and key bindings; touches nothing
  ingame_test.py [NAME ...] | --all             run them (the game must be closed)
  ingame_test.py --full [--install zip]         run every scenario of every tests/scenarios*.toml (about 30 min);
                                                refuses to start when something the mods ship has no scenario
      --install zip|sync|none                   install all three mods, including optional ones (default none)
      --update-golden                           accept screenshots from passing scenarios as the new references
      --keep-open                               leave the game running; restore later with --restore
      --player-skin NAME                        select this player skin instead of [setup]'s for the run
      --silhouette-skin NAME                    select this Silhouette skin instead of [setup]'s (Default = vanilla ghost)
      --general-skins A,B                       turn on these general skins instead of [setup]'s ('' = none)
      --scenarios FILE                          read scenarios from FILE instead of tests/scenarios.toml
      --no-launch                               wait up to 10 min for you to start Celeste with your REAL saves
                                                and settings. Cleanup can undo progress made during the run.
  ingame_test.py --restore RUN                  finish cleanup after closing Celeste, before playing again

What a default run does (docs/TESTING.md covers --no-launch and manual testing):
  1. makes a Saves folder of the run's own, build/test/<run>/save/Saves (Everest's EVEREST_SAVEPATH), with a copy
     of your settings and no player slots. It backs up your slots for verification and leaves them in place
  2. in that copy, turns on Everest debug mode (DebugRC) and selects the skins named in [setup]
  3. starts Celeste, waits for DebugRC, then for each scenario: loads the room with the console
     `load` command (a debug save), optionally moves the player with /tp,
     presses keys from your own bindings (settings.celeste), and screenshots the game window
  4. looks for the expected picture on the shots that name one (tools/find_art.py), and compares each
     screenshot with tests/golden/<scenario>/<shot>.png when one exists
  5. quits the game, checks that no real save slot changed, scans log.txt for errors, and writes
     build/test/<run>/report.md and summary.png. Exit code 1 when a scenario has a problem
Needs: Accessibility + Screen Recording permission for the terminal (key events, window capture).
"""
import os, sys, re, glob, time, json, fnmatch, shutil, hashlib, subprocess, tempfile, tomllib, urllib.request, urllib.parse
from datetime import datetime
import math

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


def load_all():
    """Every tests/scenarios*.toml as one list, with the skins and the save contents they ask for put together."""
    setup, scenarios = {}, []
    for p in sorted(glob.glob(os.path.join(ROOT, 'tests', 'scenarios*.toml'))):
        s, sc = load_scenarios(p)
        for k, v in s.items():
            if isinstance(v, list):
                setup[k] = setup.get(k, []) + [x for x in v if x not in setup.get(k, [])]
            elif setup.setdefault(k, v) != v:
                raise ValueError(f'{os.path.basename(p)}: [setup] {k} differs from the other scenario files')
        scenarios += sc
    return setup, scenarios


# what no scenario can show, and why
NOT_IN_GAME = {'sprite:RiceBowl/goldberrySeed': 'no map of the game has a golden strawberry with seeds'}


def shipped():
    """Everything the mods bring that a player can see, as ids: skin:NAME, sprite:FOLDER/ID, portrait:FOLDER/ID,
    art:PATH (each picture of the story mod) and names (ClaudeChanNames)."""
    import xml.etree.ElementTree as ET
    out = {'names'}
    out |= {f'skin:{d["SkinName"]}' for d in read_yaml(os.path.join(MOD, 'SkinModHelperConfig.yaml'))}
    for p in glob.glob(os.path.join(MOD, 'Graphics', '*', 'xml', '*.xml')):
        kind = {'Sprites.xml': 'sprite', 'Portraits.xml': 'portrait'}[os.path.basename(p)]
        folder = p.split(os.sep)[-3]
        out |= {f'{kind}:{folder}/{el.tag}' for el in ET.parse(p).getroot() if isinstance(el.tag, str)}
    base = os.path.join(MOD_STORY, 'Graphics', 'Atlases')
    out |= {'art:' + os.path.relpath(p, base)[:-4].replace(os.sep, '/')
            for p in glob.glob(os.path.join(base, '**', '*.png'), recursive=True)}
    return out


def expected_art(sc):
    """The pictures a scenario checks by itself (find_art.py): 'Checkpoints/2_3', 'Portraits/selfie', …"""
    out = []
    for st in sc.get('steps', []):
        if not isinstance(st, str) or not st.strip():
            continue
        verb, *args = st.split()
        if verb == 'checkpoints':
            out += ['Checkpoints/' + a for a in args]
        elif verb in ('shot', 'seek') and len(args) > 1:
            out.append(args[1])
    return out


def coverage(scenarios):
    """(shipped things no scenario shows, `covers` entries that match nothing). Checkpoints and selfies only
    count when a step names the very picture; the rest is claimed by a scenario's covers = ["sprite:…", "art:Farewell/*"]."""
    have = shipped()
    seen, stale = set(), []
    for sc in scenarios:
        seen |= {'art:' + a for a in expected_art(sc)}
        for pat in sc.get('covers', []):
            hit = {h for h in have if fnmatch.fnmatchcase(h, pat)}
            if not hit or any(h.startswith(('art:Checkpoints/', 'art:Portraits/')) for h in hit):
                stale.append(f'{sc["name"]}: {pat}')
            seen |= hit
    return sorted(have - seen - set(NOT_IN_GAME)), stale


def read_bindings():
    """{action: [XNA key names]} from settings.celeste (Jump, Dash, Talk, Confirm, Left, …)."""
    p = os.path.join(SAVES, 'settings.celeste')
    check_save_path(p)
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


def check_art(arts):
    import find_art
    for x in arts:
        if not re.fullmatch(r'[\w-]+/[\w-]+', x) or x.split('/')[0] not in find_art.KINDS:
            raise ValueError(f'cannot look for {x}: only pictures of {", ".join(find_art.KINDS)}')
        if os.path.isdir(find_art.VANILLA) and not os.path.exists(find_art.source(x)):
            raise ValueError(f'no picture {x}')


def validate(scen, bindings):
    """Problems with one scenario: unknown area, missing room, bad steps, unbound keys."""
    def duration(text, positive=False):
        value = float(text)
        if not math.isfinite(value) or value < 0 or (positive and value == 0):
            raise ValueError('invalid duration in seconds')

    errs = []
    if not re.fullmatch(r'[\w-]+', scen.get('name', '')):
        errs.append('scenario name must be letters, digits, _ or -')
    if 'player_skin' in scen and re.search(r'[/\\\r\n]', scen['player_skin']):
        errs.append('player skin cannot contain a path or line break')
    outputs = set()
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
        try:
            if not isinstance(st, str) or not st.strip():
                raise ValueError('expected a nonempty step')
            verb, *args = st.split()
            if verb == 'wait':
                if len(args) != 1:
                    raise ValueError('wait SECONDS')
                duration(args[0])
            elif verb in ('down', 'up'):
                if len(args) != 1:
                    raise ValueError(f'{verb} ACTION[+ACTION]')
                key_codes(args[0], bindings)
            elif verb == 'press':
                if len(args) not in (1, 2):
                    raise ValueError('press ACTION[+ACTION] [SECONDS]')
                key_codes(args[0], bindings)
                if len(args) > 1:
                    duration(args[1])
            elif verb == 'shot':
                if len(args) not in (1, 2) or not re.fullmatch(r'[\w-]+', args[0]):
                    raise ValueError('shot needs a name of letters, digits, _ or - (then the picture to look for)')
                check_art(args[1:])
            elif verb == 'seek':
                if len(args) not in (3, 4) or not re.fullmatch(r'[\w-]+', args[0]):
                    raise ValueError('seek NAME PICTURE SECONDS [ACTION,ACTION…]')
                check_art(args[1:2])
                duration(args[2], positive=True)
                for k in (args[3] if len(args) > 3 else 'Confirm').split(','):
                    key_codes(k, bindings)
            elif verb == 'breathe':
                if len(args) != 1:
                    raise ValueError('breathe SECONDS')
                duration(args[0], positive=True)
                key_codes('Confirm', bindings)
            elif verb == 'checkpoints':
                if not args:
                    raise ValueError('checkpoints PICTURE [PICTURE …]')
                pre = str(AREA_ID.get(short, '')) + MAP_SUFFIX.get(side, '')
                for x in args:
                    if x.split('_')[0] != pre:
                        raise ValueError(f'{x} is not a checkpoint of {short} side {side} ({pre}…)')
                check_art(['Checkpoints/' + x for x in args])
                for action in ('Pause', 'MenuUp', 'Confirm'):
                    key_codes(action, bindings)
                if len(args) > 1:
                    key_codes('MenuRight', bindings)
            elif verb == 'record':
                if len(args) != 2 or not re.fullmatch(r'[\w-]+', args[0]):
                    raise ValueError('record NAME SECONDS')
                duration(args[1], positive=True)
            elif verb == 'tp':
                if len(args) not in (1, 3):
                    raise ValueError('tp LEVEL [x y]')
                if not all(math.isfinite(float(c)) for c in args[1:]):
                    raise ValueError('invalid coordinates')
            elif verb == 'console':
                if not args:
                    raise ValueError('console COMMAND')
                # these leave the level for the title screen, where the next key press opens the file
                # select with save slot 1 highlighted: a Confirm there would load the player's own save
                if args and args[0].lower() in ('overworld', 'mainmenu', 'titlescreen', 'returntomap'):
                    raise ValueError(f'console {args[0]} leads to the file select (save slot 1): not allowed')
            elif verb == 'respawn' and args:
                raise ValueError('respawn takes no arguments')
            elif verb != 'respawn':
                raise ValueError(f'unknown step "{verb}"')
            labels = args if verb == 'checkpoints' else args[:1] if verb in ('shot', 'seek', 'record') else []
            for label in labels:
                filename = label.casefold() + ('.mp4' if verb == 'record' else '.png')
                if filename in outputs:
                    raise ValueError(f'repeated output name: {filename}')
                outputs.add(filename)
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
    check_save_path(p)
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


def key_event(codes, down, pid=None):
    import Quartz
    pressed = []
    try:
        if down:
            game = game_pid()
            if not game or (pid is not None and game != pid):
                raise RuntimeError('Celeste is no longer running')
        for c in (codes if down else reversed(codes)):
            # Key-down goes to the foreground app. Always release our own keys even if focus moves.
            if down and front_pid() != game:
                raise RuntimeError('Celeste is not the frontmost app; key presses skipped')
            Quartz.CGEventPost(Quartz.kCGHIDEventTap, Quartz.CGEventCreateKeyboardEvent(None, c, down))
            if down:
                pressed.append(c)
                time.sleep(0.01)
    except BaseException:
        if pressed:
            key_event(pressed, False)
        raise


def press(codes, hold, pid=None):
    key_event(codes, True, pid)
    try:
        time.sleep(hold)
    finally:
        key_event(codes, False)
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


def grab(wid):
    """The game window right now as an array of 800 px width, without the title bar (about 30 ms)."""
    import numpy as np
    import Quartz
    im = Quartz.CGWindowListCreateImage(Quartz.CGRectNull, Quartz.kCGWindowListOptionIncludingWindow, wid,
                                        Quartz.kCGWindowImageBoundsIgnoreFraming)
    w, h, row = (f(im) for f in (Quartz.CGImageGetWidth, Quartz.CGImageGetHeight, Quartz.CGImageGetBytesPerRow))
    raw = Quartz.CGDataProviderCopyData(Quartz.CGImageGetDataProvider(im))
    a = np.frombuffer(raw, dtype=np.uint8).reshape(h, row // 4, 4)[h - round(w * 9 / 16):, :w, 2::-1]
    n = w // 800 or 1     # brightest of each n x n block: a plain resize would lose the frame's thin lines
    k = np.arange(800) * w // 800
    out = a[k[:450]][:, k].copy()
    for dy in range(n + 1):
        for dx in range(n + 1):
            np.maximum(out, a[np.minimum(k[:450] + dy, len(a) - 1)][:, np.minimum(k + dx, w - 1)], out=out)
    return out.astype(np.int16)


def feather_and_frame(a):
    """(y of the feather, y of the frame's centre) in the breathing game of Chapter 4, None where not seen."""
    import numpy as np
    r, g, b = (a[:, 310:490, i] for i in range(3))
    f = (r > 190) & (g > 90) & (g < 190) & (b < 110)
    rows = f.sum(1)
    feather = float((rows * np.arange(450)).sum() / rows.sum()) if rows.sum() > 150 else None
    # the frame is two white corners: the top edge on the left, the bottom edge on the right,
    # 122 px lower at first and closer together as the game goes on (they fade in and out: count pixels that are brighter than the rows 7 px above and below, not white ones)
    m = a.min(2)
    line = np.zeros_like(m)
    line[7:-7] = np.minimum(m[7:-7] - m[:-14], m[7:-7] - m[14:])
    line = line > 18
    t = np.convolve(line[:, 322:388].sum(1), np.ones(5), 'same')
    u = np.convolve(line[:, 412:478].sum(1), np.ones(5), 'same')
    best = (0, None)
    for h in range(40, 127, 2):
        both = np.minimum(t[:450 - h], u[h:])
        y = int(both.argmax())
        best = max(best, (int(both[y]), y + h / 2), key=lambda p: p[0])
    return feather, (best[1] if best[0] > 45 else None)


def breathe(pid, codes, secs):
    """Get through the dialogue before the breathing game of Chapter 4 (it is there once the feather lies at the
    bottom of a dark screen), then play it: keep the feather inside the moving frame until the game ends.
    Returns the share of the time the feather was inside, or None if the game never showed up."""
    import math
    import numpy as np
    wid = window_id(pid)
    t0 = last = time.time()
    held, seen, inside, trail, frame, k = False, 0, 0, [], [], (0.0, 0.0)
    w, ahead = 2 * math.pi / 8.7, 0.8   # the frame swings as a sine of 8.7 s; the feather needs 0.8 s to turn
    try:
        while time.time() - t0 < secs:
            if front_pid() != pid:
                raise RuntimeError('Celeste is not the frontmost app; key presses skipped')
            now = time.time()
            a = grab(wid)
            f, c = feather_and_frame(a)
            if not seen and (f is None or f < 360 or a.mean() > 40):
                press(codes, 0.06, pid)
                time.sleep(0.4)
                continue
            if f is None:
                if seen and now - last > 2.5:
                    break
                time.sleep(0.05)
                continue
            last = now
            trail = [p for p in trail if now - p[0] < 0.35] + [(now, f)]
            vf = (f - trail[0][1]) / max(now - trail[0][0], 1e-3)
            if c is not None:
                frame = [p for p in frame if now - p[0] < 1.5] + [(now, c)]
            if len(frame) > 3:         # where the sine through the last sightings is now and will be in a moment
                x = np.array([p[0] - now for p in frame])
                k = np.linalg.lstsq(np.stack([np.cos(w * x), np.sin(w * x)], 1),
                                    np.array([p[1] - 225 for p in frame]), rcond=None)[0]
            goal = 225 + k[0] * math.cos(w * ahead) + k[1] * math.sin(w * ahead)
            c = 225 + k[0]
            seen += 1
            inside += abs(f - c) < 40
            up = f + vf * ahead > goal
            if up != held:
                key_event(codes, up, pid)
                held = up
    finally:
        if held:
            key_event(codes, False)
    return inside / seen if seen else None


def quit_game(pid, port=None):
    """Close the game. First the console `exit` command (Engine.Exit on the game's own thread, a clean
    shutdown); a signal is only the fallback: on SIGTERM Celeste tears SDL down off the main thread,
    AppKit aborts, and macOS shows a "quit unexpectedly" dialog that someone has to click away."""
    if not pid or game_pid() != pid:
        return
    if port:
        try:
            rc(port, 'console', command='exit')
        except Exception:  # noqa: BLE001 - the game may close before it answers
            pass
        for _ in range(40):
            if game_pid() != pid:
                return
            time.sleep(0.5)
        if game_pid() != pid:
            return
        log('console exit did not close the game; sending SIGTERM')
    subprocess.run(['kill', '-TERM', str(pid)])
    for _ in range(40):
        if game_pid() != pid:
            return
        time.sleep(0.5)
    if game_pid() != pid:
        return
    subprocess.run(['kill', '-KILL', str(pid)])
    time.sleep(1)


# ---------------------------------------------------------------- settings, saves, install

def sha(p):
    with open(p, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def check_save_path(path):
    if os.path.islink(path) or (os.path.exists(path) and not os.path.isfile(path)):
        raise ValueError(f'expected an ordinary save file: {path}')


def backup(run):
    d = os.path.join(run, 'backup')
    os.makedirs(d, mode=0o700)
    hashes = {}
    for f in sorted(os.listdir(SAVES)):
        if SLOT_RE.match(f) or f in CHANGED_SETTINGS:
            check_save_path(os.path.join(SAVES, f))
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


def isolated_saves(run):
    """A Saves folder of the run's own (Everest's EVEREST_SAVEPATH) with a copy of the settings and no save
    slots: whatever a scenario does, the player's saves and settings are not there to be loaded or written."""
    d = os.path.join(run, 'save', 'Saves')
    os.makedirs(d)
    # Keep this outside save/ so moving or pruning the sandbox cannot enable live writes.
    with open(os.path.join(run, 'verify_only'), 'x'):
        pass
    for f in os.listdir(SAVES):
        if f == 'settings.celeste' or re.fullmatch(r'modsettings-.*\.celeste', f):
            src = os.path.join(SAVES, f)
            check_save_path(src)
            shutil.copy2(src, d)
    return d


def write_debug_save(saves, setup):
    """The debug save of the run: [setup] completed = ["Celeste/4-GoldenRidge"] shows golden strawberries,
    collected = ["Celeste/1-ForsakenCity 3:9"] (room:id of a strawberry) turns that one into its ghost."""
    got = [c.rsplit(' ', 1) for c in setup.get('collected', [])]
    out = ['<?xml version="1.0" encoding="utf-8"?>', '<SaveData>', '  <Version>1.4.0.0</Version>',
           '  <Name>Madeline</Name>', '  <Assists><GameSpeed>10</GameSpeed></Assists>', '  <Areas>']
    for short, i in AREA_ID.items():
        if i > 9:
            continue
        sid = 'Celeste/' + short
        keys = [k for a, k in got if a == sid]
        done = str(sid in setup.get('completed', [])).lower()
        out.append(f'    <AreaStats ID="{i}" Cassette="false" SID="{sid}"><Modes>')
        out.append(f'      <AreaModeStats TotalStrawberries="{len(keys)}" Completed="{done}"><Strawberries>'
                   + ''.join(f'<EntityID Key="{k}" />' for k in keys) + '</Strawberries></AreaModeStats>')
        out.append('      <AreaModeStats /><AreaModeStats />\n    </Modes></AreaStats>')
    write(os.path.join(saves, 'debug.celeste'), '\n'.join(out + ['  </Areas>', '</SaveData>', '']))


def is_isolated(pid, run):
    """True if the running game really got the run's own save folder."""
    if not pid:
        return False
    env = subprocess.run(['ps', 'eww', '-o', 'command=', '-p', str(pid)], capture_output=True, text=True).stdout
    entry = re.escape('EVEREST_SAVEPATH=' + os.path.join(run, 'save'))
    return bool(re.search(r'(?<!\S)' + entry + r'(?=\s+[A-Za-z_]\w*=|\s*$)', env))


def apply_settings(setup, saves=None):
    saves = saves or SAVES
    set_line(os.path.join(saves, 'modsettings-Everest.celeste'), 'DebugModeInEverest', 'true')
    smh = os.path.join(saves, 'modsettings-SkinModHelperPlus.celeste')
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


def restore(run, problems=None):
    """Only --no-launch writes real saves. Isolated runs compare hashes without undoing later play."""
    d = os.path.join(run, 'backup')
    marker = os.path.join(run, 'verify_only')
    isolated = os.path.lexists(marker) or os.path.lexists(os.path.join(run, 'save'))
    notes = []
    if os.path.islink(d):
        raise ValueError('backup must not be a symlink')
    manifest = os.path.join(d, 'hashes.json')
    absent = os.path.join(d, 'absent.json')
    check_save_path(manifest)
    check_save_path(absent)
    hashes = json.loads(read(manifest))
    missing = json.loads(read(absent)) if os.path.exists(absent) else []
    if not isinstance(hashes, dict) or not isinstance(missing, list) or any(
            f not in CHANGED_SETTINGS or f in hashes for f in missing):
        raise ValueError('invalid backup manifest')
    # Check the entire backup before replacing or removing the first file.
    for f, h in hashes.items():
        if '/' in f or '\\' in f or (f not in CHANGED_SETTINGS and not SLOT_RE.fullmatch(f)):
            raise ValueError(f'unexpected backup entry: {f}')
        src = os.path.join(d, f)
        check_save_path(src)
        if not os.path.isfile(src) or sha(src) != h:
            raise ValueError(f'missing or damaged backup: {f}')
    for f in set(hashes) | set(missing):
        check_save_path(os.path.join(SAVES, f))
    changed = []
    for f, h in hashes.items():
        cur = os.path.join(SAVES, f)
        if not os.path.exists(cur) or sha(cur) != h:
            if isolated:
                if f in CHANGED_SETTINGS:
                    continue
                notes.append(f'save file {f} changed since backup (left in place)')
                if problems is not None:
                    problems.append(f)
                continue
            changed.append(f)
    if not isolated:
        with tempfile.TemporaryDirectory(dir=SAVES) as stage:
            for f in changed:
                shutil.copy2(os.path.join(d, f), os.path.join(stage, f))
            for f in changed:
                os.replace(os.path.join(stage, f), os.path.join(SAVES, f))
                if f not in CHANGED_SETTINGS:
                    notes.append(f'save file {f} changed during the run and was restored from the backup')
        for f in missing:
            if os.path.exists(os.path.join(SAVES, f)):
                os.remove(os.path.join(SAVES, f))
                notes.append(f'removed {f}: the run created it')
    if not os.path.lexists(marker):
        # Cleanup may be retried later, e.g. after a failed dev sync. Never replay old progress.
        with open(marker, 'x'):
            pass
    now = {f for f in os.listdir(SAVES) if SLOT_RE.match(f)}
    for f in sorted(now - set(hashes)):
        notes.append(f'new save file {f} appeared during the run (left in place)')
        if isolated and problems is not None:
            problems.append(f)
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
            if f.endswith('.zip') and os.path.isfile(p):
                with zipfile.ZipFile(p) as z:
                    if z.namelist().count('everest.yaml') == 1:
                        y = z.read('everest.yaml').decode('utf-8-sig')
            elif os.path.isfile(os.path.join(p, 'everest.yaml')):
                y = read(os.path.join(p, 'everest.yaml'))
        except (OSError, UnicodeError, RuntimeError, zipfile.BadZipFile):
            continue
        # Only a single top-level mod in our manifest format is safe to replace.
        # Dependencies, comments and other mods in a bundle do not establish ownership.
        if y and len(re.findall(r'^-(?:[ \t]|\r?$)', y, re.M)) == 1:
            n = re.search(r'^-[ \t]+Name:[ \t]*([A-Za-z0-9_]+)[ \t]*(?:#.*)?\r?$', y, re.M)
            v = re.search(r'^  Version:[ \t]*(\S+)', y, re.M)
            if n and n.group(1) in OUR_MODS:
                out.setdefault(n.group(1), []).append((f, v.group(1) if v else '?'))
    return out


def zip_plan():
    installed = installed_versions(include_blocked=True)
    new, old = {}, []
    for root, name in zip((MOD, MOD_NAMES, MOD_STORY), OUR_MODS):
        ev = read_yaml(os.path.join(root, 'everest.yaml'))[0]
        if ev['Name'] != name or not re.fullmatch(r'\d+\.\d+\.\d+', str(ev['Version'])):
            raise RuntimeError(f'unexpected release manifest in {root}')
        target = f'{name}-{ev["Version"]}.zip'
        copies = [f for f, _ in installed.get(name, []) if f.endswith('.zip')]
        if os.path.lexists(os.path.join(MODS, target)) and target not in copies:
            raise RuntimeError(f'cannot replace unrelated {target}')
        if any(os.path.islink(os.path.join(MODS, f)) for f in copies):
            raise RuntimeError(f'cannot replace a linked copy of {name}')
        new[name] = target
        old.extend(copies)
    return new, old


def install_zips(new, old):
    # Stage on the same volume. Roll back the whole set if a rename fails, a
    # loose duplicate is still enabled, or a new archive is blacklisted.
    stage = tempfile.mkdtemp(dir=MODS, prefix='.install-')
    saved, placed = [], []
    try:
        for f in new.values():
            shutil.copy2(os.path.join(ROOT, 'dist', f), stage)
        for f in old:
            os.replace(os.path.join(MODS, f), os.path.join(stage, 'old-' + f))
            saved.append(f)
        for f in new.values():
            os.replace(os.path.join(stage, f), os.path.join(MODS, f))
            placed.append(f)
        active = installed_versions()
        for name, f in new.items():
            if [p for p, _ in active.get(name, [])] != [f]:
                raise RuntimeError(f'check for duplicate or blacklisted copies of {name}')
    except BaseException:
        # Keep the backup directory if recovery itself is interrupted.
        for f in placed:
            os.remove(os.path.join(MODS, f))
        for f in saved:
            os.replace(os.path.join(stage, 'old-' + f), os.path.join(MODS, f))
        shutil.rmtree(stage)
        raise
    shutil.rmtree(stage)
    for f in placed:
        log(f'installed {f}')


def install(mode, run=None):
    """Install the build. Returns True when dev folders (tools/dev_sync.sh) were taken out for a zip run,
    so the caller puts them back afterwards."""
    dev_was_on = False
    if mode == 'zip':
        subprocess.run([os.path.join(ROOT, 'tools', 'build_release.sh')], check=True)
        new, old = zip_plan()
        if any(os.path.isdir(os.path.join(MODS, f'{n}_dev')) for n in OUR_MODS):
            # a loose _dev folder would load instead of (or next to) the zip: test the zip alone
            log('dev folders found: tools/dev_sync.sh off for this run (put back afterwards)')
            subprocess.run([os.path.join(ROOT, 'tools', 'dev_sync.sh'), 'off'], check=True)
            dev_was_on = True
        try:
            install_zips(new, old)
            if dev_was_on and run:
                write(os.path.join(run, 'dev_was_on'), 'tools/dev_sync.sh off was run for --install zip\n')
        except BaseException:
            if dev_was_on:
                subprocess.run([os.path.join(ROOT, 'tools', 'dev_sync.sh')], check=True)
            raise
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

def in_room(ses, level, short, side='A'):
    """DebugRC's /session is YAML (Area: Celeste/1-ForsakenCity, Side: A, Level: 1, ...): compare
    whole values. A substring test would let room "1" match any number in the text."""
    fields = {}
    for key, value in re.findall(r'^(Area|Side|Level):(.*)$', ses, re.M):
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
            value = value[1:-1]
        fields[key] = value
    return (fields.get('Area') in (short, 'Celeste/' + short) and fields.get('Side') == side
            and (not level or fields.get('Level') == level))


def seek(pid, keys, art, secs, path):
    """Press the KEYS one after the other, again and again (dialogue goes on, menus are answered), until the
    picture ART is on the screen, and save the screenshot to PATH. A key pressed while the picture was still
    sliding in closes it again: then the frame it was seen in is the screenshot. False if it did not come up
    within SECS seconds (the screenshot shows where it stopped)."""
    import find_art
    from PIL import Image
    wid = window_id(pid)
    t0 = time.time()
    while time.time() - t0 < secs:
        for codes in keys:
            frame = Image.fromarray(grab(wid).astype('uint8'))
            if find_art.check(frame, art)[1] is None:
                time.sleep(1.0)        # let it finish moving
                screenshot(pid, path)
                if find_art.check(path, art)[1]:
                    frame.save(path)
                return True
            press(codes, 0.06, pid)
        time.sleep(0.15)
    screenshot(pid, path)
    return False


def open_checkpoints(bindings, pid):
    """From a level of the debug save to the checkpoint pictures of its chapter: pause, "return to map" (the
    last item, one up from the first), yes, then Confirm on the chapter panel. All sides are open in there."""
    for name, wait in (('Pause', 0.8), ('MenuUp', 0.4), ('Confirm', 0.8), ('Confirm', 5.0), ('Confirm', 1.5)):
        press(key_codes(name, bindings), 0.08, pid)
        time.sleep(wait)


def run_scenario(sc, pid, port, bindings, run, update_golden, own=True):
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
        if in_room(ses, sc.get('level', ''), short, side):
            seen = True
            break
    if not seen:
        res['problems'].append('could not confirm the room and side from /session, skipping inputs')
        return res
    if 'x' in sc and 'y' in sc:
        rc(port, 'tp', area=sc['area'], side=side, level=sc.get('level', ''), x=sc['x'], y=sc['y'])
        time.sleep(1.0)
    focus(pid, port)
    d = os.path.join(run, name)
    os.makedirs(d, exist_ok=True)
    recs = []
    held = []

    def shot(label, art=None, taken=False):
        p = os.path.join(d, label + '.png')
        if not taken:
            screenshot(pid, p, sc.get('crop'))
        g = os.path.join(GOLDEN, name, label + '.png')
        status = 'new'
        if not update_golden and os.path.exists(g):
            ratio, ok = compare(p, g, os.path.join(d, label + '.diff.png'), sc.get('tolerance', 0.03))
            status = f'{"match" if ok else "DIFFERS"} {ratio:.1%}'
            if not ok:
                res['problems'].append(f'{label} differs from golden by {ratio:.1%} (see {label}.diff.png)')
        if art:
            import find_art
            result, problem = find_art.check(p, art)
            if problem:
                res['problems'].append(f'{label}: {problem}')
                result = 'WRONG ' + result
            status = result if status == 'new' else f'{status}, {result}'
        res['shots'].append((label, p, status))
        log(f'[{name}] shot {label}: {status}')

    try:
        try:
            for st in sc.get('steps', []):
                verb, *args = st.split()
                if verb == 'wait':
                    time.sleep(float(args[0]))
                elif verb == 'press':
                    press(key_codes(args[0], bindings), float(args[1]) if len(args) > 1 else 0.08, pid)
                elif verb == 'down':   # hold keys across the next steps (released by up, or at the end)
                    codes = key_codes(args[0], bindings)
                    key_event(codes, True, pid)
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
                elif verb == 'breathe':
                    part = breathe(pid, key_codes('Confirm', bindings), float(args[0]))
                    log(f'[{name}] breathing game: feather in the frame {part or 0:.0%} of the time')
                    if part is None:
                        res['problems'].append('the breathing game did not show up')
                elif verb == 'seek':
                    keys = [key_codes(k, bindings) for k in (args[3] if len(args) > 3 else 'Confirm').split(',')]
                    if not seek(pid, keys, args[1], float(args[2]), os.path.join(d, args[0] + '.png')):
                        res['problems'].append(f'{args[1]} did not come up within {args[2]} s')
                    shot(args[0], args[1], taken=True)
                elif verb == 'checkpoints':
                    if not own:   # leaving the level is only safe where there is no save slot to load
                        res['problems'].append('checkpoints skipped: only in a game this tool started itself')
                        continue
                    open_checkpoints(bindings, pid)
                    for i, art in enumerate(args):
                        if i:
                            press(key_codes('MenuRight', bindings), 0.08, pid)
                            time.sleep(0.9)
                        shot(art, 'Checkpoints/' + art)
                elif verb == 'shot':
                    shot(*args)
        finally:
            if held:
                key_event(held, False)
        for rec, proc in recs:
            if proc.wait(timeout=120) != 0:
                res['problems'].append(f'recording {rec} failed (ffmpeg exit {proc.returncode})')
    except BaseException:
        for _, proc in recs:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
        raise
    if update_golden and not res['problems'] and res['shots']:
        target = os.path.join(GOLDEN, name)
        if os.path.islink(GOLDEN) or os.path.islink(target):
            raise ValueError('refusing to update a linked golden folder')
        os.makedirs(target, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target) as stage:
            for label, p, _ in res['shots']:
                shutil.copy2(p, os.path.join(stage, label + '.png'))
            for f in os.listdir(stage):
                os.replace(os.path.join(stage, f), os.path.join(target, f))
        res['shots'] = [(label, p, 'golden updated') for label, p, _ in res['shots']]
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


def play(chosen, setup, run, saves, bindings, flags):
    """Start the game with these settings, run the scenarios, close it again. Returns the report rows."""
    rows, pid, port = [], None, None
    appid = None
    own = saves is not None
    try:
        apply_settings(setup, saves)
        port = debug_port()
        if not own:   # e.g. Steam offline: the user starts it and presses "Play anyway"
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
            try:
                appid = open(APPID, 'x+b')
            except FileExistsError:
                pass   # Steam or the user already provided one
            else:
                appid.write(b'504230\n')
                appid.flush()
            subprocess.run(['open', '--env', f'EVEREST_SAVEPATH={os.path.join(run, "save")}', APP], check=True)
            wait = 180
        if not wait_rc(port, wait):
            raise RuntimeError(f'DebugRC did not answer on port {port} within {wait} s')
        candidate = game_pid()
        if not candidate:
            raise RuntimeError('DebugRC answered but the Celeste process was not found')
        if own and not is_isolated(candidate, run):
            raise RuntimeError('the game does not use the run\'s own save folder: stopped before any key press')
        pid = candidate
        time.sleep(setup.get('boot_wait', 5))
        for sc in chosen:
            if game_pid() != pid:
                raise RuntimeError('Celeste exited or restarted during the run')
            try:
                rows.append(run_scenario(sc, pid, port, bindings, run, '--update-golden' in flags, own))
            except Exception as e:  # noqa: BLE001 - keep going, report it
                rows.append({'name': sc['name'], 'what': sc.get('what', ''), 'shots': [], 'problems': [f'crashed: {e}']})
    finally:
        try:
            if pid and '--keep-open' not in flags:
                quit_game(pid, port)
        finally:
            if appid is not None:
                with appid:
                    appid.seek(0)
                    try:
                        if os.path.samestat(os.fstat(appid.fileno()), os.lstat(APPID)) and appid.read(8) == b'504230\n':
                            os.remove(APPID)
                    except FileNotFoundError:
                        pass
    return rows


def main():
    a = sys.argv[1:]
    if {'-h', '--help'} & set(a):   # never fall through to a run: that changes settings and starts the game
        print(__doc__)
        return
    unknown = [x for x in a if x.startswith('-') and x not in (
        '--list', '--dry-run', '--all', '--install', '--update-golden', '--keep-open', '--player-skin',
        '--silhouette-skin', '--no-launch', '--restore', '--general-skins', '--scenarios', '--full')]
    if unknown:
        sys.exit(f'unknown option {unknown[0]} (see --help)')

    def opt(name, default=None):
        if name in a:
            i = a.index(name)
            if a.count(name) != 1 or i + 1 == len(a) or a[i + 1].startswith('-'):
                sys.exit(f'{name} needs one value (see --help)')
            v = a[i + 1]
            del a[i:i + 2]
            return v
        return default
    if '--restore' in a:
        if len(a) != 2 or a[0] != '--restore':
            sys.exit('use --restore RUN on its own')
        run = opt('--restore')
        if game_pid():
            sys.exit('quit Celeste before restoring this run')
        for n in restore(run):
            print(n)
        print('run cleanup complete')
        return 0
    inst = opt('--install', 'none')
    if inst not in ('zip', 'sync', 'none'):
        sys.exit('--install needs zip, sync or none')
    skin = opt('--player-skin')
    sil = opt('--silhouette-skin')   # e.g. Default: compare with the vanilla ghost
    gen = opt('--general-skins')
    scen_file = opt('--scenarios')
    flags = {f for f in a if f.startswith('--')}
    names = [x for x in a if not x.startswith('--')]
    full = '--full' in flags
    if full and (names or any(x is not None for x in (scen_file, skin, sil, gen))):
        sys.exit('--full runs everything with the skins of the scenario files: leave out names and other options')
    setup, scenarios = load_all() if full else load_scenarios(scen_file)
    if not scenarios or any(not isinstance(s.get('name'), str) for s in scenarios):
        print('expected at least one named scenario')
        return 1
    if len({s['name'].casefold() for s in scenarios}) != len(scenarios):
        print('scenario names must be unique')
        return 1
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
    gaps = []
    if full:
        gaps, stale = coverage(scenarios)
        for g in gaps:
            print(f'not covered by any scenario: {g}')
        for g in stale:
            print(f'covers matches nothing (or a checkpoint/selfie, which needs a step of its own): {g}')
        gaps += stale
        print(f'coverage: {len(shipped()) - len(gaps)} of {len(shipped())} shipped things have a scenario'
              if gaps else f'coverage: all {len(shipped())} shipped things (not reachable in the game: '
              + '; '.join(f'{k}, {v}' for k, v in NOT_IN_GAME.items()) + ')')
    if '--dry-run' in flags:
        print(f'{len(chosen)} scenarios, {len(bad)} with problems; bindings: '
              + ', '.join(f'{k}={v[0]}' for k, v in bindings.items() if k in ('Jump', 'Dash', 'Talk', 'Confirm', 'Up')))
        return 1 if bad or gaps else 0
    if bad or gaps:
        return 1
    # a player skin is chosen before the game starts: one start per skin
    skins = list(dict.fromkeys((None if skin else sc.get('player_skin')) for sc in chosen))
    if len(skins) > 1 and '--keep-open' in flags:
        sys.exit('--keep-open works with one player skin at a time')
    if game_pid():
        sys.exit('Celeste is running: quit it first (settings are only safe to change while it is closed)')
    run = os.path.join(ROOT, 'build', 'test', datetime.now().strftime('%Y%m%d-%H%M%S'))
    os.makedirs(run, mode=0o700)
    own = '--no-launch' not in flags   # a game the user starts has the real save folder
    if own:
        os.mkdir(os.path.join(run, 'save'))   # identify an isolated run even if interrupted during backup
    backup(run)
    saves = isolated_saves(run) if own else None
    if own:
        write_debug_save(saves, setup)
    rows, notes, errors, cleanup_problems = [], [], [], []
    try:
        install(inst, run)
        for k in skins:
            part = [sc for sc in chosen if (None if skin else sc.get('player_skin')) == k]
            rows += play(part, dict(setup, player_skin=k) if k else setup, run, saves, bindings, flags)
            errors += log_errors()
            if os.path.exists(os.path.join(RES, 'log.txt')):
                shutil.copy2(os.path.join(RES, 'log.txt'), os.path.join(run, f'log{"-" + k if k else ""}.txt'))
    finally:
        if game_pid():
            print(f'after closing Celeste run: .venv/bin/python -I tools/ingame_test.py --restore {os.path.relpath(run, ROOT)}')
            if '--keep-open' not in flags:
                notes.append('Celeste is still running, cleanup deferred')
                cleanup_problems.append('still running')
        else:
            notes += restore(run, cleanup_problems)
    summary_sheet(run, rows)
    rep = write_report(run, rows, notes, errors)
    failed = [r['name'] for r in rows if r['problems']]
    print(f'\nreport: {os.path.relpath(rep, ROOT)}   ({len(rows) - len(failed)}/{len(rows)} clean'
          + (f', problems in: {", ".join(failed)}' if failed else '') + f', {len(errors)} log lines flagged)')
    return 1 if failed or cleanup_problems else 0


if __name__ == '__main__':
    sys.exit(main())
