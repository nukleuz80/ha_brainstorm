/**
 * Brainstorm Hub card translations. Keep keys stable when editing the text.
 * English is the default and supplies any missing translations.
 */
async function loadDictionary(locale) {
  const url = new URL(`./translations/${locale}.json`, import.meta.url);
  url.search = new URL(import.meta.url).search;
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Could not load Brainstorm card translations for ${locale}: ${response.status}`);
  return response.json();
}

const [en, de, nl] = await Promise.all([
  loadDictionary("en"),
  loadDictionary("de").catch(() => null),
  loadDictionary("nl").catch(() => null),
]);
const DICTIONARIES = { en, de, nl };

let language = "en";

const code = () => language.split(/[-_]/)[0];

/** Follow the language of the person's Home Assistant profile. */
export function setLanguage(hass) {
  language = (hass?.locale?.language || hass?.language || "en").toLowerCase();
}

/** Return a translated message with its values filled in. */
export function t(key, values) {
  const dictionary = DICTIONARIES[code()];
  const fallback = Object.hasOwn(en, key) ? en[key] : key;
  let result = dictionary && Object.hasOwn(dictionary, key) ? dictionary[key] : fallback;
  if (values) {
    for (const [name, value] of Object.entries(values)) {
      result = result.split(`{${name}}`).join(String(value));
    }
  }
  return result;
}

/** Return the locale for dates. */
export function dateLocale() {
  return code() === "de" ? "de-DE" : language;
}

const pad = (value) => String(value).padStart(2, "0");

/** Return a day and month, without the year. */
export function shortDate(date) {
  if (code() === "de") return `${pad(date.getDate())}.${pad(date.getMonth() + 1)}.`;
  return date.toLocaleDateString(language, { month: "short", day: "numeric" });
}

/** Return the format a person types a date and time in. */
export function dueInputFormat() {
  return code() === "de" ? "TT.MM.JJJJ HH:MM" : "YYYY-MM-DD HH:MM";
}

/** Return a date and time in the format a person types. */
export function formatDueInput(date) {
  const clock = `${pad(date.getHours())}:${pad(date.getMinutes())}`;
  if (code() === "de") {
    return `${pad(date.getDate())}.${pad(date.getMonth() + 1)}.${date.getFullYear()} ${clock}`;
  }
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${clock}`;
}

/** Return the date a person typed, null if it does not fit the format. */
export function parseDueInput(input) {
  const text = input.trim();
  const german = text.match(/^(\d{1,2})\.(\d{1,2})\.(\d{4})\s+(\d{1,2}):(\d{2})$/);
  if (german) return new Date(+german[3], +german[2] - 1, +german[1], +german[4], +german[5]);
  const iso = text.match(/^(\d{4})-(\d{1,2})-(\d{1,2})\s+(\d{1,2}):(\d{2})$/);
  if (iso) return new Date(+iso[1], +iso[2] - 1, +iso[3], +iso[4], +iso[5]);
  return null;
}

/** Return the values of a date and a time input for a due date. */
export function dueInputValues(due) {
  const date = due ? new Date(due) : null;
  if (!date || Number.isNaN(date.getTime())) return { date: "", time: "" };
  return {
    date: `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`,
    time: `${pad(date.getHours())}:${pad(date.getMinutes())}`,
  };
}

/** Return the due date of a date and a time input, a missing time meaning 09:00. */
export function dueFromInputValues(date, time) {
  if (!date) return null;
  const due = new Date(`${date}T${time || "09:00"}`);
  return Number.isNaN(due.getTime()) ? null : due.toISOString();
}

/** Return the Echos of the Alexa Media Player integration, sorted by name. */
export function alexaEchos(hass) {
  return Object.keys((hass && hass.entities) || {})
    .filter((id) => id.startsWith("media_player.") && hass.entities[id].platform === "alexa_media")
    .map((id) => {
      const state = hass.states[id];
      return { id, name: (state && state.attributes.friendly_name) || id };
    })
    .sort((a, b) => a.name.localeCompare(b.name));
}

const ESCAPES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;" };

function escapeHtml(text) {
  return String(text).replace(/[&<>"']/g, (char) => ESCAPES[char]);
}

/** Return the link target if it is a web or mail address, otherwise null. */
function safeHref(url) {
  try {
    const parsed = new URL(url);
    return ["http:", "https:", "mailto:"].includes(parsed.protocol) ? parsed.href : null;
  } catch (err) {
    return null;
  }
}

function link(url, label) {
  const href = safeHref(url);
  if (!href) return escapeHtml(label);
  return `<a class="bs-link" href="${escapeHtml(href)}" target="_blank" rel="noopener noreferrer">${escapeHtml(label)}</a>`;
}

// `code`, [label](url), bare http(s) addresses, **bold**, ~~strike~~, *italic*
const MARKDOWN =
  /`([^`\n]+)`|\[([^\]\n]+)\]\(((?:https?:\/\/|mailto:)[^\s()]+)\)|(https?:\/\/[^\s<>"']+)|\*\*(?=\S)([^*\n]*?\S)\*\*|~~(?=\S)([^~\n]*?\S)~~|\*(?=[^\s*])([^*\n]*?[^\s*])\*/g;

/**
 * Turn the text of an idea into safe HTML with links and a little Markdown.
 *
 * Everything is escaped; only the tags made here are HTML, and links only go
 * to web or mail addresses.
 */
export function formatText(text) {
  if (text === null || text === undefined) return "";
  const raw = String(text);
  let html = "";
  let last = 0;
  for (const match of raw.matchAll(MARKDOWN)) {
    const [whole, code, label, target, bare, bold, strike, italic] = match;
    html += escapeHtml(raw.slice(last, match.index));
    last = match.index + whole.length;
    if (code !== undefined) {
      html += `<code>${escapeHtml(code)}</code>`;
    } else if (label !== undefined) {
      html += link(target, label);
    } else if (bare !== undefined) {
      // Punctuation after an address belongs to the sentence, and so does a
      // closing bracket without an opening one in the address.
      let url = bare.replace(/[.,;:!?]+$/, "");
      while (url.endsWith(")") && (url.match(/\(/g) || []).length < (url.match(/\)/g) || []).length) {
        url = url.slice(0, -1).replace(/[.,;:!?]+$/, "");
      }
      html += link(url, url);
      last = match.index + url.length;
    } else if (bold !== undefined) {
      html += `<strong>${formatText(bold)}</strong>`;
    } else if (strike !== undefined) {
      html += `<s>${formatText(strike)}</s>`;
    } else {
      html += `<em>${formatText(italic)}</em>`;
    }
  }
  return html + plainText(raw.slice(last));
}

// A tag is a word after #, such as #garten or #3d-druck, with at least one
// letter, so "#1" stays a number. It starts the text or follows a space or a bracket.
const TAG = /(^|[\s(\[,;])#((?=[\p{N}_-]*\p{L})[\p{L}\p{N}_-]+)/gu;
// A color such as #ff7800 is no tag
const COLOR = /^(?=[a-f]*\d)[0-9a-f]{6}(?:[0-9a-f]{2})?$/i;

/** Escape plain text and show its tags as chips. */
function plainText(raw) {
  let html = "";
  let last = 0;
  for (const match of raw.matchAll(TAG)) {
    if (COLOR.test(match[2])) continue;
    const start = match.index + match[1].length;
    html += escapeHtml(raw.slice(last, start));
    const tag = match[2];
    html += `<span class="bs-tag" data-tag="${escapeHtml(tag.toLowerCase())}">#${escapeHtml(tag)}</span>`;
    last = start + 1 + tag.length;
  }
  return html + escapeHtml(raw.slice(last));
}

