// End-to-end click test for q-core.html, driven through headless Google Chrome via raw CDP.
// Usage: node scripts/e2e_qcore.mjs docs/widget/q-core.html     Exit code 0 = all checks passed.
import { spawn } from "node:child_process";
import { mkdtempSync, mkdirSync, rmSync, writeFileSync, existsSync } from "node:fs";
import { createServer } from "node:net";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
// Chrome profile and screenshots go to outputs/ (not versioned).
const OUT = resolve(HERE, "..", "outputs", "qcore-e2e");
mkdirSync(OUT, { recursive: true });
// Anderes System: CHROME_PATH setzen, z. B. CHROME_PATH=/usr/bin/google-chrome (Linux).
const CHROME = process.env.CHROME_PATH || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const htmlArg = process.argv[2];
if (!htmlArg || !existsSync(htmlArg)) { console.error("usage: node scripts/e2e_qcore.mjs docs/widget/q-core.html"); process.exit(2); }
const PAGE_URL = pathToFileURL(resolve(htmlArg)).href;

const sleep = ms => new Promise(r => setTimeout(r, ms));
const results = [];      // { id, name, ok, detail }
const infos = [];        // non-gating observations
const exceptions = [];   // { scenario, text }
let currentScenario = "startup";

// ---------------- Chrome + CDP plumbing ----------------
function freePort() {
  return new Promise((res, rej) => {
    const s = createServer(); s.unref(); s.on("error", rej);
    s.listen(0, "127.0.0.1", () => { const p = s.address().port; s.close(() => res(p)); });
  });
}

class CDP {
  constructor(ws) {
    this.ws = ws; this.id = 0; this.pending = new Map(); this.handlers = new Map();
    ws.addEventListener("message", ev => {
      const msg = JSON.parse(typeof ev.data === "string" ? ev.data : ev.data.toString());
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve: ok, reject: ko, method } = this.pending.get(msg.id); this.pending.delete(msg.id);
        msg.error ? ko(new Error(method + ": " + msg.error.message)) : ok(msg.result);
      } else if (msg.method) (this.handlers.get(msg.method) || []).forEach(h => h(msg.params));
    });
  }
  send(method, params = {}) {
    const id = ++this.id;
    return new Promise((ok, ko) => { this.pending.set(id, { resolve: ok, reject: ko, method }); this.ws.send(JSON.stringify({ id, method, params })); });
  }
  on(method, h) { if (!this.handlers.has(method)) this.handlers.set(method, []); this.handlers.get(method).push(h); }
  once(method, timeout = 15000) {
    return new Promise((ok, ko) => {
      const t = setTimeout(() => ko(new Error("timeout waiting for " + method)), timeout);
      const h = p => { clearTimeout(t); this.handlers.set(method, this.handlers.get(method).filter(x => x !== h)); ok(p); };
      this.on(method, h);
    });
  }
}

let chrome = null, profileDir = null, cdp = null;
function killChrome() {
  if (chrome && chrome.exitCode === null) {
    try { process.kill(-chrome.pid, "SIGKILL"); } catch { try { chrome.kill("SIGKILL"); } catch {} }
  }
  chrome = null;
  if (profileDir) { try { rmSync(profileDir, { recursive: true, force: true }); } catch {} profileDir = null; }
}
process.on("exit", killChrome);
for (const sig of ["SIGINT", "SIGTERM"]) process.on(sig, () => { killChrome(); process.exit(130); });

async function launch() {
  const port = await freePort();
  profileDir = mkdtempSync(join(OUT, "chrome-profile-"));
  chrome = spawn(CHROME, [
    "--headless=new", `--remote-debugging-port=${port}`, `--user-data-dir=${profileDir}`,
    "--window-size=1440,900", "--autoplay-policy=no-user-gesture-required",
    "--no-first-run", "--no-default-browser-check", "--allow-file-access-from-files", "about:blank",
  ], { detached: true, stdio: "ignore" });
  const base = `http://127.0.0.1:${port}`;
  let targets = null;
  for (let i = 0; i < 100 && !targets; i++) {
    try { const r = await fetch(base + "/json"); const list = await r.json(); const pg = list.filter(t => t.type === "page"); if (pg.length) targets = pg; } catch {}
    if (!targets) await sleep(100);
  }
  if (!targets) throw new Error("Chrome DevTools endpoint did not come up");
  const ws = new WebSocket(targets[0].webSocketDebuggerUrl);
  await new Promise((ok, ko) => { ws.addEventListener("open", ok); ws.addEventListener("error", ko); });
  cdp = new CDP(ws);
  cdp.on("Runtime.exceptionThrown", p => {
    const d = p.exceptionDetails;
    const text = (d.exception && d.exception.description) || d.text;
    exceptions.push({ scenario: currentScenario, text: `${text} (line ${d.lineNumber + 1}:${d.columnNumber})` });
  });
  cdp.on("Runtime.consoleAPICalled", p => {
    if (p.type === "error") exceptions.push({ scenario: currentScenario, text: "console.error: " + p.args.map(a => a.value ?? a.description).join(" ") });
  });
  await cdp.send("Page.enable"); await cdp.send("Runtime.enable");
}

