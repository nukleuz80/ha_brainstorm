import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
globalThis.document = {documentElement: {lang: "de"}};
const shared = await import("../../custom_components/brainstorm/cards/brainstorm-i18n.js");

const card = readFileSync(new URL("../../custom_components/brainstorm/cards/brainstorm-card.js", import.meta.url), "utf8");

test("session action uses the displayed link and the edited instruction", async () => {
  const calls = [];
  await shared.sendToSession({callService: (...args) => calls.push(args)},
    {id: "a", text: "Revised", raw_text: "Original"}, {id: "A"});
  assert.match(calls[0][2].prompt, /Revised/);
  assert.doesNotMatch(calls[0][2].prompt, /Original/);
  const menu = card.slice(card.indexOf("  _openContextMenu(item"), card.indexOf("await sendToSession("));
  assert.equal(menu.match(/this\._sessionLinks/g).length, 1);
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
  assert.match(card.slice(card.indexOf("  disconnectedCallback()"), card.indexOf("  _selectedIdeas()")), /this\._endDialogMics\(\)/);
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
  globalThis.HTMLElement = class { attachShadow() {} };
  const registry = new Map();
  globalThis.customElements = {get: key => registry.get(key), define: (k, v) => registry.set(k, v)};
  await import("../../custom_components/brainstorm/cards/brainstorm-card.js");
  const instance = new (registry.get("brainstorm-card"))();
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