/** Return the tags of an idea, from its title and its description, in lower case. */
export function ideaTags(idea) {
  const tags = new Set();
  for (const field of [idea && idea.text, idea && idea.description]) {
    if (!field) continue;
    for (const match of String(field).matchAll(TAG)) {
      if (!COLOR.test(match[2])) tags.add(match[2].toLowerCase());
    }
  }
  // Tags given by an action, without # in the text
  for (const tag of (idea && Array.isArray(idea.tags) ? idea.tags : [])) {
    if (typeof tag === "string" && tag.trim()) tags.add(tag.trim().replace(/^#/, "").toLowerCase());
  }
  return [...tags];
}

// Searching ignores case and accents, so "apfel" finds "Äpfel"
const fold = (text) => String(text || "").normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();

/** Return an empty filter: no words, priorities, dates or tags. */
export function emptyFilter() {
  return { query: "", prios: new Set(), overdue: false, soon: false, working: false, myDay: false, tags: new Set(), markers: new Set() };
}

/** Tell whether a filter asks for anything. */
export function filterActive(filter) {
  return Boolean(
    filter &&
      (filter.query.trim() ||
        filter.prios.size ||
        filter.overdue ||
        filter.soon ||
        filter.working ||
        filter.myDay ||
        filter.tags.size ||
        (filter.markers && filter.markers.size)),
  );
}

/**
 * Tell whether an idea fits a filter.
 *
 * Every word of the search must appear in the title, description, result
 * or person, a word with # must start one of its tags. Priorities
 * count if any fits, overdue and next 7 days likewise, the tags all have to be there.
 */
export function ideaMatches(idea, filter, now = new Date()) {
  if (!filterActive(filter)) return true;
  const tags = ideaTags(idea);
  const words = fold(filter.query).split(/\s+/).filter(Boolean);
  if (words.length) {
    const haystack = fold([idea.text, idea.description, idea.result, idea.assignee].join(" "));
    for (const word of words) {
      if (word.startsWith("#") && word.length > 1) {
        const wanted = word.slice(1);
        if (!tags.some((tag) => fold(tag).startsWith(wanted))) return false;
      } else if (!haystack.includes(word)) {
        return false;
      }
    }
  }
  if (filter.prios.size && !filter.prios.has(String(idea.priority || "medium").toLowerCase())) return false;
  if (filter.overdue || filter.soon) {
    const due = idea.due ? new Date(idea.due).getTime() : NaN;
    if (Number.isNaN(due)) return false;
    const overdue = due < now.getTime();
    const soon = !overdue && due <= now.getTime() + 7 * 24 * 3600 * 1000;
    if (!((filter.overdue && overdue) || (filter.soon && soon))) return false;
  }
  if (filter.working && !idea.in_progress) return false;
  if (filter.myDay && !idea.my_day) return false;
  for (const tag of filter.tags) {
    if (!tags.includes(tag)) return false;
  }
  const markers = ideaMarkers(idea);
  for (const marker of filter.markers || []) {
    if (!markers.includes(marker)) return false;
  }
  return true;
}

/** The shapes a note can have on the mind map. */
export const NODE_SHAPES = ["card", "cloud", "bubble", "thought", "pill", "rect", "ellipse", "hexagon", "note", "underline"];

/** Return the name of a shape in the language of the user. */
export function shapeLabel(shape) {
  return {
    card: t("card"),
    cloud: t("cloud"),
    bubble: t("speech_bubble"),
    thought: t("thought_bubble"),
    pill: t("pill"),
    rect: t("rectangle"),
    ellipse: t("ellipse"),
    hexagon: t("hexagon"),
    note: t("note_slip"),
    underline: t("underlined"),
  }[shape];
}

/** The ways the subtasks of a note can be sorted: field, reversed, label. */
export function sortChoices() {
  return [
    ["text", false, t("a_z")],
    ["text", true, t("z_a")],
    ["priority", false, t("sort_priority")],
    ["due", false, t("sort_due_date")],
    ["created", false, t("oldest_first")],
    ["created", true, t("newest_first")],
    ["votes", false, t("votes")],
  ];
}

/**
 * The options of the parent field in the edit dialogs: every note except
 * this one and its own subtasks, notes of the same category first. The
 * current parent is always there, so saving never drops it unasked.
 */
export function parentOptions(ideas, id, currentParentId, category) {
  const list = ideas || [];
  const below = new Set([id]);
  let grew = true;
  while (grew) {
    grew = false;
    list.forEach((idea) => {
      if (idea.parent_id && below.has(idea.parent_id) && !below.has(idea.id)) {
        below.add(idea.id);
        grew = true;
      }
    });
  }
  const candidates = list
    .filter((idea) => !below.has(idea.id))
    .sort((a, b) => Number(b.category === category) - Number(a.category === category));
  const short = (text) => {
    const plain = String(text || "");
    return escapeHtml(plain.length > 50 ? `${plain.slice(0, 50)}…` : plain);
  };
  return [`<option value="">${t("none_main_task")}</option>`]
    .concat(
      candidates.map(
        (idea) =>
          `<option value="${escapeHtml(idea.id)}"${idea.id === currentParentId ? " selected" : ""}>${idea.parent_id ? "↳ " : ""}${short(idea.text)}${idea.category !== category ? ` (${escapeHtml(idea.category || "")})` : ""}</option>`,
      ),
    )
    .join("");
}

/** How often a note can come back after it is ticked off. */
export const REPEATS = ["daily", "weekdays", "weekly", "biweekly", "monthly", "yearly"];

/** Return the name of a repeat rule in the language of the user. */
export function repeatLabel(rule) {
  const labels = {
    daily: t("every_day"),
    weekdays: t("every_weekday_monfri"),
    weekly: t("every_week"),
    biweekly: t("every_2_weeks"),
    monthly: t("every_month"),
    yearly: t("every_year"),
  };
  return labels[rule] || "";
}

/** The options of the repeat field in the edit dialogs. */
export function repeatOptions(current) {
  return [`<option value="">${t("do_not_repeat")}</option>`]
    .concat(REPEATS.map((rule) => `<option value="${rule}"${rule === current ? " selected" : ""}>🔁 ${repeatLabel(rule)}</option>`))
    .join("");
}

/** A small 🔁 for notes that come back, saying how the person changes. */
export function repeatBadge(idea) {
  const label = repeatLabel(idea && idea.repeat);
  if (!label) return "";
  let title = t("repeats_rule", { rule: label });
  const mode = rotationLabel(idea.rotation && idea.rotation.mode);
  if (mode) title += ` · ${t("assigned_mode", { mode })}`;
  return `<span class="repeat-badge" title="${escapeHtml(title)}">🔁</span>`;
}

/** The parts of today a note can be picked for in "My day". */
export const MY_DAY_PARTS = ["morning", "day", "evening"];
const MY_DAY_ICONS = { morning: "🌅", day: "☀️", evening: "🌙" };

/** Return the name of a part of the day in the language of the user. */
export function myDayLabel(part) {
  return { morning: t("morning"), day: t("during_the_day"), evening: t("evening") }[part] || "";
}

/** The options of the "My day" field in the edit dialogs. */
export function myDayOptions(current) {
  return [`<option value="">${t("not_for_today")}</option>`]
    .concat(MY_DAY_PARTS.map((part) => `<option value="${part}"${part === current ? " selected" : ""}>${MY_DAY_ICONS[part]} ${myDayLabel(part)}</option>`))
    .join("");
}

/** The choices of the 📅 switch of a note: the rule of the settings, on or off. */
export function calendarOptions(current) {
  const value = current === true ? "on" : current === false ? "off" : "";
  return [
    ["", t("automatic_only_with_a_time")],
    ["on", t("always_add")],
    ["off", t("do_not_add")],
  ].map(([key, label]) => `<option value="${key}"${key === value ? " selected" : ""}>${label}</option>`).join("");
}

/** Read the 📅 switch back: undefined when it did not change. */
export function readCalendar(value, current) {
  const next = value === "on" ? true : value === "off" ? false : null;
  const before = typeof current === "boolean" ? current : null;
  return next === before ? undefined : next;
}

/** A small calendar for notes that have an event in a calendar. */
export function calendarBadge(idea) {
  if (!idea || !idea.calendar_event) return "";
  return `<span class="repeat-badge calendar-badge" title="${escapeHtml(t("in_the_calendar_calendar", { calendar: idea.calendar_event }))}">📅</span>`;
}

/** A small sun, sunrise or moon for notes picked for today. */
export function myDayBadge(idea) {
  const part = idea && idea.my_day;
  if (!MY_DAY_ICONS[part]) return "";
  return `<span class="repeat-badge my-day-badge" title="${escapeHtml(t("my_day_part", { part: myDayLabel(part) }))}">${MY_DAY_ICONS[part]}</span>`;
}

/** Sort key for "My day": morning first, evening last, the rest after. */
export function myDayRank(idea) {
  const index = MY_DAY_PARTS.indexOf(idea && idea.my_day);
  return index < 0 ? MY_DAY_PARTS.length : index;
}

/** How a repeating note can change hands each round. */
export const ROTATIONS = ["turn", "fewest", "random"];

/** Return the name of a rotation mode in the language of the user. */
export function rotationLabel(mode) {
  const labels = {
    turn: t("taking_turns"),
    fewest: t("whoever_did_the_least"),
    random: t("at_random"),
  };
  return labels[mode] || "";
}

function personsOf(hass) {
  return Object.values((hass && hass.states) || {})
    .filter((state) => state.entity_id.startsWith("person."))
    .map((state) => ({ id: state.entity_id, name: (state.attributes && state.attributes.friendly_name) || state.entity_id.slice(7) }))
    .sort((a, b) => a.name.localeCompare(b.name));
}

/**
 * The fields that let a repeating note go to someone else every round.
 * Shown below the repeat field once a rule is chosen; empty without two people.
 */
export function rotationFields(hass, idea, prefix = "dialog") {
  const people = personsOf(hass);
  const current = (idea && idea.rotation) || { mode: "", people: [] };
  if (people.length < 2 && !current.mode) return "";
  const chosen = new Set(current.people || []);
  // People of the turn come first in their order, the others after them
  const ordered = (current.people || [])
    .map((id) => people.find((person) => person.id === id) || { id, name: id.slice(7) })
    .concat(people.filter((person) => !chosen.has(person.id)));
  return `<div class="lvl bs-rotation" data-lvl="normal" id="bsRotation">
    <div class="${prefix}-label">${t("changing_assignee")}</div>
    <select class="${prefix}-input" id="bsRotationMode">
      <option value="">${t("keep_current_value")}</option>
      ${ROTATIONS.map((mode) => `<option value="${mode}"${mode === current.mode ? " selected" : ""}>🔄 ${rotationLabel(mode)}</option>`).join("")}
    </select>
    <div class="bs-rotation-people" id="bsRotationPeople">
      ${ordered.map((person) => `<label class="bs-rotation-person"><input type="checkbox" value="${escapeHtml(person.id)}"${chosen.has(person.id) ? " checked" : ""}> ${escapeHtml(person.name)}</label>`).join("")}
    </div>
    <div class="${prefix}-hint bs-rotation-hint" id="bsRotationHint" role="status">${ROTATION_HINT()}</div>
  </div>`;
}

const ROTATION_HINT = () => t("once_ticked_off_the_next_round_goes_to");

/**
 * Return true and point at the field when a rotation has too few people, so
 * the dialog stays open instead of saving without it.
 */
export function rotationInvalid(body) {
  const box = body.querySelector("#bsRotation");
  const repeat = body.querySelector("#editRepeat");
  if (!box || !repeat || !repeat.value) return false;
  if (!box.querySelector("#bsRotationMode").value || rotationPeople(body).length >= 2) return false;
  box.hidden = false;
  box.querySelector("#bsRotationPeople").hidden = false;
  const hint = box.querySelector("#bsRotationHint");
  hint.hidden = false;
  hint.classList.add("bs-rotation-warn");
  hint.textContent = t("choose_at_least_two_people_for_the_rotation");
  if (box.scrollIntoView) box.scrollIntoView({ block: "center", behavior: "smooth" });
  const first = box.querySelector("#bsRotationPeople input:not(:checked)");
  if (first) first.focus();
  return true;
}

function rotationPeople(body) {
  return [...body.querySelectorAll("#bsRotationPeople input:checked")].map((box) => box.value);
}

/** Show the rotation only for repeating notes and warn about too few people. */
export function wireRotation(body) {
  const box = body.querySelector("#bsRotation");
  if (!box) return;
  const repeat = body.querySelector("#editRepeat");
  const mode = box.querySelector("#bsRotationMode");
  const update = () => {
    box.hidden = !(repeat && repeat.value);
    box.querySelector("#bsRotationPeople").hidden = !mode.value;
    const hint = box.querySelector("#bsRotationHint");
    hint.hidden = !mode.value;
    const tooFew = !!mode.value && rotationPeople(body).length < 2;
    hint.classList.toggle("bs-rotation-warn", tooFew);
    // The warning of a refused save stays until enough people are chosen
    if (!tooFew) hint.textContent = ROTATION_HINT();
  };
  if (repeat) repeat.addEventListener("change", update);
  mode.addEventListener("change", update);
  box.querySelector("#bsRotationPeople").addEventListener("change", update);
  update();
}

/**
 * Return what the rotation fields changed: undefined for nothing, null to end
 * the rotation, or the new {mode, people}. Check rotationInvalid first.
 */
export function readRotation(body, idea) {
  const box = body.querySelector("#bsRotation");
  if (!box) return undefined;
  const repeat = body.querySelector("#editRepeat");
  const mode = repeat && repeat.value ? box.querySelector("#bsRotationMode").value : "";
  const before = (idea && idea.rotation) || null;
  if (!mode) return before ? null : undefined;
  const people = rotationPeople(body);
  if (people.length < 2) return undefined;
  if (before && before.mode === mode && before.people.join() === people.join()) return undefined;
  return { mode, people };
}

/** Colors a rule can paint a note with. */
export const RULE_COLORS = ["#e53935", "#fb8c00", "#fdd835", "#43a047", "#00acc1", "#1e88e5", "#8e24aa", "#6d4c41", "#757575"];

/** Store a filter as plain data, so a rule can keep it. */
export function filterToRule(filter) {
  return {
    query: String(filter.query || "").trim(),
    prios: [...filter.prios],
    overdue: Boolean(filter.overdue),
    soon: Boolean(filter.soon),
    working: Boolean(filter.working),
    myDay: Boolean(filter.myDay),
    tags: [...filter.tags],
    markers: [...(filter.markers || [])],
  };
}

/** Turn the condition of a rule back into a filter. */
export function ruleFilter(rule) {
  const filter = emptyFilter();
  const when = (rule && rule.when) || {};
  filter.query = String(when.query || "");
  (when.prios || []).forEach((prio) => filter.prios.add(String(prio)));
  filter.overdue = Boolean(when.overdue);
  filter.soon = Boolean(when.soon);
  filter.working = Boolean(when.working);
  filter.myDay = Boolean(when.myDay);
  (when.tags || []).forEach((tag) => filter.tags.add(String(tag)));
  (when.markers || []).forEach((marker) => filter.markers.add(String(marker)));
  return filter;
}

/** The tabs that fold a branch out of the main map, by the id of that branch. */
export function branchTabs(tabs) {
  const byBranch = new Map();
  (tabs || []).forEach((tab) => {
    if (tab && tab.branch && tab.focus && !byBranch.has(tab.focus)) byBranch.set(tab.focus, tab);
  });
  return byBranch;
}

/** The tab that shows what the map shows now, or null for the main map. */
export function activeMapTab(tabs, activeId, category, focus) {
  const tab = (tabs || []).find((item) => item.id === activeId);
  if (!tab) return null;
  return tab.category === category && (tab.focus || null) === (focus || null) ? tab : null;
}

/** The bar of map tabs, empty while there is no tab yet. */
export function mapTabBar(tabs, active, { chores = false, choreView = false, bring = null, counts = null } = {}) {
  tabs = tabs || [];
  if (!tabs.length && !chores && !bring) return "";
  const activeId = active && !choreView ? active.id : null;
  const count = (tab) => {
    const value = counts && counts[tab.id];
    return value ? `<span class="map-tab-count" title="${escapeHtml(t("count_open", { count: value }))}">${value > 99 ? "99+" : value}</span>` : "";
  };
  const items = tabs.map((tab) => {
    const icon = tab.icon || (tab.fixed ? "📌" : tab.branch ? "↗" : "📑");
    const lock = tab.private ? `<span class="map-tab-lock" title="${escapeHtml(t("only_for_me"))}">🔒</span>` : "";
    const hint = tab.fixed ? t("set_in_the_card_configuration") : t("tap_again_edit_tab");
    return `<button class="map-tab${tab.fixed ? " map-tab-fixed" : ""}${tab.id === activeId ? " active" : ""}" data-tab="${escapeHtml(tab.id)}" role="tab" aria-selected="${tab.id === activeId}" title="${escapeHtml(hint)}"><span class="map-tab-icon">${escapeHtml(icon)}</span><span class="map-tab-name">${escapeHtml(tab.name)}</span>${lock}${count(tab)}</button>`;
  });
  const main = !activeId && !choreView;
  const shop = bring
    ? `<button class="map-tab map-tab-bring${bring.id === activeId ? " active" : ""}" data-tab="${escapeHtml(bring.id)}" role="tab" aria-selected="${bring.id === activeId}" title="${escapeHtml(t("the_bring_lists_as_a_map"))}"><span class="map-tab-icon">🛒</span><span class="map-tab-name">Bring!</span>${count(bring)}</button>`
    : "";
  const chore = chores
    ? `<button class="map-tab map-tab-chores${choreView ? " active" : ""}" data-chore-tab="1" role="tab" aria-selected="${choreView}" title="${escapeHtml(t("live_from_choreops_view_only"))}"><span class="map-tab-icon">🏅</span><span class="map-tab-name">ChoreOps</span></button>`
    : "";
  return `<button class="map-tab map-tab-main${main ? " active" : ""}" data-tab="" role="tab" aria-selected="${main}"><span class="map-tab-icon">🗺️</span><span class="map-tab-name">${escapeHtml(t("map"))}</span></button>${items.join("")}${shop}${chore}<button class="map-tab map-tab-add" data-tab-add="1" data-lvl="normal" title="${escapeHtml(t("save_view_as_tab"))}" aria-label="${escapeHtml(t("save_view_as_tab"))}">＋</button>`;
}

export const MAP_TAB_CSS = `
  .map-tabs {
    display: flex;
    /* A long ChoreOps or Bring view below must not squeeze the tabs */
    flex-shrink: 0;
    gap: 6px;
    padding: 6px 12px 0;
    overflow-x: auto;
    scrollbar-width: thin;
    -webkit-overflow-scrolling: touch;
  }
  .map-tabs:empty {
    display: none;
  }
  .map-tab {
    flex: 0 0 auto;
    display: inline-flex;
    align-items: center;
    gap: 5px;
    min-height: 36px;
    max-width: 220px;
    padding: 4px 12px;
    border: 1px solid var(--divider-color, rgba(127, 127, 127, 0.3));
    border-bottom: none;
    border-radius: 10px 10px 0 0;
    background: var(--secondary-background-color, rgba(127, 127, 127, 0.08));
    color: var(--secondary-text-color);
    font: inherit;
    font-size: 0.85rem;
    cursor: pointer;
    touch-action: manipulation;
  }
  .map-tab.active {
    background: var(--card-background-color, #fff);
    color: var(--primary-text-color);
    border-color: var(--primary-color);
    box-shadow: inset 0 3px 0 var(--primary-color);
    font-weight: 600;
  }
  .map-tab:focus-visible {
    outline: 2px solid var(--primary-color);
    outline-offset: 1px;
  }
  .map-tab-name {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .map-tab-lock {
    font-size: 0.7rem;
    opacity: 0.7;
  }
  .map-tab-count {
    min-width: 18px;
    padding: 0 5px;
    border-radius: 9px;
    font-size: 0.7rem;
    font-weight: 600;
    line-height: 16px;
    text-align: center;
    color: var(--text-primary-color, #fff);
    background: var(--primary-color, #03a9f4);
  }
  .map-tab-add {
    min-width: 36px;
    justify-content: center;
    font-weight: 600;
  }
`;

/** Keep only rules that make sense, so a broken entry cannot hurt the map. */
export function cleanRules(rules) {
  if (!Array.isArray(rules)) return [];
  return rules
    .filter((rule) => rule && typeof rule === "object" && filterActive(ruleFilter(rule)))
    .map((rule) => ({
      id: String(rule.id || Math.random().toString(36).slice(2, 10)),
      name: String(rule.name || "").slice(0, 60),
      color: RULE_COLORS.includes(rule.color) ? rule.color : "",
      icon: String(rule.icon || "").slice(0, 4),
      enabled: rule.enabled !== false,
      when: filterToRule(ruleFilter(rule)),
    }))
    .filter((rule) => rule.color || rule.icon)
    .slice(0, 20);
}

/** Return the first switched-on rule a note fits, or null. */
export function ruleFor(idea, rules, now = new Date()) {
  for (const rule of rules || []) {
    if (rule.enabled === false) continue;
    if (ideaMatches(idea, ruleFilter(rule), now)) return rule;
  }
  return null;
}

const RULES_KEY = "brainstorm_rules";

/**
 * Load the rules of the user: from the user data of Home Assistant, so
 * they follow the user to every device, with the browser as fallback.
 */
export async function loadRules(hass) {
  let rules = null;
  if (hass && hass.callWS) {
    try {
      const result = await hass.callWS({ type: "frontend/get_user_data", key: RULES_KEY });
      if (result && result.value && Array.isArray(result.value.rules)) rules = result.value.rules;
    } catch (err) {
      console.warn("[Brainstorm] Rules could not be loaded from Home Assistant:", err);
    }
  }
  if (!rules) {
    try {
      rules = JSON.parse(localStorage.getItem(RULES_KEY) || "[]");
    } catch {
      rules = [];
    }
  }
  return cleanRules(rules);
}

/** Save the rules for the user and tell the other cards on the page. */
export async function saveRules(hass, rules) {
  const clean = cleanRules(rules);
  try {
    localStorage.setItem(RULES_KEY, JSON.stringify(clean));
  } catch {}
  if (hass && hass.callWS) {
    await hass.callWS({ type: "frontend/set_user_data", key: RULES_KEY, value: { rules: clean } });
  }
  window.dispatchEvent(new CustomEvent("brainstorm-rules-changed", { detail: { rules: clean } }));
  return clean;
}

/** Describe the condition of a rule in a few words. */
export function ruleSummary(rule) {
  const when = (rule && rule.when) || {};
  const prioNames = { urgent: t("urgent"), high: t("high"), medium: t("medium"), low: t("low") };
  const parts = [];
  if (when.query) parts.push(`„${when.query}“`);
  if ((when.prios || []).length) parts.push(when.prios.map((prio) => prioNames[prio] || prio).join(t("or")));
  if (when.overdue && when.soon) parts.push(t("overdue_or_due_within_7_days"));
  else if (when.overdue) parts.push(t("overdue_status"));
  else if (when.soon) parts.push(t("due_within_7_days"));
  if (when.working) parts.push(t("work_in_progress"));
  (when.markers || []).forEach((marker) => parts.push(markerIcon(marker)));
  (when.tags || []).forEach((tag) => parts.push(`#${tag}`));
  return parts.join(" · ");
}

/** The markers a note can carry, in the order the cards show them. */
export const MARKERS = ["question", "idea", "warning", "money", "star", "flag", "check", "blocked", "waiting", "heart"];
const MARKER_ICONS = {
  question: "❓",
  idea: "💡",
  warning: "⚠️",
  money: "💰",
  star: "⭐",
  flag: "🚩",
  check: "✅",
  blocked: "⛔",
  waiting: "⏳",
  heart: "❤️",
};

/** Return the sign of a marker. */
export function markerIcon(marker) {
  return MARKER_ICONS[marker] || "";
}

/** Return the name of a marker in the language of the user. */
export function markerLabel(marker) {
  const labels = {
    question: t("question"),
    idea: t("idea"),
    warning: t("warning"),
    money: t("money"),
    star: t("star"),
    flag: t("flag"),
    check: t("check"),
    blocked: t("blocked"),
    waiting: t("waiting"),
    heart: t("heart"),
  };
  return labels[marker] || marker;
}

/** Return the known markers of an idea. */
export function ideaMarkers(idea) {
  const markers = idea && Array.isArray(idea.markers) ? idea.markers : [];
  return MARKERS.filter((marker) => markers.includes(marker));
}

/** Return the markers of an idea as small signs, a tap on one filters by it. */
export function markerBadges(idea) {
  const markers = ideaMarkers(idea);
  if (!markers.length) return "";
  return `<span class="marker-badges">${markers
    .map((marker) => `<span class="marker-badge" data-marker="${marker}" title="${escapeHtml(markerLabel(marker))}">${markerIcon(marker)}</span>`)
    .join("")}</span>`;
}

/** Quick reactions to a note: key and sign. */
export const REACTIONS = [
  ["like", "👍"],
  ["heart", "❤️"],
  ["laugh", "😂"],
  ["important", "❗"],
];

/** The name of a reaction. */
export function reactionLabel(key) {
  return { like: t("like"), heart: t("love"), laugh: t("funny"), important: t("important") }[key] || key;
}

/** Whether a card needs the ideas as the signed-in user sees them. */
export function needsPersonalData(attributes) {
  return Boolean(
    attributes &&
      (attributes.privacy || Object.keys(attributes.voting || {}).length || Object.keys(attributes.rounds || {}).length),
  );
}

/** All points a note got. */
export function voteTotal(idea) {
  return Object.values((idea && idea.votes) || {}).reduce((sum, n) => sum + (Number(n) || 0), 0);
}

function peopleList(idea, ids) {
  const people = (idea && idea.people) || {};
  return ids.map((id) => people[id] || t("unknown")).join(", ");
}

/**
 * Return the reactions of a note as small buttons, yours highlighted;
 * a tap switches your own. With picker, a row of all four to choose from.
 */
export function reactionBadges(idea, me, picker = false) {
  const reactions = (idea && idea.reactions) || {};
  const id = escapeHtml(idea.id);
  const chips = REACTIONS.filter(([key]) => picker || (reactions[key] || []).length)
    .map(([key, icon]) => {
      const users = reactions[key] || [];
      const mine = me && users.includes(me);
      const who = users.length ? `: ${peopleList(idea, users)}` : "";
      return `<button type="button" class="bs-react${mine ? " mine" : ""}" data-react="${key}" data-id="${id}" title="${escapeHtml(reactionLabel(key) + who)}" aria-pressed="${mine ? "true" : "false"}">${icon}${users.length ? `<span>${users.length}</span>` : ""}</button>`;
    })
    .join("");
  return chips ? `<span class="bs-social${picker ? " bs-react-picker" : ""}">${chips}</span>` : "";
}

/**
 * Return the points of a note. While its list votes, with − and + for your
 * own points; a hidden round shows only yours.
 */
export function voteBadge(idea, voting, me) {
  const round = idea && idea.status !== "completed" && voting && voting[idea.category];
  const votes = (idea && idea.votes) || {};
  const total = voteTotal(idea);
  const mine = Number(votes[me] || 0);
  const id = escapeHtml(idea.id);
  const voters = Object.keys(votes);
  const who = voters.length && !idea.votes_hidden
    ? voters.map((v) => `${peopleList(idea, [v])} ${votes[v]}`).join(", ")
    : "";
  if (round) {
    const left = Math.max(0, (round.votes || 0) - (round.used || 0));
    const shown = idea.votes_hidden ? mine : total;
    const title = `${t("left_of_total_votes_left", { left, total: round.votes || 0 })}${who ? ` · ${who}` : ""}`;
    return `<span class="bs-social bs-vote live${mine ? " mine" : ""}" title="${escapeHtml(title)}">`
      + `<button type="button" class="bs-vote-btn" data-vote="-1" data-id="${id}" ${mine ? "" : "disabled"} aria-label="${escapeHtml(t("take_a_vote_back"))}">−</button>`
      + `<span class="bs-vote-count">● ${shown}${idea.votes_hidden ? "🙈" : ""}</span>`
      + `<button type="button" class="bs-vote-btn" data-vote="1" data-id="${id}" ${left ? "" : "disabled"} aria-label="${escapeHtml(t("give_a_vote"))}">+</button></span>`;
  }
  if (!total) return "";
  return `<span class="bs-social bs-vote${mine ? " mine" : ""}" title="${escapeHtml(`${t("points_votes", { points: total })}${who ? ` · ${who}` : ""}`)}"><span class="bs-vote-count">● ${total}</span></span>`;
}

/** Styles of reactions and points, the same in both cards. */
export const SOCIAL_CSS = `
  .chore-badge.chore-claimed {
    background: rgba(245, 158, 11, 0.18);
  }
  .chore-badge.chore-done {
    background: rgba(34, 197, 94, 0.18);
  }
  .bs-chore-points {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
  }
  .bs-chore-chip {
    min-width: 44px;
    min-height: 40px;
    border-radius: 20px;
    border: 1px solid var(--divider-color, rgba(127, 127, 127, 0.3));
    background: var(--secondary-background-color, transparent);
    color: var(--primary-text-color);
    font: inherit;
    font-weight: 600;
    cursor: pointer;
  }
  .bs-chore-chip.selected {
    background: var(--primary-color);
    border-color: var(--primary-color);
    color: var(--text-primary-color, #fff);
  }
  .bs-chore-points .bs-chore-custom {
    width: 96px;
    flex: 0 0 auto;
  }
  .reward-badge {
    background: rgba(236, 72, 153, 0.16);
  }
  .bs-chore-suggest {
    min-height: 40px;
    padding: 0 12px;
    border-radius: 20px;
    border: 1px dashed var(--primary-color);
    background: transparent;
    color: var(--primary-color);
    font: inherit;
    font-weight: 600;
    cursor: pointer;
  }
  .bs-chore-suggest:disabled {
    opacity: 0.5;
    cursor: default;
  }
  .bs-chore-rows {
    display: flex;
    flex-direction: column;
    gap: 6px;
    max-height: 46vh;
    overflow-y: auto;
  }
  .bs-chore-row {
    display: grid;
    grid-template-columns: auto 1fr;
    gap: 4px 8px;
    align-items: center;
    padding: 6px 8px;
    border-radius: 10px;
    background: var(--secondary-background-color, rgba(127, 127, 127, 0.08));
  }
  .bs-chore-row input[type="checkbox"] {
    width: 22px;
    height: 22px;
  }
  .bs-chore-row-text {
    overflow-wrap: anywhere;
  }
  .bs-chore-row-fields {
    grid-column: 2;
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
  }
  .bs-chore-row-fields select {
    flex: 1 1 120px;
    min-height: 36px;
  }
  .bs-chore-row-fields input {
    width: 84px;
    min-height: 36px;
  }
  .bs-chore-users {
    display: flex;
    flex-wrap: wrap;
    gap: 6px 14px;
  }
  .bs-chore-user {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    min-height: 36px;
    cursor: pointer;
  }
  .bs-chore-user input {
    width: 20px;
    height: 20px;
  }
  .bs-social { display: inline-flex; align-items: center; gap: 3px; flex-wrap: wrap; vertical-align: middle; }
  .bs-react, .bs-vote-btn {
    min-width: 28px; min-height: 26px; padding: 0 6px; display: inline-flex; align-items: center; justify-content: center; gap: 3px;
    border-radius: 13px; cursor: pointer; font: inherit; font-size: 0.78rem; line-height: 1;
    color: var(--primary-text-color, #212121);
    background: color-mix(in srgb, var(--secondary-text-color, #727272) 10%, transparent);
    border: 1px solid var(--divider-color, rgba(127, 127, 127, 0.25));
  }
  .bs-react span { font-size: 0.72rem; font-weight: 600; }
  .bs-react.mine {
    border-color: var(--primary-color, #03a9f4);
    background: color-mix(in srgb, var(--primary-color, #03a9f4) 16%, transparent);
  }
  .bs-react-picker .bs-react { min-width: 40px; min-height: 36px; font-size: 1rem; }
  .bs-vote { padding: 0 2px; border-radius: 13px; }
  .bs-vote-count { font-size: 0.76rem; font-weight: 700; color: var(--primary-color, #03a9f4); padding: 0 4px; white-space: nowrap; }
  .bs-vote.live { background: color-mix(in srgb, var(--primary-color, #03a9f4) 10%, transparent); border: 1px solid color-mix(in srgb, var(--primary-color, #03a9f4) 40%, transparent); }
  .bs-vote.mine .bs-vote-count { text-decoration: underline; text-underline-offset: 2px; }
  .bs-vote-btn { min-width: 26px; font-weight: 700; font-size: 0.9rem; }
  .bs-vote-btn:disabled { opacity: 0.35; cursor: default; }
  @media (pointer: coarse) { .bs-react, .bs-vote-btn { min-width: 34px; min-height: 32px; } }
  .bs-comment {
    min-height: 26px; padding: 0 7px; display: inline-flex; align-items: center; gap: 3px; border-radius: 13px; cursor: pointer;
    font: inherit; font-size: 0.76rem; font-weight: 600; line-height: 1; color: var(--primary-text-color, #212121);
    background: color-mix(in srgb, var(--secondary-text-color, #727272) 10%, transparent);
    border: 1px solid var(--divider-color, rgba(127, 127, 127, 0.25));
  }
  @media (pointer: coarse) { .bs-comment { min-height: 32px; } }
  .bs-comments { display: flex; flex-direction: column; gap: 10px; max-height: min(45vh, 380px); overflow-y: auto; margin: 4px 0 10px; }
  .bs-comments-empty { color: var(--secondary-text-color, #727272); font-size: 0.85rem; padding: 6px 0; }
  .bs-c { display: flex; gap: 8px; align-items: flex-start; }
  .bs-c-avatar {
    flex: 0 0 30px; width: 30px; height: 30px; border-radius: 50%; display: flex; align-items: center; justify-content: center;
    background: color-mix(in srgb, var(--primary-color, #03a9f4) 18%, transparent); color: var(--primary-color, #03a9f4);
    font-weight: 700; font-size: 0.8rem; background-size: cover; background-position: center;
  }
  .bs-c-body { flex: 1 1 auto; min-width: 0; padding: 6px 10px; border-radius: 12px; background: color-mix(in srgb, var(--secondary-text-color, #727272) 9%, transparent); }
  .bs-c.mine .bs-c-body { background: color-mix(in srgb, var(--primary-color, #03a9f4) 12%, transparent); }
  .bs-c-head { display: flex; gap: 8px; align-items: baseline; font-size: 0.75rem; color: var(--secondary-text-color, #727272); }
  .bs-c-head b { color: var(--primary-text-color, #212121); font-size: 0.8rem; }
  .bs-c-text { font-size: 0.9rem; overflow-wrap: anywhere; color: var(--primary-text-color, #212121); }
  .bs-c-text .bs-mention { color: var(--primary-color, #03a9f4); font-weight: 600; }
  .bs-c-del { margin-left: auto; min-width: 28px; min-height: 28px; border: none; background: none; cursor: pointer; color: var(--secondary-text-color, #727272); font: inherit; border-radius: 14px; }
  .bs-c-del:hover { color: var(--error-color, #db4437); }
  .bs-stats-tools { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 8px; }
  .bs-stats-weeks { max-width: 160px; }
  .bs-stats-only { display: flex; gap: 6px; align-items: center; font-size: 0.85rem; color: var(--primary-text-color, #212121); min-height: 36px; }
  .bs-stats-tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(70px, 1fr)); gap: 6px; margin-bottom: 8px; }
  .bs-stats-tile { display: flex; flex-direction: column; align-items: center; padding: 8px 4px; border-radius: 10px; background: color-mix(in srgb, var(--secondary-text-color, #727272) 8%, transparent); }
  .bs-stats-tile b { font-size: 1.3rem; color: var(--primary-text-color, #212121); }
  .bs-stats-tile span { font-size: 0.75rem; color: var(--secondary-text-color, #727272); }
  .bs-stats-tile.warn b { color: var(--error-color, #db4437); }
  .bs-stats-legend { font-weight: 400; font-size: 0.75rem; margin-left: 8px; color: var(--secondary-text-color, #727272); }
  .bs-stats-legend i { display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin: 0 3px 0 6px; vertical-align: -1px; }
  .bs-stats-weekrows { display: flex; flex-direction: column; gap: 3px; margin-bottom: 8px; }
  .bs-stats-week { display: grid; grid-template-columns: 52px 1fr 28px; gap: 6px; align-items: center; font-size: 0.75rem; color: var(--secondary-text-color, #727272); }
  .bs-stats-bars { display: flex; flex-direction: column; gap: 2px; }
  .bs-stats-bar { display: block; height: 6px; min-width: 2px; border-radius: 3px; }
  .bs-stats-bar.done, .bs-stats-legend i.done { background: var(--success-color, #43a047); }
  .bs-stats-bar.added, .bs-stats-legend i.added { background: color-mix(in srgb, var(--primary-color, #03a9f4) 55%, transparent); }
  .bs-stats-num { text-align: right; color: var(--primary-text-color, #212121); }
  .bs-stats-line { font-size: 0.85rem; color: var(--primary-text-color, #212121); margin-bottom: 8px; }
  .bs-stats-list { display: flex; flex-direction: column; gap: 2px; margin-bottom: 8px; max-height: 30vh; overflow-y: auto; }
  .bs-stats-row { display: flex; justify-content: space-between; gap: 8px; font-size: 0.85rem; padding: 3px 6px; border-radius: 6px; color: var(--primary-text-color, #212121); }
  .bs-stats-row:nth-child(odd) { background: color-mix(in srgb, var(--secondary-text-color, #727272) 6%, transparent); }
  .bs-stats-row.muted span { color: var(--secondary-text-color, #727272); }
  .bs-stats-row.running b { color: var(--warning-color, #ff9800); }
  .bs-stats-row.caught { align-items: center; flex-wrap: wrap; }
  .bs-stats-row.caught span { flex: 1 1 160px; min-width: 0; overflow-wrap: anywhere; }
  .bs-stats-row.caught small { color: var(--secondary-text-color, #727272); }
  .bs-stats-row.caught .bs-caught-actions { display: flex; gap: 4px; flex: 0 0 auto; }
  .bs-stats-row.caught button { min-height: 36px; min-width: 36px; border: 1px solid var(--divider-color, #e0e0e0); border-radius: 8px; background: var(--card-background-color, #fff); color: var(--primary-text-color, #212121); cursor: pointer; font-size: 0.8rem; padding: 0 8px; }
  .bs-gantt { display: flex; flex-direction: column; gap: 3px; margin-bottom: 8px; max-height: 40vh; overflow-y: auto; }
  .bs-gantt-axis, .bs-gantt-row { display: grid; grid-template-columns: minmax(80px, 35%) 1fr; gap: 6px; align-items: center; }
  .bs-gantt-axis { font-size: 0.7rem; color: var(--secondary-text-color, #727272); }
  .bs-gantt-axis span:last-child { display: flex; justify-content: space-between; }
  .bs-gantt-name { font-size: 0.8rem; color: var(--primary-text-color, #212121); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .bs-gantt-track { position: relative; height: 14px; border-radius: 4px; background: color-mix(in srgb, var(--secondary-text-color, #727272) 8%, transparent); }
  .bs-gantt-bar { position: absolute; top: 2px; bottom: 2px; min-width: 4px; border-radius: 3px; background: color-mix(in srgb, var(--primary-color, #03a9f4) 70%, transparent); }
  .bs-gantt-bar.done { background: var(--success-color, #43a047); }
  .bs-gantt-bar.overdue { background: var(--error-color, #db4437); }
  .bs-gantt-today { position: absolute; top: 0; bottom: 0; width: 2px; background: var(--warning-color, #ff9800); }
  .bs-trash { display: flex; flex-direction: column; gap: 6px; max-height: min(50vh, 420px); overflow-y: auto; margin: 6px 0 10px; }
  .bs-trash-item {
    display: flex; align-items: center; gap: 6px; padding: 6px 8px; border-radius: 10px;
    background: color-mix(in srgb, var(--secondary-text-color, #727272) 8%, transparent);
  }
  .bs-trash-main { flex: 1 1 auto; min-width: 0; }
  .bs-trash-text { font-size: 0.9rem; color: var(--primary-text-color, #212121); overflow-wrap: anywhere; }
  .bs-trash-meta { font-size: 0.75rem; color: var(--secondary-text-color, #727272); }
  .bs-trash-btn {
    flex: 0 0 auto; min-width: 36px; min-height: 36px; border-radius: 18px; cursor: pointer; font: inherit; font-size: 0.95rem;
    border: 1px solid var(--divider-color, rgba(127, 127, 127, 0.25)); background: none; color: var(--primary-text-color, #212121);
  }
  .bs-trash-btn:hover { border-color: var(--primary-color, #03a9f4); }
  .bs-trash-del:hover { border-color: var(--error-color, #db4437); color: var(--error-color, #db4437); }
  .bs-trash-btn:disabled { opacity: 0.4; cursor: default; }
  .bs-rotation[hidden], .bs-rotation [hidden] { display: none; }
  .bs-rotation-people { display: flex; flex-wrap: wrap; gap: 6px; margin: 6px 0 2px; }
  .bs-rotation-person { display: inline-flex; align-items: center; gap: 6px; min-height: 36px; padding: 2px 10px; border: 1px solid var(--divider-color, #ccc); border-radius: 18px; cursor: pointer; font-size: 0.9rem; color: var(--primary-text-color); }
  .bs-rotation-warn { color: var(--error-color, #db4437); }
  .bs-trash-notice { font-size: 0.82rem; color: var(--success-color, #43a047); margin-top: 4px; }
  .bs-speech-text { width: 100%; min-height: 110px; box-sizing: border-box; resize: vertical; font: inherit; }
  .bs-speech-row { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; padding: 8px 0; border-bottom: 1px solid var(--divider-color, rgba(127, 127, 127, 0.2)); }
  .bs-speech-row input[type="checkbox"] { width: 22px; height: 22px; flex: 0 0 auto; }
  .bs-speech-row .bs-speech-task { flex: 1 1 200px; min-width: 0; }
  .bs-speech-row .bs-speech-meta { display: flex; flex-wrap: wrap; gap: 6px; flex: 1 1 100%; padding-left: 28px; }
  .bs-speech-row .bs-speech-meta > * { flex: 1 1 110px; min-width: 0; min-height: 36px; }
  .bs-speech-row.off .bs-speech-task, .bs-speech-row.off .bs-speech-meta { opacity: 0.45; }
  .habit-badge { cursor: pointer; white-space: nowrap; }
  .habit-badge.habit-done { color: var(--success-color, #43a047); }
  .bs-habit-stats { display: flex; flex-wrap: wrap; gap: 8px 16px; margin: 4px 0 10px; font-size: 0.95rem; color: var(--primary-text-color); }
  .bs-habit-grid { display: grid; grid-template-rows: repeat(7, 1fr); grid-auto-flow: column; grid-auto-columns: 1fr; gap: 3px; max-width: 100%; }
  .bs-habit-cell { aspect-ratio: 1; min-width: 0; min-height: 14px; padding: 0; border: none; border-radius: 3px; background: var(--divider-color, #ddd); cursor: pointer; }
  .bs-habit-cell.on { background: var(--success-color, #43a047); }
  .bs-habit-cell.today { outline: 2px solid var(--primary-color); outline-offset: 1px; }
  .bs-habit-cell:disabled { visibility: hidden; cursor: default; }
  .bs-habit-cell:focus-visible { outline: 2px solid var(--primary-text-color); }
`;

/** A small flame with the streak of a habit, green once today is done. */
export function habitBadge(idea) {
  const habit = idea && idea.habit;
  if (!habit) return "";
  const title = t("habit_streak_days_in_a_row_best_streak", { streak: habit.streak, best: habit.best });
  return `<span class="due-badge habit-badge${habit.today ? " habit-done" : ""}" data-habit="${escapeHtml(idea.id)}" role="button" tabindex="0" title="${escapeHtml(title)}">🔥 ${Number(habit.streak) || 0}</span>`;
}

/** The ChoreOps person for a Brainstorm person, by name or a unique first name. */
export function matchChoreUser(name, users) {
  const wanted = String(name || "").replace(/\s+/g, " ").trim().toLowerCase();
  if (!wanted || !Array.isArray(users)) return null;
  const exact = users.find((user) => user.toLowerCase() === wanted);
  if (exact) return exact;
  const first = wanted.split(" ")[0];
  const matches = users.filter((user) => user.toLowerCase().split(" ")[0] === first);
  return matches.length === 1 ? matches[0] : null;
}

/** 🏅 at a note handed over to ChoreOps: open, reported done, approved. */
export function choreopsBadge(idea) {
  const chore = idea && idea.choreops;
  if (!chore) return "";
  const user = chore.done_by || chore.user || "";
  if (chore.status === "approved") {
    const points = chore.points_earned ?? chore.points ?? 0;
    return `<span class="due-badge chore-badge chore-done" title="${escapeHtml(t("approved_in_choreops_points_points_for_user", { points, user }))}">🏅 +${escapeHtml(points)}</span>`;
  }
  if (chore.status === "claimed") {
    return `<span class="due-badge chore-badge chore-claimed" title="${escapeHtml(t("user_reported_it_done_waiting_for_approval_in", { user }))}">🏅 ✋ ${escapeHtml(chore.points ?? 0)}</span>`;
  }
  return `<span class="due-badge chore-badge" title="${escapeHtml(t("at_choreops_for_user_points_points", { user, points: chore.points ?? 0 }))}">🏅 ${escapeHtml(chore.points ?? 0)}</span>`;
}

/** The to-do list a category is kept in step with, from the sensor attribute linked_lists. */
export function linkedListOf(sensor, category) {
  const lists = (sensor && sensor.attributes && sensor.attributes.linked_lists) || {};
  const link = category ? lists[category] : null;
  return link && link.entity ? link : null;
}

/** Where a linked category comes from, as a sentence: the list and whether it is local. */
export function linkedListText(link) {
  if (!link) return "";
  const name = link.name || link.entity;
  return link.local
    ? t("linked_to_the_local_to_do_list_name", { name })
    : t("linked_to_the_to_do_list_name", { name });
}

/** The small sign next to a linked category name, the list in the tooltip. */
export function linkedListMark(sensor, category) {
  const link = linkedListOf(sensor, category);
  if (!link) return "";
  return `<span class="linked-list-mark" title="${escapeHtml(`${linkedListText(link)} (${link.entity})`)}" style="margin-left: 3px; font-size: 0.85em;">${link.local ? "📋" : "🔗"}</span>`;
}

/** The plain sign for places without HTML, such as the entries of a dropdown. */
export function linkedListSign(sensor, category) {
  const link = linkedListOf(sensor, category);
  return link ? (link.local ? " 📋" : " 🔗") : "";
}

/**
 * The batteries the open battery tasks of a category need, as "4× AA, 1× CR2032",
 * or "" when the card should not offer putting them on Bring.
 */
export function batteriesNeeded(info, category) {
  if (!info || !info.needed || !Array.isArray(info.categories)) return "";
  if (!category || category === "all" || !info.categories.includes(category)) return "";
  return Object.entries(info.needed).map(([kind, count]) => `${count}× ${kind}`).join(", ");
}

/** What putting the batteries on Bring did, for a short message. */
export function batteriesBringText(response, bring) {
  const item = ((bring && bring.lists) || []).find((entry) => entry.entity === (response && response.entity_id));
  const name = (item && item.name) || "Bring!";
  const added = (response && Array.isArray(response.added)) ? response.added : [];
  if (!added.length) return t("everything_is_already_on_name", { name });
  return t("on_name_items", { name, items: added.join(", ") });
}

/** The badge of a note that was sent to a Bring list: how much is still to buy. */
export function bringBadge(idea) {
  const sent = idea && idea.bring_sent;
  if (!sent || !sent.total) return "";
  const name = sent.name || "Bring!";
  if (!sent.open) {
    return `<span class="due-badge bring-badge bring-done" title="${escapeHtml(t("on_the_bring_list_name_all_bought", { name }))}">🛒 ✓</span>`;
  }
  return `<span class="due-badge bring-badge" title="${escapeHtml(t("on_the_bring_list_name_open_of_total", { name, open: sent.open, total: sent.total }))}">🛒 ${escapeHtml(sent.open)}/${escapeHtml(sent.total)}</span>`;
}

/** Whether the menu offers sending a note to Bring: any open note outside the Bring category. */
export function canSendToBring(idea, bring) {
  return Boolean(bring && Array.isArray(bring.lists) && bring.lists.length && idea && !idea.bring_list && idea.category !== bring.category && idea.status === "active");
}

export const BRING_TAB_ID = "__bring__";

/** The tab that opens the Bring category on the map, while Bring is switched on. */
export function bringTab(bring) {
  if (!bring || !bring.category) return null;
  return { id: BRING_TAB_ID, name: "Bring!", icon: "🛒", category: bring.category, focus: null, virtual: true };
}

/**
 * Fill a dialog body with sending a note to Bring: a list, and the note
 * itself or a choice of its open subtasks as items.
 */
export function renderBringSend(body, { hass, idea, bring, children = [], close, done, prefix = "dialog" }) {
  const c = (names) => names.split(" ").map((n) => `${prefix}-${n}`).join(" ");
  const lists = bring.lists || [];
  const open = (children || []).filter((child) => child && child.status === "active");
  const sentTo = idea.bring_sent && idea.bring_sent.entity;
  let list = [sentTo, bring.default].find((entity) => lists.some((item) => item.entity === entity)) || (lists[0] && lists[0].entity);
  let mode = open.length ? "items" : "note";
  const picked = new Set(open.map((child) => child.id));
  let busy = false;
  const draw = (error = "") => {
    if (!body.isConnected) return;
    const choice = open.length
      ? `<div class="${c("label")}">${t("what_goes_on_the_list")}</div>
        <div class="bs-bring-modes" role="radiogroup">
          <label class="bs-bring-mode"><input type="radio" name="bsBringMode" value="items"${mode === "items" ? " checked" : ""}> ${t("subtasks_count", { count: open.length })}</label>
          <label class="bs-bring-mode"><input type="radio" name="bsBringMode" value="note"${mode === "note" ? " checked" : ""}> ${t("this_note_as_one_item")}</label>
        </div>
        <div class="bs-bring-items" style="display: ${mode === "items" ? "flex" : "none"};">
          ${open.map((child) => `<label class="bs-bring-item"><input type="checkbox" data-bring-item="${escapeHtml(child.id)}"${picked.has(child.id) ? " checked" : ""}> <span>${formatText(child.text || "")}</span></label>`).join("")}
        </div>`
      : "";
    body.innerHTML = `
      <div class="${c("hint")}">${formatText(idea.text || "")}</div>
      <div class="${c("label")}">${t("list")}</div>
      <select class="${c("input")}" id="bsBringList">${lists.map((item) => `<option value="${escapeHtml(item.entity)}"${item.entity === list ? " selected" : ""}>${escapeHtml(item.name || item.entity)}</option>`).join("")}</select>
      ${choice}
      <div class="${c("hint")}">${t("what_is_already_open_on_the_list_is")}</div>
      <div class="${c("error")}" style="display: ${error ? "flex" : "none"};">${escapeHtml(error)}</div>
      <div class="${c("footer")}">
        <button class="${c("btn btn-secondary")}" id="bsBringCancel">${t("cancel")}</button>
        <button class="${c("btn btn-primary")}" id="bsBringSend"${busy ? " disabled" : ""}>${t("send")}</button>
      </div>`;
    body.querySelector("#bsBringList").addEventListener("change", (e) => {
      list = e.target.value;
    });
    body.querySelectorAll('input[name="bsBringMode"]').forEach((radio) => {
      radio.addEventListener("change", () => {
        mode = radio.value;
        const box = body.querySelector(".bs-bring-items");
        if (box) box.style.display = mode === "items" ? "flex" : "none";
      });
    });
    body.querySelectorAll("[data-bring-item]").forEach((box) => {
      box.addEventListener("change", () => {
        if (box.checked) picked.add(box.dataset.bringItem);
        else picked.delete(box.dataset.bringItem);
      });
    });
    body.querySelector("#bsBringCancel").addEventListener("click", () => close());
    body.querySelector("#bsBringSend").addEventListener("click", async () => {
      if (busy) return;
      const data = { id: idea.id, list };
      if (mode === "items") {
        data.items = open.map((child) => child.id).filter((id) => picked.has(id));
        if (!data.items.length) {
          draw(t("please_choose_at_least_one_subtask"));
          return;
        }
      }
      busy = true;
      try {
        const result = await hass.callService("brainstorm", "send_to_bring", data, undefined, true, true);
        close();
        if (done) done((result && result.response) || {});
      } catch (err) {
        busy = false;
        draw((err && err.message) || t("action_failed"));
      }
    });
  };
  draw();
}

/** What the toast says after sending to Bring. */
export function bringSentText(response, bring) {
  const item = ((bring && bring.lists) || []).find((entry) => entry.entity === response.entity_id);
  const name = (item && item.name) || "Bring!";
  const added = Number(response.added) || 0;
  const skipped = Array.isArray(response.skipped) ? response.skipped.length : 0;
  if (!added) return t("everything_is_already_on_name", { name });
  const text = added === 1 ? t("label_1_item_on_name", { name }) : t("count_items_on_name", { count: added, name });
  return skipped ? `${text} · ${t("count_already_there", { count: skipped })}` : text;
}

export const BRING_SEND_CSS = `
  .bring-badge.bring-done {
    opacity: 0.7;
  }
  .bs-bring-modes {
    display: flex;
    flex-wrap: wrap;
    gap: 6px 16px;
    margin-bottom: 8px;
  }
  .bs-bring-mode,
  .bs-bring-item {
    display: flex;
    align-items: center;
    gap: 8px;
    min-height: 36px;
    cursor: pointer;
  }
  .bs-bring-items {
    flex-direction: column;
    gap: 2px;
    max-height: 40vh;
    overflow: auto;
    padding: 4px 8px;
    border: 1px solid var(--divider-color, rgba(127, 127, 127, 0.3));
    border-radius: 8px;
    margin-bottom: 8px;
  }
  .bs-bring-item input,
  .bs-bring-mode input {
    width: 18px;
    height: 18px;
    flex: 0 0 auto;
  }
`;

/** Whether the menu offers the hand-over for a note. */
export function canHandOver(idea, choreops) {
  return Boolean(choreops && Array.isArray(choreops.users) && choreops.users.length && idea && !idea.choreops && idea.status !== "completed");
}

// What the status sensors of ChoreOps show, sorted by what needs attention first
const CHORE_DONE_STATES = new Set(["approved", "completed", "approved_in_part", "completed_in_part"]);
const CHORE_CLAIMED_STATES = new Set(["claimed", "claimed_in_part"]);
const CHORE_NAME_MAX = 80;

function choreRank(chore) {
  if (chore.done) return 3;
  if (chore.overdue) return 0;
  return chore.claimed ? 1 : 2;
}

/** The people of ChoreOps with their points and chores, read live from its sensors. */
export function choreMapData(states, ideas = []) {
  const people = new Map();
  const person = (name) => {
    if (!people.has(name)) people.set(name, { name, points: null, chores: [] });
    return people.get(name);
  };
  const squeeze = (text) => String(text ?? "").split(/\s+/).filter(Boolean).join(" ");
  for (const [entityId, state] of Object.entries(states || {})) {
    const attrs = state && state.attributes;
    if (!attrs || !entityId.startsWith("sensor.") || typeof attrs.user_name !== "string") continue;
    if (attrs.purpose === "purpose_points") {
      const points = Number(state.state);
      person(attrs.user_name).points = Number.isFinite(points) ? points : null;
    } else if (attrs.purpose === "purpose_chore_status" && attrs.chore_name) {
      const name = squeeze(attrs.chore_name);
      const user = attrs.user_name;
      // A chore Brainstorm handed over keeps the text of the note
      const idea = (ideas || []).find((item) => item && item.choreops && item.choreops.user === user && squeeze(item.text).slice(0, CHORE_NAME_MAX) === name);
      const labels = Array.isArray(attrs.labels) ? attrs.labels : [];
      const points = Number(attrs.default_points);
      const earned = Number(attrs.chore_points_earned);
      person(user).chores.push({
        entity: entityId,
        name,
        state: String(state.state),
        done: CHORE_DONE_STATES.has(state.state),
        claimed: CHORE_CLAIMED_STATES.has(state.state),
        overdue: state.state === "overdue",
        points: Number.isFinite(points) ? points : 0,
        earned: Number.isFinite(earned) ? earned : 0,
        due: typeof attrs.due_date === "string" ? attrs.due_date : null,
        brainstorm: Boolean(idea) || labels.includes("brainstorm"),
        idea: idea ? idea.id : null,
      });
    }
  }
  const list = [...people.values()].sort((a, b) => a.name.localeCompare(b.name));
  for (const item of list) {
    item.chores.sort((a, b) => choreRank(a) - choreRank(b) || String(a.due || "~").localeCompare(String(b.due || "~")) || a.name.localeCompare(b.name));
  }
  return list;
}

function formatPoints(value) {
  return Number.isInteger(value) ? String(value) : String(Math.round(value * 10) / 10);
}

function choreState(chore) {
  if (chore.done) return ["✅", t("done"), "done"];
  if (chore.overdue) return ["⏰", t("overdue_status"), "overdue"];
  if (chore.claimed) return ["✋", t("reported_waiting_for_approval"), "claimed"];
  return ["○", t("open"), "open"];
}

/** The read-only map of ChoreOps: a branch per person with the chores and points. */
export function renderChoreMap(people, { showDone = false } = {}) {
  if (!people || !people.length) {
    return `<div class="chore-map-empty">🏅 ${escapeHtml(t("choreops_shows_no_people_yet"))}</div>`;
  }
  const all = people.flatMap((item) => item.chores);
  const count = (test) => all.filter(test).length;
  const doneCount = count((c) => c.done);
  const summary = [
    t("count_open", { count: count((c) => !c.done && !c.claimed) }),
    t("count_reported", { count: count((c) => c.claimed) }),
    t("count_done", { count: doneCount }),
  ].join(" · ");
  const branches = people.map((item, index) => {
    const chores = item.chores.filter((c) => showDone || !c.done);
    const rows = chores.map((chore) => {
      const [icon, label, cls] = choreState(chore);
      const due = chore.due && !chore.done ? new Date(chore.due) : null;
      const date = due && !Number.isNaN(due.getTime()) ? shortDate(due) : "";
      const points = chore.done && chore.earned ? `+${formatPoints(chore.earned)}` : formatPoints(chore.points);
      const meta = [t("points_pts", { points }), date].filter(Boolean).join(" · ");
      const from = chore.brainstorm ? `<span class="chore-from" title="${escapeHtml(t("handed_over_from_brainstorm"))}">💡</span>` : "";
      const title = [chore.name, label, date && t("due_date", { date })].filter(Boolean).join(" – ");
      return `<li class="chore-item chore-is-${cls}" title="${escapeHtml(title)}"><span class="chore-state" aria-label="${escapeHtml(label)}">${icon}</span><span class="chore-name">${escapeHtml(chore.name)}</span>${from}<span class="chore-meta">${escapeHtml(meta)}</span></li>`;
    });
    const hidden = item.chores.length - chores.length;
    let empty = "";
    if (!item.chores.length) empty = `<li class="chore-none">${escapeHtml(t("no_chores"))}</li>`;
    else if (!chores.length) empty = `<li class="chore-none">${escapeHtml(t("all_done"))}</li>`;
    const points = item.points === null ? "" : `<span class="chore-points" title="${escapeHtml(t("points_balance"))}">⭐ ${escapeHtml(formatPoints(item.points))}</span>`;
    const open = item.chores.filter((c) => !c.done).length;
    const more = hidden ? `<div class="chore-hidden">${escapeHtml(t("count_completed_chores", { count: hidden }))}</div>` : "";
    return `<section class="chore-person" style="--chore-hue: ${(index * 137 + 200) % 360}"><header class="chore-person-head"><span class="chore-avatar" aria-hidden="true">${escapeHtml(item.name.charAt(0).toUpperCase())}</span><span class="chore-person-name">${escapeHtml(item.name)}</span>${points}<span class="chore-open" title="${escapeHtml(t("still_open"))}">${open}</span></header><ul class="chore-list">${rows.join("")}${empty}</ul>${more}</section>`;
  });
  const toggle = doneCount
    ? `<button class="chore-toggle" data-chore-done aria-pressed="${showDone}">${escapeHtml(showDone ? t("hide_done") : t("show_done"))}</button>`
    : "";
  return `<div class="chore-root"><span class="chore-root-icon" aria-hidden="true">🏅</span><span class="chore-root-name">ChoreOps</span><span class="chore-root-sum">${escapeHtml(summary)}</span>${toggle}</div><div class="chore-branches">${branches.join("")}</div><p class="chore-note">${escapeHtml(t("view_only_approving_and_giving_points_happens_in"))}</p>`;
}

export const CHORE_MAP_CSS = `
  .chore-map {
    display: none;
    flex: 1 1 auto;
    min-height: 0;
    overflow: auto;
    padding: 14px 12px 16px;
    box-sizing: border-box;
  }
  .chore-root {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: center;
    gap: 6px 10px;
    width: fit-content;
    max-width: 100%;
    margin: 0 auto;
    padding: 10px 18px;
    border-radius: 24px;
    background: var(--primary-color, #03a9f4);
    color: var(--text-primary-color, #fff);
    box-sizing: border-box;
  }
  .chore-root-name {
    font-weight: 700;
    font-size: 1.05rem;
  }
  .chore-root-sum {
    font-size: 0.82rem;
    opacity: 0.9;
  }
  .chore-toggle {
    min-height: 32px;
    padding: 2px 12px;
    border: 1px solid currentColor;
    border-radius: 999px;
    background: transparent;
    color: inherit;
    font: inherit;
    font-size: 0.8rem;
    cursor: pointer;
  }
  .chore-branches {
    position: relative;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 14px;
    margin-top: 22px;
  }
  .chore-branches::before {
    content: "";
    position: absolute;
    top: -22px;
    left: 50%;
    height: 22px;
    border-left: 2px solid var(--divider-color, rgba(127, 127, 127, 0.4));
  }
  .chore-person {
    --chore-color: hsl(var(--chore-hue), 60%, 50%);
    border: 1px solid var(--divider-color, rgba(127, 127, 127, 0.25));
    border-top: 4px solid var(--chore-color);
    border-radius: 12px;
    background: var(--secondary-background-color, rgba(127, 127, 127, 0.06));
    padding: 8px 10px 10px;
    min-width: 0;
  }
  .chore-person-head {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 6px;
  }
  .chore-avatar {
    flex: 0 0 auto;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 30px;
    height: 30px;
    border-radius: 50%;
    background: var(--chore-color);
    color: #fff;
    font-weight: 700;
  }
  .chore-person-name {
    flex: 1 1 auto;
    min-width: 0;
    font-weight: 600;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .chore-points {
    font-size: 0.85rem;
    font-weight: 600;
  }
  .chore-open {
    min-width: 22px;
    padding: 1px 6px;
    border-radius: 999px;
    background: var(--chore-color);
    color: #fff;
    font-size: 0.75rem;
    text-align: center;
  }
  .chore-list {
    list-style: none;
    margin: 0;
    padding: 0 0 0 10px;
    border-left: 2px solid var(--chore-color);
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .chore-item {
    display: flex;
    align-items: center;
    gap: 6px;
    min-height: 34px;
    padding: 4px 8px;
    border-radius: 8px;
    background: var(--card-background-color, #fff);
    font-size: 0.88rem;
  }
  .chore-name {
    flex: 1 1 auto;
    min-width: 0;
    overflow-wrap: anywhere;
  }
  .chore-meta {
    flex: 0 0 auto;
    color: var(--secondary-text-color);
    font-size: 0.75rem;
  }
  .chore-is-overdue {
    box-shadow: inset 3px 0 0 var(--error-color, #db4437);
  }
  .chore-is-claimed {
    box-shadow: inset 3px 0 0 var(--warning-color, #ffa600);
  }
  .chore-is-done {
    opacity: 0.6;
  }
  .chore-is-done .chore-name {
    text-decoration: line-through;
  }
  .chore-none,
  .chore-hidden {
    color: var(--secondary-text-color);
    font-size: 0.8rem;
    padding: 4px 2px;
  }
  .chore-note {
    margin: 14px 0 0;
    text-align: center;
    color: var(--secondary-text-color);
    font-size: 0.78rem;
  }
  .chore-map-empty {
    padding: 40px 12px;
    text-align: center;
    color: var(--secondary-text-color);
  }
`;

const CHORE_POINTS = [5, 10, 20, 50];

/** The dialog that hands a note to ChoreOps: who does it and for how many points. */
export function renderChoreHandover(body, { hass, idea, users, points: preset = 10, close, done, prefix = "dialog" }) {
  const c = (names) => names.split(" ").map((n) => `${prefix}-${n}`).join(" ");
  let user = matchChoreUser(idea.assignee, users) || users[0];
  let points = typeof preset === "number" && Number.isFinite(preset) ? preset : 10;
  let busy = false;
  const draw = (error = "") => {
    if (!body.isConnected) return;
    body.innerHTML = `
      <div class="${c("hint")}">${formatText(idea.text || "")}</div>
      <div class="${c("label")}">${t("who_does_it")}</div>
      <select class="${c("input")}" id="bsChoreUser">${users.map((name) => `<option value="${escapeHtml(name)}"${name === user ? " selected" : ""}>${escapeHtml(name)}</option>`).join("")}</select>
      <div class="${c("label")}">${t("points")}</div>
      <div class="bs-chore-points">
        ${CHORE_POINTS.map((n) => `<button type="button" class="bs-chore-chip${n === points ? " selected" : ""}" data-points="${n}">${n}</button>`).join("")}
        <input type="number" class="${c("input")} bs-chore-custom" id="bsChorePoints" min="0" max="10000" inputmode="numeric" value="${points}" aria-label="${escapeHtml(t("points"))}">
        <button type="button" class="bs-chore-suggest" id="bsChoreSuggest" title="${escapeHtml(t("suggest_points_by_effort_with_ai_if_set"))}">${t("suggest")}</button>
      </div>
      <div class="${c("hint")}">${t("the_person_reports_done_in_choreops_as_soon")}</div>
      <div class="${c("error")}" style="display: ${error ? "flex" : "none"};">${escapeHtml(error)}</div>
      <div class="${c("footer")}">
        <button class="${c("btn btn-secondary")}" id="bsChoreCancel">${t("cancel")}</button>
        <button class="${c("btn btn-primary")}" id="bsChoreSend"${busy ? " disabled" : ""}>${t("hand_over")}</button>
      </div>`;
    const input = body.querySelector("#bsChorePoints");
    body.querySelector("#bsChoreUser").addEventListener("change", (e) => {
      user = e.target.value;
    });
    body.querySelectorAll("[data-points]").forEach((chip) => {
      chip.addEventListener("click", () => {
        points = Number(chip.dataset.points);
        input.value = String(points);
        body.querySelectorAll("[data-points]").forEach((other) => other.classList.toggle("selected", other === chip));
      });
    });
    input.addEventListener("input", () => {
      points = Math.max(0, Math.min(10000, Math.round(Number(input.value) || 0)));
      body.querySelectorAll("[data-points]").forEach((chip) => chip.classList.toggle("selected", Number(chip.dataset.points) === points));
    });
    const suggest = body.querySelector("#bsChoreSuggest");
    suggest.addEventListener("click", async () => {
      suggest.disabled = true;
      const result = await suggestPoints(hass, [idea.id], "chore");
      const value = result && result.points[idea.id];
      if (typeof value === "number") {
        points = value;
        input.value = String(points);
        body.querySelectorAll("[data-points]").forEach((chip) => chip.classList.toggle("selected", Number(chip.dataset.points) === points));
      }
      suggest.disabled = false;
    });
    body.querySelector("#bsChoreCancel").addEventListener("click", () => close());
    body.querySelector("#bsChoreSend").addEventListener("click", async () => {
      if (busy) return;
      busy = true;
      try {
        await hass.callService("brainstorm", "send_to_choreops", { id: idea.id, points, user });
        close();
        if (done) done(user, points);
      } catch (err) {
        busy = false;
        draw((err && err.message) || t("action_failed"));
      }
    });
  };
  draw();
}

/** Ask Brainstorm for points (tasks) or costs (wishes); null when it did not work. */
export async function suggestPoints(hass, ids, kind = "chore") {
  try {
    const result = await hass.callWS({ type: "brainstorm/choreops/suggest_points", ids, kind, language: hass.language });
    return result && result.points ? result : null;
  } catch (err) {
    console.error("[Brainstorm] Suggesting points failed:", err);
    return null;
  }
}

/** The badge of a wish that became a ChoreOps reward. */
export function choreopsRewardBadge(idea) {
  const reward = idea && idea.choreops_reward;
  if (!reward) return "";
  return `<span class="due-badge reward-badge" title="${escapeHtml(t("reward_in_choreops_cost_points", { cost: reward.cost ?? 0 }))}">🎁 ${escapeHtml(reward.cost ?? 0)}</span>`;
}

/** Whether the menu offers making a note a ChoreOps reward. */
export function canMakeReward(idea, choreops) {
  return Boolean(choreops && choreops.rewards && idea && !idea.choreops_reward && idea.status === "active");
}

/** The open subtasks of a project that can still go to ChoreOps: the lowest level of each branch. */
export function projectChores(idea, ideas) {
  const below = new Map();
  (ideas || []).forEach((item) => {
    if (!item || !item.parent_id || item.status !== "active") return;
    if (!below.has(item.parent_id)) below.set(item.parent_id, []);
    below.get(item.parent_id).push(item);
  });
  const found = [];
  const seen = new Set();
  const walk = (id) => {
    (below.get(id) || []).forEach((child) => {
      if (seen.has(child.id)) return;
      seen.add(child.id);
      if (below.has(child.id)) walk(child.id);
      else if (!child.choreops) found.push(child);
    });
  };
  if (idea) walk(idea.id);
  return found;
}

/** Whether the menu offers handing a whole project to ChoreOps. */
export function canHandOverProject(idea, ideas, choreops) {
  return Boolean(choreops && Array.isArray(choreops.users) && choreops.users.length && idea && idea.status === "active" && projectChores(idea, ideas).length);
}

/**
 * Fill a dialog body with handing a project to ChoreOps: every open subtask
 * with a person and points, all sent at once.
 */
export function renderChoreProject(body, { hass, idea, ideas, users, points: preset = 10, close, done, prefix = "dialog" }) {
  const c = (names) => names.split(" ").map((n) => `${prefix}-${n}`).join(" ");
  const base = typeof preset === "number" && Number.isFinite(preset) ? preset : 10;
  const fallback = matchChoreUser(idea.assignee, users) || users[0];
  const rows = projectChores(idea, ideas).map((item) => ({
    item,
    on: true,
    user: matchChoreUser(item.assignee, users) || fallback,
    points: base,
    error: "",
  }));
  let busy = false;
  let suggesting = false;
  const draw = (error = "") => {
    if (!body.isConnected) return;
    const count = rows.filter((row) => row.on).length;
    body.innerHTML = `
      <div class="${c("hint")}">${t("every_open_subtask_of_name_becomes_a_chore", { name: escapeHtml(idea.text || "") })}</div>
      <div class="bs-chore-rows">
        ${rows.map((row, index) => `
          <div class="bs-chore-row">
            <input type="checkbox" data-row-on="${index}"${row.on ? " checked" : ""} aria-label="${escapeHtml(row.item.text || "")}">
            <div class="bs-chore-row-text">${formatText(row.item.text || "")}${row.error ? `<div class="${c("error")}" style="display: flex;">${escapeHtml(row.error)}</div>` : ""}</div>
            <div class="bs-chore-row-fields">
              <select class="${c("input")}" data-row-user="${index}" aria-label="${escapeHtml(t("who_does_it"))}">${users.map((name) => `<option value="${escapeHtml(name)}"${name === row.user ? " selected" : ""}>${escapeHtml(name)}</option>`).join("")}</select>
              <input type="number" class="${c("input")}" data-row-points="${index}" min="0" max="10000" inputmode="numeric" value="${row.points}" aria-label="${escapeHtml(t("points"))}">
            </div>
          </div>`).join("")}
      </div>
      <div class="bs-chore-points">
        <button type="button" class="bs-chore-suggest" id="bsProjectSuggest"${suggesting ? " disabled" : ""}>${t("suggest_points")}</button>
      </div>
      <div class="${c("error")}" style="display: ${error ? "flex" : "none"};">${escapeHtml(error)}</div>
      <div class="${c("footer")}">
        <button class="${c("btn btn-secondary")}" id="bsProjectCancel">${t("cancel")}</button>
        <button class="${c("btn btn-primary")}" id="bsProjectSend"${busy || !count ? " disabled" : ""}>${t("hand_over_count", { count })}</button>
      </div>`;
    body.querySelectorAll("[data-row-on]").forEach((box) => box.addEventListener("change", () => {
      rows[Number(box.dataset.rowOn)].on = box.checked;
      const send = body.querySelector("#bsProjectSend");
      const count = rows.filter((row) => row.on).length;
      send.textContent = t("hand_over_count", { count });
      send.disabled = !count;
    }));
    body.querySelectorAll("[data-row-user]").forEach((select) => select.addEventListener("change", () => {
      rows[Number(select.dataset.rowUser)].user = select.value;
    }));
    body.querySelectorAll("[data-row-points]").forEach((input) => input.addEventListener("input", () => {
      rows[Number(input.dataset.rowPoints)].points = Math.max(0, Math.min(10000, Math.round(Number(input.value) || 0)));
    }));
    body.querySelector("#bsProjectSuggest").addEventListener("click", async () => {
      suggesting = true;
      draw();
      const result = await suggestPoints(hass, rows.map((row) => row.item.id), "chore");
      suggesting = false;
      if (result) rows.forEach((row) => {
        if (typeof result.points[row.item.id] === "number") row.points = result.points[row.item.id];
      });
      draw(result ? "" : t("action_failed"));
    });
    body.querySelector("#bsProjectCancel").addEventListener("click", () => close());
    body.querySelector("#bsProjectSend").addEventListener("click", async () => {
      if (busy) return;
      busy = true;
      draw();
      let sent = 0;
      for (const row of rows.filter((item) => item.on)) {
        try {
          await hass.callService("brainstorm", "send_to_choreops", { id: row.item.id, points: row.points, user: row.user });
          row.on = false;
          row.sent = true;
          row.error = "";
          sent += 1;
        } catch (err) {
          row.error = (err && err.message) || t("action_failed");
        }
      }
      busy = false;
      if (rows.every((row) => !row.error)) {
        close();
        if (done) done(sent);
        return;
      }
      // Keep only what is still to send, with the reason next to it
      for (let i = rows.length - 1; i >= 0; i--) if (rows[i].sent) rows.splice(i, 1);
      draw();
    });
  };
  draw();
}

/**
 * Fill a dialog body with making a wish a ChoreOps reward: its name, its
 * cost in points and who may redeem it.
 */
export function renderChoreReward(body, { hass, idea, users, points: preset = 10, close, done, prefix = "dialog" }) {
  const c = (names) => names.split(" ").map((n) => `${prefix}-${n}`).join(" ");
  const base = typeof preset === "number" && Number.isFinite(preset) ? preset : 10;
  const votes = voteTotal(idea);
  let name = String(idea.text || "").replace(/\s+/g, " ").trim().slice(0, 80);
  let cost = base * 5 + Math.round((base * votes) / 2);
  const chosen = new Set(users);
  let busy = false;
  let suggesting = false;
  const draw = (error = "") => {
    if (!body.isConnected) return;
    body.innerHTML = `
      ${votes ? `<div class="${c("hint")}">${t("count_votes_for_this_wish", { count: votes })}</div>` : ""}
      <div class="${c("label")}">${t("name_of_the_reward")}</div>
      <input type="text" class="${c("input")}" id="bsRewardName" maxlength="80" value="${escapeHtml(name)}">
      <div class="${c("label")}">${t("price_in_points")}</div>
      <div class="bs-chore-points">
        <input type="number" class="${c("input")} bs-chore-custom" id="bsRewardCost" min="0" max="100000" inputmode="numeric" value="${cost}" aria-label="${escapeHtml(t("price_in_points"))}">
        <button type="button" class="bs-chore-suggest" id="bsRewardSuggest"${suggesting ? " disabled" : ""} title="${escapeHtml(t("suggest_a_price_by_size_and_votes_with"))}">${t("suggest")}</button>
      </div>
      <div class="${c("label")}">${t("who_may_redeem_it")}</div>
      <div class="bs-chore-users">
        ${users.map((user) => `<label class="bs-chore-user"><input type="checkbox" data-reward-user="${escapeHtml(user)}"${chosen.has(user) ? " checked" : ""}> ${escapeHtml(user)}</label>`).join("")}
      </div>
      <div class="${c("hint")}">${t("the_reward_appears_in_choreops_and_costs_points")}</div>
      <div class="${c("error")}" style="display: ${error ? "flex" : "none"};">${escapeHtml(error)}</div>
      <div class="${c("footer")}">
        <button class="${c("btn btn-secondary")}" id="bsRewardCancel">${t("cancel")}</button>
        <button class="${c("btn btn-primary")}" id="bsRewardSend"${busy ? " disabled" : ""}>${t("create")}</button>
      </div>`;
    const nameInput = body.querySelector("#bsRewardName");
    nameInput.addEventListener("input", () => {
      name = nameInput.value;
    });
    const costInput = body.querySelector("#bsRewardCost");
    costInput.addEventListener("input", () => {
      cost = Math.max(0, Math.min(100000, Math.round(Number(costInput.value) || 0)));
    });
    body.querySelectorAll("[data-reward-user]").forEach((box) => box.addEventListener("change", () => {
      if (box.checked) chosen.add(box.dataset.rewardUser);
      else chosen.delete(box.dataset.rewardUser);
    }));
    body.querySelector("#bsRewardSuggest").addEventListener("click", async () => {
      suggesting = true;
      draw();
      const result = await suggestPoints(hass, [idea.id], "reward");
      suggesting = false;
      if (result && typeof result.points[idea.id] === "number") cost = result.points[idea.id];
      draw(result ? "" : t("action_failed"));
    });
    body.querySelector("#bsRewardCancel").addEventListener("click", () => close());
    body.querySelector("#bsRewardSend").addEventListener("click", async () => {
      if (busy) return;
      const clean = name.replace(/\s+/g, " ").trim();
      if (!clean) {
        nameInput.focus();
        return;
      }
      if (!chosen.size) {
        draw(t("please_choose_at_least_one_person"));
        return;
      }
      busy = true;
      try {
        const data = { id: idea.id, cost, name: clean };
        // Everybody chosen: also people who join ChoreOps later
        if (chosen.size < users.length) data.users = [...chosen];
        await hass.callService("brainstorm", "send_reward_to_choreops", data);
        close();
        if (done) done(clean, cost);
      } catch (err) {
        busy = false;
        draw((err && err.message) || t("action_failed"));
      }
    });
  };
  draw();
}

/** The switch in the edit dialogs that turns a note into a daily habit. */
export function habitField(idea, prefix = "dialog") {
  return `<label class="${prefix}-label bs-habit-switch" style="display: flex; align-items: center; gap: 8px; cursor: pointer;">
    <input type="checkbox" id="editHabit"${idea && idea.habit ? " checked" : ""}> ${t("habit_tick_off_every_day_with_a_streak")}
  </label>`;
}

/** Return true or false when the habit switch changed, undefined if not. */
export function readHabit(body, idea) {
  const box = body.querySelector("#editHabit");
  if (!box) return undefined;
  return box.checked === Boolean(idea && idea.habit) ? undefined : box.checked;
}

const isoDay = (date) => `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;

/** Put off until a day: the quick choices of the cards. */
export const SNOOZE_CHOICES = ["week", "month", "spring"];

/** Return the day a quick choice puts a note off to, "YYYY-MM-DD". */
export function snoozeDay(choice, now = new Date()) {
  const day = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  if (choice === "week") {
    day.setDate(day.getDate() + ((8 - day.getDay()) % 7 || 7));
  } else if (choice === "month") {
    day.setDate(1);
    day.setMonth(day.getMonth() + 1);
  } else if (choice === "spring") {
    return isoDay(new Date(day.getMonth() >= 2 ? day.getFullYear() + 1 : day.getFullYear(), 2, 1));
  } else {
    return null;
  }
  return isoDay(day);
}

/** Return the label of a quick choice. */
export function snoozeLabel(choice) {
  return { week: t("next_week"), month: t("next_month"), spring: t("until_spring") }[choice] || choice;
}

/**
 * Read a typed day: "1.3.", "01.03.2027" or "2027-03-01". A day without a year
 * is the next one to come; a day that has passed gives null.
 */
export function parseSnoozeInput(text, now = new Date()) {
  const value = String(text || "").trim();
  const today = isoDay(now);
  let year;
  let month;
  let day;
  let match = value.match(/^(\d{4})-(\d{1,2})-(\d{1,2})$/);
  if (match) {
    [, year, month, day] = match.map(Number);
  } else if ((match = value.match(/^(\d{1,2})\.(\d{1,2})\.?(\d{2}|\d{4})?$/))) {
    day = Number(match[1]);
    month = Number(match[2]);
    year = match[3] ? Number(match[3].length === 2 ? `20${match[3]}` : match[3]) : now.getFullYear();
  } else {
    return null;
  }
  const date = new Date(year, month - 1, day);
  if (date.getMonth() !== month - 1 || date.getDate() !== day) return null;
  if (!match[3] && match.length === 4 && isoDay(date) <= today) date.setFullYear(year + 1);
  return isoDay(date) > today ? isoDay(date) : null;
}

/** The badge of a note put off until a day. */
export function snoozeBadge(idea) {
  const until = idea && idea.snoozed_until;
  if (!until) return "";
  const day = shortDate(new Date(`${until}T12:00`));
  return `<span class="repeat-badge snooze-badge" title="${escapeHtml(t("put_off_until_day_does_not_count_and", { day }))}">💤 ${escapeHtml(day)}</span>`;
}

/** The field in the edit dialogs that puts a note off until a day. */
export function snoozeField(idea, prefix = "dialog") {
  const until = (idea && idea.snoozed_until) || "";
  return `<label class="${prefix}-label" for="editSnooze">${t("put_off_until")}</label>
    <input type="date" class="${prefix}-input" id="editSnooze" value="${escapeHtml(until)}" min="${isoDay(new Date(Date.now() + 86400000))}" title="${escapeHtml(t("hidden_until_this_day_not_counted_and_not"))}">`;
}

/** Return the new snooze day or null when the field changed, undefined if not. */
export function readSnooze(body, idea) {
  const input = body.querySelector("#editSnooze");
  if (!input) return undefined;
  const value = input.value || "";
  if (value === ((idea && idea.snoozed_until) || "")) return undefined;
  return value || null;
}

/**
 * Fill a dialog body with the calendar of a habit: the streak, the best one,
 * all days done, and the last 18 weeks to tick off or take back day by day.
 */
export function renderHabit(body, { hass, idea, close, prefix = "dialog", today = new Date() }) {
  const c = (names) => names.split(" ").map((n) => `${prefix}-${n}`).join(" ");
  let data = idea.habit || { days: [], streak: 0, best: 0, total: 0, today: false };
  let busy = false;
  const first = new Date(today.getFullYear(), today.getMonth(), today.getDate());
  // Weeks run from Monday, the last column is the current week
  first.setDate(first.getDate() + (6 - ((first.getDay() + 6) % 7)) - 18 * 7 + 1);
  const todayIso = isoDay(today);
  const draw = (error = "") => {
    if (!body.isConnected) return;
    const done = new Set(data.days || []);
    const cells = [];
    for (let i = 0; i < 18 * 7; i += 1) {
      const day = new Date(first.getFullYear(), first.getMonth(), first.getDate() + i);
      const iso = isoDay(day);
      const label = day.toLocaleDateString(dateLocale(), { weekday: "short", day: "numeric", month: "short" });
      const on = done.has(iso);
      cells.push(`<button type="button" class="bs-habit-cell${on ? " on" : ""}${iso === todayIso ? " today" : ""}" data-day="${iso}" aria-pressed="${on}" title="${escapeHtml(label)}" aria-label="${escapeHtml(label)}"${iso > todayIso ? " disabled" : ""}></button>`);
    }
    body.innerHTML = `
      <div class="${c("hint")}">${formatText(idea.text || "")}</div>
      <div class="bs-habit-stats">
        <span>🔥 ${escapeHtml(t("streak_count", { count: data.streak }))}</span>
        <span>🏆 ${escapeHtml(t("best_streak_count", { count: data.best }))}</span>
        <span>✅ ${escapeHtml(t("done_in_total_count", { count: data.total }))}</span>
      </div>
      <div class="bs-habit-grid">${cells.join("")}</div>
      <div class="${c("hint")}">${t("tap_a_day_to_add_or_remove_it")}</div>
      <div class="${c("error")}" style="display: ${error ? "flex" : "none"};">${escapeHtml(error)}</div>
      <div class="${c("footer")}"><button class="${c("btn btn-primary")}" id="bsHabitClose">${t("close")}</button></div>
    `;
    body.querySelector("#bsHabitClose").addEventListener("click", close);
    body.querySelectorAll(".bs-habit-cell").forEach((cell) =>
      cell.addEventListener("click", async () => {
        if (busy || cell.disabled) return;
        busy = true;
        const day = cell.getAttribute("data-day");
        try {
          await hass.callService("brainstorm", "update_idea", { id: idea.id, habit_done: !done.has(day), habit_date: day });
          data = await hass.callWS({ type: "brainstorm/habit", idea_id: idea.id });
          busy = false;
          draw();
        } catch (err) {
          busy = false;
          draw((err && err.message) || t("that_did_not_work"));
        }
      })
    );
  };
  draw();
}

/**
 * Fill a dialog body with the saved templates: create a fresh copy of one in
 * the current list, or delete one. A note is saved as a template from its menu.
 */
export function renderTemplates(body, { hass, category = null, close, created = () => {}, prefix = "dialog" }) {
  const c = (names) => names.split(" ").map((n) => `${prefix}-${n}`).join(" ");
  let templates = null;
  const draw = (error = "", notice = "") => {
    if (!body.isConnected) return;
    const rows = (templates || []).map((tpl) => `
      <div class="bs-trash-item bs-template-row" data-id="${escapeHtml(tpl.id)}">
        <div class="bs-trash-main">
          <div class="bs-trash-text">📋 ${escapeHtml(tpl.name)}${tpl.private ? ` <span title="${escapeHtml(t("only_for_you"))}">🔒</span>` : ""}</div>
          <div class="bs-trash-meta">${escapeHtml(t("count_notes_goes_to_category", { count: tpl.count, category: category || tpl.category }))}</div>
        </div>
        <button class="bs-trash-btn bs-template-use" data-id="${escapeHtml(tpl.id)}" title="${escapeHtml(t("create_a_fresh_copy_everything_open"))}">${t("create_note")}</button>
        <button class="bs-trash-btn bs-trash-del bs-template-del" data-id="${escapeHtml(tpl.id)}" title="${escapeHtml(t("delete_template"))}" aria-label="${escapeHtml(t("delete_template"))}">🗑</button>
      </div>`).join("");
    body.innerHTML = `
      <div class="${c("hint")}">${t("a_note_with_subtasks_you_need_again_and")}</div>
      ${templates === null ? `<div class="${c("hint")}">${t("loading")}</div>` : templates.length ? `<div class="bs-trash">${rows}</div>` : `<div class="${c("hint")}">${t("no_templates_yet")}</div>`}
      <div class="bs-trash-notice" style="display: ${notice ? "block" : "none"};">${escapeHtml(notice)}</div>
      <div class="${c("error")}" style="display: ${error ? "flex" : "none"};">${escapeHtml(error)}</div>
      <div class="${c("footer")}">
        <button class="${c("btn btn-secondary")}" id="bsTemplatesClose">${t("close")}</button>
      </div>`;
    body.querySelector("#bsTemplatesClose").addEventListener("click", close);
    body.querySelectorAll(".bs-template-use").forEach((btn) => btn.addEventListener("click", async () => {
      const tpl = templates.find((item) => item.id === btn.dataset.id);
      btn.disabled = true;
      try {
        const data = { template: tpl.id };
        if (category) data.category = category;
        await hass.callService("brainstorm", "create_from_template", data);
        created(tpl);
        draw("", t("name_created", { name: tpl.name }));
      } catch (err) {
        draw((err && err.message) || t("that_did_not_work"));
      }
    }));
    body.querySelectorAll(".bs-template-del").forEach((btn) => btn.addEventListener("click", async () => {
      const tpl = templates.find((item) => item.id === btn.dataset.id);
      if (!window.confirm(t("delete_the_template_name_notes_created_from_it", { name: tpl.name }))) return;
      try {
        await hass.callService("brainstorm", "delete_template", { template: tpl.id });
        templates = templates.filter((item) => item.id !== tpl.id);
        draw();
      } catch (err) {
        draw((err && err.message) || t("that_did_not_work"));
      }
    }));
  };
  draw();
  hass.callWS({ type: "brainstorm/templates" }).then(
    (result) => { templates = result.templates || []; draw(); },
    (err) => { templates = []; draw((err && err.message) || t("that_did_not_work")); }
  );
}

/** Ask for a name and keep a note with its subtasks as a template. */
export async function saveAsTemplate(hass, idea, notify = () => {}) {
  const name = window.prompt(t("name_of_the_template"), idea.text || "");
  if (name === null || !name.trim()) return;
  try {
    await hass.callService("brainstorm", "save_template", { id: idea.id, name: name.trim().slice(0, 60) });
    notify(t("saved_as_the_template_name_create_it_from", { name: name.trim() }));
  } catch (err) {
    notify((err && err.message) || t("that_did_not_work"));
  }
}

/**
 * Fill a dialog body for free speech: what was said or typed goes to the AI,
 * which splits it into notes with due date and person. The person checks and
 * changes the list before anything is created.
 */
export function renderSpeech(body, { hass, category = null, text = "", close, created = () => {}, prefix = "dialog", language }) {
  const c = (names) => names.split(" ").map((n) => `${prefix}-${n}`).join(" ");
  const people = personsOf(hass);
  let draft = text;
  const ask = (error = "") => {
    body.innerHTML = `
      <div class="${c("hint")}">${t("just_talk_or_type_away_several_tasks_at")}</div>
      <textarea class="${c("input")} bs-speech-text" id="bsSpeechText" placeholder="${escapeHtml(t("e_g_call_the_plumber_tomorrow_at_ten"))}">${escapeHtml(draft)}</textarea>
      <div class="${c("error")}" style="display: ${error ? "flex" : "none"};">${escapeHtml(error)}</div>
      <div class="${c("footer")}">
        <button class="${c("btn btn-secondary")}" id="bsSpeechCancel">${t("cancel")}</button>
        <button class="${c("btn btn-primary")}" id="bsSpeechSplit">${t("split")}</button>
      </div>`;
    const area = body.querySelector("#bsSpeechText");
    area.focus();
    body.querySelector("#bsSpeechCancel").addEventListener("click", close);
    body.querySelector("#bsSpeechSplit").addEventListener("click", async (event) => {
      draft = area.value.trim();
      if (!draft) return;
      event.currentTarget.disabled = true;
      event.currentTarget.textContent = t("splitting");
      try {
        const result = await hass.callWS({ type: "brainstorm/split_speech", text: draft, language: language || code() });
        if (!body.isConnected) return;
        if (!result.tasks || !result.tasks.length) {
          ask(t("i_found_no_task_in_it"));
          return;
        }
        review(result.tasks, result.ai);
      } catch (err) {
        if (body.isConnected) ask((err && err.message) || t("that_did_not_work"));
      }
    });
  };
  const review = (tasks, ai, error = "") => {
    const personOptions = (selected) =>
      `<option value="">${t("nobody")}</option>` +
      people.map((p) => `<option value="${escapeHtml(p.id)}"${p.id === selected ? " selected" : ""}>${escapeHtml(p.name)}</option>`).join("");
    body.innerHTML = `
      <div class="${c("hint")}">${ai ? t("this_is_how_the_ai_understood_it_change") : t("split_sentence_by_sentence_without_the_ai_change")}</div>
      <div class="bs-speech-list">${tasks.map((task, index) => {
        const due = dueInputValues(task.due);
        return `<div class="bs-speech-row" data-index="${index}">
          <input type="checkbox" class="bs-speech-on" checked aria-label="${escapeHtml(t("create_note"))}">
          <input type="text" class="${c("input")} bs-speech-task" value="${escapeHtml(task.text)}" aria-label="${escapeHtml(t("task"))}">
          <div class="bs-speech-meta">
            <input type="date" class="${c("input")} bs-speech-date" value="${due.date}" aria-label="${escapeHtml(t("date"))}">
            <input type="time" class="${c("input")} bs-speech-time" value="${due.time}" aria-label="${escapeHtml(t("time_of_day"))}">
            ${people.length ? `<select class="${c("input")} bs-speech-person" aria-label="${escapeHtml(t("assignee"))}">${personOptions(task.assignee)}</select>` : ""}
          </div>
        </div>`;
      }).join("")}</div>
      <div class="${c("error")}" style="display: ${error ? "flex" : "none"};">${escapeHtml(error)}</div>
      <div class="${c("footer")}">
        <button class="${c("btn btn-secondary")}" id="bsSpeechBack">${t("back")}</button>
        <button class="${c("btn btn-primary")}" id="bsSpeechCreate"></button>
      </div>`;
    const rows = [...body.querySelectorAll(".bs-speech-row")];
    const create = body.querySelector("#bsSpeechCreate");
    const count = () => {
      const n = rows.filter((row) => row.querySelector(".bs-speech-on").checked).length;
      create.textContent = t("create_count", { count: n });
      create.disabled = n === 0;
      rows.forEach((row) => row.classList.toggle("off", !row.querySelector(".bs-speech-on").checked));
    };
    rows.forEach((row) => row.querySelector(".bs-speech-on").addEventListener("change", count));
    count();
    body.querySelector("#bsSpeechBack").addEventListener("click", () => ask());
    create.addEventListener("click", async () => {
      create.disabled = true;
      const left = [];
      for (const row of rows) {
        const task = tasks[Number(row.dataset.index)];
        const textValue = row.querySelector(".bs-speech-task").value.trim();
        if (!row.querySelector(".bs-speech-on").checked || !textValue) continue;
        const person = row.querySelector(".bs-speech-person");
        const payload = { text: textValue, source: "dashboard" };
        if (category) payload.category = category;
        const due = dueFromInputValues(row.querySelector(".bs-speech-date").value, row.querySelector(".bs-speech-time").value);
        if (due) payload.due = due;
        if (person && person.value) payload.assignee = person.value;
        try {
          await hass.callService("brainstorm", "add_idea", payload);
        } catch (err) {
          left.push({ ...task, text: textValue, error: (err && err.message) || "" });
        }
      }
      if (!body.isConnected) return;
      if (left.length) {
        review(left, ai, left[0].error || t("that_did_not_work"));
        return;
      }
      created();
      close();
    });
  };
  ask();
}

/**
 * Fill a dialog body with the trash: deleted notes with their age, to restore
 * or delete for good one by one, or to empty all at once. Both cards use it.
 */
export function renderTrash(body, { hass, close, prefix = "dialog" }) {
  const c = (names) => names.split(" ").map((n) => `${prefix}-${n}`).join(" ");
  const when = (iso) => {
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return "";
    return date.toLocaleString(dateLocale(), { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
  };
  let items = [];
  let days = 30;
  let notice = "";
  let confirming = false;
  const draw = (error = "") => {
    if (!body.isConnected) return;
    body.innerHTML = `
      <div class="${c("hint")}">${t("deleted_notes_stay_here_for_days_days_then", { days })}</div>
      ${notice ? `<div class="bs-trash-notice">${escapeHtml(notice)}</div>` : ""}
      <div class="bs-trash">
        ${
          items.length
            ? items
                .map(
                  (item) => `
          <div class="bs-trash-item">
            <div class="bs-trash-main">
              <div class="bs-trash-text">${formatText(item.text || "")}</div>
              <div class="bs-trash-meta">${escapeHtml(item.category || "")} · ${escapeHtml(t("deleted_when", { when: when(item.deleted_at) }))}${
                item.subtasks ? ` · ${escapeHtml(t("count_subitems", { count: item.subtasks }))}` : ""
              }${item.attachments ? ` · 📎 ${escapeHtml(t("count_attachments", { count: item.attachments }))}` : ""}</div>
            </div>
            <button type="button" class="bs-trash-btn" data-restore="${escapeHtml(item.id)}" title="${t("restore")}" aria-label="${t("restore")}">↩️</button>
            <button type="button" class="bs-trash-btn bs-trash-del" data-purge="${escapeHtml(item.id)}" title="${t("delete_for_good")}" aria-label="${t("delete_for_good")}">✕</button>
          </div>`
                )
                .join("")
            : `<div class="bs-comments-empty">${t("the_trash_is_empty")}</div>`
        }
      </div>
      <div class="${c("error")}" style="display: ${error ? "flex" : "none"};">${escapeHtml(error)}</div>
      ${
        confirming
          ? `<div class="${c("hint")}">${t("really_delete_all_count_notes_for_good", { count: items.length })}</div>`
          : ""
      }
      <div class="${c("footer")}">
        ${
          confirming
            ? `<button class="${c("btn btn-cancel")}" id="bsTrashNo">${t("cancel")}</button>
               <button class="${c("btn btn-primary")}" id="bsTrashYes" style="background: var(--error-color, #db4437);">${t("yes_delete_for_good")}</button>`
            : `${items.length ? `<button class="${c("btn btn-cancel")}" id="bsTrashEmpty" style="color: var(--error-color, #db4437);">${t("empty_trash")}</button>` : ""}
               <button class="${c("btn btn-primary")}" id="bsTrashClose">${t("close")}</button>`
        }
      </div>
    `;
    const on = (id, handler) => {
      const el = body.querySelector(id);
      if (el) el.addEventListener("click", handler);
    };
    on("#bsTrashClose", close);
    on("#bsTrashEmpty", () => {
      confirming = true;
      draw();
    });
    on("#bsTrashNo", () => {
      confirming = false;
      draw();
    });
    on("#bsTrashYes", () => run({ type: "brainstorm/trash/delete", ids: items.map((item) => item.id) }));
    body.querySelectorAll("[data-restore]").forEach((btn) =>
      btn.addEventListener("click", () => {
        const item = items.find((entry) => entry.id === btn.dataset.restore);
        run({ type: "brainstorm/trash/restore", ids: [btn.dataset.restore] }, item ? t("restored_text", { text: item.text || "" }) : "");
      })
    );
    body.querySelectorAll("[data-purge]").forEach((btn) =>
      btn.addEventListener("click", () => run({ type: "brainstorm/trash/delete", ids: [btn.dataset.purge] }))
    );
  };
  const load = async () => {
    try {
      const result = await hass.callWS({ type: "brainstorm/trash" });
      items = (result && result.items) || [];
      days = (result && result.days) || days;
      draw();
    } catch (err) {
      draw((err && err.message) || t("that_did_not_work"));
    }
  };
  const run = async (message, done = "") => {
    body.querySelectorAll("button").forEach((btn) => (btn.disabled = true));
    try {
      await hass.callWS(message);
      notice = done;
      confirming = false;
      await load();
    } catch (err) {
      draw((err && err.message) || t("that_did_not_work"));
    }
  };
  body.innerHTML = `<div class="${c("label")}">${t("loading")}</div>`;
  load();
}

/** Return a lead time in hours as "5 Std." or "3,5 Tage". */
export function leadTimeText(hours) {
  if (hours === null || hours === undefined || Number.isNaN(Number(hours))) return "–";
  const value = Number(hours);
  const number = (n) => n.toLocaleString(dateLocale(), { maximumFractionDigits: 1 });
  if (value < 24) return t("hours_h", { hours: number(value) });
  return t("days_days", { days: number(value / 24) });
}

/** Return a duration in seconds as "1 h 20 min", "45 min" or "< 1 min". */
export function durationText(seconds) {
  const minutes = Math.floor((Number(seconds) || 0) / 60);
  if (minutes < 1) return "< 1 min";
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  if (!hours) return `${rest} min`;
  return rest ? `${hours} h ${rest} min` : `${hours} h`;
}

/** Return the ⏱️ badge with the tracked time of a note, nothing without any. */
export function timeBadge(idea) {
  if (!idea) return "";
  const running = Boolean(idea.timer && idea.timer.since);
  const seconds = Number(idea.time_spent) || 0;
  if (!running && !seconds) return "";
  const name = running && idea.timer.name ? escapeHtml(idea.timer.name) : "";
  const title = running
    ? (name ? t("stopwatch_running_name_time_so_far", { name, time: durationText(seconds) }) : t("stopwatch_running_time_so_far", { time: durationText(seconds) }))
    : t("tracked_time_time", { time: durationText(seconds) });
  return `<span class="time-badge${running ? " running" : ""}" title="${title}">⏱️ ${durationText(seconds)}${running ? ` · ${t("running")}` : ""}</span>`;
}

/** Return the Gantt chart of the statistics: bars from start to due over a date axis. */
export function ganttHtml(rows, weeks) {
  if (!rows || !rows.length) return `<div class="bs-stats-line">${t("no_notes_with_a_due_date_or_tracked")}</div>`;
  const now = Date.now();
  const day = 86400000;
  const parse = (iso) => new Date(iso).getTime();
  const starts = rows.map((r) => parse(r.start)).filter((n) => !Number.isNaN(n));
  const ends = rows.map((r) => parse(r.end)).filter((n) => !Number.isNaN(n));
  const from = Math.max(Math.min(now, ...starts), now - weeks * 7 * day);
  const to = Math.max(Math.min(Math.max(now, ...ends), now + weeks * 7 * day), from + day);
  const pos = (ms) => Math.min(100, Math.max(0, ((ms - from) / (to - from)) * 100));
  const label = (ms) => new Date(ms).toLocaleDateString(dateLocale(), { day: "2-digit", month: "2-digit" });
  const when = (iso) => new Date(iso).toLocaleDateString(dateLocale(), { day: "2-digit", month: "2-digit", year: "2-digit" });
  return `<div class="bs-gantt">
    <div class="bs-gantt-axis"><span></span><span><span>${label(from)}</span><span>${label((from + to) / 2)}</span><span>${label(to)}</span></span></div>
    ${rows.map((row) => {
      const left = pos(parse(row.start));
      const width = Math.max(0.8, pos(parse(row.end)) - left);
      const cls = row.done ? " done" : row.overdue ? " overdue" : "";
      const title = [
        row.text || "",
        `${when(row.start)} – ${when(row.end)}`,
        row.seconds ? t("tracked_time_time", { time: durationText(row.seconds) }) : "",
      ].filter(Boolean).join(" · ");
      return `<div class="bs-gantt-row" title="${escapeHtml(title)}">
        <span class="bs-gantt-name">${row.done ? "✓ " : ""}${escapeHtml(row.text || "")}</span>
        <span class="bs-gantt-track"><span class="bs-gantt-bar${cls}" style="left: ${left.toFixed(2)}%; width: ${width.toFixed(2)}%"></span>${now >= from && now <= to ? `<span class="bs-gantt-today" style="left: ${pos(now).toFixed(2)}%"></span>` : ""}</span>
      </div>`;
    }).join("")}
  </div>`;
}

/**
 * Fill a dialog body with the statistics: done and added per week as bars,
 * lead time, who ticked off and the categories. Both cards can use it.
 */
export function renderStatistics(body, { hass, close, category = null, prefix = "dialog" }) {
  const c = (names) => names.split(" ").map((n) => `${prefix}-${n}`).join(" ");
  const caughtWhen = (item) => {
    const date = new Date(item.at);
    const when = Number.isNaN(date.getTime()) ? "" : date.toLocaleString(dateLocale(), { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
    return [when, item.echo].filter(Boolean).join(" · ");
  };
  let weeks = 8;
  let onlyCategory = Boolean(category);
  const draw = (stats, error = "") => {
    if (!body.isConnected) return;
    if (error || !stats) {
      body.innerHTML = `<div class="${c("error")}" style="display: flex;">${escapeHtml(error || t("that_did_not_work"))}</div>
        <div class="${c("footer")}"><button class="${c("btn btn-primary")}" id="bsStatsClose">${t("close")}</button></div>`;
      body.querySelector("#bsStatsClose").addEventListener("click", close);
      return;
    }
    const top = Math.max(1, ...stats.weeks.map((w) => Math.max(w.completed, w.added)));
    const bar = (value, cls) => `<span class="bs-stats-bar ${cls}" style="width: ${Math.round((value / top) * 100)}%"></span>`;
    const lead = stats.lead_time || {};
    const time = stats.time || { total_seconds: 0, categories: [], notes: [] };
    body.innerHTML = `
      <div class="bs-stats-tools">
        <select class="${c("input")} bs-stats-weeks" id="bsStatsWeeks" aria-label="${t("period")}">
          ${[4, 8, 12, 26, 52].map((n) => `<option value="${n}"${n === weeks ? " selected" : ""}>${t("weeks_weeks", { weeks: n })}</option>`).join("")}
        </select>
        ${category ? `<label class="bs-stats-only"><input type="checkbox" id="bsStatsOnly"${onlyCategory ? " checked" : ""}> ${t("only_category", { category: escapeHtml(category) })}</label>` : ""}
      </div>
      <div class="bs-stats-tiles">
        <div class="bs-stats-tile"><b>${stats.completed}</b><span>${t("done")}</span></div>
        <div class="bs-stats-tile"><b>${stats.added}</b><span>${t("new")}</span></div>
        <div class="bs-stats-tile"><b>${stats.open}</b><span>${t("open")}</span></div>
        <div class="bs-stats-tile${stats.overdue ? " warn" : ""}"><b>${stats.overdue}</b><span>${t("overdue_status")}</span></div>
      </div>
      ${Array.isArray(stats.intercepted) ? `<div class="${c("label")}">🔌 ${t("intercepted_device_commands")}</div>
      <div class="bs-stats-line">${stats.intercepted.length ? t("the_alexa_skill_did_not_store_these_sentences") : t("no_sentences_intercepted")}</div>
      ${stats.intercepted.length ? `<div class="bs-stats-list">
        ${stats.intercepted.map((item) => `<div class="bs-stats-row caught"><span>„${escapeHtml(item.text || "")}“ <small>${escapeHtml(caughtWhen(item))}</small></span>
          <span class="bs-caught-actions"><button type="button" data-caught-keep="${escapeHtml(item.id)}" title="${escapeHtml(t("save_as_note"))}" aria-label="${escapeHtml(t("save_as_note"))}">📝</button><button type="button" data-caught-drop="${escapeHtml(item.id)}" title="${escapeHtml(t("remove"))}" aria-label="${escapeHtml(t("remove"))}">✕</button></span></div>`).join("")}
      </div>` : ""}` : ""}
      <div class="${c("label")}">${t("per_week")} <span class="bs-stats-legend"><i class="done"></i>${t("done")} <i class="added"></i>${t("new")}</span></div>
      <div class="bs-stats-weekrows">
        ${stats.weeks.map((w) => `
          <div class="bs-stats-week" title="${escapeHtml(t("week_week_done_done_added_new", { week: w.week, done: w.completed, added: w.added }))}">
            <span class="bs-stats-kw">${t("w_week", { week: w.week })}</span>
            <span class="bs-stats-bars">${bar(w.completed, "done")}${bar(w.added, "added")}</span>
            <span class="bs-stats-num">${w.completed}</span>
          </div>`).join("")}
      </div>
      <div class="${c("label")}">${t("lead_time")}</div>
      <div class="bs-stats-line">${lead.count
        ? t("median_median_average_average_count_done_notes", { median: leadTimeText(lead.median_hours), average: leadTimeText(lead.average_hours), count: lead.count })
        : t("no_done_notes_in_this_period_yet")}</div>
      <div class="${c("label")}">${t("ticked_off_by")}</div>
      <div class="bs-stats-list">
        ${stats.people.map((p) => `<div class="bs-stats-row"><span>${escapeHtml(p.name)}</span><b>${p.completed}</b></div>`).join("")}
        ${stats.unknown ? `<div class="bs-stats-row muted"><span>${t("unknown_voice_automations_older_notes")}</span><b>${stats.unknown}</b></div>` : ""}
        ${!stats.people.length && !stats.unknown ? `<div class="bs-stats-row muted"><span>–</span></div>` : ""}
      </div>
      <div class="${c("label")}">⏱️ ${t("tracked_time")}</div>
      ${time.total_seconds
        ? `<div class="bs-stats-line">${t("time_in_total", { time: durationText(time.total_seconds) })}${time.running ? ` · ${t("count_stopwatch_running", { count: time.running })}` : ""}</div>
      ${onlyCategory ? "" : `<div class="bs-stats-list">
        ${time.categories.map((cat) => `<div class="bs-stats-row"><span>${escapeHtml(cat.category)}</span><b>${durationText(cat.seconds)}</b></div>`).join("")}
      </div>`}
      <div class="bs-stats-list">
        ${time.notes.map((note) => `<div class="bs-stats-row${note.running ? " running" : ""}"><span>${note.running ? "▶ " : ""}${escapeHtml(note.text || "")}</span><b>${durationText(note.seconds)}</b></div>`).join("")}
      </div>`
        : `<div class="bs-stats-line">${t("no_time_tracked_yet_start_the_stopwatch_in")}</div>`}
      <div class="${c("label")}">📊 ${t("timeline")}</div>
      ${ganttHtml(stats.gantt, weeks)}
      ${onlyCategory ? "" : `<div class="${c("label")}">${t("categories")}</div>
      <div class="bs-stats-list">
        ${stats.categories.map((cat) => `<div class="bs-stats-row"><span>${escapeHtml(cat.category)}</span><b title="${escapeHtml(t("done_open"))}">${cat.completed} / ${cat.open}</b></div>`).join("")}
      </div>`}
      <div class="${c("footer")}"><button class="${c("btn btn-primary")}" id="bsStatsClose">${t("close")}</button></div>
    `;
    body.querySelectorAll("[data-caught-keep], [data-caught-drop]").forEach((btn) =>
      btn.addEventListener("click", async () => {
        btn.disabled = true;
        const keep = Boolean(btn.dataset.caughtKeep);
        try {
          await hass.callWS({ type: "brainstorm/intercepted", entry_id: keep ? btn.dataset.caughtKeep : btn.dataset.caughtDrop, keep });
          await load();
        } catch (err) {
          draw(null, (err && err.message) || t("that_did_not_work"));
        }
      })
    );
    body.querySelector("#bsStatsClose").addEventListener("click", close);
    body.querySelector("#bsStatsWeeks").addEventListener("change", (event) => {
      weeks = Number(event.target.value) || 8;
      load();
    });
    const only = body.querySelector("#bsStatsOnly");
    if (only) only.addEventListener("change", () => {
      onlyCategory = only.checked;
      load();
    });
  };
  const load = async () => {
    try {
      const message = { type: "brainstorm/statistics", weeks };
      if (onlyCategory && category) message.category = category;
      draw(await hass.callWS(message));
    } catch (err) {
      draw(null, (err && err.message) || t("that_did_not_work"));
    }
  };
  body.innerHTML = `<div class="${c("label")}">${t("loading")}</div>`;
  load();
}

/** Return the 💬 badge with the number of comments, nothing without any. */
export function commentBadge(idea) {
  const count = Number(idea && idea.comment_count) || 0;
  if (!count) return "";
  const label = count === 1 ? t("label_1_comment") : t("count_comments", { count });
  return `<button type="button" class="bs-comment" data-comment="${escapeHtml(idea.id)}" title="${escapeHtml(label)}">💬 ${count}</button>`;
}

/**
 * Fill a dialog body with the comments of a note: load them, write a new one
 * (Ctrl+Enter sends) and delete your own. Both cards use it.
 */
export function renderComments(body, { hass, idea, close, prefix = "dialog" }) {
  const c = (names) => names.split(" ").map((n) => `${prefix}-${n}`).join(" ");
  const when = (iso) => {
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return "";
    return date.toLocaleString(dateLocale(), { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
  };
  const initials = (name) => String(name || "?").trim().split(/\s+/).map((w) => w[0] || "").join("").slice(0, 2).toUpperCase() || "?";
  const mention = (html) => html.replace(/(^|[\s(>])@([\p{L}\p{N}_-]+)/gu, '$1<span class="bs-mention">@$2</span>');
  let draft = "";
  const draw = (comments, error = "") => {
    if (!body.isConnected) return;
    body.innerHTML = `
      <div class="${c("hint")}">${formatText(idea.text)}</div>
      <div class="bs-comments">
        ${
          comments.length
            ? comments
                .map(
                  (item) => `
          <div class="bs-c${item.mine ? " mine" : ""}">
            <div class="bs-c-avatar"${item.picture ? ` style="background-image: url('${escapeHtml(item.picture)}'); color: transparent;"` : ""}>${escapeHtml(initials(item.name))}</div>
            <div class="bs-c-body">
              <div class="bs-c-head"><b>${escapeHtml(item.name || t("unknown"))}</b><span>${escapeHtml(when(item.at))}</span>
                ${item.can_delete ? `<button type="button" class="bs-c-del" data-del="${escapeHtml(item.id)}" title="${t("delete_comment")}" aria-label="${t("delete_comment")}">✕</button>` : ""}
              </div>
              <div class="bs-c-text">${mention(formatText(item.text))}</div>
            </div>
          </div>`
                )
                .join("")
            : `<div class="bs-comments-empty">${t("no_comments_yet")}</div>`
        }
      </div>
      <textarea class="${c("input textarea")}" id="bsCommentText" rows="3" maxlength="2000" placeholder="${t("write_a_comment_name_tells_that_person")}"></textarea>
      <div class="${c("error")}" style="display: ${error ? "flex" : "none"};">${escapeHtml(error)}</div>
      <div class="${c("footer")}">
        <button class="${c("btn btn-cancel")}" id="bsCommentClose">${t("close")}</button>
        <button class="${c("btn btn-primary")}" id="bsCommentSend">${t("send_comment")}</button>
      </div>
    `;
    const area = body.querySelector("#bsCommentText");
    const send = body.querySelector("#bsCommentSend");
    area.value = draft;
    send.disabled = !draft.trim();
    area.addEventListener("input", () => {
      draft = area.value;
      send.disabled = !draft.trim();
    });
    area.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
        e.preventDefault();
        submit();
      }
    });
    const list = body.querySelector(".bs-comments");
    list.scrollTop = list.scrollHeight;
    body.querySelector("#bsCommentClose").addEventListener("click", close);
    send.addEventListener("click", submit);
    body.querySelectorAll("[data-del]").forEach((btn) =>
      btn.addEventListener("click", async () => {
        btn.disabled = true;
        try {
          await hass.callService("brainstorm", "delete_comment", { id: idea.id, comment_id: btn.dataset.del });
          await load();
        } catch (err) {
          draw(comments, (err && err.message) || t("that_did_not_work"));
        }
      })
    );
    if (!error) setTimeout(() => area.focus(), 50);
  };
  let current = [];
  const load = async () => {
    try {
      const result = await hass.callWS({ type: "brainstorm/comments", idea_id: idea.id });
      current = (result && result.comments) || [];
      draw(current);
    } catch (err) {
      draw(current, (err && err.message) || t("that_did_not_work"));
    }
  };
  const submit = async () => {
    const text = draft.trim();
    if (!text) return;
    const send = body.querySelector("#bsCommentSend");
    if (send) send.disabled = true;
    try {
      await hass.callWS({
        type: "call_service",
        domain: "brainstorm",
        service: "add_comment",
        service_data: { id: idea.id, text },
        return_response: true,
      });
      draft = "";
      await load();
    } catch (err) {
      draw(current, (err && err.message) || t("that_did_not_work"));
    }
  };
  body.innerHTML = `<div class="${c("label")}">${t("loading")}</div>`;
  load();
}

/**
 * Return how far an idea is: from its subtasks if it has any, else what was
 * set by hand, or nothing.
 */
export function ideaProgress(idea) {
  const subtasks = idea && idea.subtasks;
  if (subtasks && subtasks.total) {
    return { percent: Math.max(0, Math.min(100, Number(subtasks.percent) || 0)), done: subtasks.done || 0, total: subtasks.total, auto: true };
  }
  const own = Number(idea && idea.progress) || 0;
  return own > 0 ? { percent: Math.min(100, own), auto: false } : null;
}

/** Return the next step of a progress set by hand: 0, 25, 50, 75, 100 and back to 0. */
/** Numbering styles a note can give its subtasks, as in MindManager. */
export const NUMBERING = ["decimal", "alpha", "roman"];

const toAlpha = (n) => {
  let out = "";
  for (let x = n; x > 0; x = Math.floor((x - 1) / 26)) out = String.fromCharCode(97 + ((x - 1) % 26)) + out;
  return out;
};

const toRoman = (n) => {
  const steps = [[1000, "M"], [900, "CM"], [500, "D"], [400, "CD"], [100, "C"], [90, "XC"], [50, "L"], [40, "XL"], [10, "X"], [9, "IX"], [5, "V"], [4, "IV"], [1, "I"]];
  let out = "";
  let rest = n;
  steps.forEach(([value, sign]) => {
    while (rest >= value) {
      out += sign;
      rest -= value;
    }
  });
  return out;
};

/**
 * Work out the number of every note below a numbered note, in list order.
 * The style of a note reaches all its subtasks until one sets its own;
 * decimal numbers carry the number of their parent (1, 1.1, 1.1.2).
 * Returns a Map of id to the label shown in front of the text.
 */
export function numberLabels(ideas) {
  const labels = new Map();
  const list = ideas || [];
  const ids = new Set(list.map((i) => i.id));
  const byParent = new Map();
  list.forEach((idea) => {
    const parent = idea.parent_id && ids.has(idea.parent_id) && idea.parent_id !== idea.id ? idea.parent_id : null;
    if (!byParent.has(parent)) byParent.set(parent, []);
    byParent.get(parent).push(idea);
  });
  const seen = new Set();
  const walk = (parentId, style, prefix) => {
    (byParent.get(parentId) || []).forEach((child, index) => {
      if (seen.has(child.id)) return;
      seen.add(child.id);
      let number = "";
      if (style === "decimal") {
        number = prefix ? `${prefix}.${index + 1}` : `${index + 1}`;
        labels.set(child.id, prefix ? number : `${number}.`);
      } else if (style === "alpha") {
        labels.set(child.id, `${toAlpha(index + 1)})`);
      } else if (style === "roman") {
        labels.set(child.id, `${toRoman(index + 1)}.`);
      }
      const own = NUMBERING.includes(child.numbering) ? child.numbering : null;
      const next = own || style;
      const carry = next === "decimal" && style === "decimal" ? number : "";
      walk(child.id, next, carry);
    });
  };
  walk(null, null, "");
  return labels;
}

// The notes as a tree in list order; notes whose parent is not in the list are roots
function outlineTree(ideas) {
  const list = ideas || [];
  const ids = new Set(list.map((i) => i.id));
  const byParent = new Map();
  list.forEach((idea) => {
    const parent = idea.parent_id && ids.has(idea.parent_id) && idea.parent_id !== idea.id ? idea.parent_id : null;
    if (!byParent.has(parent)) byParent.set(parent, []);
    byParent.get(parent).push(idea);
  });
  const seen = new Set();
  const build = (parentId) =>
    (byParent.get(parentId) || [])
      .filter((idea) => !seen.has(idea.id) && seen.add(idea.id))
      .map((idea) => ({ idea, children: build(idea.id) }));
  return build(null);
}

const oneLine = (text) => String(text || "").replace(/\s+/g, " ").trim();
const xmlText = (text) =>
  String(text || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/\r?\n/g, "&#10;");

/**
 * Prepare a chosen file for import_outline. A Trello export carries every
 * action of the board and easily weighs megabytes, so only the lists, cards
 * and checklists go to Home Assistant. CSV files get their own format.
 */
export const IMPORT_TEXT_MAX = 200000;
export function importFileText(name, raw) {
  const lower = String(name || "").toLowerCase();
  const text = String(raw || "");
  if (lower.endsWith(".csv") || lower.endsWith(".tsv")) {
    return text.length > IMPORT_TEXT_MAX ? { error: t("the_file_is_too_big_200_kb_at") } : { text, format: "csv" };
  }
  if (!lower.endsWith(".json")) {
    return text.length > IMPORT_TEXT_MAX ? { error: t("the_file_is_too_big_200_kb_at") } : { text, format: null };
  }
  let board;
  try {
    board = JSON.parse(text);
  } catch (err) {
    return { error: t("this_is_not_a_trello_board_json") };
  }
  if (!board || typeof board !== "object" || !Array.isArray(board.cards)) {
    return { error: t("this_is_not_a_trello_board_json") };
  }
  const pick = (item, keys) => Object.fromEntries(keys.filter((key) => item[key] !== undefined && item[key] !== null).map((key) => [key, item[key]]));
  const open = (item) => item && typeof item === "object" && !item.closed;
  const slim = {
    name: board.name,
    lists: (board.lists || []).filter(open).map((item) => pick(item, ["id", "name", "pos"])),
    cards: board.cards.filter(open).map((card) => pick(card, ["id", "name", "desc", "idList", "due", "dueComplete", "pos"])),
    checklists: (board.checklists || [])
      .filter((item) => item && typeof item === "object")
      .map((item) => ({ ...pick(item, ["id", "idCard", "pos"]), checkItems: (item.checkItems || []).map((check) => pick(check, ["name", "state", "pos"])) })),
  };
  const result = JSON.stringify(slim);
  return result.length > IMPORT_TEXT_MAX ? { error: t("the_board_is_too_big_for_one_import") } : { text: result, format: "trello" };
}

/** The notes as a Markdown outline: the title as heading, the notes as a nested list. */
export function outlineMarkdown(ideas, title) {
  const lines = [`# ${oneLine(title)}`, ""];
  const walk = (nodes, depth) =>
    nodes.forEach(({ idea, children }) => {
      const pad = "  ".repeat(depth);
      lines.push(`${pad}- ${oneLine(idea.text)}`);
      if (idea.description) lines.push(`${pad}  > ${oneLine(idea.description)}`);
      walk(children, depth + 1);
    });
  walk(outlineTree(ideas), 0);
  return `${lines.join("\n")}\n`;
}

