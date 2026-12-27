/**
 * Reproducible Node.js verification harness for Block A — Chrome Single Download Authority.
 * Tests:
 * 1. Static single-authority invariant across background.js, ai-bridge.js, service-worker-loader.js
 * 2. Duplicate interrupted/complete events (single-flight & idempotency)
 * 3. Interruption -> scheduled resume (10/15/20/25/30s) -> recovery -> completion
 * 4. Service Worker hibernation/restart mid-retry (storage rehydration + alarm recovery)
 * 5. Service Worker restart after background completion (missed event recovery, delivered once)
 * 6. Exhaustion after 5 retries or non-resumable error (no regeneration triggered)
 * 7. 24-scene f13id burst with out-of-order completions and mixed interruptions
 * 8. Classic Factory compatibility (non-f13id download lifecycle)
 */
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const EXT_DIR = String.raw`C:\Users\Usuario\OneDrive\Desktop\veo-automation-extension`;
const AUTH_PATH = path.join(EXT_DIR, "assets", "f13-download-authority.js");
const BG_PATH = path.join(EXT_DIR, "assets", "background.js");
const BRIDGE_PATH = path.join(EXT_DIR, "assets", "ai-bridge.js");
const LOADER_PATH = path.join(EXT_DIR, "service-worker-loader.js");

function createFakeChrome({ storageBacking, downloadsBacking, nowRef }) {
  const onChangedListeners = [];
  const onAlarmListeners = [];
  const resumeCalls = [];
  const alarms = new Map();
  let nextDownloadId = 100;

  const chrome = {
    runtime: {
      id: "lnadnaegfljibehcgclljdefggflfpkn",
      lastError: null,
    },
    storage: {
      local: {
        async get(keys) {
          if (keys == null) return JSON.parse(JSON.stringify(storageBacking));
          const list = Array.isArray(keys) ? keys : typeof keys === "string" ? [keys] : Object.keys(keys);
          const out = {};
          for (const k of list) {
            if (k in storageBacking) out[k] = JSON.parse(JSON.stringify(storageBacking[k]));
          }
          return out;
        },
        async set(obj) {
          for (const [k, v] of Object.entries(obj || {})) {
            storageBacking[k] = JSON.parse(JSON.stringify(v));
          }
        },
        async remove(keys) {
          const list = Array.isArray(keys) ? keys : [keys];
          for (const k of list) delete storageBacking[k];
        },
      },
    },
    alarms: {
      create(name, info) {
        alarms.set(name, { name, scheduledTime: info?.when || nowRef.now });
      },
      clear(name, cb) {
        alarms.delete(name);
        if (cb) cb(true);
      },
      onAlarm: {
        addListener(fn) {
          onAlarmListeners.push(fn);
        },
        removeListener(fn) {
          const idx = onAlarmListeners.indexOf(fn);
          if (idx >= 0) onAlarmListeners.splice(idx, 1);
        },
      },
    },
    downloads: {
      onChanged: {
        addListener(fn) {
          onChangedListeners.push(fn);
        },
        removeListener(fn) {
          const idx = onChangedListeners.indexOf(fn);
          if (idx >= 0) onChangedListeners.splice(idx, 1);
        },
      },
      download(opts, cb) {
        const id = ++nextDownloadId;
        downloadsBacking.set(id, {
          id,
          url: opts.url,
          filename: opts.filename || `C:\\Downloads\\${id}.png`,
          state: "in_progress",
          canResume: true,
          exists: true,
          fileSize: 4096,
          mime: "image/png",
          byExtensionId: chrome.runtime.id,
          error: null,
        });
        cb(id);
      },
      search(query, cb) {
        const id = query?.id;
        const item = downloadsBacking.get(id);
        cb(item ? [JSON.parse(JSON.stringify(item))] : []);
      },
      resume(id, cb) {
        resumeCalls.push({ id, at: nowRef.now });
        const item = downloadsBacking.get(id);
        if (!item || !item.canResume) {
          chrome.runtime.lastError = { message: "Cannot resume download" };
          if (cb) cb();
          chrome.runtime.lastError = null;
          return;
        }
        item.state = "in_progress";
        item.error = null;
        chrome.runtime.lastError = null;
        if (cb) cb();
      },
    },
    _emitChanged(delta) {
      for (const fn of [...onChangedListeners]) fn(delta);
    },
    _fireAlarm(name) {
      const a = alarms.get(name) || { name };
      alarms.delete(name);
      for (const fn of [...onAlarmListeners]) fn(a);
    },
    _resumeCalls: resumeCalls,
    _alarms: alarms,
    _onChangedListeners: onChangedListeners,
  };
  return chrome;
}

