#!/usr/bin/env node
// Nano Banana runner — drives the already-open Google Chrome (Gemini web) with native clicks,
// screenshots and on-screen text recognition. No DevTools, no debug port, no extensions.
//
//   node runner.mjs check  <jobdir>                 validate a job, no browser
//   node runner.mjs status <jobdir>                 print progress
//   node runner.mjs run    <jobdir> [options]       generate pending sheets
//
// run options:
//   --account auto|pro|plus   (default auto: Pro first, then Plus)
//   --only 01,05              only these sheet ids (folder names or their numeric prefix)
//   --max N                   stop after N generated sheets
//   --require-idle SEC        exit 13 if the Mac was used in the last SEC seconds (for scheduled runs)
//   --redo                    also re-generate sheets already marked generated (saved as _v2, _v3 …)
//
// Exit codes (also printed as the last line, JSON):
//   0  nothing left to do            10 both accounts limited (see next_reset)
//   2  only blocked/failed sheets    11 another run holds the lock
//   12 Gemini overloaded, try later  13 user is using the Mac (--require-idle)
//   20 lost the page (UI)            30 environment problem (Chrome missing, helper missing)
//
// A job is a folder whose sub-folders each hold prompt.txt and numbered images 1_*.png, 2_*.png …
// (attachment order = number). A gap (e.g. only 2_ and 3_) means "waiting for image 1": the sheet is
// skipped as blocked until you put the missing file there. Results go to
// tools/nano_banana/jobs/<job>/results/<sheet>.png, state to tools/nano_banana/jobs/<job>/state.json.
// Optional <jobdir>/job.json: { "results_dir": "...", "accounts": ["pro","plus"] }.

import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const CUAA = path.join(HERE, "bin", "cuaa");
const ACCOUNTS = {
  pro: { url: "https://gemini.google.com/u/1/app", plan: /^Pro$/ },
  plus: { url: "https://gemini.google.com/u/0/app", plan: /^Plus$/ },
};
// Fixed positions in the 1652-wide frame (screenshot of the 1440x875 window). Only used where no
// text can be found: the editor download icon and the place to click a finished image.
const FIXED = { openImage: [700, 650], download: [1407, 181], more: [1594, 175], back: [52, 178], replyRegion: [600, 560, 630, 260] };
const RX = {
  limit: /已达到上限|额度将于|上限|Limit reached|limit resets|Resets (at|on)|reached your limit|daily limit|create more images/i,
  overload: /暂时无法|暂时不可用|服务.*(繁忙|不可用)|稍后再试|出了点问题|temporarily|unavailable|overloaded|try again later|Something went wrong/i,
  generating: /正在(创建|生成|制作|绘制|思考|使用)|使用\s*Nano\s*Banana[^|]{0,6}生成|Generating with|Creating with|生成中|Creating your image|Generating|Evaluating|Analyzing|Refining|Drafting/i,
  imagePlaceholder: /描述你的图片|Describe your image/i,
  askPlaceholder: /问[问间]?\s*Gemini|Ask Gemini|输入\s*[@®]/i,
  createImage: /制作图片|Create images?|生成图片/i,
  refusal: /(cannot|can.t|unable to|not able to) (generate|create|render|output|produce)[^.|]{0,30}im ?ages?|image generation (is )?not available|(image|file|raster)[^.|]{0,25}output is (not available|unavailable)|无法(直接)?(生成|创建|制作|输出)[^。|]{0,8}图|不能(直接)?(生成|创建|制作|输出)[^。|]{0,8}图/i,
  editorSave: /^(保存|Save)$/i,
  editorPrompt: /描述要进行|要进行的修|描述.{0,4}修改|Describe (your )?(ed|ch)/i,
  downloadItem: /^.{0,2}(下载|Download)$/i,
  model: /Hydrogen/i,
  modelHigh: /Hydrogen\s*(高|High)/i,
  everyday: /日常帮助|Everyday/i,
  thinking: /思考等级|Thinking level/i,
  high: /^(高|High)$/i,
};

// ---------------------------------------------------------------- utilities
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const now = () => new Date();
const stamp = () => now().toTimeString().slice(0, 8);
function sh(cmd, args, opts = {}) {
  const r = spawnSync(cmd, args, { encoding: "utf8", maxBuffer: 64 << 20, ...opts });
  if (cmd === CUAA && r.status === 20) throw new Stop(20, "Chrome lost focus");
  if (r.error || r.status !== 0) throw new Error(path.basename(cmd) + " failed");
  return (r.stdout || "").trim();
}
function cuaa(action, ...args) {
  if (["key", "click", "clip", "pastekey", "pastetext"].includes(action)) requireChrome();
  return sh(CUAA, [action, ...args.map(String)]);
}
const record = (v) => v !== null && typeof v === "object" && !Array.isArray(v);
function readJSON(p, dflt) {
  const info = fs.lstatSync(p, { throwIfNoEntry: false });
  if (!info) return dflt;
  if (!info.isFile()) throw new Error("expected a regular file: " + p);
  const data = fs.readFileSync(p, "utf8");
  let result;
  try { result = JSON.parse(data); } catch { throw new Error("invalid JSON in " + p); }
  if (!record(result)) throw new Error("expected an object in " + p);
  return result;
}
function writeJSON(p, v, exclusive = false) {
  const dir = fs.mkdtempSync(p + ".tmp-");
  try {
    const tmp = path.join(dir, "data");
    fs.writeFileSync(tmp, JSON.stringify(v, null, 2) + "\n", { mode: 0o600, flag: "wx" });
    if (exclusive) fs.linkSync(tmp, p);
    else fs.renameSync(tmp, p);
  } finally { fs.rmSync(dir, { recursive: true, force: true }); }
}

