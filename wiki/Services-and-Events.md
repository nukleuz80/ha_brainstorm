🏠 [Home](Home) · 🇩🇪 [Deutsche Version](Dienste-und-Ereignisse)

## 📋 Overview

All parameters are [further down](#brainstormadd_idea) and under [**Developer tools ➔ Actions**](https://my.home-assistant.io/redirect/tools_actions/).

| Service | Short example |
|---|---|
| `brainstorm.add_idea` | `text: "Replace filter"`, `category: Smart Home`, `priority: high`, `due: "2026-12-01 18:00"` |
| `brainstorm.send_to_choreops` | `id: …`, `points: 20` makes the note a ChoreOps chore |
| `brainstorm.send_reward_to_choreops` | `id: …`, `cost: 100` makes the note a ChoreOps reward |
| `brainstorm.add_from_speech` | `text: "Call the plumber tomorrow at ten, Anna buys milk on Friday"` creates one note per task |
| `brainstorm.update_idea` | `id: …`, `status: completed`, `in_progress: true`, `markers: [question, money]`, `progress: 50`, `links: [{to: …, label: needs, blocks: true}]`, `frame: Phase 1` or `callout: colour open` |
| `brainstorm.delete_idea` | `id: …` |
| `brainstorm.save_template` / `create_from_template` / `delete_template` | save a note with subtasks as a template, create a fresh copy (`template: Packing list holiday`) or delete it |
| `brainstorm.delete_done` | delete done notes, optionally only older ones (`older_than_days`) |
| `brainstorm.restore_idea` | bring a deleted note back |
| `brainstorm.get_ideas` | list as a response, e.g. `category: Shopping` |
| `brainstorm.get_announcement` | ready-to-read text (`speech`) |
| `brainstorm.done_by_text` | `text: "Milch gekauft"` ticks off a clear match (from 2.0) |
| `brainstorm.test_sentence` | `text: "remind me tomorrow at 8 about the bins"` shows what it would become, without saving |
| `brainstorm.add_category` / `rename_category` / `remove_category` | add, rename or remove a category |
| `brainstorm.set_category_style` | icon and color |
| `brainstorm.export_markdown` / `export_json` / `import_json` | back up and transfer |
| `brainstorm.bring_message` | message to Bring! |
| `brainstorm.send_to_bring` | `id: …`, `list: todo.camper` puts the note or chosen subtasks on a Bring list |
| `brainstorm.reorder_ideas` | set the order |
| `brainstorm.import_outline` | add an outline: `text: …`, `category: …` or `parent_id: …`, `format: auto` |
| `brainstorm.import_recipe` | add a recipe from a web page: `url: …`, `category: …` |
| `brainstorm.import_mealplan` | add the Mealie meal plan: `days: 7`, `category: …` |
| `brainstorm.move_branch` | move a branch to its own map: `id: …`, `category: Camping`, optional `parent_id: …` |
| `brainstorm.sort_children` | sort subtasks: `parent_id: …`, `by: text`, `priority`, `due`, `created` or `votes` |
| `brainstorm.track_time` | stopwatch: `id: …`, `action: start`, `stop` or `toggle` |
| `brainstorm.react` | toggle a reaction: `id: …`, `reaction: heart` |
| `brainstorm.add_comment` / `delete_comment` | comment: `id: …`, `text: "@Frida can you bring salad?"`; delete with `comment_id` |
| `brainstorm.start_voting` / `vote` / `end_voting` | voting: `category: Holiday`, `votes: 5`, `hidden: true`; `vote` with `id`, `delta`; `end_voting` responds with the ranking |
| `brainstorm.start_round` / `end_round` | hidden round: `category: Holiday`, `minutes: 10`; `end_round` reveals and responds with `revealed` |
| `brainstorm.share` | share a list with people |

With `parse_due: true`, `add_idea` reads a point in time from the text like speech does:

```yaml
action: brainstorm.add_idea
data:
  text: "Remind me tomorrow at 8 to take out the bins"
  parse_due: true
```

Every action stays available while the integration is not loaded and then explains why it cannot run.

## `brainstorm.add_idea`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.add_idea)

Adds a new idea and detects the category in the text, such as `Garden: plant flowers` or `#smarthome`.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `text` | Yes | The content of the idea. |
| `category` | No | Category. If empty, it is detected from the text or set to `Inbox`. |
| `priority` | No | Urgency (`low`, `medium`, `high`, `urgent`). Detected automatically if empty. |
| `source` | No | Where the idea comes from, such as `alexa`, `assist` or `dashboard`. Without a source the text counts as typed and keeps its wording. Any other source except `dashboard` and `todo_list` counts as speech, so sentences are shortened and a time in them becomes the due date. |
| `device` | No | The device that triggered it, such as `Echo Show Küche`. |
| `tags` | No | Additional keywords. |
| `parent_id` | No | ID of the parent idea, to create a subtask. |
| `due` | No | When Brainstorm should remind you of this idea. |
| `parse_due` | No | Detects phrases like `tomorrow at 8` in the text and uses them as the time. |
| `verbatim` | No | Keeps text and category exactly as given, whatever the source (v1.30.20): no date, category, tag or wording is taken out. Useful for AI agents and scripts that name a source. |
| `assignee` | No | The person to remind. |
| `zone` | No | Reminds when entering this zone. |
| `snoozed_until` | No | Puts the idea off until this day (v1.29.0): hidden, not counted, not read out, and back at the top of its list on that day. Spoken notes like "trim hedge from March" set it themselves. |
| `language` | No | Language of the text, such as `de` or `en`. Without it, the language of Home Assistant applies. |

## `brainstorm.add_from_speech`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.add_from_speech)

Splits freely spoken text into single notes with due date and person (v1.12.4), with the AI task entity under *Configure ➔ AI* if one is set, otherwise sentence by sentence. Returns `ai` (whether the AI split it) and the created `ideas`.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `text` | Yes | What was said, up to 4000 characters. |
| `category` | No | Category of the new notes. If empty, it is detected per note. |
| `device` | No | The Echo or device the text came from. |
| `language` | No | Language of the text, such as `de` or `en`. |

## `brainstorm.send_to_choreops`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.send_to_choreops)

Hands a note to [ChoreOps](https://github.com/ccpk1/choreops) as a one-time chore with points (v1.13.1). Once a parent approves the chore in ChoreOps, the note is ticked off; when the child reports “done”, it shows ✋. Returns `chore_id` and `user`. Needs the ChoreOps integration and the bridge switched on in the settings (error `choreops_off` otherwise); ChoreOps checks whether the caller may create chores.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `id` | Yes | ID of the note. |
| `points` | No | Points in ChoreOps; without it the default points from *🔗 Connected integrations › 🏅 ChoreOps* (10 unless changed). |
| `user` | No | ChoreOps person. Empty takes the note's assignee (name or unique first name). |

## `brainstorm.send_reward_to_choreops`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.send_reward_to_choreops)

Creates a ChoreOps reward from a note, for example the winner of a vote on a wish map. The reward costs points that the family earns with chores; the note shows 🎁 with the price. A note becomes a reward only once. Needs the [ChoreOps](https://github.com/ccpk1/choreops) integration. Answers with `reward_id` and `cost`.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `id` | Yes | ID of the note. |
| `cost` | Yes | Points the reward costs (0–100000). |
| `users` | No | ChoreOps people who may redeem it; empty means everybody. |
| `name` | No | Name of the reward; empty takes the text of the note. |

## `brainstorm.update_idea`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.update_idea)

Changes an existing idea.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `id` | Yes | Unique ID of the idea. |
| `text` | No | New text. |
| `category` | No | New category. |
| `priority` | No | New priority (`low`, `medium`, `high`, `urgent`). |
| `status` | No | New status (`active`, `completed`, `archived`). |
| `device` | No | New device. |
| `parent_id` | No | ID of the parent idea. Empty makes it a main task. |
| `order` | No | Custom sort index. |
| `due` | No | When Brainstorm should remind you of this idea. |
| `assignee` | No | The person to remind. |
| `zone` | No | Reminds when entering this zone. |
| `echos` | No | The Echos that speak the reminder of this idea, as a list. `null` goes back to the reminder settings. |
| `result` | No | What came of the idea, usually written when ticking it off (at most 1000 characters). Both cards show it below the text. It stays when the idea is reopened; empty or `null` removes it. |
| `shape` | No | Shape of the note on the mind map: `card`, `cloud`, `bubble`, `thought`, `pill`, `rect`, `ellipse`, `hexagon`, `note` or `underline`. Empty or `null` goes back to the look of the map. |
| `markers` | No | Markers as a list: `question`, `idea`, `warning`, `money`, `star`, `flag`, `check`, `blocked`, `waiting`, `heart`. Replaces the old ones; an empty list or `null` removes them. |
| `progress` | No | Progress of a note without subtasks: `0`, `25`, `50`, `75` or `100`. `0` or `null` removes it. Notes with subtasks work it out themselves. |
| `links` | No | Links to other notes as a list of `{to: <id>, label: <text, up to 40>, blocks: true/false}`, at most 20. `blocks: true` makes the target wait until this note is done. Replaces the old ones; an empty list or `null` removes them. |
| `frame` | No | Name of a frame on the mind map, up to 40 characters. Notes with the same name share one frame. Empty or `null` removes it. |
| `callout` | No | Short remark shown in a speech bubble above the note, up to 200 characters. Empty or `null` removes it. |
| `repeat` | No | Lets the idea come back when it is ticked off: `daily`, `weekdays`, `weekly`, `biweekly`, `monthly` or `yearly`. The new idea is due at the next date after now, with the same details and its subtasks open again. Empty or `null` stops it. |
| `my_day` | No | Picks the idea for today (v1.12.2): `morning`, `day` or `evening`. Counts only today, shows in the cards under ☀️ My day and in the briefing. Empty or `null` takes it out. |
| `snoozed_until` | No | Puts the idea off until this day (v1.29.0). A past day, empty or `null` brings it back now; ticking it off ends the snooze. |
| `habit` | No | Makes the idea a daily habit (v1.12.3) or an ordinary note again (`false`; the days are kept for switching it on again). A habit never gets done: ticking it off (`status: completed`) counts today, `status: active` takes today back. |
| `habit_done` | No | Marks (`true`) or unmarks (`false`) one day of a habit, today unless `habit_date` is given. |
| `habit_date` | No | The day for `habit_done`, e.g. `2026-11-13`. Not in the future and at most 400 days back. |
| `rotation` | No | Changing assignee of a repeating idea (v1.12.0): `{mode: turn, people: [person.anna, person.ben]}`. `mode` is `turn` (taking turns), `fewest` (whoever finished the fewest of their own notes in the last 30 days, the next in turn on a tie) or `random` (never the same person twice in a row). `people` are 2 to 10 person entities. If the idea belongs to none of them, it goes to the first at once; every new round goes to the next one, with their subtasks and a reminder on arrival. `null` ends the rotation. |
| `numbering` | No | Numbers the subtasks below the note and theirs: `decimal` (1., 1.1), `alpha` (a), b)) or `roman` (I., II.). Empty or `null` removes it. |

## `brainstorm.delete_idea`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.delete_idea)

Removes an idea. It then stays in the trash for 30 days, and `brainstorm.restore_idea` brings it back.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `id` | Yes | ID of the idea to delete. |

## `brainstorm.delete_done`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.delete_done)

Deletes ideas that are done (ticked off or archived), in one go. With privacy on, only the caller's own ideas. Deleted ideas cannot be brought back. The response says how many were deleted (`deleted`).

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `older_than_days` | No | Only ideas done at least this many days ago. `0` (default) deletes all done ideas. |

## `brainstorm.restore_idea`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.restore_idea)

Brings an idea back from the trash, with the links to its subtasks. Deleted ideas stay in the trash for 30 days, also across a restart. Whoever deleted it or may edit it can do this. The mind map card uses it for undo, both cards for the 🗑️ trash. The cards read the trash through the WebSocket commands `brainstorm/trash`, `brainstorm/trash/restore` and `brainstorm/trash/delete`.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `id` | Yes | ID of the deleted idea. |

## `brainstorm.get_ideas`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.get_ideas)

Returns stored ideas as a response, for templates and automations.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `category` | No | Only this category. |
| `priority` | No | Only this priority (`low`, `medium`, `high`, `urgent`). |
| `status` | No | Status filter (`active`, `completed` or `all`). |

## `brainstorm.get_announcement`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.get_announcement)

Returns a spoken text about all categories or one of them as a response, for Alexa or Assist.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `category` | No | Only this category, such as `Smarthome`. Empty means all. |
| `device` | No | The device that asked. With privacy on, it decides whose entries are named. |

## `brainstorm.done_by_text`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.done_by_text)

From 2.0. Ticks off the entry a sentence names, with the same fuzzy matching as [tick off by voice](Voice-Control#-tick-off-by-voice-from-20). Meant for Siri shortcuts, NFC tags and automations where nobody can answer a question: only a clear match is ticked off, otherwise nothing changes. The response holds `result` (`done`, `ask` or `none`), `speech` (what Alexa would say, the question for `ask`), the entry `idea` for `done`, and for `ask` the `candidates` with `id`, `text`, `category` and `score` plus `lists`. With privacy on, only entries the calling person may edit count. A shortcut of the companion app runs as the signed-in person; an automation without a person counts as the system, as with the other actions, and sees every entry.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `text` | Yes | The sentence, such as "I bought milk" or "list shopping milk done", at most 500 characters. A lone "done" changes nothing and gets a hint on how it works as `speech`. |
| `language` | No | Language, otherwise the one of Home Assistant. |

**Privacy:** When a user calls the action, that user's rights apply. Without a user (automation, NFC tag) it acts as the voice owner of the privacy setting: private entries of others are neither ticked off nor listed in `candidates`.

## `brainstorm.test_sentence`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.test_sentence)

Shows what Brainstorm would make of a sentence, without saving anything. The response holds `text`, `category`, `category_reason` (why this category), `priority`, `due`, `tags`, `assignee` and `zone`. The same is available to click under **Settings › Sentence tester**.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `text` | Yes | The sentence, at most 500 characters. |
| `mode` | No | `auto` (default), `voice` (spoken note), `reminder` (“remind me …”) or `typed` (quick input). |
| `language` | No | Language, otherwise the one of Home Assistant. |

## `brainstorm.add_category`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.add_category)

Creates a new category and its to-do list.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `name` | Yes | Name of the new category. |
| `icon` | No | Optional Home Assistant / MDI icon. |
| `color` | No | Optional accent color as hexadecimal, such as `#ff7800`. |

## `brainstorm.set_category_style`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.set_category_style)

Sets a custom icon and accent color for a category.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `category` | Yes | Name of the category. |
| `icon` | No | Home Assistant / MDI icon. |
| `color` | No | Accent color as hexadecimal, such as `#06b6d4`. |
| `reset` | No | Removes the custom icon and color. |

## `brainstorm.rename_category`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.rename_category)

Renames a category (since 2.0). Its notes, icon, color, shares and every setting naming it move along; its to-do list and counter keep their entity IDs. Under privacy only admins, automations and scripts may rename. The card does the same in the 🎨 design dialog of a category.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `category` | Yes | Current name of the category. |
| `name` | Yes | The new name, not yet in use. The Inbox cannot be renamed. |

## `brainstorm.remove_category`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.remove_category)

Removes a category. Its ideas move to `Inbox`.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `name` | Yes | Name of the category. |

## `brainstorm.export_markdown`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.export_markdown)

Writes all categories and ideas as Markdown files.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `path` | No | Target folder. Default: the Markdown folder from the options (`/config/brainstorm`). Only admins may choose a folder, and it must lie in `/config/brainstorm`, the Markdown folder from the options or `allowlist_external_dirs`. |

## `brainstorm.export_json`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.export_json)

Returns the ideas you may see, with their categories, icons and colors, as JSON. Use it as a backup, to move to another Home Assistant or to share a category.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `category` | No | Only export this category. Default: all categories. |
| `path` | No | Also write the export to this file, such as `brainstorm/backup.json` (relative to `/config`). The name must end in `.json`. Only `/config/brainstorm`, the Markdown folder from the options and `allowlist_external_dirs` are allowed. Only admins may write files. |

```yaml
action: brainstorm.export_json
data:
  path: brainstorm/backup.json
response_variable: backup
```

## `brainstorm.import_json`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.import_json)

Adds the ideas of a JSON export that are not here yet. Ideas whose ID exists are skipped, so importing the same file twice changes nothing. Missing categories are created, and icons and colors are taken over where a category has none.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `data` | One of both | The response of `brainstorm.export_json`. |
| `path` | One of both | A file written by `brainstorm.export_json`, relative to `/config`, from the same folders as the export. Only admins may read files. |

Owners and shares only stay for users of this Home Assistant, and owners only when an admin imports. Otherwise the ideas belong to whoever imports them. The response says how many ideas were `added` and `skipped`, and which categories were added.

## `brainstorm.bring_message`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.bring_message)

Tells everyone on a Bring list something, through Bring's own notifications. In the card, the 🛒 button of a list note offers *I'm going shopping*, *Shopping done* and *List changed*; the menu of an item on a list offers *Report as urgent in Bring!*.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `id` | Yes | ID of a Bring list note, or of an item on such a list. |
| `message` | Yes | `going_shopping`, `changed_list`, `shopping_done` or `urgent_message`. An urgent message needs an item, whose text Bring sends along. |

## `brainstorm.send_to_bring`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.send_to_bring)

Puts a note of any other category, or some of its open subtasks, on a Bring list as items (v1.13.4). The items become subtasks of the list note and the sync brings them to Bring; what is already open on that list is not added twice. The note then shows *🛒 open/total*. Returns `entity_id`, `added` and the texts that were `skipped`. Errors: `bring_off` (Bring switched off), `bring_list_unknown` (list not synced), `bring_send_own` (note already in the Bring category), `bring_send_nothing` (none of the subtasks open).

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `id` | Yes | ID of the note. |
| `list` | No | Bring to-do list such as `todo.camper`; without it the default list from the settings. |
| `items` | No | IDs of open subtasks of the note to send instead of the note itself. |

## `brainstorm.reorder_ideas`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.reorder_ideas)

Saves the custom order of the ideas.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `idea_ids` | Yes | Ordered list of idea IDs. |

## `brainstorm.import_outline`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.import_outline)

Adds a tree of notes from a Markdown outline, indented text, OPML, a FreeMind/Freeplane map (`.mm`), a Trello board (JSON) or a CSV table (Todoist, Miro, Excel), at most 300 notes. Returns `added` and the new `ids`.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `text` | Yes | The outline: headings, `-`/`*`/`1.` lists or indented lines; `- [x]` adds an item as done, a `>` line below an item is its description. Or the content of an OPML, `.mm`, Trello JSON or CSV file. |
| `format` | No | `auto` (default), `markdown`, `opml`, `freemind`, `trello` or `csv`. `auto` recognises XML, JSON (Trello) and a Todoist export; other tables need `csv`. |
| `category` | No | Where the notes go; without it, the default category. |
| `parent_id` | No | Puts the outline below this note, in its category. |

## `brainstorm.import_recipe`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.import_recipe)

Reads the schema.org recipe data of a web page (Chefkoch, Lecker, EatSmarter, BBC Good Food and most recipe sites) and adds the recipe as a note: servings, time, the numbered steps and the source link in the description, every ingredient a subtask, tagged `recipe` (`rezept` when Home Assistant speaks German). Home Assistant loads the page itself, addresses inside your own network are refused. Returns `id`, `title` and the number of `ingredients`. A page without recipe data gives an error.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `url` | Yes | The web address of the recipe. |
| `category` | No | Where the recipe goes; without it, the default category. |

## `brainstorm.import_mealplan`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.import_mealplan)

Since v1.28.0. Reads the meal plan from today through the [Mealie integration](https://www.home-assistant.io/integrations/mealie/) and adds it as a note *Meal plan 11/23 – 11/29*, tagged `mealplan` (`essensplan` when Home Assistant speaks German). Every meal becomes a subtask like *11/24 · Lasagne*, with servings and recipe steps in its description and every ingredient a subtask below. Returns `id`, `title` and the number of meals (`meals`). Without a loaded Mealie or without meals in that time there is an error.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `days` | No | How many days from today, 1 to 14; without it the value from the settings (7 by default). |
| `category` | No | Where the meal plan goes; without it the category from the settings or the default category. |
| `config_entry_id` | No | Which Mealie entry to read, when there are several. |

## `brainstorm.sort_children`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.sort_children)

Sorts the subtasks of a note, or the main notes of a category, within the places they already take. Other notes keep their place.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `parent_id` | No | The note whose subtasks are sorted. |
| `category` | No | Without `parent_id`: the category whose main notes are sorted. |
| `by` | No | `text` (A–Z), `priority` (urgent first), `due` (earliest first, notes without a date last) or `created` (oldest first), `votes` (most votes first). |
| `ids` | No | Instead of `by`: the subtasks in a fixed order, for example to undo a sort. |
| `reverse` | No | Sorts the other way round. |

## `brainstorm.track_time`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.track_time)

Starts or stops the stopwatch of the calling user on a note (v1.13.23). Each person runs at most one stopwatch: starting one stops their other. Ticking off and archiving stop it too. A forgotten stopwatch counts 12 hours at most. Responds with `running` and `seconds` (tracked time of the note).

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `id` | Yes | ID of the note. |
| `action` | No | `start`, `stop` or `toggle` (default). |

## `brainstorm.react`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.react)

Sets or removes your own reaction on a note. Each person counts once per reaction; whoever may see a note may react to it.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `id` | Yes | ID of the note. |
| `reaction` | Yes | `like` 👍, `heart` ❤️, `laugh` 😂 or `important` ❗ |
| `active` | No | `true` sets, `false` removes; without it the reaction toggles. |

## `brainstorm.add_comment`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.add_comment)

Adds a comment to a note. Whoever may see the note may comment. People named with `@Name` get a message over their channels under *Reminders ➔ Persons*; with privacy only when they may see the note. Responds with `comment` and `notified` (the people told). Fires the event `brainstorm_comment_added`.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `id` | Yes | ID of the note. |
| `text` | Yes | The comment, up to 2000 characters. `@Frida` or `@Frida Sommer` tells that person. |
| `notify` | No | `false` adds the comment without telling anyone. |

## `brainstorm.delete_comment`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.delete_comment)

Removes a comment. Its author may, and whoever may change the note.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `id` | Yes | ID of the note. |
| `comment_id` | Yes | ID of the comment. |

## `brainstorm.group_ideas`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.group_ideas)

Puts notes of one category below a new note with this title, for example a theme the AI suggested. The new note takes the place of the first note; the notes keep their order and subtasks. Answers with the ID of the new note (`id`).

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `title` | Yes | Text of the new parent note. |
| `ids` | Yes | The notes that go below it, all from the same category. |

## `brainstorm.move_branch`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.move_branch)

Moves a note with all its subtasks to another category, for example to give a big branch a map of its own. A category that does not exist yet is created. The moved notes lose their pinboard spots and fixed map positions; tabs on the branch follow it. Answers with the number of moved notes (`moved`), the new category and where the branch came from (`from_category`, `from_parent`), which is enough to move it back.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `id` | Yes | ID of the note at the top of the branch. |
| `category` | Yes | The target category. |
| `parent_id` | No | Put the branch below this note of the target category; without it, it becomes a main note. |

## `brainstorm.start_round`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.start_round)

Starts a hidden brainstorm round in a category: until the reveal, new notes are seen only by whoever wrote them. If a round is already running, it stays as it is. Answers with the round (`round`: `since`, `by`, `ends_at`).

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `category` | Yes | The category of the round. |
| `minutes` | No | The round reveals itself after this many minutes (1–60, 0 = until revealed). |

## `brainstorm.end_round`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.end_round)

Reveals the hidden round of a category. Answers with the number of revealed notes (`revealed`) and fires the event `brainstorm_round_ended`.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `category` | Yes | The category of the round. |

## `brainstorm.start_voting`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.start_voting)

Starts a vote in a category. Everyone gets the same number of votes and spreads them over the notes, several on one if they like.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `category` | Yes | The category whose notes are voted on. |
| `votes` | No | Votes per person (1–20, default 5). |
| `hidden` | No | Hidden: everyone sees only their own votes until the end. |
| `clear` | No | Removes the points of an earlier round. |

## `brainstorm.vote`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.vote)

Gives a note votes in a running vote, or takes them back. Responds with `votes` (yours on this note), `used` and `allowed`.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `id` | Yes | ID of the note. |
| `delta` | No | How many votes to add (default 1); negative takes them back. |

## `brainstorm.end_voting`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.end_voting)

Ends the vote of a category and responds with the ranking (`ranking`: `id`, `text`, `points`, `voters`). The points stay on the notes, and `sort_children` with `by: votes` sorts by them.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `category` | Yes | The category of the vote. |

## `brainstorm.share`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.share)

Shares several ideas or a whole category. Needs privacy to be switched on.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `ids` | No | IDs of the ideas to share. |
| `category` | No | Shares all your ideas in this category, including later ones. |
| `shares` | Yes | User ID (or `all`) and level, such as `{"all": "view"}`. Levels are `view` and `edit`; `null` removes a share. |

## `brainstorm.save_template`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.save_template)

Keeps a note with all its subtasks as a template (since v1.30.0). A template of the same name is replaced. With privacy on, the template belongs to whoever saves it.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `id` | Yes | ID of the main note. |
| `name` | No | Name of the template. Without one, the text of the note. |

## `brainstorm.create_from_template`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.create_from_template)

Creates a fresh copy of a template, all subtasks open and in the same order (since v1.30.0). The response holds the new main note (`idea`).

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `template` | Yes | Name or ID of the template, case ignored. |
| `category` | No | Where the copy goes. Without one, the category of the template. |
| `due` | No | When Brainstorm reminds of the main note. |

```yaml
# Create the packing list a day before the holiday
actions:
  - action: brainstorm.create_from_template
    data:
      template: Packing list holiday
      due: "{{ (states('input_datetime.holiday') | as_datetime - timedelta(days=1)).isoformat() }}"
```

## `brainstorm.delete_template`

▶️ [Try it in Home Assistant](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.delete_template)

Removes a template (since v1.30.0). Notes created from it stay.

| Field | Required | Meaning |
| :--- | :--- | :--- |
| `template` | Yes | Name or ID of the template. |

## Events

| Event | When |
|---|---|
| `brainstorm_idea_added` | new note |
| `brainstorm_idea_updated` | note changed |
| `brainstorm_idea_completed` | note completed |
| `brainstorm_idea_deleted` | note deleted |
| `brainstorm_reminder_due` | a reminder is due |
| `brainstorm_comment_added` | a new comment (`idea_id`, `idea_text`, `text`, `by`, `mentions`) |
| `brainstorm_round_ended` | a hidden round was revealed (`category`, `revealed`) |
| `brainstorm_idea_unblocked` | a note no longer waits: the last open note blocking it was ticked off (`id`, `text`, `category`, `assignee`, `by_id`, `by_text`); since v1.13.7 |
| `brainstorm_idea_woke` | a note put off is back because its day has come (`id`, `text`, `category`, `assignee`, `entity_id`); since v1.29.0 |

The event data holds the whole note (`id`, `text`, `category`, `priority`, `source`, …):

```yaml
triggers:
  - trigger: event
    event_type: brainstorm_idea_added
    event_data:
      priority: urgent
actions:
  - action: light.turn_on
    target:
      entity_id: light.hallway
    data:
      color_name: red
```