async function flushMicrotasks(n = 8) {
  for (let i = 0; i < n; i++) await new Promise((r) => setImmediate(r));
}

async function main() {
  // 1. Static single-authority invariant check on real extension files
  const bgSrc = fs.readFileSync(BG_PATH, "utf8");
  const bridgeSrc = fs.readFileSync(BRIDGE_PATH, "utf8");
  const loaderSrc = fs.readFileSync(LOADER_PATH, "utf8");

  assert.ok(fs.existsSync(AUTH_PATH), "Missing assets/f13-download-authority.js");
  assert.ok(
    loaderSrc.includes("f13-download-authority.js"),
    "service-worker-loader.js must load f13-download-authority.js before background.js and ai-bridge.js"
  );
  assert.ok(
    !bridgeSrc.includes("chrome.downloads.resume"),
    "ai-bridge.js must NOT call chrome.downloads.resume directly (duplicate authority defect)"
  );
  assert.ok(
    !bridgeSrc.includes("chrome.downloads.onChanged.addListener"),
    "ai-bridge.js must NOT register a competing chrome.downloads.onChanged listener"
  );
  assert.ok(
    !bgSrc.includes("chrome.downloads.resume"),
    "background.js must NOT call chrome.downloads.resume directly; delegate to Single Download Authority"
  );
  console.log("[PASS] 1. Static single-authority invariants across service-worker-loader.js, background.js, ai-bridge.js");

  const authSrc = fs.readFileSync(AUTH_PATH, "utf8");
  const mod = await import(`data:text/javascript;base64,${Buffer.from(authSrc, "utf8").toString("base64")}`);
  assert.equal(typeof mod.createDownloadAuthority, "function", "createDownloadAuthority export required");

  // 2. Duplicate interrupted & duplicate complete events (single-flight + idempotency)
  {
    const storageBacking = {};
    const downloadsBacking = new Map();
    const nowRef = { now: 1_000_000 };
    const timers = [];
    const fakeChrome = createFakeChrome({ storageBacking, downloadsBacking, nowRef });

    const auth = mod.createDownloadAuthority({
      chromeApi: fakeChrome,
      nowFn: () => nowRef.now,
      setTimeoutFn: (fn, ms) => {
        const t = { fn, ms, runAt: nowRef.now + ms, cancelled: false };
        timers.push(t);
        return t;
      },
      clearTimeoutFn: (t) => {
        if (t) t.cancelled = true;
      },
    });
    await auth.init();

    const events = [];
    auth.subscribe((ev) => events.push(ev));

    const folder = "f13id-0123456789abcdef0123";
    auth.setBatchContext({
      folder,
      expediente: "20261129_test_ep",
      projectPath: "C:\\Users\\Usuario\\yt-fabrica\\videos\\20261129_test_ep",
      attempt: 1,
      scenes: [{ escena_num: 3, request_id: "F13REQ0123456789ABCDEF0123N003X" }],
    });

    downloadsBacking.set(501, {
      id: 501,
      url: "https://lh3.googleusercontent.com/img3",
      filename: `C:\\Downloads\\${folder}\\003_scene.png`,
      state: "in_progress",
      canResume: true,
      exists: true,
      fileSize: 8192,
      mime: "image/png",
      byExtensionId: fakeChrome.runtime.id,
    });

    const resultPromise = auth.registerAndTrackDownload({
      downloadId: 501,
      url: "https://lh3.googleusercontent.com/img3",
      filename: `${folder}/003_scene.png`,
      folder,
      sceneId: 3,
      requestId: "F13REQ0123456789ABCDEF0123N003X",
      expediente: "20261129_test_ep",
      attempt: 1,
    });
    await flushMicrotasks();

    // Fire 3 duplicate interrupted events for the same downloadId
    downloadsBacking.get(501).state = "interrupted";
    downloadsBacking.get(501).error = "NETWORK_FAILED";
    fakeChrome._emitChanged({ id: 501, state: { current: "interrupted" }, error: { current: "NETWORK_FAILED" } });
    fakeChrome._emitChanged({ id: 501, state: { current: "interrupted" }, error: { current: "NETWORK_FAILED" } });
    fakeChrome._emitChanged({ id: 501, state: { current: "interrupted" }, error: { current: "NETWORK_FAILED" } });
    await flushMicrotasks();

    // Exactly ONE resume timer at 10s scheduled (excluding 180s watchdog); ZERO immediate duplicate resumes
    const activeTimers = timers.filter((t) => !t.cancelled && t.ms <= 60000);
    assert.equal(activeTimers.length, 1, "Single-flight must schedule exactly 1 resume timer for duplicate interrupts");
    assert.equal(activeTimers[0].runAt - nowRef.now, 10000, "First retry interval must be 10000 ms");
    assert.equal(fakeChrome._resumeCalls.length, 0, "Resume must wait for 10s interval");

    // Advance virtual clock to 10s and execute BOTH timer and alarm (race test)
    nowRef.now += 10000;
    activeTimers[0].fn();
    fakeChrome._fireAlarm("f13_dl_resume_501");
    await flushMicrotasks();
    assert.equal(fakeChrome._resumeCalls.length, 1, "Timer + alarm race must invoke chrome.downloads.resume EXACTLY ONCE");

    // Now fire 3 duplicate complete events
    downloadsBacking.get(501).state = "complete";
    fakeChrome._emitChanged({ id: 501, state: { current: "complete" } });
    fakeChrome._emitChanged({ id: 501, state: { current: "complete" } });
    fakeChrome._emitChanged({ id: 501, state: { current: "complete" } });
    await flushMicrotasks();

    const res = await resultPromise;
    assert.equal(res.success, true);
    assert.equal(res.downloadId, 501);
    assert.equal(res.requestId, "F13REQ0123456789ABCDEF0123N003X");
    assert.equal(res.sceneId, 3);
    assert.equal(res.expediente, "20261129_test_ep");

    const completedEvents = events.filter((e) => e.type === "complete" && e.downloadId === 501);
    assert.equal(completedEvents.length, 1, "Idempotency: duplicate complete events must emit EXACTLY ONCE");
    console.log("[PASS] 2 & 3. Single-flight resume (10s) and idempotent completion on duplicate events");
  }

  // 4. Service Worker hibernation/restart mid-retry + recovery
  {
    const storageBacking = {};
    const downloadsBacking = new Map();
    const nowRef = { now: 2_000_000 };
    const timers1 = [];
    const fakeChrome1 = createFakeChrome({ storageBacking, downloadsBacking, nowRef });

    const auth1 = mod.createDownloadAuthority({
      chromeApi: fakeChrome1,
      nowFn: () => nowRef.now,
      setTimeoutFn: (fn, ms) => {
        const t = { fn, runAt: nowRef.now + ms, cancelled: false };
        timers1.push(t);
        return t;
      },
      clearTimeoutFn: (t) => { if (t) t.cancelled = true; },
    });
    await auth1.init();

    const folder = "f13id-abcdef0123456789abcd";
    downloadsBacking.set(701, {
      id: 701,
      url: "https://lh3.googleusercontent.com/img7",
      filename: `C:\\Downloads\\${folder}\\007_scene.png`,
      state: "in_progress",
      canResume: true,
      exists: true,
      fileSize: 9000,
      mime: "image/png",
      byExtensionId: fakeChrome1.runtime.id,
    });
    auth1.registerAndTrackDownload({
      downloadId: 701,
      url: "https://lh3.googleusercontent.com/img7",
      filename: `${folder}/007_scene.png`,
      folder,
      sceneId: 7,
      requestId: "F13REQABCDEF0123456789ABCDN007X",
      expediente: "20261129_restart_ep",
      attempt: 2,
    });
    await flushMicrotasks();

    // Interrupt -> schedules 10s resume, persists to chrome.storage.local
    downloadsBacking.get(701).state = "interrupted";
    downloadsBacking.get(701).error = "NETWORK_DISCONNECTED";
    fakeChrome1._emitChanged({ id: 701, state: { current: "interrupted" }, error: { current: "NETWORK_DISCONNECTED" } });
    await flushMicrotasks();

    // Verify association persisted in storage
    const persisted = storageBacking.f13_download_authority_v1?.records?.["701"];
    assert.ok(persisted, "Download record must be persisted in chrome.storage.local");
    assert.equal(persisted.requestId, "F13REQABCDEF0123456789ABCDN007X");
    assert.equal(persisted.sceneId, 7);
    assert.equal(persisted.expediente, "20261129_restart_ep");
    assert.equal(persisted.attempt, 2);

    // SIMULATE SERVICE WORKER HIBERNATION / RESTART: discard auth1 & timers1 completely!
    auth1.dispose();
    nowRef.now += 11000; // past the 10s scheduled retry
    const fakeChrome2 = createFakeChrome({ storageBacking, downloadsBacking, nowRef });
    const timers2 = [];
    const auth2 = mod.createDownloadAuthority({
      chromeApi: fakeChrome2,
      nowFn: () => nowRef.now,
      setTimeoutFn: (fn, ms) => {
        const t = { fn, runAt: nowRef.now + ms, cancelled: false };
        timers2.push(t);
        return t;
      },
      clearTimeoutFn: (t) => { if (t) t.cancelled = true; },
    });
    const events2 = [];
    auth2.subscribe((ev) => events2.push(ev));
    await auth2.init();
    await flushMicrotasks();

    // New Service Worker MUST recover and call resume EXACTLY ONCE!
    assert.equal(fakeChrome2._resumeCalls.length, 1, "Restarted SW must recover and execute due resume exactly once");
    assert.equal(fakeChrome2._resumeCalls[0].id, 701);

    // Now download completes in new SW
    downloadsBacking.get(701).state = "complete";
    fakeChrome2._emitChanged({ id: 701, state: { current: "complete" } });
    await flushMicrotasks();

    const doneEv = events2.filter((e) => e.type === "complete" && e.downloadId === 701);
    assert.equal(doneEv.length, 1);
    assert.equal(doneEv[0].requestId, "F13REQABCDEF0123456789ABCDN007X");
    assert.equal(doneEv[0].sceneId, 7);
    assert.equal(doneEv[0].expediente, "20261129_restart_ep");
    assert.equal(doneEv[0].attempt, 2);
    console.log("[PASS] 4. Service Worker hibernation/restart recovery with persisted associations");
  }

  // 5. Service Worker restart after download already completed while SW slept
  {
    const storageBacking = {};
    const downloadsBacking = new Map();
    const nowRef = { now: 3_000_000 };
    const fakeChrome1 = createFakeChrome({ storageBacking, downloadsBacking, nowRef });
    const auth1 = mod.createDownloadAuthority({ chromeApi: fakeChrome1, nowFn: () => nowRef.now });
    await auth1.init();

    const folder = "f13id-11112222333344445555";
    downloadsBacking.set(801, {
      id: 801,
      url: "https://lh3.googleusercontent.com/img8",
      filename: `C:\\Downloads\\${folder}\\008_scene.png`,
      state: "in_progress",
      canResume: true,
      exists: true,
      fileSize: 5500,
      mime: "image/png",
      byExtensionId: fakeChrome1.runtime.id,
    });
    auth1.registerAndTrackDownload({
      downloadId: 801,
      url: "https://lh3.googleusercontent.com/img8",
      filename: `${folder}/008_scene.png`,
      folder,
      sceneId: 8,
      requestId: "F13REQ11112222333344445555N008X",
      expediente: "20261129_asleep_ep",
      attempt: 1,
    });
    await flushMicrotasks();

    // Download completes while SW is asleep (no onChanged received by auth1)
    auth1.dispose();
    downloadsBacking.get(801).state = "complete";

    // Restart SW
    const fakeChrome2 = createFakeChrome({ storageBacking, downloadsBacking, nowRef });
    const auth2 = mod.createDownloadAuthority({ chromeApi: fakeChrome2, nowFn: () => nowRef.now });
    const events2 = [];
    auth2.subscribe((ev) => events2.push(ev));
    await auth2.init();
    await flushMicrotasks();

    assert.equal(fakeChrome2._resumeCalls.length, 0);
    assert.equal(events2.filter((e) => e.type === "complete" && e.downloadId === 801).length, 1);

    // Second restart must NOT re-emit already delivered completion (idempotency across restarts)
    const fakeChrome3 = createFakeChrome({ storageBacking, downloadsBacking, nowRef });
    const auth3 = mod.createDownloadAuthority({ chromeApi: fakeChrome3, nowFn: () => nowRef.now });
    const events3 = [];
    auth3.subscribe((ev) => events3.push(ev));
    await auth3.init();
    await flushMicrotasks();
    assert.equal(events3.filter((e) => e.type === "complete" && e.downloadId === 801).length, 0);
    console.log("[PASS] 5. Background completion recovery after SW sleep + cross-restart idempotency");
  }

  // 6. Exhaustion after 5 resumes (10/15/20/25/30s) -> fails cleanly without requesting regeneration
  {
    const storageBacking = {};
    const downloadsBacking = new Map();
    const nowRef = { now: 4_000_000 };
    const timers = [];
    const fakeChrome = createFakeChrome({ storageBacking, downloadsBacking, nowRef });
    const auth = mod.createDownloadAuthority({
      chromeApi: fakeChrome,
      nowFn: () => nowRef.now,
      setTimeoutFn: (fn, ms) => {
        const t = { fn, ms, runAt: nowRef.now + ms, cancelled: false };
        timers.push(t);
        return t;
      },
      clearTimeoutFn: (t) => { if (t) t.cancelled = true; },
    });
    await auth.init();

    const folder = "f13id-99998888777766665555";
    downloadsBacking.set(901, {
      id: 901,
      url: "https://lh3.googleusercontent.com/img9",
      filename: `C:\\Downloads\\${folder}\\009_scene.png`,
      state: "in_progress",
      canResume: true,
      exists: true,
      fileSize: 0,
      mime: "image/png",
      byExtensionId: fakeChrome.runtime.id,
    });
    const p = auth.registerAndTrackDownload({
      downloadId: 901,
      url: "https://lh3.googleusercontent.com/img9",
      filename: `${folder}/009_scene.png`,
      folder,
      sceneId: 9,
      requestId: "F13REQ99998888777766665555N009X",
      expediente: "20261129_exhaust_ep",
      attempt: 1,
    });
    await flushMicrotasks();

    const expectedDelays = [10000, 15000, 20000, 25000, 30000];
    const observedDelays = [];
    for (let i = 0; i < 6; i++) {
      downloadsBacking.get(901).state = "interrupted";
      downloadsBacking.get(901).error = "NETWORK_TIMEOUT";
      fakeChrome._emitChanged({ id: 901, state: { current: "interrupted" }, error: { current: "NETWORK_TIMEOUT" } });
      await flushMicrotasks();
      if (i < 5) {
        const pending = timers.filter((t) => !t.cancelled && !t.fired && t.ms <= 60000);
        assert.equal(pending.length, 1);
        observedDelays.push(pending[0].ms);
        nowRef.now += pending[0].ms;
        pending[0].fired = true;
        pending[0].fn();
        await flushMicrotasks();
      }
    }
    const res = await p;
    assert.deepEqual(observedDelays, expectedDelays, "Resume intervals must be exactly 10/15/20/25/30s");
    assert.equal(fakeChrome._resumeCalls.length, 5, "Must execute at most 5 resume retries");
    assert.equal(res.success, false);
    assert.equal(res.regenerateImage, false, "Download failure must NEVER request regenerating valid Flow image");
    console.log("[PASS] 6. Exhaustion after 5 resumes (10/15/20/25/30s) with regenerateImage=false");
  }

  // 7. 24-scene f13id burst with out-of-order completions & mixed interruptions
  {
    const storageBacking = {};
    const downloadsBacking = new Map();
    const nowRef = { now: 5_000_000 };
    const timers = [];
    const fakeChrome = createFakeChrome({ storageBacking, downloadsBacking, nowRef });
    const auth = mod.createDownloadAuthority({
      chromeApi: fakeChrome,
      nowFn: () => nowRef.now,
      setTimeoutFn: (fn, ms) => {
        const t = { fn, ms, runAt: nowRef.now + ms, cancelled: false };
        timers.push(t);
        return t;
      },
      clearTimeoutFn: (t) => { if (t) t.cancelled = true; },
    });
    await auth.init();

    const folder = "f13id-fedcba9876543210abcd";
    const promises = new Map();
    const delivered = [];
    auth.subscribe((ev) => {
      if (ev.type === "complete") delivered.push(ev);
    });

    for (let sc = 1; sc <= 24; sc++) {
      const dlId = 1000 + sc;
      const reqId = `F13REQFEDCBA9876543210ABCDN${String(sc).padStart(3, "0")}X`;
      downloadsBacking.set(dlId, {
        id: dlId,
        url: `https://lh3.googleusercontent.com/burst_${sc}`,
        filename: `C:\\Downloads\\${folder}\\${String(sc).padStart(3, "0")}_scene.png`,
        state: "in_progress",
        canResume: true,
        exists: true,
        fileSize: 4000 + sc,
        mime: "image/png",
        byExtensionId: fakeChrome.runtime.id,
      });
      promises.set(
        sc,
        auth.registerAndTrackDownload({
          downloadId: dlId,
          url: `https://lh3.googleusercontent.com/burst_${sc}`,
          filename: `${folder}/${String(sc).padStart(3, "0")}_scene.png`,
          folder,
          sceneId: sc,
          requestId: reqId,
          expediente: "20261129_burst24",
          attempt: 1,
        })
      );
    }
    await flushMicrotasks();

    // Interrupt 6 scenes (4, 8, 12, 16, 20, 24)
    const interruptedScenes = [4, 8, 12, 16, 20, 24];
    for (const sc of interruptedScenes) {
      const dlId = 1000 + sc;
      downloadsBacking.get(dlId).state = "interrupted";
      downloadsBacking.get(dlId).error = "NETWORK_FAILED";
      fakeChrome._emitChanged({ id: dlId, state: { current: "interrupted" }, error: { current: "NETWORK_FAILED" } });
    }
    await flushMicrotasks();

    // Complete non-interrupted 18 scenes in scrambled out-of-order sequence
    const normalScenes = Array.from({ length: 24 }, (_, i) => i + 1)
      .filter((n) => !interruptedScenes.includes(n))
      .reverse();
    for (const sc of normalScenes) {
      const dlId = 1000 + sc;
      downloadsBacking.get(dlId).state = "complete";
      fakeChrome._emitChanged({ id: dlId, state: { current: "complete" } });
    }
    await flushMicrotasks();

    // Advance 10s, trigger the 6 resumes, then complete them out of order
    nowRef.now += 10000;
    for (const t of timers.filter((x) => !x.cancelled && !x.fired && x.ms <= 60000)) {
      t.fired = true;
      t.fn();
    }
    await flushMicrotasks();
    assert.equal(fakeChrome._resumeCalls.length, 6);

    for (const sc of [24, 12, 4, 20, 8, 16]) {
      const dlId = 1000 + sc;
      downloadsBacking.get(dlId).state = "complete";
      fakeChrome._emitChanged({ id: dlId, state: { current: "complete" } });
    }
    await flushMicrotasks();

    const results = await Promise.all([...promises.values()]);
    assert.equal(results.length, 24);
    assert.equal(delivered.length, 24, "All 24 burst downloads must deliver exactly once");
    for (let sc = 1; sc <= 24; sc++) {
      const ev = delivered.find((e) => e.sceneId === sc);
      assert.ok(ev, `Missing scene ${sc}`);
      assert.equal(ev.downloadId, 1000 + sc);
      assert.equal(ev.requestId, `F13REQFEDCBA9876543210ABCDN${String(sc).padStart(3, "0")}X`);
      assert.equal(ev.expediente, "20261129_burst24");
    }
    console.log("[PASS] 7. 24-scene f13id burst with mixed interruptions and out-of-order completions");
  }

  // 8. Classic Factory compatibility (non-f13id folder)
  {
    const storageBacking = {};
    const downloadsBacking = new Map();
    const nowRef = { now: 6_000_000 };
    const fakeChrome = createFakeChrome({ storageBacking, downloadsBacking, nowRef });
    const auth = mod.createDownloadAuthority({ chromeApi: fakeChrome, nowFn: () => nowRef.now });
    await auth.init();

    const events = [];
    auth.subscribe((ev) => events.push(ev));

    downloadsBacking.set(2001, {
      id: 2001,
      url: "https://lh3.googleusercontent.com/classic1",
      filename: "C:\\Downloads\\reinicia_clasico_001\\001_escena.png",
      state: "in_progress",
      canResume: true,
      exists: true,
      fileSize: 6000,
      mime: "image/png",
      byExtensionId: fakeChrome.runtime.id,
    });
    const p = auth.registerAndTrackDownload({
      downloadId: 2001,
      url: "https://lh3.googleusercontent.com/classic1",
      filename: "reinicia_clasico_001/001_escena.png",
      folder: "reinicia_clasico_001",
    });
    await flushMicrotasks();

    downloadsBacking.get(2001).state = "complete";
    fakeChrome._emitChanged({ id: 2001, state: { current: "complete" } });
    await flushMicrotasks();

    const res = await p;
    assert.equal(res.success, true);
    assert.equal(res.strictF13, false);
    assert.equal(events.filter((e) => e.type === "complete" && e.downloadId === 2001).length, 1);
    console.log("[PASS] 8. Classic Factory non-f13id download compatibility");
  }

  console.log("ALL_BLOCK_A_HARNESS_TESTS_PASSED=true");
}

main().catch((err) => {
  console.error("BLOCK_A_HARNESS_FAILED:", err);
  process.exit(1);
});