let LOGFILE = null, EVID = null;
function log(m) {
  const s = `[${stamp()}] ${m}`;
  console.log(s);
  if (LOGFILE) {
    const { O_WRONLY, O_APPEND, O_CREAT, O_NOFOLLOW } = fs.constants;
    fs.appendFileSync(LOGFILE, s + "\n", { flag: O_WRONLY | O_APPEND | O_CREAT | O_NOFOLLOW, mode: 0o600 });
  }
}

// ---------------------------------------------------------------- job model
function loadJob(jobdir) {
  jobdir = path.resolve(jobdir);
  if (!fs.existsSync(jobdir)) throw new Error("job folder not found: " + jobdir);
  const cfg = readJSON(path.join(jobdir, "job.json"), {});
  if (cfg.accounts !== undefined && (!Array.isArray(cfg.accounts) || !cfg.accounts.length ||
      cfg.accounts.some((a) => typeof a !== "string" || !Object.hasOwn(ACCOUNTS, a))))
    throw new Error("invalid accounts in job.json");
  if (cfg.results_dir !== undefined && (typeof cfg.results_dir !== "string" || !cfg.results_dir.trim()))
    throw new Error("invalid results_dir in job.json");
  // state and results live in the runner folder, so the task folder keeps only images + prompt.txt
  const home = path.join(HERE, "jobs", path.basename(jobdir));
  const resultsDir = cfg.results_dir ? path.resolve(jobdir, cfg.results_dir) : path.join(home, "results");
  const sheets = [];
  for (const name of fs.readdirSync(jobdir).sort()) {
    const dir = path.join(jobdir, name);
    if (name.startsWith("_") || name.startsWith(".")) continue;
    const entry = fs.lstatSync(dir);
    if (entry.isSymbolicLink()) throw new Error("linked job input: " + name);
    if (!entry.isDirectory()) continue;
    const promptFile = path.join(dir, "prompt.txt");
    const info = fs.lstatSync(promptFile, { throwIfNoEntry: false });
    if (!info) continue;
    if (!info.isFile()) throw new Error("expected a regular prompt file in " + name);
    const imgs = fs.readdirSync(dir)
      .map((f) => ({ f, m: f.match(/^(\d+)_.*\.(png|jpe?g|webp)$/i) }))
      .filter((x) => x.m)
      .map((x) => ({ n: Number(x.m[1]), file: path.join(dir, x.f) }))
      .sort((p, q) => p.n - q.n);
    const issues = [];
    let top = 0;
    for (const { n, file } of imgs) {
      if (!fs.lstatSync(file).isFile()) throw new Error("expected a regular image file in " + name);
      if (!Number.isSafeInteger(n) || n < 1) issues.push("invalid image number");
      else if (n === top) issues.push("duplicate image " + n);
      else {
        if (n > top + 1) issues.push("missing image " + (top + 1) + (n > top + 2 ? "-" + (n - 1) : ""));
        top = n;
      }
    }
    const prompt = fs.readFileSync(promptFile, "utf8").trim();
    if (!prompt) issues.push("empty prompt.txt");
    if (!imgs.length) issues.push("no numbered images");
    sheets.push({ id: name, dir, files: imgs.map((x) => x.file), issues, top, prompt });
  }
  if (!sheets.length) throw new Error("no sheets with prompt.txt in job folder");
  return { jobdir, name: path.basename(jobdir), cfg, resultsDir, sheets, statePath: path.join(home, "state.json"), home };
}

function lint(sheet) {
  const issues = [...sheet.issues];
  const refs = [...sheet.prompt.matchAll(/image\s+(\d+)|图\s*(\d+)/gi)].map((m) => Number(m[1] || m[2]));
  const maxRef = refs.length ? Math.max(...refs) : 0;
  const count = sheet.top;
  if (maxRef > count) issues.push(`prompt mentions image ${maxRef} but only ${count} attached`);
  if (count > 0 && maxRef > 0 && maxRef < count) issues.push(`image ${count} attached but the prompt never mentions it`);
  return issues;
}

function loadState(job) {
  const st = readJSON(job.statePath, { sheets: {}, accounts: {} });
  if (!record(st.sheets) || (st.accounts !== undefined && !record(st.accounts)))
    throw new Error("invalid job state: " + job.statePath);
  st.accounts ??= {};
  st.sheets = Object.assign(Object.create(null), st.sheets);
  for (const s of job.sheets) {
    if (!Object.hasOwn(st.sheets, s.id)) st.sheets[s.id] = { status: "pending", attempts: 0 };
    if (!["pending", "retry", "in_progress", "generated", "failed"].includes(st.sheets[s.id]?.status))
      throw new Error("invalid sheet state for " + s.id);
  }
  return st;
}
function saveState(job, st) { st.updated = now().toISOString(); fs.mkdirSync(job.home, { recursive: true }); writeJSON(job.statePath, st); }

