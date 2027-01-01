import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
globalThis.document = {documentElement: {lang: "de"}};
const shared = await import("../../custom_components/brainstorm/cards/brainstorm-i18n.js");

globalThis.window = {};
globalThis.HTMLElement = class { attachShadow() {} };
const registry = new Map();
globalThis.customElements = {get: key => registry.get(key), define: (k, v) => registry.set(k, v)};
await import("../../custom_components/brainstorm/cards/brainstorm-card.js");
const Card = registry.get("brainstorm-card");

test("session action uses the displayed link and the edited instruction", async () => {
  const instance = new Card();
  let click;
  const actions = {
    querySelectorAll: selector => selector === ".apple-menu-btn" ? [{
      getAttribute: () => "session-send",
      addEventListener: (_, fn) => click = fn,
    }] : [],
  };
  const calls = [];
  instance.shadowRoot = {getElementById: id => id === "appleMenuActions" ? actions : {style: {}}};
  instance._hass = {callService: (...args) => calls.push(args)};
  instance._notify = () => {};
  instance._getSensorEntity = () => null;
  instance._refreshSessionLinks = () => {};
  instance._sessionLinks = {Inbox: [{id: "A", name: "Alpha"}]};
  const item = {id: "a", category: "Inbox", text: "Revised", raw_text: "Original"};
  instance._openContextMenu(item, null, null, null, []);
  assert.match(actions.innerHTML, /Alpha/);
  instance._sessionLinks = {Inbox: [{id: "B", name: "Beta"}]};
  await click({stopPropagation() {}});
  assert.equal(calls[0][2].session_id, "A");
  assert.match(calls[0][2].prompt, /Revised/);
  assert.doesNotMatch(calls[0][2].prompt, /Original/);
});

function microphone(fail = false) {
  let stops = 0;
  const processor = {connect() {}, disconnect() {}};
  Object.defineProperty(navigator, "mediaDevices", {configurable: true, value: {
    getUserMedia: async () => ({getTracks: () => [{stop: () => stops++}]})
  }});
  globalThis.window = {AudioContext: class {
    sampleRate = 16000;
    async resume() { if (fail) throw Error("resume"); }
    close() {}
    createMediaStreamSource() { return {connect() {}, disconnect() {}}; }
    createScriptProcessor() { return processor; }
  }};
  return {processor, stops: () => stops};
}

test("stop before run-start sends buffered speech and accepts transcription", async () => {
  const mic = microphone();
  const sent = [];
  let receive, text;
  const handle = await shared.startDictation({connection: {
    socket: {send: data => sent.push([...data])},
    subscribeMessage(fn) { receive = fn; return () => {}; }
  }}, {onText: value => text = value});
  mic.processor.onaudioprocess({inputBuffer: {getChannelData: () => new Float32Array(32)}});
  handle.stop();
  receive({type: "run-start", data: {runner_data: {stt_binary_handler_id: 7}}});
  receive({type: "stt-end", data: {stt_output: {text: "Hallo"}}});
  assert.equal(text, "Hallo");
  assert.ok(sent[0].length > 1);
  assert.deepEqual(sent[1], [7]);
  assert.equal(mic.stops(), 1);
});

test("audio initialization failure closes the mic", async () => {
  const mic = microphone(true);
  await shared.startDictation({});
  assert.equal(mic.stops(), 1);
});

test("keyboard and dialog listeners follow card lifetime", async () => {
  const keys = new Set();
  globalThis.window = {
    addEventListener(type, fn) { if (type === "keydown") keys.add(fn); },
    removeEventListener(type, fn) { if (type === "keydown") keys.delete(fn); }
  };
  const instance = new Card();
  for (let i = 0; i < 2; i++) {
    instance.connectedCallback();
    assert.equal(keys.size, 1);
    let ended = false;
    instance._dialogMics = () => ended = true;
    instance.disconnectedCallback();
    assert.ok(ended);
    assert.equal(keys.size, 0);
  }
});

