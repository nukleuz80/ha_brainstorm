🏠 [Home](Home) · 🇩🇪 [Deutsche Version](Listenkarte)

## List View (`brainstorm-card`)
```yaml
type: custom:brainstorm-card
title: Brainstorm Hub
sensor: sensor.brainstorm_ideen_ubersicht
color_mode: multicolor
hide_empty_categories: true
show_quick_input: true
show_categories: true
```

## Your Own Sidebar Dashboard

Brainstorm also works as its own entry in the Home Assistant sidebar, for example under the path `/brainstorm-hub`, with three views: the mindmap above the list, the mindmap as a full-screen panel, and the list alone for fast typing and touch input.

`sensor.brainstorm_ideen_ubersicht` is the fixed entity ID in every language, so cards and automations keep working.

## ✨ Features at a glance

- 🎯 **Intelligent Priority Management & Visual Urgency Levels:**
  - **4 Priority Levels:** `low` (🟢 Low), `medium` (🟡 Medium / Default), `high` (🔴 High), and `urgent` (🔥 Urgent).
  - **Natural Language Urgency Detection:** Recognizes priority words in spoken or typed notes (e.g. *“Urgent garden: repair lawnmower”*, *“Priority 1…”*) and the tags *“!urgent”*, *“!high”* and *“!low”*, cleans the text, and sets the priority automatically.
  - **1-Click Priority Cycling:** Cycle priorities directly (`Medium` ➔ `High` ➔ `Urgent` ➔ `Low`) by clicking the priority badge in either the list or mindmap view.
  - **Visual Mindmap Pulse Effects:** Urgent idea nodes pulse with an animated flame effect (`cloud-urgent`), while high-priority notes glow with a warm highlight.