function summary(job, st) {
  const c = {};
  for (const s of job.sheets) {
    const k = s.issues.length && ["pending", "retry"].includes(st.sheets[s.id].status) ? "blocked" : st.sheets[s.id].status;
    (c[k] ??= []).push(s.id);
  }
  return c;
}

// ---------------------------------------------------------------- screen
let B = null; // window bounds in points
function bounds() {
  const out = cuaa("winbounds", "Google Chrome");
  if (!out || out === "none") return null;
  const [x, y, w, h] = out.split(/\s+/).map(Number);
  if (![x, y, w, h].every(Number.isFinite) || w <= 0 || h <= 0) return null;
  return { x, y, w, h };
}
function requireChrome() {
  if (cuaa("frontapp") !== "Google Chrome") throw new Stop(20, "Chrome lost focus");
  const current = bounds();
  if (!current || !B || ["x", "y", "w", "h"].some((k) => current[k] !== B[k]))
    throw new Stop(20, "Chrome window moved or changed");
}
const k = () => B.w / 1652;                // frame px -> points
function clickF(fx, fy) { cuaa("click", Math.round(B.x + fx * k()), Math.round(B.y + fy * k())); }
function key(vk, mods) { mods ? cuaa("key", vk, mods) : cuaa("key", vk); }
const ESC = 53, RETURN = 36, L = 37;

let shotN = 0;
function shot(tag) {
  requireChrome();
  const p = path.join(EVID, `${String(++shotN).padStart(4, "0")}_${tag}.png`);
  sh("screencapture", ["-x", "-o", "-R" + [B.x, B.y, B.w, B.h].join(","), p]);
  return p;
}
// OCR a screenshot; returns tokens in the 1652 frame.
function read(png) {
  const imgW = Number(sh("sips", ["-g", "pixelWidth", png]).split(/\s+/).pop()) || B.w * 2;
  const s = 1652 / imgW;
  let toks = [];
  try { toks = JSON.parse(cuaa("ocr", png)); } catch {}
  const items = toks.map((t) => ({ t: t.t.trim(), x: t.x * s, y: t.y * s, w: t.w * s, h: t.h * s, cx: (t.x + t.w / 2) * s, cy: (t.y + t.h / 2) * s }));
  // main = the chat area only: sidebar chat titles must never look like a limit or error message
  const main = items.filter((i) => i.cx > 300 && i.cy > 120);
  return { png, s, items, text: main.map((i) => i.t).join(" | ") };
}
const find = (page, rx, area) => page.items.find((i) => rx.test(i.t) && (!area || (i.cx >= area[0] && i.cy >= area[1] && i.cx <= area[2] && i.cy <= area[3])));
function look(tag) { return read(shot(tag)); }
function regionStats(page, [x, y, w, h]) {
  const out = cuaa("stats", page.png, x / page.s, y / page.s, w / page.s, h / page.s);
  const m = out.match(/white=([\d.]+) lit=([\d.]+)/);
  return m ? { white: +m[1], lit: +m[2] } : { white: 0, lit: 0 };
}
function brightnessAt(page, item) {
  // brightest pixel across the token's middle row: greyed-out menu items stay dim
  let best = 0;
  for (let f = 0.1; f <= 0.9; f += 0.1) {
    const v = cuaa("px", page.png, (item.x + item.w * f) / page.s, item.cy / page.s).split(" ").map(Number);
    best = Math.max(best, ...v.filter((n) => !isNaN(n)));
  }
  return best;
}

// "额度将于 16:28 重置" / "Resets at 4:28 PM" / "额度将于12月7日重置" / "Resets on 7 Dec"
function parseReset(text) {
  const t = now();
  // the banner is often cut off ("Resets at 01:1"): a one-digit minute is read as its latest value (01:19)
  let m = text.match(/(上午|下午)?\s*(\d{1,2})[:：](\d{1,2})\s*(AM|PM)?/i);
  if (m && RX.limit.test(text)) {
    let h = Number(m[2]); const min = m[3].length === 1 ? Number(m[3]) * 10 + 9 : Number(m[3]);
    if (/PM|下午/i.test((m[1] || "") + (m[4] || "")) && h < 12) h += 12;
    if (/AM|上午/i.test((m[1] || "") + (m[4] || "")) && h === 12) h = 0;
    const d = new Date(t); d.setHours(h, min, 0, 0);
    if (d <= t) d.setDate(d.getDate() + 1);
    return d;
  }
  const mon = { jan: 0, feb: 1, mar: 2, apr: 3, may: 4, jun: 5, jul: 6, aug: 7, sep: 8, oct: 9, nov: 10, dec: 11 };
  m = text.match(/(\d{1,2})\s*月\s*(\d{1,2})\s*日/) ;
  let month = null, day = null;
  if (m) { month = Number(m[1]) - 1; day = Number(m[2]); }
  else if ((m = text.match(/(\d{1,2})\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)/i))) { day = Number(m[1]); month = mon[m[2].toLowerCase()]; }
  else if ((m = text.match(/(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+(\d{1,2})/i))) { day = Number(m[2]); month = mon[m[1].toLowerCase().slice(0, 3)]; }
  if (month !== null) {
    const d = new Date(t.getFullYear(), month, day, 0, 5, 0);
    if (d < t && t - d > 86400e3) d.setFullYear(d.getFullYear() + 1);
    return d;
  }
  return null;
}