// --- PDF: a page with the picture of the map and pages with the outline ---

// Characters of the standard PDF fonts outside Latin-1, in WinAnsi order
const WIN_ANSI = { "€": 0x80, "‚": 0x82, "„": 0x84, "…": 0x85, "‘": 0x91, "’": 0x92, "“": 0x93, "”": 0x94, "•": 0x95, "–": 0x96, "—": 0x97, "™": 0x99 };

/** Remove Markdown signs and characters the PDF fonts cannot show. */
export function pdfPlain(text) {
  return oneLine(text)
    .replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
    .replace(/(\*\*|__|~~|`)/g, "")
    .replace(/(^|\s)[*_](\S[^*_]*\S|\S)[*_](?=\s|$)/g, "$1$2")
    .split("")
    .filter((ch) => WIN_ANSI[ch] || (ch.charCodeAt(0) >= 32 && ch.charCodeAt(0) <= 255 && !(ch.charCodeAt(0) > 126 && ch.charCodeAt(0) < 160)))
    .join("")
    .replace(/\s+/g, " ")
    .trim();
}

// A PDF string in brackets; everything outside plain ASCII as octal escapes
function pdfString(text) {
  let out = "(";
  for (const ch of text) {
    const code = WIN_ANSI[ch] || ch.charCodeAt(0);
    if (ch === "(" || ch === ")" || ch === "\\") out += `\\${ch}`;
    else if (code < 32 || code > 126) out += `\\${code.toString(8).padStart(3, "0")}`;
    else out += ch;
  }
  return `${out})`;
}

// Rough widths of Helvetica, enough to break lines before the margin
function pdfWidth(text, size) {
  let width = 0;
  for (const ch of text) {
    if (" il.,:;'|!ijtfrI()[]".includes(ch)) width += 0.28;
    else if ("mwMW@".includes(ch)) width += 0.85;
    else if (ch >= "A" && ch <= "Z") width += 0.68;
    else width += 0.54;
  }
  return width * size;
}

function pdfWrap(text, size, maxWidth) {
  const lines = [];
  let line = "";
  for (const word of text.split(" ")) {
    const next = line ? `${line} ${word}` : word;
    if (line && pdfWidth(next, size) > maxWidth) {
      lines.push(line);
      line = word;
    } else {
      line = next;
    }
  }
  if (line) lines.push(line);
  return lines;
}

/**
 * Build a PDF file: a first page with the picture of the map (a JPEG) when
 * there is one, then the notes as an outline with their descriptions.
 */
export function outlinePdf(ideas, title, map = null, date = new Date()) {
  const A4 = [595.28, 841.89];
  const margin = 42;
  const pages = [];
  const heading = pdfPlain(title) || "Brainstorm";
  const stamp = pdfPlain(date.toLocaleDateString(dateLocale(), { day: "2-digit", month: "2-digit", year: "numeric" }));
  const text = (x, y, size, value, bold = false, gray = 0) =>
    `${gray ? `${gray} g ` : ""}BT /${bold ? "F2" : "F1"} ${size} Tf ${x.toFixed(2)} ${y.toFixed(2)} Td ${pdfString(value)} Tj ET${gray ? " 0 g" : ""}`;

  if (map && map.jpeg && map.width && map.height) {
    const landscape = map.width > map.height;
    const [w, h] = landscape ? [A4[1], A4[0]] : A4;
    const boxW = w - 2 * margin;
    const boxH = h - 2 * margin - 34;
    const scale = Math.min(boxW / map.width, boxH / map.height);
    const iw = map.width * scale;
    const ih = map.height * scale;
    const x = margin + (boxW - iw) / 2;
    const y = margin + (boxH - ih) / 2;
    pages.push({
      size: [w, h],
      image: true,
      ops: [
        text(margin, h - margin - 16, 16, heading, true),
        text(w - margin - pdfWidth(stamp, 9), h - margin - 14, 9, stamp, false, 0.45),
        `q ${iw.toFixed(2)} 0 0 ${ih.toFixed(2)} ${x.toFixed(2)} ${y.toFixed(2)} cm /Im1 Do Q`,
      ],
    });
  }

  // The outline flows over as many pages as it needs
  let ops = [];
  let y = 0;
  const newPage = () => {
    if (ops.length) pages.push({ size: A4, ops });
    ops = [];
    y = A4[1] - margin;
  };
  newPage();
  ops.push(text(margin, y - 16, 16, pages.length ? `${heading} – ${pdfPlain(t("outline"))}` : heading, true));
  if (!pages.length) ops.push(text(A4[0] - margin - pdfWidth(stamp, 9), y - 14, 9, stamp, false, 0.45));
  y -= 40;
  const ensure = (needed) => {
    if (y - needed < margin) newPage();
  };
  const walk = (nodes, depth) =>
    nodes.forEach(({ idea, children }) => {
      const indent = margin + Math.min(depth, 8) * 16;
      const width = A4[0] - margin - indent - 12;
      const size = depth ? 10.5 : 12;
      const lines = pdfWrap(pdfPlain(idea.text) || "…", size, width);
      lines.forEach((line, index) => {
        ensure(size + 4);
        if (!index) ops.push(text(indent, y - size, size, depth ? "–" : "•", !depth));
        ops.push(text(indent + 12, y - size, size, line, !depth));
        y -= size + 4;
      });
      const description = pdfPlain(idea.description);
      if (description) {
        pdfWrap(description, 9, width).slice(0, 12).forEach((line) => {
          ensure(12);
          ops.push(text(indent + 12, y - 9, 9, line, false, 0.4));
          y -= 12;
        });
      }
      y -= depth ? 2 : 6;
      walk(children, depth + 1);
    });
  walk(outlineTree(ideas), 0);
  pages.push({ size: A4, ops });

  // Objects: 1 catalog, 2 pages, 3 and 4 fonts, 5 the picture, then page and content pairs
  const encoder = new TextEncoder();
  const chunks = [];
  const offsets = [];
  let length = 0;
  const add = (part) => {
    const bytes = typeof part === "string" ? encoder.encode(part) : part;
    chunks.push(bytes);
    length += bytes.length;
  };
  const object = (number, body) => {
    offsets[number] = length;
    add(`${number} 0 obj\n${body}\nendobj\n`);
  };
  const first = 6;
  add("%PDF-1.4\n%\xE2\xE3\xCF\xD3\n");
  object(1, "<< /Type /Catalog /Pages 2 0 R >>");
  object(2, `<< /Type /Pages /Kids [${pages.map((_, i) => `${first + i * 2} 0 R`).join(" ")}] /Count ${pages.length} >>`);
  object(3, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>");
  object(4, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>");
  if (pages.some((page) => page.image)) {
    offsets[5] = length;
    add(`5 0 obj\n<< /Type /XObject /Subtype /Image /Width ${map.pixelWidth || Math.round(map.width)} /Height ${map.pixelHeight || Math.round(map.height)} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${map.jpeg.length} >>\nstream\n`);
    add(map.jpeg);
    add("\nendstream\nendobj\n");
  } else {
    object(5, "null");
  }
  pages.forEach((page, i) => {
    const content = page.ops.join("\n");
    const resources = `<< /Font << /F1 3 0 R /F2 4 0 R >>${page.image ? " /XObject << /Im1 5 0 R >>" : ""} >>`;
    object(first + i * 2, `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${page.size[0]} ${page.size[1]}] /Resources ${resources} /Contents ${first + i * 2 + 1} 0 R >>`);
    object(first + i * 2 + 1, `<< /Length ${content.length} >>\nstream\n${content}\nendstream`);
  });
  const xref = length;
  const count = first + pages.length * 2;
  let table = `xref\n0 ${count}\n0000000000 65535 f \n`;
  for (let n = 1; n < count; n += 1) table += `${String(offsets[n]).padStart(10, "0")} 00000 n \n`;
  add(`${table}trailer\n<< /Size ${count} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`);
  const out = new Uint8Array(length);
  let at = 0;
  chunks.forEach((bytes) => {
    out.set(bytes, at);
    at += bytes.length;
  });
  return out;
}

/** The notes as OPML 2.0, for outliners such as Workflowy, OmniOutliner or Logseq. */
export function outlineOpml(ideas, title) {
  const walk = (nodes, depth) =>
    nodes
      .map(({ idea, children }) => {
        const pad = "  ".repeat(depth + 2);
        const note = idea.description ? ` _note="${xmlText(idea.description)}"` : "";
        const attrs = `text="${xmlText(oneLine(idea.text))}"${note}`;
        return children.length
          ? `${pad}<outline ${attrs}>\n${walk(children, depth + 1)}\n${pad}</outline>`
          : `${pad}<outline ${attrs}/>`;
      })
      .join("\n");
  const body = walk(outlineTree(ideas), 0);
  return `<?xml version="1.0" encoding="UTF-8"?>\n<opml version="2.0">\n  <head><title>${xmlText(oneLine(title))}</title></head>\n  <body>\n${body}\n  </body>\n</opml>\n`;
}

/** The notes as a FreeMind map (.mm), which Freeplane, XMind and MindManager open. */
export function outlineFreemind(ideas, title) {
  const walk = (nodes, depth) =>
    nodes
      .map(({ idea, children }) => {
        const pad = "  ".repeat(depth + 1);
        const note = idea.description
          ? `\n${pad}  <richcontent TYPE="NOTE"><html><head/><body><p>${xmlText(idea.description)}</p></body></html></richcontent>`
          : "";
        const inner = `${note}${children.length ? `\n${walk(children, depth + 1)}` : ""}`;
        return inner
          ? `${pad}<node TEXT="${xmlText(oneLine(idea.text))}">${inner}\n${pad}</node>`
          : `${pad}<node TEXT="${xmlText(oneLine(idea.text))}"/>`;
      })
      .join("\n");
  const body = walk(outlineTree(ideas), 1);
  return `<map version="1.0.1">\n  <node TEXT="${xmlText(oneLine(title))}">\n${body}\n  </node>\n</map>\n`;
}

/** Return the label of a numbering style for chips and menus. */
export function numberingLabel(style) {
  if (style === "decimal") return t("label_1_1_1_1_2");
  if (style === "alpha") return t("a_b_c");
  if (style === "roman") return t("i_ii_iii");
  return t("none");
}

export function nextProgress(percent) {
  const steps = [0, 25, 50, 75, 100];
  const index = steps.indexOf(Number(percent) || 0);
  return steps[(index + 1) % steps.length];
}

/** Return a small ring that fills up with the progress of an idea, or nothing. */
export function progressBadge(idea, { always = false } = {}) {
  const progress = ideaProgress(idea);
  if (!progress && !always) return "";
  const percent = progress ? progress.percent : 0;
  const circumference = 2 * Math.PI * 6;
  const filled = (circumference * percent) / 100;
  const label = progress && progress.auto ? `${progress.done}/${progress.total}` : `${percent} %`;
  const title = progress && progress.auto
    ? t("done_of_total_subtasks_done_percent_complete", { done: progress.done, total: progress.total, percent })
    : t("progress_percent_tap_for_the_next_step", { percent });
  return `<span class="progress-badge${percent >= 100 ? " progress-full" : ""}${progress && progress.auto ? " progress-auto" : ""}" data-id="${escapeHtml(idea.id)}" title="${title}">`
    + `<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><circle cx="8" cy="8" r="6" class="progress-track"/>`
    + `<circle cx="8" cy="8" r="6" class="progress-fill" stroke-dasharray="${filled.toFixed(2)} ${circumference.toFixed(2)}" transform="rotate(-90 8 8)"/></svg>`
    + `<span>${label}</span></span>`;
}

const ATTACHMENT_URL = "/api/brainstorm/attachments";
const ATTACHMENT_ACCEPT = "image/*,.pdf,.txt,.log,.md,.csv,.json,.yaml,.yml,.zip";
const signedUrls = new Map();

/** Return a signed address, so an image tag can load a file without a token. */
/** Return the first picture among the files of a note, shown on the map. */
export function coverAttachment(idea) {
  const files = (idea && idea.attachments) || [];
  return files.find((a) => String(a.type || "").startsWith("image/") && a.type !== "image/heic") || null;
}

/** Return a short-lived address of an attachment that an image or a tab can open. */
export async function attachmentUrl(hass, ideaId, attachmentId) {
  return signedAttachmentUrl(hass, ideaId, attachmentId);
}

async function signedAttachmentUrl(hass, ideaId, attachmentId) {
  const path = `${ATTACHMENT_URL}/${encodeURIComponent(ideaId)}/${encodeURIComponent(attachmentId)}`;
  const cached = signedUrls.get(path);
  if (cached && cached.until > Date.now()) return cached.url;
  const result = await hass.callWS({ type: "auth/sign_path", path, expires: 3600 });
  signedUrls.set(path, { url: result.path, until: Date.now() + 50 * 60 * 1000 });
  return result.path;
}

async function attachmentRequest(hass, path, init) {
  const response = await hass.fetchWithAuth(path, init);
  let body = {};
  try {
    body = await response.json();
  } catch (_err) {
    body = {};
  }
  if (!response.ok) {
    throw new Error(body.message || t("the_attachment_could_not_be_saved_status", { status: response.status }));
  }
  return body;
}

function formatSize(bytes) {
  if (bytes >= 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1).replace(".", code() === "de" ? "," : ".")} MB`;
  return `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

/** Return the 🔧 badge of an idea someone is working on, or nothing. */
export function inProgressBadge(idea) {
  const mark = idea && idea.in_progress;
  if (!mark) return "";
  const since = mark.since ? new Date(mark.since) : null;
  const when = since && !Number.isNaN(since.getTime())
    ? since.toLocaleString(dateLocale(), { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" })
    : "";
  const name = mark.name ? escapeHtml(mark.name) : "";
  const title = name ? t("name_has_been_working_on_it_since_time", { name, time: when }) : t("in_progress_since_time", { time: when });
  return `<span class="in-progress-badge" title="${title}">🔧 ${t("in_progress")}${name ? ` · ${name}` : ""}</span>`;
}

/** Return the ⛔ badge of a note that waits for other open notes, or nothing. */
export function blockedBadge(idea) {
  const waits = (idea && idea.blocked_by) || [];
  if (!waits.length) return "";
  const names = waits.map((w) => escapeHtml(w.text || "")).join(", ");
  return `<span class="blocked-badge" title="${t("waiting_for_names", { names })}">⛔ ${t("waiting")}${waits.length > 1 ? ` · ${waits.length}` : ""}</span>`;
}

// Operating levels: beginners see the basics, pros see everything. Hiding
// never deletes anything, it only takes the controls out of sight.
export const LEVELS = ["beginner", "normal", "pro"];

/** Return the level of a card: its own option first, then the setting of the integration. */
export function uiLevel(config, sensor) {
  const own = config && config.level;
  if (LEVELS.includes(own)) return own;
  const shared = sensor && sensor.attributes && sensor.attributes.ui_level;
  // Installations from before the levels keep seeing everything
  return LEVELS.includes(shared) ? shared : "pro";
}

/** Return whether a level shows what needs at least the given level. */
export function levelAllows(level, needed) {
  const have = LEVELS.indexOf(level);
  return (have < 0 ? LEVELS.length - 1 : have) >= LEVELS.indexOf(needed);
}

/** Return the label of a level. */
export function levelLabel(level) {
  return { beginner: t("beginner"), normal: t("normal"), pro: t("pro") }[level] || t("as_in_the_settings");
}

/** CSS that hides what needs a higher level; the card sets data-level on itself. */
export const LEVEL_CSS = `
  .lvl { display: contents; }
  :host([data-level="beginner"]) [data-lvl="normal"],
  :host([data-level="beginner"]) [data-lvl="pro"],
  :host([data-level="normal"]) [data-lvl="pro"] { display: none !important; }
  .lvl-more { width: 100%; min-height: 44px; margin: 8px 0 4px; }
`;

/**
 * Add a "More fields" button to a dialog with hidden fields. It shows them all,
 * so values set at a higher level stay editable.
 */
export function addMoreFields(body, level, className) {
  const hidden = [...body.querySelectorAll("[data-lvl]")].filter((el) => !levelAllows(level, el.dataset.lvl));
  if (!hidden.length) return null;
  const footer = body.querySelector(".action-dialog-footer, .dialog-footer");
  const button = document.createElement("button");
  button.type = "button";
  button.className = `${className} lvl-more`;
  button.textContent = t("more_fields");
  button.addEventListener("click", () => {
    body.querySelectorAll("[data-lvl]").forEach((el) => el.removeAttribute("data-lvl"));
    button.remove();
  });
  if (footer) footer.before(button);
  else body.append(button);
  return button;
}

// Boards: Kanban by state, a timeline by due date, the Eisenhower matrix
export const BOARDS = ["kanban", "timeline", "matrix"];

function startOfDay(date, plusDays = 0) {
  const day = new Date(date);
  day.setHours(0, 0, 0, 0);
  day.setDate(day.getDate() + plusDays);
  return day;
}

function dueDate(idea) {
  const due = idea && idea.due ? new Date(idea.due) : null;
  return due && !Number.isNaN(due.getTime()) ? due : null;
}

function isImportant(idea) {
  return ["urgent", "high"].includes(String((idea && idea.priority) || "medium").toLowerCase());
}

// Urgent is the 🔥 priority or a due date within the next three days
function isUrgent(idea, now) {
  if (String((idea && idea.priority) || "").toLowerCase() === "urgent") return true;
  const due = dueDate(idea);
  return Boolean(due && due < startOfDay(now, 3));
}

function boardColumnKeys(kind) {
  if (kind === "timeline") return ["overdue", "today", "tomorrow", "week", "later", "none"];
  if (kind === "matrix") return ["do", "plan", "delegate", "drop"];
  return ["open", "doing", "waiting", "done"];
}

export function boardColumnLabel(kind, key) {
  const labels = {
    open: t("open_with_icon"),
    doing: t("in_progress_with_icon"),
    waiting: t("waiting_with_icon"),
    done: t("done_with_icon"),
    overdue: t("overdue_with_icon"),
    today: t("today"),
    tomorrow: t("tomorrow"),
    week: t("this_week"),
    later: t("later"),
    none: t("no_date"),
    do: t("do_now"),
    plan: t("schedule"),
    delegate: t("delegate"),
    drop: t("later_or_never"),
  };
  return labels[key] || key;
}

/** Return the column of a note on a board. */
export function boardColumnOf(kind, idea, now = new Date()) {
  if (kind === "timeline") {
    const due = dueDate(idea);
    if (!due) return "none";
    if (due < now) return "overdue";
    if (due < startOfDay(now, 1)) return "today";
    if (due < startOfDay(now, 2)) return "tomorrow";
    if (due < startOfDay(now, 7)) return "week";
    return "later";
  }
  if (kind === "matrix") {
    const important = isImportant(idea);
    const urgent = isUrgent(idea, now);
    if (important && urgent) return "do";
    if (important) return "plan";
    if (urgent) return "delegate";
    return "drop";
  }
  if (idea.status === "completed") return "done";
  if (idea.blocked_by && idea.blocked_by.length) return "waiting";
  return idea.in_progress ? "doing" : "open";
}

/** Return the columns of a board, each with the ids of its notes in their order. */
export function boardColumns(kind, ideas, now = new Date()) {
  const columns = boardColumnKeys(kind).map((key) => ({ key, label: boardColumnLabel(kind, key), ids: [] }));
  const byKey = new Map(columns.map((column) => [column.key, column]));
  ideas.forEach((idea) => {
    const column = byKey.get(boardColumnOf(kind, idea, now));
    if (column) column.ids.push(idea.id);
  });
  return columns;
}

// A due date on the given day, at the time the note had or at 09:00
function dueOn(idea, day) {
  const old = dueDate(idea);
  const due = new Date(day);
  if (old) due.setHours(old.getHours(), old.getMinutes(), 0, 0);
  else due.setHours(9, 0, 0, 0);
  return due.toISOString();
}

/**
 * Return what update_idea needs so a note dropped on a column belongs there,
 * {} when it already does, or null when that column cannot be reached by hand.
 */
export function boardDrop(kind, key, idea, now = new Date()) {
  if (boardColumnOf(kind, idea, now) === key) return {};
  if (kind === "kanban") {
    if (key === "done") return { status: "completed" };
    if (key === "doing") return { in_progress: true };
    if (key === "open") return { in_progress: false };
    return null;
  }
  if (kind === "timeline") {
    const days = { today: 0, tomorrow: 1, week: 3, later: 14 };
    if (key === "none") return { due: null };
    if (key in days) return { due: dueOn(idea, startOfDay(now, days[key])) };
    return null;
  }
  if (kind === "matrix") {
    // Importance is the priority, urgency the 🔥 priority or a near due date
    const change = {};
    const priority = String(idea.priority || "medium").toLowerCase();
    const wanted = { do: "urgent", plan: "high" }[key];
    if (wanted && priority !== wanted) change.priority = wanted;
    if (!wanted && isImportant(idea)) change.priority = "medium";
    const after = { ...idea, ...change };
    if (key === "delegate" && !isUrgent(after, now)) change.due = dueOn(idea, startOfDay(now, 1));
    // A note due within three days stays urgent, its date is not moved here
    if ((key === "plan" || key === "drop") && isUrgent(after, now)) return null;
    return change;
  }
  return null;
}

/**
 * Fit the notes and the visible part of the map into a minimap of w × h.
 * rects and view are boxes {x, y, w, h} in map coordinates. Returns the scale
 * and offset that turn a map point into a minimap point.
 */
export function minimapFrame(rects, view, w, h, pad = 6) {
  let minX = view.x;
  let minY = view.y;
  let maxX = view.x + view.w;
  let maxY = view.y + view.h;
  rects.forEach((r) => {
    minX = Math.min(minX, r.x);
    minY = Math.min(minY, r.y);
    maxX = Math.max(maxX, r.x + r.w);
    maxY = Math.max(maxY, r.y + r.h);
  });
  const spanX = Math.max(1, maxX - minX);
  const spanY = Math.max(1, maxY - minY);
  const innerW = Math.max(1, w - pad * 2);
  const innerH = Math.max(1, h - pad * 2);
  const scale = Math.min(innerW / spanX, innerH / spanY);
  return {
    scale,
    ox: pad + (innerW - spanX * scale) / 2 - minX * scale,
    oy: pad + (innerH - spanY * scale) / 2 - minY * scale,
  };
}

/** Turn a point on the minimap back into map coordinates. */
export function minimapToMap(frame, x, y) {
  return { x: (x - frame.ox) / frame.scale, y: (y - frame.oy) / frame.scale };
}

/**
 * Return the content templates: ready branches for common kinds of thinking,
 * each as a Markdown outline that import_outline understands.
 */
export function contentTemplates() {
  const outline = (title, items) => {
    const lines = [`# ${title}`];
    items.forEach((item) => {
      const [text, subs] = Array.isArray(item) ? item : [item, []];
      lines.push(`- ${text}`);
      subs.forEach((sub) => lines.push(`  - ${sub}`));
    });
    return `${lines.join("\n")}\n`;
  };
  return [
    { key: "swot", icon: "🧭", name: t("swot_analysis"), outline: outline(t("swot_analysis"), [t("strengths"), t("weaknesses"), t("opportunities"), t("threats")]) },
    { key: "procon", icon: "⚖️", name: t("pros_and_cons"), outline: outline(t("decision"), [t("pro_argument"), t("con"), t("open_questions"), t("result")]) },
    {
      key: "project",
      icon: "🚀",
      name: t("project_plan"),
      outline: outline(t("project"), [
        t("goal"),
        [t("tasks"), [t("planning"), t("doing"), t("testing")]],
        t("dates"),
        t("budget"),
        t("threats"),
        t("open_questions"),
      ]),
    },
    {
      key: "week",
      icon: "🗓️",
      name: t("week_plan"),
      outline: outline(t("week"), [t("monday"), t("tuesday"), t("wednesday"), t("thursday"), t("friday"), t("weekend")]),
    },
    {
      key: "party",
      icon: "🎉",
      name: t("plan_a_party"),
      outline: outline(t("party"), [t("guests"), t("food_and_drinks"), t("shopping"), t("decoration"), t("music"), t("party_schedule")]),
    },
    {
      key: "trip",
      icon: "🧳",
      name: t("plan_a_trip"),
      outline: outline(t("trip"), [t("getting_there"), t("accommodation"), [t("packing_list"), [t("clothes"), t("documents"), t("gadgets")]], t("trips"), t("budget")]),
    },
    {
      key: "retro",
      icon: "🔁",
      name: t("retrospective"),
      outline: outline(t("retrospective"), [t("what_went_well"), t("what_went_badly"), t("what_we_change")]),
    },
    {
      key: "room",
      icon: "🏠",
      name: t("renovate_a_room"),
      outline: outline(t("renovation"), [t("measure"), t("material"), t("tools"), t("tradespeople"), t("order_of_work"), t("budget")]),
    },
  ];
}

