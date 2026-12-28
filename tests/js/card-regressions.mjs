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