class Stop extends Error { constructor(code, msg, extra = {}) { super(msg); this.code = code; this.extra = extra; } }
class SheetFail extends Error { constructor(kind, msg, extra = {}) { super(msg); this.kind = kind; this.extra = extra; } }

// ---------------------------------------------------------------- page steps
async function ensureFront() {
  for (let i = 0; i < 5; i++) {
    if (cuaa("frontapp") === "Google Chrome") return;
    if (i < 2) cuaa("activate", "com.google.Chrome");
    else sh("osascript", ["-e", 'tell application id "com.google.Chrome" to activate']);
    await sleep(1200);
  }
  if (cuaa("frontapp") !== "Google Chrome") throw new SheetFail("ui", "cannot bring Chrome to the front");
}

function checkLimit(page, acct) {
  if (!RX.limit.test(page.text)) return;
  const reset = parseReset(page.text) || new Date(Date.now() + 60 * 60e3);
  throw new SheetFail("quota", `${acct} limited (reset ${reset.toLocaleString()})`, { reset: reset.toISOString() });
}

// Fresh chat on the account: address bar -> /u/N/app. Also clears editors, menus and stray chats.
async function openFresh(acct, id) {
  await ensureFront();
  key(ESC); await sleep(250); key(ESC); await sleep(250);
  key(L, "cmd"); await sleep(500);
  cuaa("pastetext", ACCOUNTS[acct].url); await sleep(400);
  key(RETURN);
  for (let i = 0; i < 6; i++) {
    await sleep(i === 0 ? 5000 : 2000);
    const page = look(`${id}_open${i}`);
    checkLimit(page, acct);
    const plan = page.items.find((t) => /^(Pro|Plus|Ultra)$/.test(t.t) && t.cx < 300 && t.cy > 850);
    if (plan && !ACCOUNTS[acct].plan.test(plan.t)) throw new SheetFail("ui", `wrong account: page shows ${plan.t}, expected ${acct}`);
    const ask = find(page, RX.askPlaceholder) || find(page, RX.imagePlaceholder);
    if (ask) return { page, ask };
    if (i === 5 && find(page, /^(对话|Chat)$/))
      throw new Stop(20, "cannot confirm an empty composer. Check for a draft before resuming");
  }
  throw new SheetFail("ui", "new chat did not appear");
}

async function enterImageMode(acct, id, ask) {
  for (let attempt = 0; attempt < 2; attempt++) {
    let page = look(`${id}_pre_img${attempt}`);
    if (find(page, RX.imagePlaceholder)) return page;
    const anchor = find(page, RX.askPlaceholder) || ask;
    // the "+" sits just left of the placeholder text, on the composer's bottom row in image mode.
    // OCR often merges the "+" into the placeholder token ("十问问 Gemini"), so there x is the plus.
    const merged = /^[十＋+]/.test(anchor.t.trim());
    clickF(merged ? anchor.x + 13 : anchor.x - 28, anchor.cy); await sleep(1500);
    page = look(`${id}_menu${attempt}`);
    checkLimit(page, acct);
    const item = find(page, RX.createImage);
    if (!item) { key(ESC); await sleep(500); continue; }
    const glow = brightnessAt(page, item);
    log(`${id} "${item.t}" brightness ${glow}`);
    clickF(item.cx, item.cy); await sleep(2200);
    page = look(`${id}_img${attempt}`);
    checkLimit(page, acct);
    if (find(page, RX.imagePlaceholder)) return page;
    key(ESC); await sleep(500);
    if (glow < 120) throw new SheetFail("quota", `${acct}: "${item.t}" is greyed out and does nothing (image quota used up)`, { reset: null });
  }
  throw new SheetFail("ui", "could not switch the composer to image mode");
}

async function ensureModel(acct, id, page) {
  if (find(page, RX.modelHigh)) return page;
  log(`${id} model chip reads "${(page.items.find((t) => RX.model.test(t.t)) || {}).t || "?"}" -> setting Hydrogen High`);
  const placeholder = find(page, RX.imagePlaceholder);
  const chipArea = [placeholder.x + 300, placeholder.cy - 10, 1400, placeholder.cy + 120];
  const findChip = () => page.items.find((t) => t.cx > chipArea[0] && t.cx < chipArea[2] && t.cy > chipArea[1] && t.cy < chipArea[3] && /[A-Za-z一-鿿]{3,}/.test(t.t) && !RX.imagePlaceholder.test(t.t) && !/宽高比|格式|Aspect|Format|图片|Image/i.test(t.t));
  // Dec 2026: 制作图片 opens the dedicated /image page (Nano Banana), which has no model chip at all.
  if (!RX.model.test(page.text) && !findChip()) { log(`${id} no model chip (image page): using Gemini's image model`); return page; }
  const clickChip = () => {
    const chip = findChip();
    if (!chip) throw new SheetFail("ui", "model chip not found");
    clickF(chip.cx, chip.cy);
  };
  clickChip(); await sleep(1400);
  let menu = look(`${id}_model_a`);
  const everyday = find(menu, RX.everyday);
  if (everyday) { clickF(everyday.cx, everyday.cy); await sleep(1500); }
  page = look(`${id}_model_b`);
  if (!find(page, RX.thinking)) { clickChip(); await sleep(1400); }
  menu = look(`${id}_model_c`);
  const thinking = find(menu, RX.thinking);
  if (!thinking) { key(ESC); throw new SheetFail("ui", "thinking-level entry not found in the model menu"); }
  clickF(thinking.cx, thinking.cy); await sleep(1300);
  menu = look(`${id}_model_d`);
  const high = menu.items.filter((t) => RX.high.test(t.t)).sort((p, q) => Math.abs(p.cy - thinking.cy) - Math.abs(q.cy - thinking.cy))[0];
  if (!high) { key(ESC); throw new SheetFail("ui", "'High' option not found"); }
  clickF(high.cx, high.cy); await sleep(1100);
  key(ESC); await sleep(400);
  page = look(`${id}_model_e`);
  if (!find(page, RX.imagePlaceholder)) throw new SheetFail("ui", "image mode lost while setting the model");
  if (!find(page, RX.modelHigh)) throw new SheetFail("ui", "model still not Hydrogen High");
  return page;
}