// ---------------- page helpers ----------------
async function open(query = "?intro=0") {
  await cdp.send("Emulation.clearDeviceMetricsOverride");
  const loaded = cdp.once("Page.loadEventFired");
  await cdp.send("Page.navigate", { url: PAGE_URL + query });
  await loaded;
  await cdp.send("Page.bringToFront");
  await waitFor("typeof S === 'object' && S.sim !== null", 5000);
  await sleep(300);
}
async function ev(expr) {
  const r = await cdp.send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw new Error("evaluate failed: " + expr + " -> " + (r.exceptionDetails.exception?.description || r.exceptionDetails.text));
  return r.result.value;
}
async function waitFor(expr, timeout, poll = 100) {
  const t0 = Date.now();
  while (Date.now() - t0 < timeout) { if (await ev(`!!(${expr})`)) return Date.now() - t0; await sleep(poll); }
  throw new Error(`timeout (${timeout} ms) waiting for: ${expr}`);
}
// Centre of an element; also verifies the element is the hit target there (not covered by an overlay).
async function centre(sel) {
  const r = await ev(`(() => { const el = document.querySelector(${JSON.stringify(sel)}); if (!el) return { err: "missing" };
    const b = el.getBoundingClientRect(); if (b.width === 0 || b.height === 0) return { err: "not displayed" };
    const x = b.left + b.width / 2, y = b.top + b.height / 2;
    if (y < 0 || y > innerHeight || x < 0 || x > innerWidth) { el.scrollIntoView({ block: "center" }); }
    const b2 = el.getBoundingClientRect(), x2 = b2.left + b2.width / 2, y2 = b2.top + b2.height / 2;
    const hit = document.elementFromPoint(x2, y2);
    return { x: x2, y: y2, hit: hit === el || el.contains(hit), hitDesc: hit ? hit.tagName + "#" + hit.id + "." + hit.className : "none" }; })()`);
  if (r.err) throw new Error(`element ${sel}: ${r.err}`);
  if (!r.hit) throw new Error(`element ${sel} is covered by ${r.hitDesc}`);
  return r;
}
async function mouse(type, x, y, buttons = 0, extra = {}) {
  await cdp.send("Input.dispatchMouseEvent", { type, x, y, button: type === "mouseMoved" && !buttons ? "none" : "left", buttons, clickCount: 1, ...extra });
}
async function clickAt(x, y) { await mouse("mouseMoved", x, y); await mouse("mousePressed", x, y, 1); await mouse("mouseReleased", x, y, 0); await sleep(60); }
async function click(sel) { const c = await centre(sel); await clickAt(c.x, c.y); }
const KEYS = {
  " ": { code: "Space", vk: 32, text: " " }, ArrowRight: { code: "ArrowRight", vk: 39 }, Escape: { code: "Escape", vk: 27 }, PageDown: { code: "PageDown", vk: 34 }, PageUp: { code: "PageUp", vk: 33 },
};
async function key(k) {
  let d = KEYS[k];
  if (!d) {
    if (/^[a-z]$/.test(k)) d = { code: "Key" + k.toUpperCase(), vk: k.toUpperCase().charCodeAt(0), text: k };
    else if (/^[0-9]$/.test(k)) d = { code: "Digit" + k, vk: k.charCodeAt(0), text: k };
    else throw new Error("unknown key " + k);
  }
  // No nativeVirtualKeyCode: on macOS a native code of 27 (= Windows VK of Escape) hid the headless page and froze rAF.
  const base = { key: k, code: d.code, windowsVirtualKeyCode: d.vk };
  await cdp.send("Input.dispatchKeyEvent", { type: d.text ? "keyDown" : "rawKeyDown", ...base, ...(d.text ? { text: d.text, unmodifiedText: d.text } : {}) });
  await cdp.send("Input.dispatchKeyEvent", { type: "keyUp", ...base });
  await sleep(80);
  if (await ev("document.visibilityState") !== "visible") throw new Error(`harness: page became hidden after key ${k}`);
}
async function blurAll() { await ev("document.activeElement && document.activeElement.blur && document.activeElement.blur(), 1"); }
async function displayed(sel) {
  return ev(`(() => { const el = document.querySelector(${JSON.stringify(sel)}); if (!el) return null;
    if (el.hidden) return false; let e = el; while (e && e !== document.documentElement) { if (getComputedStyle(e).display === "none") return false; e = e.parentElement; } return true; })()`);
}