/** Return the 📎 badge of an idea with files, or nothing. */
export function attachmentBadge(idea) {
  const count = (idea && idea.attachments && idea.attachments.length) || 0;
  if (!count) return "";
  return `<span class="attachment-badge" data-id="${escapeHtml(idea.id)}" title="${t("show_attachments")}">📎 ${count}</span>`;
}

/**
 * Show the files of an idea in a container, with adding and removing for people
 * who may edit it. Images can also be pasted or dropped onto `dropTarget`.
 */
export function renderAttachments(container, { hass, idea, canEdit, dropTarget, onChange }) {
  let attachments = [...((idea && idea.attachments) || [])];
  let busy = false;

  const draw = () => {
    container.innerHTML = `
      <style>
        .bs-att { display: flex; flex-direction: column; gap: 8px; }
        .bs-att-grid { display: flex; flex-wrap: wrap; gap: 8px; }
        .bs-att-item { position: relative; width: 84px; height: 84px; border-radius: 10px; overflow: hidden;
          border: 1px solid var(--divider-color, rgba(127,127,127,0.3)); background: var(--secondary-background-color, rgba(127,127,127,0.1));
          display: flex; align-items: center; justify-content: center; cursor: pointer; }
        .bs-att-item img { width: 100%; height: 100%; object-fit: cover; }
        .bs-att-file { display: flex; flex-direction: column; align-items: center; gap: 2px; padding: 4px; text-align: center;
          font-size: 0.68rem; line-height: 1.2; color: var(--primary-text-color); word-break: break-all; }
        .bs-att-file span:first-child { font-size: 1.5rem; }
        .bs-att-del { position: absolute; top: 2px; right: 2px; width: 26px; height: 26px; border-radius: 50%; border: none;
          background: rgba(0,0,0,0.6); color: #fff; font-size: 0.8rem; cursor: pointer; display: flex; align-items: center; justify-content: center; }
        .bs-att-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
        .bs-att-add { min-height: 40px; padding: 0 14px; border-radius: 10px; cursor: pointer; font: inherit;
          border: 1px dashed var(--primary-color, #03a9f4); background: transparent; color: var(--primary-color, #03a9f4); }
        .bs-att-add:disabled { opacity: 0.5; cursor: progress; }
        .bs-att-hint { font-size: 0.75rem; color: var(--secondary-text-color); }
        .bs-att-error { font-size: 0.8rem; color: var(--error-color, #db4437); }
        .bs-att-empty { font-size: 0.8rem; color: var(--secondary-text-color); }
      </style>
      <div class="bs-att">
        ${attachments.length ? `<div class="bs-att-grid">${attachments.map((a) => `
          <div class="bs-att-item" data-att="${escapeHtml(a.id)}" title="${escapeHtml(a.name)} · ${formatSize(a.size || 0)}">
            ${String(a.type || "").startsWith("image/") && a.type !== "image/heic"
              ? `<img alt="${escapeHtml(a.name)}" data-img="${escapeHtml(a.id)}">`
              : `<div class="bs-att-file"><span>${a.type === "application/pdf" ? "📕" : a.type === "application/zip" ? "🗜️" : "📄"}</span><span>${escapeHtml(a.name.length > 24 ? `${a.name.slice(0, 21)}…` : a.name)}</span></div>`}
            ${canEdit ? `<button class="bs-att-del" data-del="${escapeHtml(a.id)}" title="${t("delete_attachment")}" aria-label="${t("delete_attachment")}">✕</button>` : ""}
          </div>`).join("")}</div>` : canEdit ? "" : `<div class="bs-att-empty">${t("no_attachments")}</div>`}
        ${canEdit ? `
          <div class="bs-att-actions">
            <button type="button" class="bs-att-add" ${busy ? "disabled" : ""}>${busy ? t("uploading") : t("attach_file")}</button>
            <span class="bs-att-hint">${t("images_can_also_be_pasted_or_dropped_attachments")}</span>
            <input type="file" multiple accept="${ATTACHMENT_ACCEPT}" style="display: none;">
          </div>` : ""}
        <div class="bs-att-error" style="display: none;"></div>
      </div>`;

    container.querySelectorAll("img[data-img]").forEach(async (img) => {
      try {
        img.src = await signedAttachmentUrl(hass, idea.id, img.dataset.img);
      } catch (err) {
        console.error("[Brainstorm] Could not load attachment", err);
      }
    });
    container.querySelectorAll(".bs-att-item").forEach((el) => {
      el.addEventListener("click", async (e) => {
        if (e.target.closest(".bs-att-del")) return;
        // Open the window first, so pop-up blockers see the tap
        const win = window.open("", "_blank");
        try {
          const url = await signedAttachmentUrl(hass, idea.id, el.dataset.att);
          if (win) win.location.href = url;
          else window.location.href = url;
        } catch (err) {
          if (win) win.close();
          showError(err.message);
        }
      });
    });
    container.querySelectorAll(".bs-att-del").forEach((btn) => {
      btn.addEventListener("click", async (e) => {
        e.stopPropagation();
        const att = attachments.find((a) => a.id === btn.dataset.del);
        if (!att || !window.confirm(t("delete_name", { name: att.name }))) return;
        try {
          const body = await attachmentRequest(hass, `${ATTACHMENT_URL}/${encodeURIComponent(idea.id)}/${encodeURIComponent(att.id)}`, { method: "DELETE" });
          attachments = body.attachments || [];
          draw();
          if (onChange) onChange(attachments);
        } catch (err) {
          showError(err.message);
        }
      });
    });
    const input = container.querySelector('input[type="file"]');
    const addBtn = container.querySelector(".bs-att-add");
    if (input && addBtn) {
      addBtn.addEventListener("click", () => input.click());
      input.addEventListener("change", () => upload([...input.files]));
    }
  };

  const showError = (message) => {
    const el = container.querySelector(".bs-att-error");
    if (!el) return;
    el.textContent = `⚠️ ${message}`;
    el.style.display = "block";
  };

  const upload = async (files) => {
    if (!canEdit || busy || !files.length) return;
    const form = new FormData();
    files.forEach((file, idx) => {
      // Pasted screenshots are all called image.png
      const name = file.name && file.name !== "image.png"
        ? file.name
        : `Screenshot ${new Date().toISOString().slice(0, 19).replace("T", " ").replace(/:/g, "-")}${idx ? `-${idx + 1}` : ""}.png`;
      form.append("file", file, name);
    });
    busy = true;
    draw();
    try {
      const body = await attachmentRequest(hass, `${ATTACHMENT_URL}/${encodeURIComponent(idea.id)}`, { method: "POST", body: form });
      attachments = body.attachments || attachments;
      busy = false;
      draw();
      if (onChange) onChange(attachments);
    } catch (err) {
      busy = false;
      draw();
      showError(err.message);
    }
  };

  if (dropTarget) {
    // The dialog body is reused, so the listeners of the last idea must go
    if (dropTarget._bsAttachments) dropTarget._bsAttachments.abort();
    dropTarget._bsAttachments = null;
  }
  if (canEdit && dropTarget) {
    const controller = new AbortController();
    dropTarget._bsAttachments = controller;
    const { signal } = controller;
    dropTarget.addEventListener("paste", (e) => {
      const files = [...((e.clipboardData && e.clipboardData.files) || [])];
      if (!files.length) return;
      e.preventDefault();
      upload(files);
    }, { signal });
    dropTarget.addEventListener("dragover", (e) => {
      if (e.dataTransfer && [...e.dataTransfer.types].includes("Files")) e.preventDefault();
    }, { signal });
    dropTarget.addEventListener("drop", (e) => {
      const files = [...((e.dataTransfer && e.dataTransfer.files) || [])];
      if (!files.length) return;
      e.preventDefault();
      upload(files);
    }, { signal });
  }

  draw();
}