async function stageAndSend(sheet, page) {
  const ph = find(page, RX.imagePlaceholder);
  clickF(ph.cx, ph.cy); await sleep(600);
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "nbr-"));
  try { await pasteImages(sheet, tmp); }
  finally { fs.rmSync(tmp, { recursive: true, force: true }); }
  cuaa("pastetext", sheet.prompt); await sleep(1800);
  key(RETURN); await sleep(5000);
  let after = look(`${sheet.id}_sent`);
  if (find(after, RX.imagePlaceholder) && !RX.generating.test(after.text)) {
    // still on the composer with nothing moving: one more Return
    key(RETURN); await sleep(5000);
    after = look(`${sheet.id}_sent2`);
  }
  return after;
}

async function pasteImages(sheet, tmp) {
  for (const f of sheet.files) {
    if (!fs.lstatSync(sheet.dir).isDirectory() || !fs.lstatSync(f).isFile())
      throw new Error("sheet input changed before upload: " + sheet.id);
    let src = f;
    if (!/\.png$/i.test(f)) { src = path.join(tmp, path.basename(f) + ".png"); sh("sips", ["-s", "format", "png", f, "--out", src]); }
    if (cuaa("clip", src) !== "clipped") throw new SheetFail("ui", "clipboard refused " + path.basename(f));
    cuaa("pastekey"); await sleep(3200);
  }
}

async function waitForImage(acct, sheet) {
  let lastText = "", sameCount = 0, imageSeen = 0;
  for (let t = 0; t <= 420; t += 15) {
    await sleep(t === 0 ? 45000 : 15000);
    const page = look(`${sheet.id}_wait`);
    checkLimit(page, acct);
    if (RX.refusal.test(page.text.replace(/\s+/g, " "))) throw new SheetFail("text", "Gemini refused in text: " + (page.text.replace(/\s+/g, " ").match(RX.refusal) || [""])[0]);
    if (RX.overload.test(page.text)) throw new SheetFail("overload", "Gemini says the image service is unavailable");
    const st = regionStats(page, FIXED.replyRegion);
    log(`${sheet.id} wait ${t + 45}s lit=${st.lit.toFixed(2)} white=${st.white.toFixed(2)}`);
    if (st.lit > 0.2 && !RX.generating.test(page.text)) { if (++imageSeen >= 2) return page; continue; }
    imageSeen = 0;
    const reply = page.items.filter((i) => i.cy > 300 && i.cx > 500 && !RX.imagePlaceholder.test(i.t)).map((i) => i.t).join(" ");
    if (!RX.generating.test(page.text) && st.lit < 0.12 && reply.length > 40 && reply === lastText) {
      if (++sameCount >= 3) throw new SheetFail("text", "Gemini replied with text only: " + reply.slice(0, 160));
    } else sameCount = 0;
    lastText = reply;
  }
  throw new SheetFail("text", "no image after 7 minutes");
}

function downloads() {
  const dl = path.join(os.homedir(), "Downloads");
  return fs.readdirSync(dl, { withFileTypes: true })
    .filter((f) => f.isFile() && /^Gemini_Generated_Image.*\.(png|jpe?g|webp)$/i.test(f.name))
    .map((f) => path.join(dl, f.name));
}

function newDownload(before) {
  const fresh = downloads().filter((f) => !before.has(f));
  if (fresh.length > 1) throw new Stop(20, "multiple downloads arrived, check Downloads");
  return fresh[0];
}