// ---------------- check framework ----------------
class Fail extends Error {}
function expect(cond, msg) { if (!cond) throw new Fail(msg); }
async function check(id, name, fn) {
  currentScenario = `${id} ${name}`;
  const exBefore = exceptions.length;
  const notes = [];
  let ok = true, detail = "";
  try { await fn(notes); } catch (e) { ok = false; detail = e instanceof Fail ? e.message : "ERROR " + (e.stack || e.message); }
  const newEx = exceptions.slice(exBefore);
  if (newEx.length) { ok = false; detail += (detail ? "; " : "") + `${newEx.length} uncaught exception(s): ${newEx[0].text.split("\n")[0]}`; }
  if (ok && notes.length) detail = notes.join("; ");
  results.push({ id, name, ok, detail });
  console.log(`${ok ? "PASS" : "FAIL"}  ${String(id).padStart(2)}  ${name}${detail ? "  -- " + detail : ""}`);
}
async function info(name, fn) {
  currentScenario = "info: " + name;
  let text;
  try { text = await fn(); } catch (e) { text = "could not evaluate: " + e.message; }
  infos.push({ name, text });
  console.log(`INFO      ${name}  -- ${text}`);
}

// ---------------- scenarios ----------------
async function run() {
  await launch();

  await check(1, "Intro overlay", async () => {
    await open("");
    expect(await displayed("#intro") === true, "#intro not visible without params");
    expect(await ev("S.playing") === false, "playback should be paused while intro is shown");
    await click("#intro-go");
    expect(await displayed("#intro") === false, "#intro still visible after #intro-go");
    expect(await ev("S.playing") === true, "S.playing not true after #intro-go");
    await blurAll();
    await key("h");
    expect(await displayed("#intro") === true, "key H did not reopen intro");
    await key("Escape");
    expect(await displayed("#intro") === false, "Escape did not close intro");
  });

  await open("?intro=0");
  await check(2, "Drive playback, step, speeds", async notes => {
    if (await ev("S.playing")) await click("#play");
    expect(await ev("S.playing") === false, "could not pause");
    await click("#play");
    expect(await ev("S.playing") === true, "#play did not start playback");
    const e0 = await ev("S.sim.elapsed"); await sleep(2000); const e1 = await ev("S.sim.elapsed");
    expect(e1 > e0, `elapsed did not increase (${e0} -> ${e1})`);
    notes.push(`+${e1 - e0} sim s in 2 s at speed ${await ev("S.speed")}`);
    await click("#play");
    expect(await ev("S.playing") === false, "second #play click did not pause");
    const p0 = await ev("S.sim.elapsed"); await sleep(500);
    expect(await ev("S.sim.elapsed") === p0, "elapsed changed while paused");
    await click("#step");
    expect(await ev("S.sim.elapsed") === p0 + 1, "#step did not advance by exactly 1");
    const ks = await ev(`[...document.querySelectorAll("#speeds .btn")].map(b => b.dataset.k)`);
    expect(ks.length === 4, "expected 4 speed buttons, got " + ks.length);
    for (const k of ks) { await click(`#speeds .btn[data-k="${k}"]`); expect(await ev("S.speed") === +k, `speed button ${k} -> S.speed ${await ev("S.speed")}`); }
  });

  await check(3, "Brain buttons", async () => {
    for (const k of ["agent0", "agent50", "agent500", "faust", "tages"]) {
      await click(`.brainbtn[data-k="${k}"]`);
      expect(await ev("S.brain") === k, `click ${k} -> S.brain ${await ev("S.brain")}`);
      expect(await ev(`document.querySelector('.brainbtn[data-k="${k}"]').classList.contains("on")`), `${k} button not highlighted`);
      const vis = await displayed("#m-agree-box");
      const want = k === "faust" || k === "tages";
      expect(vis === want, `#m-agree-box visible=${vis} for ${k}, expected ${want}`);
    }
    await click(`.brainbtn[data-k="agent500"]`);
  });

  await check(4, "Traffic presets and sliders", async () => {
    const presets = await ev(`[...document.querySelectorAll("#presets .btn")].map(b => b.dataset.k)`);
    expect(presets.length === 3, "expected 3 presets, got " + presets.length);
    for (const k of presets) {
      await click(`#presets .btn[data-k="${k}"]`);
      const same = await ev(`S.rates.every((v, i) => Math.abs(v - PRESETS["${k}"].rates[i]) < 1e-9) && S.sim.rates.every((v, i) => Math.abs(v - PRESETS["${k}"].rates[i]) < 1e-9)`);
      expect(same, `preset ${k} did not set S.rates/S.sim.rates`);
    }
    await ev(`(() => { const r = document.getElementById("r-ns"); r.value = "0.3"; r.dispatchEvent(new Event("input", { bubbles: true })); })()`);
    let r = await ev("S.rates");
    expect(Math.abs(r[0] - 0.3) < 1e-9 && Math.abs(r[1] - 0.3) < 1e-9, "r-ns did not set N/S rates: " + r);
    await ev(`(() => { const r = document.getElementById("r-ow"); r.value = "0.05"; r.dispatchEvent(new Event("input", { bubbles: true })); })()`);
    r = await ev("S.rates");
    expect(Math.abs(r[2] - 0.05) < 1e-9 && Math.abs(r[3] - 0.05) < 1e-9 && Math.abs(r[0] - 0.3) < 1e-9, "r-ow did not set O/W rates: " + r);
    expect(await ev(`document.getElementById("v-ns").textContent`) === "18/min", "v-ns label not updated");
    await click(`#presets .btn[data-k="rush_ns"]`);
  });

  await check(5, "Bursts (buttons + city click, not in training)", async notes => {
    if (await ev("S.playing")) await click("#play");
    const n = await ev(`document.querySelectorAll("#bursts .btn").length`);
    expect(n === 4, "expected 4 burst buttons, got " + n);
    for (let lane = 0; lane < 4; lane++) {
      const ex0 = await ev(`S.sim.extra[${lane}]`), q0 = await ev(`S.sim.lanes[${lane}].length`);
      await click(`#bursts .btn:nth-child(${lane + 1})`);
      const ex1 = await ev(`S.sim.extra.slice()`);
      expect(ex1[lane] === ex0 + 6, `burst button ${lane}: extra[${lane}] ${ex0} -> ${ex1[lane]}`);
      expect(ex1.every((v, i) => i === lane || v === 0), `burst button ${lane} touched another lane: ${ex1}`);
      await click("#step");
      const q1 = await ev(`S.sim.lanes[${lane}].length`);
      expect(q1 - q0 >= 5, `lane ${lane} queue grew only ${q0} -> ${q1} after one step`);
    }
    const cityPt = await ev(`(() => { const r = document.getElementById("city").getBoundingClientRect(); return { x: r.left + r.width / 2 - 0.1 * r.width, y: r.top + 0.15 * r.height }; })()`);
    const ex0 = await ev("S.sim.extra[0]");
    await clickAt(cityPt.x, cityPt.y);
    const ex1 = await ev("S.sim.extra.slice()");
    expect(ex1[0] === ex0 + 6, `city click north: extra[0] ${ex0} -> ${ex1[0]}`);
    await click("#step");
    // training mode: the same click must not add cars
    await click('.mode[data-m="train"]');
    expect(await ev("S.mode") === "train", "could not enter train mode");
    const tx0 = await ev("T.sim.extra.join() + '|' + T.sim.queues().join()");
    await clickAt(cityPt.x, cityPt.y);
    const tx1 = await ev("T.sim.extra.join() + '|' + T.sim.queues().join()");
    expect(tx0 === tx1, `city click in train mode changed training sim: ${tx0} -> ${tx1}`);
    const dx = await ev("S.driveSim.extra.join()");
    expect(dx === "0,0,0,0", "city click in train mode changed the drive sim: " + dx);
    notes.push("city click at (" + Math.round(cityPt.x) + "," + Math.round(cityPt.y) + ")");
    await click('.mode[data-m="drive"]');
  });

  await check(6, "Landscape drag rotates", async notes => {
    const c = await centre("#land");
    const y0 = await ev("S.yaw");
    await mouse("mouseMoved", c.x, c.y);
    await mouse("mousePressed", c.x, c.y, 1);
    for (let i = 1; i <= 10; i++) { await mouse("mouseMoved", c.x + i * 20, c.y, 1); await sleep(20); }
    await mouse("mouseReleased", c.x + 200, c.y, 0);
    const y1 = await ev("S.yaw");
    expect(Math.abs(y1 - y0) > 0.5, `S.yaw changed only ${y0} -> ${y1}`);
    await mouse("mouseMoved", c.x + 300, c.y);
    const y2 = await ev("S.yaw");
    expect(y2 === y1, "yaw kept changing after mouse release");
    notes.push(`yaw ${y0.toFixed(2)} -> ${y1.toFixed(2)}`);
  });

  await check(7, "Mode switch drive <-> train", async () => {
    if (await ev("S.playing")) await click("#play");
    const before = await ev("S.sim.elapsed");
    const simId = await ev("(window.__driveSimMark = S.sim, 1)");
    for (let round = 0; round < 3; round++) {
      await click('.mode[data-m="train"]');
      expect(await ev("S.mode") === "train", "S.mode not train");
      expect(await ev(`document.body.classList.contains("mode-train")`), "body lacks mode-train");
      expect(await ev(`getComputedStyle(document.getElementById("presets").closest(".card")).display`) === "none", "#presets card visible in train mode");
      expect(await ev(`getComputedStyle(document.getElementById("bursts").closest(".card")).display`) === "none", "#bursts card visible in train mode");
      expect(await ev(`getComputedStyle(document.getElementById("bursts")).display === "none" || document.getElementById("bursts").getBoundingClientRect().width === 0`), "#bursts displayed in train mode");
      const tr = await ev(`[...document.querySelectorAll(".card.train-only")].map(c => getComputedStyle(c).display)`);
      expect(tr.length >= 2 && tr.every(d => d !== "none"), "train-only cards hidden: " + tr);
      expect(await displayed("#learn-step"), "#learn-step not displayed in train mode");
      await click('.mode[data-m="drive"]');
      expect(await ev("S.mode") === "drive", "S.mode not drive");
      expect(!(await ev(`document.body.classList.contains("mode-train")`)), "body still has mode-train");
      expect(await ev(`getComputedStyle(document.getElementById("presets").closest(".card")).display`) !== "none", "#presets card hidden after switching back");
      expect(await ev(`getComputedStyle(document.getElementById("bursts").closest(".card")).display`) !== "none", "#bursts card hidden after switching back");
      const tr2 = await ev(`[...document.querySelectorAll(".card.train-only")].map(c => getComputedStyle(c).display)`);
      expect(tr2.every(d => d === "none"), "train-only cards visible in drive mode");
    }
    expect(await ev("S.sim === window.__driveSimMark"), "drive sim object replaced by round trip");
    const after = await ev("S.sim.elapsed");
    expect(after === before, `drive sim time not preserved: ${before} -> ${after}`);
    void simId;
  });

  await check(8, "Training slow motion", async notes => {
    await click('.mode[data-m="train"]');
    await click('#speeds .btn[data-k="4"]');
    expect(await ev("S.speed") === 4, "speed 4 not set in train mode");
    await click("#play");
    expect(await ev("S.playing") === true, "#play did not start slow motion");
    await sleep(3000);
    expect(await ev("T.last !== null"), "T.last not set after 3 s");
    const txt = await ev(`document.getElementById("learn-step").textContent`);
    expect(txt.includes("Q(s,a)"), "#learn-step lacks Q(s,a): " + txt.slice(0, 80));
    notes.push(`T.steps=${await ev("T.steps")} after 3 s`);
    await click("#play");
    expect(await ev("S.playing") === false, "could not pause slow motion");
    const e0 = await ev("T.sim.elapsed");
    await click("#step");
    const e1 = await ev("T.sim.elapsed");
    expect(e1 === e0 + 1, `#step in train mode: T.sim.elapsed ${e0} -> ${e1}`);
  });

  // Scenarios 9 and 10 are interleaved in one training run; episode count is sampled continuously.
  const epLog = []; let sampling = true, monotoneViolation = null;
  const sampler = (async () => {
    while (sampling) {
      try { const e = await ev("T ? T.episode : -1"); if (epLog.length && e < epLog[epLog.length - 1]) monotoneViolation = `${epLog[epLog.length - 1]} -> ${e}`; epLog.push(e); } catch {}
      await sleep(150);
    }
  })();
  let turboMs = 0, turboPhase1 = null, turboPhase2 = null, turboPhase3 = null;
  let r9a = null, r10 = null;
  currentScenario = "9 Turbo";
  const exAt9 = exceptions.length;
  try {
    expect(await ev("S.mode") === "train", "not in train mode");
    const ep0 = await ev("T.episode");
    await click("#t-turbo");
    expect(await ev("T.turbo") === true, "T.turbo not true after #t-turbo");
    const t0 = Date.now();
    await waitFor("T.episode >= 30", 30000, 100);
    const ms = Date.now() - t0; turboMs += ms;
    turboPhase1 = { from: ep0, to: await ev("T.episode"), ms };
    await click("#t-turbo");
    expect(await ev("T.turbo") === false, "second #t-turbo click did not pause turbo");
    const pe = await ev("T.episode"); await sleep(1000);
    expect(await ev("T.episode") === pe, "episodes advanced while turbo paused");
    r9a = { ok: true };
  } catch (e) { r9a = { ok: false, detail: e.message }; }

  // ---- 10 interleave
  await check(10, "Interleave turbo / slow motion", async notes => {
    expect(r9a && r9a.ok, "precondition (turbo phase 1) failed");
    await click("#t-turbo");
    expect(await ev("T.turbo") === true, "turbo resume failed");
    const t0 = Date.now(); const e0 = await ev("T.episode");
    await waitFor(`T.episode >= ${e0 + 3}`, 15000, 100);
    await click("#play");
    const ms = Date.now() - t0; turboMs += ms;
    turboPhase2 = { from: e0, to: await ev("T.episode"), ms };
    expect(await ev("T.turbo") === false, "#play during turbo did not stop turbo");
    expect(await ev("S.playing") === true, "#play during turbo did not start slow motion");
    const steps0 = await ev("T.steps"); await sleep(1500);
    expect(await ev("T.steps") > steps0, "slow motion made no learning steps");
    expect(await ev("T.last !== null"), "T.last not set in slow motion after turbo");
    await click("#t-turbo");
    expect(await ev("T.turbo") === true, "turbo after slow motion not on");
    expect(await ev("S.playing") === false, "slow motion still playing during turbo");
    expect(!monotoneViolation, "episode count decreased: " + monotoneViolation);
    notes.push("episode samples " + epLog.length + ", monotone");
  });

  // ---- 9 continued: run to completion
  currentScenario = "9 Turbo";
  await check(9, "Turbo training to 500 episodes", async notes => {
    expect(r9a && r9a.ok, "phase 1: " + (r9a && r9a.detail));
    if (!(await ev("T.turbo"))) await click("#t-turbo");
    const t0 = Date.now(), e0 = await ev("T.episode");
    await waitFor("T.done === true", 90000, 200);
    const ms = Date.now() - t0; turboMs += ms;
    turboPhase3 = { from: e0, to: await ev("T.episode"), ms };
    expect(await ev("T.episode") === 500, "T.episode " + (await ev("T.episode")));
    expect(await ev("T.turbo") === false, "T.turbo still true after done");
    const len = await ev("T.curve.length");
    expect(len === 51, "T.curve length " + len);
    const last = await ev("T.curve[T.curve.length - 1]"), fixed = await ev("T.ref.fixed"), faust = await ev("T.ref.faust");
    expect(last[0] === 500, "last curve point at episode " + last[0]);
    expect(last[1] < fixed, `final curve ${last[1].toFixed(2)} not below fixed ${fixed.toFixed(2)}`);
    expect(await ev(`document.getElementById("t-turbo").disabled`), "#t-turbo not disabled after done");
    expect(!monotoneViolation, "episode count decreased: " + monotoneViolation);
    notes.push(`turbo active ${(turboMs / 1000).toFixed(1)} s total; final ${last[1].toFixed(2)} s vs fixed ${fixed.toFixed(2)} / faust ${faust.toFixed(2)}; Q size ${await ev("T.q.size")}`);
  });
  // exceptions between 9a and 10 are attributed to scenario label "9 Turbo" and caught by check(9) only if after it started:
  if (exceptions.slice(exAt9).some(e => e.scenario === "9 Turbo") && results.find(r => r.id === 9).ok) {
    const r = results.find(r => r.id === 9); r.ok = false; r.detail += "; exception during turbo phase 1";
  }
  sampling = false; await sampler;

  await check(11, "Adopt trained table", async notes => {
    expect(await ev("T && T.done"), "precondition: training not done");
    expect(!(await ev(`document.getElementById("t-adopt").disabled`)), "#t-adopt disabled");
    await click("#t-adopt");
    expect(await ev("S.mode") === "drive", "S.mode " + (await ev("S.mode")));
    expect(await ev("S.brain") === "own", "S.brain " + (await ev("S.brain")));
    expect(await ev(`!!document.querySelector('.brainbtn[data-k="own"]')`), "no own brain button");
    expect(await ev(`document.querySelector('.brainbtn[data-k="own"]').classList.contains("on")`), "own brain button not highlighted");
    const size = await ev("TABLES.own.size");
    expect(size > 0, "TABLES.own.size " + size);
    if (!(await ev("S.playing"))) await click("#play");
    const e0 = await ev("S.sim.elapsed"); await sleep(2000);
    const e1 = await ev("S.sim.elapsed");
    expect(e1 > e0, `drive did not advance with own brain (${e0} -> ${e1})`);
    notes.push(`TABLES.own.size=${size}, +${e1 - e0} sim s`);
    await click("#play");
  });

  await check(12, "Clear training memory", async () => {
    await click('.mode[data-m="train"]');
    expect(await ev("S.mode") === "train", "not in train mode");
    await click("#t-clear");
    expect(await ev("T.episode") === 0, "T.episode " + (await ev("T.episode")));
    expect(await ev("T.q.size") === 0, "T.q.size " + (await ev("T.q.size")));
    expect(await ev("T.done") === false, "T.done still true");
    expect(await ev("S.sim === T.sim"), "S.sim not the fresh training sim");
    expect(!(await ev(`document.getElementById("t-turbo").disabled`)), "#t-turbo still disabled after clear");
    expect(await ev(`document.getElementById("t-adopt").disabled`), "#t-adopt still enabled after clear");
    expect(await ev("TABLES.own.size") > 0, "clear wiped the adopted table");
    await sleep(500);
    await click('.mode[data-m="drive"]');
  });

  await open("?intro=0");
  await check(13, "Sound toggle (button + key T)", async () => {
    const s0 = await ev("S.sound");
    await click("#sound");
    expect(await ev("S.sound") === !s0, "#sound click did not toggle");
    expect(await ev("AC !== null"), "AudioContext not created");
    await blurAll();
    await key("t");
    expect(await ev("S.sound") === s0, "key T did not toggle back");
    await key("t");
    expect(await ev("S.sound") === !s0, "key T did not toggle again");
    await sleep(500);
    await click("#sound");
    expect(await ev("S.sound") === s0, "final #sound click did not toggle");
  });

  await check(14, "Keyboard shortcuts", async () => {
    await blurAll();
    const p0 = await ev("S.playing");
    await key(" ");
    expect(await ev("S.playing") === !p0, "Space did not toggle play");
    await key(" ");
    expect(await ev("S.playing") === p0, "Space did not toggle play back");
    await key(" "); if (await ev("S.playing")) await key(" ");
    const e0 = await ev("S.sim.elapsed");
    await key("ArrowRight");
    expect(await ev("S.sim.elapsed") === e0 + 1, "ArrowRight did not advance by 1");
    expect(await ev("S.playing") === false, "ArrowRight left playback running");
    await key("m");
    expect(await ev("S.mode") === "train", "M did not switch to train");
    await key("m");
    expect(await ev("S.mode") === "drive", "M did not switch back to drive");
    const want = { 1: "agent0", 2: "agent50", 3: "agent500", 4: "faust", 5: "tages" };
    for (const [k, b] of Object.entries(want)) { await key(k); expect(await ev("S.brain") === b, `key ${k} -> ${await ev("S.brain")}, expected ${b}`); }
    await key("3");
  });

  await check(15, "Responsive layout + screenshots", async notes => {
    const sizes = [[1280, 720, false], [1920, 1080, false], [390, 844, true]];
    for (const [w, h, mobile] of sizes) {
      await cdp.send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile });
      await sleep(800);
      for (const mode of ["drive", "train"]) {
        if ((await ev("S.mode")) !== mode) { await ev(`setMode("${mode}")`); await sleep(400); }
        const m = await ev(`(() => {
          const iw = innerWidth, sw = document.documentElement.scrollWidth;
          const over = [...document.querySelectorAll(".controls .card, .controls .card *")].filter(e => getComputedStyle(e).display !== "none")
            .map(e => ({ e, r: e.getBoundingClientRect() })).filter(o => o.r.width > 0 && (o.r.right > iw + 0.5 || o.r.left < -0.5))
            .map(o => (o.e.id || o.e.tagName + "." + o.e.className) + "[" + Math.round(o.r.left) + ".." + Math.round(o.r.right) + "]");
          const cv = id => { const r = document.getElementById(id).getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; };
          return { iw, sw, over, land: cv("land"), city: cv("city") };
        })()`);
        expect(m.sw <= m.iw, `${w}x${h} ${mode}: scrollWidth ${m.sw} > innerWidth ${m.iw}`);
        expect(m.over.length === 0, `${w}x${h} ${mode}: overflowing control elements: ${m.over.slice(0, 5).join(", ")}`);
        expect(m.land[0] > 50 && m.land[1] > 50, `${w}x${h} ${mode}: #land ${m.land}`);
        expect(m.city[0] > 50 && m.city[1] > 50, `${w}x${h} ${mode}: #city ${m.city}`);
        if (mode === "drive") {
          const shot = await cdp.send("Page.captureScreenshot", { format: "png", captureBeyondViewport: mobile });
          const file = join(OUT, `screenshot-${w}x${h}.png`);
          writeFileSync(file, Buffer.from(shot.data, "base64"));
          notes.push(`${w}x${h}: land ${m.land.join("x")}, city ${m.city.join("x")}`);
        }
      }
      await ev(`setMode("drive")`);
    }
    await cdp.send("Emulation.clearDeviceMetricsOverride");
  });

  await open("?intro=0");
  await check(16, "Guided demo: button, PageDown/PageUp, scenes, Escape", async notes => {
    await click("#demo-btn");
    expect(await ev("S.scene") === 0 && await displayed("#demobar"), "demo did not start at scene 1");
    const want = [["drive", "tages"], ["drive", "agent0"], ["train", null], ["train", null], ["drive", "agent500"], ["drive", "faust"]];
    for (let i = 0; i < want.length; i++) {
      const [mode, brain] = want[i];
      expect(await ev("S.scene") === i, "expected scene " + i + ", got " + await ev("S.scene"));
      expect(await ev("S.mode") === mode, "scene " + i + ": mode " + await ev("S.mode"));
      if (brain) expect(await ev("S.brain") === brain, "scene " + i + ": brain " + await ev("S.brain"));
      if (i === 3) { await sleep(1500); expect(await ev("T.turbo") === true && await ev("T.episode") > 0, "scene 4 turbo not running"); notes.push("turbo episode after 1.5 s: " + await ev("T.episode")); }
      else expect(await ev("S.playing") === true, "scene " + i + " not playing");
      if (i < want.length - 1) { if (i % 2) await click("#scene-next"); else await key("PageDown"); await sleep(250); }
    }
    await key("PageUp"); await sleep(200);
    expect(await ev("S.scene") === 4, "PageUp did not go back");
    await key("Escape"); await sleep(150);
    expect(await ev("S.scene") === -1 && !(await displayed("#demobar")), "Escape did not end the demo");
    await key("d"); await sleep(200);
    expect(await ev("S.scene") === 0, "key D did not start the demo");
    await click("#scene-close"); await sleep(150);
    expect(await ev("S.scene") === -1, "close button did not end the demo");
  });
  await open("?demo=1");
  await check(17, "URL ?demo=1 starts the demo without intro", async () => {
    expect(await ev("S.scene") === 0 && !(await displayed("#intro")), "demo param ignored");
  });

  // ---------------- non-gating observations (possible bugs) ----------------
  await open("?intro=0");
  await info("Space on a focused #play button toggles exactly once", async () => {
    if (await ev("S.playing")) await click("#play");
    await click("#play");                       // now playing, focus on #play
    const p0 = await ev("S.playing");
    await key(" ");
    const p1 = await ev("S.playing");
    return p1 !== p0 ? `OK (playing ${p0} -> ${p1})` : `BUG: playing stayed ${p1} (handler toggled and button click toggled back)`;
  });
  await info("Escape closes help overlay in train mode", async () => {
    await blurAll(); await ev(`setMode("train")`);
    await click("#help");
    const v0 = await displayed("#intro"); await key("Escape"); const v1 = await displayed("#intro");
    const r = v0 && !v1 ? "OK" : `BUG: intro visible ${v0} -> ${v1} after Escape`;
    if (v1) await click("#intro-go");
    return r;
  });
  await info("Key H opens help in train mode", async () => {
    await blurAll(); if (await ev("S.playing")) await click("#play");
    await key("h"); const v = await displayed("#intro");
    if (v) await click("#intro-go");
    return v ? "OK" : "BUG: H ignored in train mode (button title says 'Erklärung (H)')";
  });
  await info("Key T toggles sound in train mode", async () => {
    await blurAll(); const s0 = await ev("S.sound"); await key("t"); const s1 = await ev("S.sound");
    if (s1 !== s0) await key("t");
    return s1 !== s0 ? "OK" : "BUG: T ignored in train mode (sound button stays visible and titled 'T')";
  });
  await info("#intro-go in train mode", async () => {
    if (await ev("S.playing")) await click("#play");
    await click("#help"); await click("#intro-go");
    return `S.playing=${await ev("S.playing")} after closing help with #intro-go (starts slow-motion training)`;
  });
  await ev(`setMode("drive")`);

  return { turboMs, turboPhase1, turboPhase2, turboPhase3 };
}