test("signed attachment URLs expire and have a size bound", async (t) => {
  const source = readFileSync(new URL("../../custom_components/brainstorm/cards/brainstorm-i18n.js", import.meta.url), "utf8");
  const code = Buffer.from(source + "\nexport {signedUrls};").toString("base64");
  const {attachmentUrl, signedUrls} = await import("data:text/javascript;base64," + code);
  const hass = {callWS: async ({path}) => ({path})};
  let now = 0;
  t.mock.method(Date, "now", () => now);
  await attachmentUrl(hass, "a", "1");
  now += 3600000;
  await attachmentUrl(hass, "b", "2");
  assert.equal(signedUrls.size, 1);
  for (let i = 0; i < 300; i++) await attachmentUrl(hass, "c", i);
  assert.ok(signedUrls.size <= 256);
});

function controls() {
  const elements = new Map();
  return selector => {
    if (!elements.has(selector)) elements.set(selector, {
      value: "", style: {}, focus() {},
      addEventListener(type, fn) { this[type] = fn; },
    });
    return elements.get(selector);
  };
}

test("speech preview submits recurrence and arrival details", async () => {
  const tasks = [
    {text: "Sport", repeat: "weekly", due: "2027-03-01T09:00:00"},
    {text: "Post", trigger: {person: "person.anna", zone: "zone.home"}},
    {text: "Milch", place: "zone.shop"},
  ];
  const rows = tasks.map((task, index) => {
    const field = controls();
    field(".bs-speech-task").value = task.text;
    field(".bs-speech-on").checked = true;
    return {dataset: {index}, classList: {toggle() {}}, querySelector: field};
  });
  const control = controls();
  const body = {isConnected: true, querySelector: control, querySelectorAll: () => rows};
  const calls = [];
  const hass = {callWS: async () => ({tasks}), callService: (_, __, data) => calls.push(data)};
  shared.renderSpeech(body, {hass, close() {}});
  control("#bsSpeechText").value = "Sport und dann Post";
  await control("#bsSpeechSplit").click({currentTarget: {}});
  await control("#bsSpeechCreate").click();
  assert.equal(calls[0].repeat, "weekly");
  assert.deepEqual(calls[1].trigger, tasks[1].trigger);
  assert.equal(calls[2].place, "zone.shop");
});

test("partial upload shows both the saved file and the error", async () => {
  const querySelector = controls();
  const container = {querySelector, querySelectorAll: () => []};
  const added = [{name: "photo.jpg", id: "1", type: "image/jpeg"}];
  const body = {added, attachments: added, message: "Unsupported file"};
  const hass = {fetchWithAuth: async () => ({ok: false, json: async () => body})};
  let saved;
  shared.renderAttachments(container, {
    hass, idea: {id: "a"}, canEdit: true, onChange: value => saved = value,
  });
  const input = querySelector('input[type="file"]');
  input.files = [new File(["a"], "photo.jpg"), new File(["b"], "photo.avif")];
  await input.change();
  assert.deepEqual(saved, added);
  assert.match(container.innerHTML, /photo.jpg/);
  assert.match(querySelector(".bs-att-error").textContent, /Unsupported file/);
});

test("place picker lists zones, preserves missing selections and escapes badges", () => {
  const card = new Card();
  card._hass = {states: {}};
  assert.equal(card._placeField(null), "");
  card._hass.states = {
    "zone.market": {attributes: {friendly_name: "Shop <West>"}},
    "person.someone": {attributes: {friendly_name: "Someone"}},
  };
  const field = card._placeField("zone.market");
  assert.match(field, /value="">Ohne Ort/);
  assert.match(field, /value="zone.market" selected>Shop &lt;West&gt;/);
  assert.doesNotMatch(field, /Someone/);
  assert.match(card._placeField("zone.missing"), /value="zone.missing" selected/);
  const badge = card._formatTargetBadges({place: "zone.market"});
  assert.match(badge, /📍 Shop &lt;West&gt;/);
  assert.equal(card._formatTargetBadges({}), "");
});