async function download(sheet, outPath) {
  let before;
  const grab = (f) => {
    const dir = fs.mkdtempSync(path.join(path.dirname(outPath), ".download-"));
    try {
      const tmp = path.join(dir, "result.png");
      sh("sips", ["-s", "format", "png", f, "--out", tmp]);
      if (!fs.lstatSync(tmp).size) throw new Error("empty download");
      fs.linkSync(tmp, outPath);
      return true;
    } catch {
      throw new Stop(20, "could not save the result. Check Downloads and the results folder");
    } finally { fs.rmSync(dir, { recursive: true, force: true }); }
  };
  for (let n = 0; n < 3; n++) {
    if (before) { const f = newDownload(before); if (f && grab(f)) return true; } // a late file from the previous click

    // Nano Banana 3 puts a caption above the image: click the image itself, found by the guide's
    // title/labels printed in it (e.g. "Badeline boss", "1. boss00"); fall back to the fixed spot
    const cur = look(`${sheet.id}_find${n}`);
    const lab = cur.items.filter((i) => /boss\s?\d|Badeline|frames at|animation order/i.test(i.t) && i.cy > 450 && i.cy < 800 && i.cx > 450).sort((p, q) => p.cy - q.cy)[0];
    if (lab) clickF(Math.min(lab.cx, 900), lab.cy + 40 + n * 12); else clickF(FIXED.openImage[0], FIXED.openImage[1] + n * 40);
    await sleep(3500);
    let page = look(`${sheet.id}_editor${n}`);
    // Nano Banana 3 chat: hovering the image shows "修改 | share | copy | download" along its top edge
    // (translucent, OCR can't read it). Find the card's right edge on the row just above the first
    // cell label; the download button sits ~30 px inside that edge, level with the label.
    const lab1 = (() => {
      const inCard = (i) => i.cy > 450 && i.cy < 800 && i.cx > 450 && i.cx < 1000;
      const l = cur.items.filter((i) => inCard(i) && /^\s*1\.\s*b|^\s*1\.\s*\w+\d{2}$/i.test(i.t)).sort((p, q) => p.cy - q.cy)[0];
      if (l) return { cx: l.cx, cy: l.cy };
      const t = cur.items.filter((i) => inCard(i) && /px frames|frames at|\(\d\/\d\)|（\d\/\d）|animation order/i.test(i.t)).sort((p, q) => p.cy - q.cy)[0];
      return t ? { cx: Math.min(t.cx, 800), cy: t.cy + 18 } : null; // label row sits ~18 px under the title
    })();
    if (lab1 && !find(page, RX.editorPrompt)) {
      let edge = 0;
      for (let x = 1450; x > lab1.cx; x -= 4) { if (regionStats(cur, [x, lab1.cy - 12, 4, 8]).lit > 0.5) { edge = x; break; } }
      if (edge) {
        // a click on the image body opens the editor (the first click often only focuses the chat)
        log(`${sheet.id} image card edge x=${edge}: clicking the image body at ${edge - 150},${Math.round(lab1.cy + 60)}`);
        clickF(edge - 150, lab1.cy + 60); await sleep(3500);
        page = look(`${sheet.id}_editor${n}b`);
      }
    }
    const oldEditor = find(page, RX.editorSave, [1300, 100, 1652, 260]);
    if (!oldEditor && !find(page, RX.editorPrompt)) { log(`${sheet.id} editor not open`); key(ESC); await sleep(8000); continue; }
    before ??= new Set(downloads());
    if (oldEditor) clickF(...FIXED.download);
    else {
      // Dec 2026 editor: download lives in the "..." menu at the top right
      clickF(...FIXED.more); await sleep(1500);
      const menu = look(`${sheet.id}_more${n}`);
      const item = find(menu, RX.downloadItem, [1100, 150, 1652, 600]) || find(menu, RX.downloadItem);
      log(`${sheet.id} more-menu: ${item ? "download at " + Math.round(item.cx) + "," + Math.round(item.cy) : "no download item; tokens: " + menu.items.filter((i) => i.cx > 1100 && i.cy < 600).map((i) => i.t).join(" | ")}`);
      if (!item) { key(ESC); await sleep(1000); continue; }
      clickF(item.cx, item.cy);
    }
    for (let i = 0; i < 30; i++) {
      await sleep(2000);
      const f = newDownload(before);
      if (f) { await sleep(1000); if (grab(f)) return true; }
    }
    log(`${sheet.id} download not in ~/Downloads after 60 s`);
    key(ESC); await sleep(800);
  }
  return false;
}

function leaveEditor() { key(ESC); spawnSync("sleep", ["0.4"]); key(ESC); }

function outFile(job, sheet) {
  fs.mkdirSync(job.resultsDir, { recursive: true });
  let p = path.join(job.resultsDir, sheet.id + ".png");
  for (let v = 2; fs.existsSync(p); v++) p = path.join(job.resultsDir, `${sheet.id}_v${v}.png`);
  return p;
}

async function runSheet(job, sheet, acct) {
  const { ask } = await openFresh(acct, sheet.id);
  let page = await enterImageMode(acct, sheet.id, ask);
  page = await ensureModel(acct, sheet.id, page);
  await stageAndSend(sheet, page);
  await waitForImage(acct, sheet);
  const out = outFile(job, sheet);
  const ok = await download(sheet, out);
  leaveEditor();
  if (!ok) throw new SheetFail("ui", "download did not arrive");
  return out;
}

// ---------------------------------------------------------------- main loop
function lock() {
  const p = path.join(HERE, "run.lock");
  const old = readJSON(p, null);
  if (old) {
    if (!Number.isSafeInteger(old.pid) || old.pid <= 0) throw new Error("invalid run.lock");
    try { process.kill(old.pid, 0); return null; }
    catch (e) { if (e.code !== "ESRCH") return null; }
    // Only one runner may remove a stale lock. Recheck ownership while holding the link.
    const guard = p + ".reap";
    try { fs.linkSync(p, guard); }
    catch (e) { if (["EEXIST", "ENOENT"].includes(e.code)) return null; throw e; }
    try {
      if (readJSON(p, {}).pid !== old.pid) return null;
      fs.unlinkSync(p);
    } finally { fs.unlinkSync(guard); }
  }
  try { writeJSON(p, { pid: process.pid, at: now().toISOString() }, true); }
  catch (e) { if (e.code === "EEXIST") return null; throw e; }
  return p;
}