// How much a note shows on the map: everything, only its title, or one of
// the two depending on the zoom. Compact notes keep the map readable when
// it is zoomed out or full; a tap opens a single note.
export const NODE_DETAIL_MODES = ["auto", "compact", "normal"];
export const NODE_DETAIL_ZOOM = 0.75;

/** Return a known way of showing notes, automatic when unknown. */
export function nodeDetailMode(value) {
  return NODE_DETAIL_MODES.includes(value) ? value : "auto";
}

/** Tell whether notes are shown compact in this mode at this zoom. */
export function nodeDetailCompact(mode, scale) {
  const known = nodeDetailMode(mode);
  if (known === "compact") return true;
  if (known === "normal") return false;
  return Number(scale) < NODE_DETAIL_ZOOM;
}

/** Return the next mode of the button: automatic, compact, normal. */
export function nextNodeDetail(mode) {
  const index = NODE_DETAIL_MODES.indexOf(nodeDetailMode(mode));
  return NODE_DETAIL_MODES[(index + 1) % NODE_DETAIL_MODES.length];
}

/** Return the icon and the hint of the button for a mode. */
export function nodeDetailButton(mode) {
  const known = nodeDetailMode(mode);
  if (known === "compact") return { icon: "▭", title: t("notes_compact_titles_only_tap_for_normal") };
  if (known === "normal") return { icon: "▤", title: t("notes_with_all_details_tap_for_automatic") };
  return { icon: "◐", title: t("notes_automatic_by_zoom_tap_for_compact") };
}