test("plan menu follows the AI switch and opens only on main notes", () => {
  const card = new Card();
  let click, opened;
  const actions = {
    querySelectorAll: selector => selector === ".apple-menu-btn" ? [{
      getAttribute: () => "plan",
      addEventListener: (_, fn) => click = fn,
    }] : [],
  };
  card.shadowRoot = {getElementById: id => id === "appleMenuActions" ? actions : {style: {}}};
  card._getSensorEntity = () => null;
  card._refreshSessionLinks = () => {};
  card._showSubtaskSuggestions = (...args) => opened = args;
  const item = {id: "a", category: "Inbox", text: "Party"};
  const open = note => card._openContextMenu(note, null, null, null, []);
  open(item);
  assert.doesNotMatch(actions.innerHTML, /data-act="plan"/);
  card._aiSubtasks = true;
  open({...item, isSubtask: true});
  assert.doesNotMatch(actions.innerHTML, /data-act="plan"/);
  open(item);
  assert.match(actions.innerHTML, /data-act="plan"/);
  click({stopPropagation() {}});
  assert.deepEqual(opened, [item, true]);
});

test("plan preview retries, validates edits and saves only confirmed steps", async () => {
  const card = new Card();
  const calls = [], writes = [];
  const item = {id: "a", category: "Inbox", text: "Party"};
  const suggestions = ["Invite", "Shop", "Decorate"].map((text, i) =>
    ({text, due: `2099-01-0${i + 1}`}));
  card._hass = {
    language: "en",
    async callWS(request) {
      calls.push(request);
      if (calls.length === 1) throw {translation_key: "ai_unavailable"};
      return {response: {start: "2099-01-01", suggestions}};
    },
    callService: (...args) => writes.push(args),
  };
  const button = () => ({addEventListener(event, fn) { this[event] = fn; }});
  const save = button(), retry = button();
  const checks = suggestions.map((_, index) => ({...button(), checked: true, dataset: {index}}));
  const controls = {"#saveSuggestBtn": save, "#retrySuggestBtn": retry, "#cancelSuggestBtn": button()};
  suggestions.forEach(({text, due}, i) => {
    controls[`.suggest-text[data-index="${i}"]`] = {...button(), value: text};
    controls[`.suggest-due[data-index="${i}"]`] = {...button(), value: due};
  });
  const body = {
    contains: () => true,
    querySelector: key => controls[key],
    querySelectorAll: () => checks,
  };
  card._openDialog = (_, render) => { card._isDialogOpen = true; render(body); };
  card._closeDialog = () => { card._isDialogOpen = false; };
  card._showSubtaskSuggestions(item, true);
  await new Promise(resolve => setImmediate(resolve));
  assert.match(body.innerHTML, /nicht erreichbar|unavailable|unreachable/);
  await retry.click();
  assert.deepEqual(calls[1], {
    type: "call_service", domain: "brainstorm", service: "make_plan",
    service_data: {idea_id: "a", language: "en"}, return_response: true,
  });
  assert.match(body.innerHTML, /type="date".*value="2099-01-02"/);
  checks[0].checked = checks[2].checked = false;
  controls['.suggest-text[data-index="1"]'].value = " Buy drinks ";
  const date = controls['.suggest-due[data-index="1"]'];
  date.value = "2000-01-01";
  checks[1].input();
  assert.equal(save.disabled, true);
  await save.click();
  date.value = "2099-01-07";
  checks[1].input();
  assert.equal(save.disabled, false);
  assert.deepEqual(writes, []);
  await save.click();
  assert.deepEqual(writes, [["brainstorm", "add_idea", {
    text: "Buy drinks", category: "Inbox", parent_id: "a", source: "dashboard",
    due: new Date("2099-01-07T09:00").toISOString(), verbatim: true,
  }]]);
});