function nextAccount(st, order) {
  const t = Date.now();
  return order.find((a) => !st.accounts[a]?.limitedUntil || Date.parse(st.accounts[a].limitedUntil) <= t);
}
function earliestReset(st, order) {
  return order.map((a) => st.accounts[a]?.limitedUntil).filter(Boolean).sort()[0] || null;
}

async function cmdRun(job, opts) {
  const st = loadState(job);
  const order = opts.account === "auto" ? (job.cfg.accounts || ["pro", "plus"]) : [opts.account];
  const only = opts.only ? opts.only.split(",").map((s) => s.trim()) : null;
  const matches = (s, o) => s.id === o || s.id.startsWith(o + "_");
  if (only?.some((o) => !job.sheets.some((s) => matches(s, o)))) throw new Error("unknown sheet in --only");
  const selected = job.sheets.filter((s) => !only || only.some((o) => matches(s, o)));
  const todo = selected.filter((s) => {
    const status = st.sheets[s.id].status;
    return status === "pending" || status === "retry" || (opts.redo && status === "generated");
  });
  const runnable = todo.filter((s) => !s.issues.length);
  const finish = (code, msg, extra = {}) => {
    saveState(job, st);
    const c = summary(job, st);
    const res = { exit: code, message: msg, job: job.name, ...Object.fromEntries(Object.entries(c).map(([kk, v]) => [kk, v.length])), next_reset: earliestReset(st, order), results_dir: job.resultsDir, ...extra };
    log(msg);
    console.log(JSON.stringify(res));
    return code;
  };
  const stuck = () => selected.some((s) => ["failed", "in_progress"].includes(st.sheets[s.id].status) ||
    (s.issues.length && (opts.redo || st.sheets[s.id].status !== "generated")));
  if (!runnable.length) return stuck() ? finish(2, "blocked, failed or interrupted sheets need review") : finish(0, "nothing left to do");
  if (!nextAccount(st, order)) return finish(10, "all accounts are limited; not touching Chrome");
  if (opts.requireIdle) {
    const idle = Number(cuaa("idle"));
    if (idle < opts.requireIdle) return finish(13, `Mac was used ${idle}s ago; skipping this run`);
  }
  B = bounds();
  if (!B) return finish(30, "Google Chrome window not found (open Chrome with the Gemini tab first)");

  let produced = 0, uiFails = 0, overloads = 0;
  for (const sheet of runnable) {
    if (opts.max && produced >= opts.max) break;
    let tries = 0;
    while (true) {
      const acct = nextAccount(st, order);
      if (!acct) return finish(10, "all accounts are limited");
      const rec = st.sheets[sheet.id];
      rec.status = "in_progress"; rec.attempts = (rec.attempts || 0) + 1; rec.account = acct; saveState(job, st);
      log(`sheet ${sheet.id} on ${acct} (attempt ${rec.attempts})`);
      try {
        B = bounds();
        if (!B) throw new Stop(20, "Chrome window disappeared");
        const out = await runSheet(job, sheet, acct);
        Object.assign(rec, { status: "generated", file: out, at: now().toISOString(), error: undefined, textFails: undefined });
        saveState(job, st);
        log(`sheet ${sheet.id} OK -> ${out}`);
        produced++; uiFails = 0; overloads = 0;
        break;
      } catch (e) {
        if (e instanceof Stop) {
          rec.error = e.message;
          return finish(e.code, e.message);
        }
        if (!(e instanceof SheetFail)) { rec.status = "pending"; rec.error = String(e.stack || e); saveState(job, st); throw e; }
        leaveEditor();
        rec.error = `${e.kind}: ${e.message}`;
        log(`sheet ${sheet.id} ${e.kind}: ${e.message}`);
        rec.attempts -= e.kind === "quota" ? 1 : 0; // a quota hit is not the sheet's fault
        if (e.kind === "quota") {
          // never trust a reset that is already past or missing: back off at least 30 min
          // (a reset read off the banner and still ahead is trusted, +2 min; anything else: 30 min)
          const r = e.extra.reset ? Date.parse(e.extra.reset) : 0;
          const until = r > Date.now() + 60e3 ? Math.max(r + 2 * 60e3, Date.now() + 5 * 60e3) : Date.now() + 30 * 60e3;
          st.accounts[acct] = { limitedUntil: new Date(until).toISOString(), seen: e.message };
          rec.status = "pending"; saveState(job, st);
          continue; // try the other account
        }
        if (e.kind === "overload") {
          rec.status = "pending"; saveState(job, st);
          if (++overloads >= 3) return finish(12, "image service unavailable 3 times in a row");
          log("overloaded: waiting 4 min"); await sleep(4 * 60e3);
          continue;
        }
        if (e.kind === "text") {
          tries++;
          rec.textFails = (rec.textFails || 0) + 1;
          rec.status = rec.textFails >= 3 ? "failed" : "retry"; saveState(job, st);
          if (tries < 2 && rec.status === "retry") continue; // fresh chat, same sheet
          break;
        }
        // ui
        rec.status = "pending"; saveState(job, st);
        if (++uiFails >= 2) return finish(20, "lost the page twice in a row; see evidence screenshots", { evidence: EVID });
        tries++;
        if (tries < 2) continue;
        break;
      }
    }
  }
  const left = selected.filter((s) => ["pending", "retry"].includes(st.sheets[s.id].status) && !s.issues.length).length;
  if (left && opts.max && produced >= opts.max) return finish(0, `stopped after --max ${opts.max}; ${left} left`, { produced });
  // a sheet still pending or in "retry" (a text-only reply, fewer than 3 so far) runs again next time:
  // that is not exit 2, which tells wrappers (nb-loop, nb-rolls) to give up
  if (left) return finish(0, `${produced} generated this run; ${left} to run again`, { produced });
  return finish(stuck() ? 2 : 0, `${produced} generated this run`, { produced });
}