/** Return the one status a compact note shows as a dot. */
export function nodeStatus(idea, now = Date.now()) {
  if (!idea) return { key: "normal", label: "" };
  if (idea.blocked_by && idea.blocked_by.length) return { key: "blocked", label: t("waiting") };
  const due = idea.due ? new Date(idea.due).getTime() : NaN;
  if (!Number.isNaN(due) && due < now) return { key: "overdue", label: t("overdue_status") };
  if (idea.in_progress) return { key: "working", label: t("in_progress") };
  const prio = String(idea.priority || "medium").toLowerCase();
  if (prio === "urgent") return { key: "urgent", label: t("urgent") };
  if (prio === "high") return { key: "high", label: t("high") };
  return { key: "normal", label: "" };
}

/** Return the status dot and the number of subtasks of a compact note. */
export function compactNodeInfo(idea, childCount, now = Date.now()) {
  const status = nodeStatus(idea, now);
  const dot = `<span class="node-dot dot-${status.key}"${status.label ? ` title="${escapeHtml(status.label)}"` : ""}></span>`;
  const kids = childCount > 0
    ? `<span class="node-kids" title="${escapeHtml(t("count_subtasks", { count: childCount }))}">${childCount}</span>`
    : "";
  return `<span class="cloud-compact">${dot}${kids}</span>`;
}