// ---------------- main ----------------
let timings = null, fatal = null;
const tStart = Date.now();
try { timings = await run(); }
catch (e) { fatal = e; console.log("FATAL " + (e.stack || e.message)); }
finally { killChrome(); }

console.log("\n==== summary ====");
for (const r of [...results].sort((a, b) => a.id - b.id)) console.log(`${r.ok ? "PASS" : "FAIL"}  ${String(r.id).padStart(2)}  ${r.name}`);
if (timings) {
  const p = [timings.turboPhase1, timings.turboPhase2, timings.turboPhase3].filter(Boolean);
  const eps = p.reduce((a, x) => a + (x.to - x.from), 0);
  console.log(`turbo: ${p.map(x => `ep ${x.from}->${x.to} in ${(x.ms / 1000).toFixed(1)} s`).join(" | ")}`);
  console.log(`turbo total: ${eps} episodes in ${(timings.turboMs / 1000).toFixed(1)} s active turbo time (${(eps / (timings.turboMs / 1000)).toFixed(1)} ep/s; slow-motion steps excluded)`);
}
console.log(`uncaught exceptions / console errors: ${exceptions.length}`);
for (const e of exceptions) console.log(`  [${e.scenario}] ${e.text}`);
const failed = results.filter(r => !r.ok).length + (fatal ? 1 : 0) + (results.length < 15 ? 1 : 0);
console.log(`${results.length} checks, ${results.length - results.filter(r => !r.ok).length} passed, wall ${((Date.now() - tStart) / 1000).toFixed(1)} s`);
process.exit(failed || exceptions.length ? 1 : 0);