function parseArgs(argv) {
  const o = { account: "auto" };
  const pos = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--redo") o.redo = true;
    else if (["--account", "--only", "--max", "--require-idle"].includes(a)) {
      const v = argv[++i]?.trim();
      if (!v || v.startsWith("--")) throw new Error("missing value for " + a);
      if (a === "--account") {
        if (v !== "auto" && !Object.hasOwn(ACCOUNTS, v)) throw new Error("unknown account");
        o.account = v;
      } else if (a === "--only") {
        if (v.split(",").some((id) => !id.trim())) throw new Error("empty sheet id");
        o.only = v;
      } else {
        if (!/^\d+$/.test(v) || !Number.isSafeInteger(Number(v)) || (a === "--max" && !Number(v)))
          throw new Error("invalid value for " + a);
        o[a === "--max" ? "max" : "requireIdle"] = Number(v);
      }
    } else if (a.startsWith("-") || pos.length === 2) throw new Error("unexpected argument " + a);
    else pos.push(a);
  }
  return [pos, o];
}

async function main() {
  const [[cmd, jobdir], opts] = parseArgs(process.argv.slice(2));
  if (!cmd || !jobdir) { console.log("usage: node runner.mjs check|status|run <jobdir> [--account auto|pro|plus] [--only ids] [--max N] [--require-idle SEC] [--redo]"); return 30; }
  if (cmd === "run" && !fs.existsSync(CUAA)) { console.log(JSON.stringify({ exit: 30, message: "helper missing: run bin/build.sh" })); return 30; }
  const job = loadJob(jobdir);
  if (cmd === "check") {
    let bad = 0;
    for (const s of job.sheets) {
      const issues = lint(s);
      if (issues.length) bad++;
      console.log(`${issues.length ? "!!" : "ok"} ${s.id}: ${s.files.length} image(s)${issues.length ? " — " + issues.join("; ") : ""}`);
    }
    console.log(`${job.sheets.length} sheets, ${bad} with issues; results -> ${job.resultsDir}`);
    return bad ? 2 : 0;
  }
  if (cmd === "status") {
    const st = loadState(job);
    const c = summary(job, st);
    for (const [kk, v] of Object.entries(c)) console.log(`${kk.padEnd(11)} ${v.length}  ${v.join(" ")}`);
    for (const [a, v] of Object.entries(st.accounts)) console.log(`account ${a}: limited until ${v.limitedUntil}`);
    for (const s of job.sheets) if (st.sheets[s.id].error && st.sheets[s.id].status !== "generated") console.log(`  ${s.id}: ${st.sheets[s.id].error}`);
    return 0;
  }
  if (cmd !== "run") { console.log("unknown command " + cmd); return 30; }
  const lockPath = lock();
  if (!lockPath) { console.log(JSON.stringify({ exit: 11, message: "another run is active" })); return 11; }
  try {
    prepareLogs(job);
    return await cmdRun(job, opts);
  } finally {
    if (readJSON(lockPath, {}).pid === process.pid) fs.rmSync(lockPath, { force: true });
  }
}

function prepareLogs(job) {
  const day = now().toISOString().slice(0, 10);
  const evidence = path.join(HERE, "evidence");
  for (const dir of [path.join(HERE, "logs"), evidence]) {
    fs.mkdirSync(dir, { recursive: true, mode: 0o700 });
    if (!fs.lstatSync(dir).isDirectory()) throw new Error("expected local directory: " + dir);
  }
  LOGFILE = path.join(HERE, "logs", `${job.name}-${day}.log`);
  const time = now().toISOString().slice(0, 19).replace(/:/g, "-");
  EVID = fs.mkdtempSync(path.join(evidence, job.name + "-" + time + "-"));
  const cutoff = Date.now() - 3 * 86400e3;
  for (const d of fs.readdirSync(evidence, { withFileTypes: true })) {
    if (!d.isDirectory() || !/-\d{4}-\d\d-\d\dT\d\d-\d\d-\d\d(-[a-z0-9]{6})?$/i.test(d.name)) continue;
    const p = path.join(evidence, d.name);
    if (fs.lstatSync(p).mtimeMs >= cutoff) continue;
    for (const file of fs.readdirSync(p, { withFileTypes: true })) {
      if (!file.isFile() || !/^\d{4,}_.+\.png$/.test(file.name)) continue;
      const shot = path.join(p, file.name);
      if (fs.lstatSync(shot).mtimeMs < cutoff) fs.unlinkSync(shot);
    }
    if (!fs.readdirSync(p).length) fs.rmdirSync(p);
  }
}

main().then((c) => process.exit(c ?? 0), (e) => { console.error(e); console.log(JSON.stringify({ exit: 30, message: String(e.message || e) })); process.exit(30); });