- **Sort list:** Show notes by priority (urgent first), oldest first, or newest first. Subtasks stay with their parent. The card remembers your choice in this browser when you reload the dashboard. Switch to *Manual* to return to the saved order and use drag and drop.
- **Intuitive Reordering:** Reorder items in the list view smoothly via drag handle (`⠿`). Order is preserved persistently via `brainstorm.reorder_ideas`.
- **Drag & Drop Subtasks:** Drag a note onto another note to instantly nest it as a subtask.
- **New subtask with 🌿:** 🌿 on a main task, or in its long-press menu, adds a subtask right under it, in the same category (v1.6.29).
- **Attachments (v1.7.9):** 📎 in the edit dialog of both cards attaches screenshots, photos, PDFs, logs and other files to a note, up to 10 MB each and 20 per note. On a computer, paste a screenshot with Ctrl+V or drop files onto the dialog; on a phone the button offers the camera and the gallery. The list shows 📎 and the number; a tap shows the files, images as thumbnails, and opens them. Attachments of a note that is done (or archived) are deleted after 30 days, and reopening it keeps them. The files live in `/config/brainstorm_attachments/` and are only served to people who may see the note. Allowed: images, PDF, TXT/LOG/MD, CSV, JSON, YAML, ZIP.
- **Delete done entries (v1.7.13):** Settings › Delete done entries deletes done (ticked off or archived) entries after a number of days by themselves, checked every six hours, and has a switch to delete all of them right away. Their attachments go with them. Off (0 days) by default. Action: `brainstorm.delete_done`.
- **Title and description (v1.7.8):** ✎ edits the title and, below it, an optional description for details, links or notes. The list shows up to three lines of it under the title; tapping it shows the rest. The mind map's edit dialog has it too, and the to-do lists of Home Assistant show and edit it as the item's description. Actions: `description` in `brainstorm.add_idea` and `brainstorm.update_idea` (empty removes it).
- **☀️ My day (v1.12.2):** Pick notes for today on purpose: *My day* in the edit dialog of both cards (🌅 morning, ☀️ during the day, 🌙 evening) or *Pick for today* in the long-press menu. The pick counts only today and runs out at midnight by itself. The *☀️ My day* button above the list shows only these notes, morning first, evening last, parents in grey for context; the mind map has the filter *☀️ My day*. The daily briefing names the plan first, by part of the day, then what is due. Action: `my_day` in `brainstorm.update_idea`.
- **💤 Put off (v1.29.0):** What is due later leaves the list until a day: *Put off* in the menu (next week, next month, until spring or pick a day) or *💤 Put off until* in the edit dialog of both cards. Notes put off do not count, are not read out and stay out of the to-do lists. At the bottom of the list *💤 N put off* unfolds them pale with their day, and search still finds them; the mind map keeps them pale with 💤. On their day the note is back at the top of its list and the event `brainstorm_idea_woke` fires. *Bring back now* or ticking it off ends it early. Spoken, say *"from March"*, see [Voice Control](Voice-Control#putting-off). Action: `snoozed_until` in `brainstorm.update_idea`.

- **🤖 Send to session (2.0):** *Send to session* in the menu of a note hands it to the Claude session of the AI Sessions panel whose backlog category is the note's category, marks it *in progress* and asks the session to tick it off when done. It sends the current text, and the entry is greyed out without a linked session. *This needs the AI Sessions panel, a private add-on project that is not published, so for most installations the entry stays greyed out and can be ignored.*

- **📅 Create plan (2.0):** With AI subtasks turned on, *Create plan* in the menu of a main note lets the AI split it into 3–8 subtasks with dates, spread over the next 4 weeks (not in the past). A preview lets you untick or change steps; only after you confirm are the subtasks created. Action: `brainstorm.make_plan` (`idea_id`, optional `start`, `end` or `weeks`) returns the preview only.
- **📋 Your templates (v1.30.0):** What you need again and again, such as a packing list, a BBQ or *flat before the holiday*, you save once with all its subtasks: *Save as template* in the menu of the note, in the mind map at the bottom of the edit dialog. *📋 Templates* above the list (📋 at the top of the mind map) shows all templates; *Create* makes a fresh copy in the chosen category, everything open and in the same order, 🗑 deletes the template. The same name replaces the old template. With privacy, everyone sees only their own templates (🔒). Spoken: *"create packing list holiday"*, see [Voice Control](Voice-Control#templates). Actions: `brainstorm.save_template`, `create_from_template`, `delete_template`.
- **📊 Statistics (v1.13.20):** the *📊* button in the card header (before 2.0 *📊 Statistics* above the list) shows done and new notes per week as bars (4 to 52 weeks), plus open and overdue, the lead time (median and average from *added* to *done*), who ticked off what and the categories with done/open. Within a category you can switch to *Only this category*. Since v1.13.20 Brainstorm remembers who ticks off a note (the Home Assistant user; with ChoreOps the person who did the chore). Older notes and those ticked off by voice or automations are listed as *unknown*. With privacy only what you may see counts. WebSocket: `brainstorm/statistics` (`weeks`, `category`). Since v1.25.0 admins also see **🔌 Intercepted device commands** there: sentences the Alexa skill took for a switch command and did not store, with time and Echo (the last 50). 📝 saves one as a note after all, ✕ removes it (WebSocket `brainstorm/intercepted` with `entry_id` and `keep`).
- **⏱️ Time tracking and timeline (v1.13.23):** in the menu of a note (long press) *⏱️ Start stopwatch* starts measuring, *⏹️ Stop stopwatch* ends it. Each person runs one stopwatch; starting one on another note stops the first, and ticking off or archiving stops it too. Notes with tracked time carry **⏱️ 1 h 20 min**, a running one also *running* (on the mind map too). The 📊 Statistics show the tracked time in the period, as a sum per category and the ten notes with the most time. Below it the **📊 Timeline** is a Gantt chart: one bar per note with a due date or tracked time, from the first work (else from when it was added) to the due date or when it was ticked off; green done, red overdue, the orange line is today. A forgotten stopwatch counts 12 hours at most. Service: `brainstorm.track_time`.
- **🛒 Send to Bring! (v1.13.4):** With Bring switched on, the ⋯ menu of an open note outside the Bring category offers *🛒 Send to Bring!*: choose the list and send the note itself or a choice of its open subtasks as items. What is already open there is not added twice; the note shows *🛒 1/3* until everything is bought.
- **🏅 ChoreOps (v1.13.1):** With the [ChoreOps](https://github.com/ccpk1/choreops) integration installed, the ⋯ menu of an open note offers *🏅 Hand over to ChoreOps*: pick the person (the note's assignee is preselected) and the points (5, 10, 20, 50 or any), done. Brainstorm creates a one-time ChoreOps chore with the label `brainstorm`. The note shows 🏅 and the points, ✋ once the child reported “done” in ChoreOps, and is ticked off (🏅 +points) as soon as a parent approves it in ChoreOps. If a parent turns it down, it is open again. ChoreOps itself checks who may create chores; points and approval stay with the parents.
- **🏅 ChoreOps II (v1.13.10):** *🏅 Hand the project to ChoreOps* in the ⋯ menu of a note with subtasks sends every open subtask (the lowest level of each branch) as a chore of its own, with a person and points per row. *🎁 Make it a ChoreOps reward* turns a note into a ChoreOps reward that costs points, for example the winner of a vote on a wish map: name, price and who may redeem it; the note then shows 🎁 with the price. *✨ Suggest* in all three dialogs proposes points by effort, or a price by size and votes; with an AI task entity the AI suggests them (service `brainstorm.send_reward_to_choreops`).
- **🔥 Habits (v1.12.3):** Switch on *Habit* in the edit dialog and the note is ticked off once a day instead of being done. The tick counts today and the note stays; a second tap takes today back. The 🔥 badge shows the streak (it still counts from yesterday until today is done) and turns green once today is ticked off. Tap it for the calendar: streak, best streak, all days done and the last 18 weeks as a heatmap; tap a day to add or remove it. At midnight the list starts the new day.
- **🗣️ Talk freely (v1.12.4):** *🗣️ Talk freely* below the quick input opens a dialog for several tasks at once, with whatever is already in the input. Speak with 🎙️ first or type, e.g. “Call the plumber tomorrow at ten, Anna buys milk on Friday and then tidy up the basement”. ✨ *Split* lets the AI make single notes with date, time and person; change what does not fit, untick what you do not want, then *Create*. The notes land in the chosen category or the one shown. Without an AI task entity the text is split sentence by sentence and dates such as “tomorrow at 10” are still recognized.
- **🎙️ Speaking in dialogs (2.0):** the *🌿 New subidea* dialog and the *description* in the *✏️ Edit note* dialog have a 🎙️ too. Tap once to record, tap again (or pause) to stop; the recognised text is appended. It uses the speech-to-text of your Assist pipeline and works over HTTPS only, `show_mic: false` hides it. The edit dialog also has a second *Save* button on top that stays put while you scroll. Both work on the mind map as well.
- **Search in the list (v1.8.11):** the 🔍 field above the list filters while you type, in the title, description, result and person, ignoring case and accents. `#tag` finds tags. A found subtask keeps its parent visible in grey, a found main task shows its subtasks. ✕ or Esc clears it; `show_search: false` hides the field.
- **Fold subtasks (v1.7.4):** A main task with subtasks shows ▾ and their number. Tap it to fold them away; ▸ unfolds them again. Handy for long Bring lists. Each browser remembers what is folded, per card.
- **Apple Reminders Context Menu:** Long-press on mobile (~420ms) or right-click on desktop triggers haptic feedback and opens a quick menu for indenting, unindenting, moving, editing, or deleting.
- 🎴 **Quick Capture Card (`custom:brainstorm-card`):**
  - Two-tiered sleek design with quick-input bar, priority selector, category pills, and full edit/delete modal dialogs.
  - View switcher (`🧠 Mindmap` ⇄ `📋 List`) in card header.
  - Automatically hides empty categories (`hide_empty_categories: true`) to keep dashboards clutter-free.
- 🔗 **Links and a little Markdown in notes (both cards):**
  - Web addresses become clickable, and so does `[text](https://…)`. `**bold**`, `*italic*`, `~~struck out~~` and `` `code` `` are shown formatted, in the note and in its result note.
  - Safe by design: everything else is shown as plain text, HTML in a note is never run, and links only go to `http`, `https` and `mailto` addresses. They open in a new tab, and a click on a link does not open the editor.

## Formatting and links

Every note supports a little Markdown:

| You write | Result |
|---|---|
| `**milk**` | **milk** |
| `*soon*` | *soon* |
| `~~done~~` | ~~done~~ |
| `` `sensor.bath` `` | `sensor.bath` |
| `[Manual](https://example.com)` | clickable link |
| `https://example.com` | becomes a link by itself |

With **Smart Text Optimization** (General Settings) spoken notes are tidied up as well: filler words go, the start is capitalized, German nouns as well; an adjective after a preposition stays lowercase (*„An alten Fenstern arbeiten“*, since v1.30.7). The **glossary** holds your own terms, one per line (`Lenia`), or corrections (`wrong = Right`). Names of people and categories are known automatically.

## List card

| Action | How |
|---|---|
| New note | type in the quick input, e.g. `Garden: cut the tree`, and press **Enter** |
| Take over a recipe | paste a recipe link (Chefkoch, BBC Good Food, …) alone into the quick input and press **Enter**: the recipe becomes a note with servings, time and steps, every ingredient a subtask, tag `recipe` (in German Home Assistant `rezept`). ⋯ ➔ *🛒 Send to Bring!* puts the ingredients on the shopping list. Without recipe data on the page, the link stays a normal note. |
| Preset category and priority | the 🏷️ and priority selectors below the input (*Auto* detects them from the text) |
| Edit | tap the text or the pencil; in the dialog **Ctrl+Enter** saves |
| Context menu | long press a note or tap ⋯ on the right of the row |
| React | 👍 ❤️ 😂 ❗ at the top of the context menu, or tap a reaction already on the note |
| Comment | context menu ➔ 💬 *Comments*, or tap 💬 on the note; **Ctrl+Enter** sends, `@Name` tells that person |
| Vote | in a running vote, − / + on the note |
| Buttons of a row | on phones and narrow cards under ⋯ (indent, subidea, AI, edit, delete), with a mouse they appear on hover; `row_actions` changes this |
| Fold subtasks | tap the ▾ 0/2 badge next to the priority |
| Complete | tap the circle on the left, reactivate it in the Done tab |
| Delete | ✕ |
| Subtask | *Add a subidea*, or drag a note onto another |
| Indent and outdent | *Indent under the previous task* and *Outdent* buttons |
| Suggest subtasks | ✨ lets the AI suggest subtasks (AI under Configure) |
| Sort | hold and drag |
| Search | 🔍 field above the list: words search title, description, result and person, `#tag` a tag; ✕ or **Esc** clears it |
| Filter | category pills at the top; on a phone **▴ Fold** folds them down to the chosen one, **▾ Categories** unfolds them (remembered per device, since v1.20.0) |
| Color mode | 🌈 colorful / 🎨 theme colors in the header |
| Mind map | 🧠 in the header opens it as a layer, **Esc** closes it |

## ⚙️ Card options (`brainstorm-card`)

Every option is also in the visual card editor.

```yaml
type: custom:brainstorm-card
title: Shopping & Ideas
default_category: Shopping   # filter when opening, "all" = all
max_items: 20                 # 0 = all
compact_mode: true
color_mode: multicolor        # or theme
show_mic: true
show_search: true
hide_empty_categories: true
allow_delete: false           # e.g. for a wall tablet
```

| Option | Default | Meaning |
|---|---|---|
| `title` | Brainstorm Hub | card title |
| `sensor` | `sensor.brainstorm_ideen_ubersicht` | data source |
| `level` | as in the settings | operating level of this card only: `beginner`, `normal` or `pro`, see [4.0](Settings#operating-level) |
| `color_mode` | `multicolor` | `multicolor` (color per category) or `theme` (theme colors) |
| `default_category` | `all` | filter when opening |
| `max_items` | `0` | at most this many notes (0 = all) |
| `compact_mode` | `false` | lower rows |
| `row_actions` | `auto` | buttons in the rows: `auto` (⋯ on phones, on hover with a mouse), `inline` (always all) or `menu` (always only ⋯) |
| `show_logo` | `true` | logo in the header |
| `show_badge` | `true` | counter in the header |
| `show_quick_input` | `true` | quick input |
| `show_mic` | `true` | 🎙️ in the input (HTTPS only) |
| `show_search` | `true` | 🔍 search field above the list |
| `show_categories` | `true` | category pills |
| `hide_empty_categories` | `true` | hide empty categories |
| `show_mindmap_button` | `true` | 🧠 in the header |
| `show_color_toggle` | `true` | 🎨/🌈 in the header |
| `show_source_icons` | `true` | source (Alexa, Assist, phone …) |
| `show_timestamps` | `true` | "5 min ago" |
| `allow_edit` | `true` | editing allowed |
| `allow_delete` | `true` | deleting allowed |
| `show_last_alexa` | `false` | show the last active Echo |
| `last_alexa_entity` | `sensor.last_alexa` | entity for it |
