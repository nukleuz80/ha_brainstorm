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