/**
 * Return the hint for notes that waited only for the notes just done, or
 * nothing. The ideas are those from before, with their blocked_by lists.
 */
export function unblockedText(ideas, doneIds) {
  const done = new Set(doneIds || []);
  const free = (ideas || []).filter((idea) => {
    const waits = idea.blocked_by || [];
    return idea.status === "active" && !done.has(idea.id) && waits.length > 0 && waits.every((w) => done.has(w.id));
  });
  if (!free.length) return "";
  if (free.length === 1) return t("text_can_start_now", { text: free[0].text || "" });
  return t("count_notes_can_start_now", { count: free.length });
}

// Tabs set in the card configuration: the same for everybody, not editable
// on the map. Each needs a name and a category ("all" for all lists).
export const CONFIG_TAB_PREFIX = "__cfg_";

/** Return the tabs of the card option tabs: in a known shape, broken ones left out. */
export function configTabs(list) {
  if (!Array.isArray(list)) return [];
  return list
    .map((raw, index) => {
      if (!raw || typeof raw !== "object") return null;
      const name = String(raw.name || "").replace(/\s+/g, " ").trim().slice(0, 40);
      const category = String(raw.category || "").trim();
      if (!name || !category) return null;
      return {
        id: `${CONFIG_TAB_PREFIX}${index}`,
        name,
        icon: String(raw.icon || "").slice(0, 8),
        category,
        focus: raw.focus ? String(raw.focus) : null,
        layout: raw.layout ? String(raw.layout) : null,
        detail: NODE_DETAIL_MODES.includes(raw.detail) ? raw.detail : null,
        filter: {},
        view: null,
        fixed: true,
        virtual: true,
      };
    })
    .filter(Boolean)
    .slice(0, 20);
}

/** Return the number of open notes a tab shows: its list, its branch. */
export function tabCount(tab, ideas) {
  if (!tab) return 0;
  const open = (ideas || []).filter((idea) => idea.status === "active" && (tab.category === "all" || idea.category === tab.category));
  if (!tab.focus) return open.length;
  const below = new Map();
  open.forEach((idea) => {
    if (!idea.parent_id) return;
    if (!below.has(idea.parent_id)) below.set(idea.parent_id, []);
    below.get(idea.parent_id).push(idea.id);
  });
  const seen = new Set();
  const todo = open.some((idea) => idea.id === tab.focus) ? [tab.focus] : [];
  while (todo.length) {
    const id = todo.shift();
    if (seen.has(id)) continue;
    seen.add(id);
    todo.push(...(below.get(id) || []));
  }
  return seen.size;
}

/** Return the counts of all tabs by their id. */
export function tabCounts(tabs, ideas) {
  const counts = {};
  (tabs || []).forEach((tab) => {
    if (tab) counts[tab.id] = tabCount(tab, ideas);
  });
  return counts;
}
