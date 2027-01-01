🏠 [Home](Home) · 🇩🇪 [Deutsche Version](Einstellungen)

An overview with typical examples per menu is [further down](#integration). For events, the sensor and services see [Services & Events](Services-and-Events) and [Entities & Attributes](Entities-and-Attributes).

## During Setup

These can be changed later under **Reconfigure**. None of them is required, the defaults work for everyone.

| Field | What it does |
| :--- | :--- |
| Hide categories without notes (0) | Hides categories that have no notes from the cards. |
| Auto-export ideas to Markdown files | Writes one Markdown file per category to the folder below whenever ideas change. |
| File path for Markdown files | Folder for the Markdown files, for example /config/brainstorm. |

Reconfigure also offers:

| Field | What it does |
| :--- | :--- |
| Smart Text Optimization | Corrects capitalization and grammar of new ideas and removes filler words. |

## After Setup

Find these under [**Settings ➔ Devices & Services ➔ Brainstorm Hub ➔ Configure**](https://my.home-assistant.io/redirect/integration/?domain=brainstorm).

### Brainstorm › Categories

| Field | What it does |
| :--- | :--- |
| ➕ Add new category (optional) | Name of a category to add. Leave empty to add none. |
| 🗑️ Delete existing category (optional) | The ideas of a deleted category move to Inbox. |
| ✏️ Edit full list (comma-separated) | All categories, separated by commas. Change this list to rename, reorder or remove several at once. Since v1.30.10 a renamed category keeps its notes, icon, color, shares and every setting naming it; from 2.0 also its to-do list and counter with the same entity ID. A name changed in its place counts as a rename, and so does exactly one name gone and exactly one new. A removed category hands its notes to the Inbox. |
| Hide categories without notes (0) | Hides categories that have no notes from the cards. |

### Brainstorm › Category Design

| Field | What it does |
| :--- | :--- |
| Select Category | The category whose icon and color you want to change. |

### Brainstorm › Category Design

| Field | What it does |
| :--- | :--- |
| Category Icon (Home Assistant / MDI) | Shown for this category on the cards. |
| Category Color | Color of this category on the cards. |
| Reset to default icon and color | Removes the icon and color of this category and ignores the two fields above. |

### Brainstorm › General

| Field | What it does |
| :--- | :--- |
| Operating level | How many controls the cards and these settings show: Beginner, Normal or Pro. New installations start with Normal, existing ones keep Pro. Hiding deletes nothing, and each card can set its own `level`. Details [below](#operating-level). |
| Default category for new ideas | Used when an idea cannot be assigned to a category. |
| Smart Text Optimization (grammar, capitalization, infinitive formatting) | Corrects capitalization and grammar of new ideas and removes filler words. |
| Take dates from spoken text as a due date | A spoken "tomorrow" or "on 25.11." moves out of the text and becomes a due date. A due date leads to a reminder at that time, without a time of day at 09:00. |
| Split several items into separate entries | On a shopping list a spoken "butter, eggs and milk" becomes three entries, so each can be ticked off and sent to Bring! on its own. A shopping list is the Bring! category, a category of your own that the name of the shopping list leads to (such as *Einkauf*), or any note whose sentence names the shopping list. Pairs like "salt and pepper" stay one item, a decimal comma like "1,5 kg" does not split, and typed notes, notes with a due date and subtasks are never split. On by default. |
| Learn categories from moved notes | When you move a note to another category by hand, Brainstorm remembers its words (without filler words like "please" or "maybe"). A new note with these words then lands there right away; a learned word counts twice as much as a built-in keyword, but a category name in the sentence still wins. The latest move wins. Moving a note to the Inbox or the default category forgets its words again. At most 500 words are kept, the oldest go first. The sentence tester shows "learned words" when they decided. Turning this off forgets everything learned. On by default. |
| Do not add a note twice | If a note is already open in the same category, like "Milk" on the shopping list, Brainstorm does not add it again but moves the existing one to the top. Case, punctuation and tags do not count. With "butter and milk" only the butter is added. Alexa then says "Milk is already under Shopping", the list card shows a hint. A reminder you say again right away counts as the same too, when its due time is less than a minute apart and it is for the same person; Alexa then sets no second Alexa reminder (v1.30.21). Subtasks, notes with another due date or a description and entries from Bring!, to-do lists and automatic rules are always added; notes you may not edit do not count. On by default. |
| Own terms for spoken text | One term per line, for example Lenia, or a correction, for example fehler = Richtig. Names of people and categories are known automatically. |
| Auto-export ideas to Markdown files | Writes one Markdown file per category to the folder below whenever ideas change. |
| File path for Markdown files | Folder for the Markdown files, for example /config/brainstorm. |
| Echo devices for voice input | Only these Echos can capture ideas and open Brainstorm by voice. Leave empty to use all Echos. |

### Brainstorm › Alexa

| Field | What it does |
| :--- | :--- |
| Voice input | Native uses the Alexa Media sentence without a skill. Skill and Both use your own Alexa skill. |

### Brainstorm › Alexa › Skill

| Field | What it does |
| :--- | :--- |
| Skill code (lambda_function.py) | Copy this into lambda_function.py of your skill. Keep it private, it contains your secret address. |
| Voice model (JSON editor) | Paste this into the JSON editor of the Alexa developer console. |
| Create a new secret address and remove the skill link | Use this if the address leaked or you built a new skill. Copy the new skill code afterwards. |
| Name for this unknown device | For example Alexa App iPhone. Home Assistant cannot detect the Alexa app by itself. The name applies to the last idea and all later ones from this device. |

### Brainstorm › Reminders › On/Off & Channels

| Field | What it does |
| :--- | :--- |
| Use reminders | Off stops all reminders, the briefing, the review and everything else in this menu. |
| Alexa announcement | Which Echo speaks a reminder. Off means no announcement. |
| Echos for announcements | Used for fixed Echos, as a fallback and for the briefing and review. |
| Send notifications | Off stops notifications but keeps the chosen services. |
| Notification services | These services receive reminders, for example your phone. |
| Wait before sending notifications (minutes) | Only with Alexa: gives you time to react before your phone is notified. 0 sends both at once. |
| Send important open ideas again | Sends entries with high or urgent priority again while they stay open. |
| Services for important ideas | These services receive the repeated message. |
| Send again after (minutes) | Applies to ideas with high or urgent priority that are still open. |

### Brainstorm › Reminders › Quiet Hours, Briefing & Review

| Field | What it does |
| :--- | :--- |
| Use quiet hours | Off ignores the times below but keeps them. |
| Quiet hours from | Reminders wait until the quiet hours end. Urgent ideas still reach your notification services, but no Echo speaks. |
| Quiet hours until | Reminders that had to wait are sent at this time. |
| Daily briefing | Sends an overview of the day once a day. |
| Time of the briefing | When the briefing is sent. |
| Only when someone is detected here | Optional: The briefing then waits up to 6 hours after its time until a sensor or person here reports someone. |
| Weekly review | Sends an overview of older open entries once a week. |
| Day of the review | The day of the week for the review. |
| Time of the review | When the review is sent. |
| Mention ideas open for more than (days) | Entries that have been open for longer than this appear in the review. |

### Brainstorm › Reminders › Rules per List

| Field | What it does |
| :--- | :--- |
| Use rules per list | Off makes all lists use the normal settings and keeps the rules. |
| List to edit | Choose a list to edit its rule on the next page. |

### Brainstorm › Reminders › Rules › …

| Field | What it does |
| :--- | :--- |
| Reminders of this list go to | Normal channels follow the general settings of the reminders. |
| Own notification services for this list | Replace the normal services for this list. Empty uses the normal ones. |
| Send the open ideas on certain days | Sends the open entries of this list on the days and at the time below. |
| Days | The days on which the list is sent. |
| Time | When the list is sent on these days. |
| Send the open ideas at a place | Sent once a day when someone arrives there. Needs the switch for places. |
| Place | The zone in which the open entries of this list are sent. |

### Brainstorm › Reminders › Places & Coming Home

| Field | What it does |
| :--- | :--- |
| Remind when coming home | Lets you say that a reminder should come when you get home. |
| Remind at places (zones) | Lets you name a zone for a reminder, for example a supermarket. |
| Who is meant by "ich" | Without a person, anyone arriving there triggers the reminder. |

### Brainstorm › Reminders › People

| Field | What it does |
| :--- | :--- |
| Use reminders for other people | Lets a reminder be meant for someone else, such as: remind Alex. |
| Person to edit | Choose a person to set their channels on the next page. |

### Brainstorm › Reminders › People › …

| Field | What it does |
| :--- | :--- |
| Notification services | This person's notification services. |
| Echos | The Echos that speak this person's reminders. |

### Brainstorm › Reminders › Calendar & Alexa

| Field | What it does |
| :--- | :--- |
| Put tasks with a time in a calendar | Since v1.13.19: every open task with a due date and time gets a calendar event (30 minutes). Changing the text, the time or the category moves the event; deleting the task removes it. Ticked off, it stays. Only towards the calendar. |
| Calendar | The default calendar for all categories without a calendar of their own. |
| Category with its own calendar | Pick a category and its calendar below, such as *Work* → `calendar.private`. The chosen pairs are shown at the top of the page. |
| Calendar of this category | Leaving it empty takes the chosen category back to the default calendar. |
| Also create real Alexa reminders | In the Alexa console, also switch on Reminders under Build ➔ Permissions. Alexa then rings itself and Home Assistant does not speak as well. |

- **Without a time:** Brainstorm stores a due date without a time as 09:00. Such tasks only go to the calendar when their **📅 Calendar** switch in the note dialog is set to *Always add*. *Do not add* keeps a task out and removes an existing event. As an action: `brainstorm.update_idea` with `calendar: true/false` (or `null` for the rule).
- **Calendars that cannot change events** (such as Google): moving means deleting and adding again. If a calendar cannot delete (some CalDAV calendars), the old event stays.
- Tasks with an event show 📅 in the card. No event is added for tasks that are already late.

### Brainstorm › AI

Brainstorm uses an AI task entity of Home Assistant, such as Google Gemini, OpenAI or Ollama. Without one, all of this stays off.

| Field | What it does |
| :--- | :--- |
| AI task entity | When set, ✨ on a note of the mind map suggests subtasks. Only this note, its category and its subtasks are sent, and only when you press the button. |
| Improve spoken entries with AI | Each spoken entry is stored first and improved a few seconds later. The result is dropped if it adds words or changes a negation. The text is sent to the provider of the chosen AI. |
| Shorten the briefing and review with AI | The morning briefing and weekly review of the reminders are shortened. Your ideas are sent to the provider of the chosen AI. |

### Brainstorm › Sentence tester

_Since v1.19.0._

Type a sentence the way you would say it to Alexa, Assist or Siri. Brainstorm shows below what it would make of it: title, category and why, due time, priority, tags, person and place. Nothing is saved, so try as much as you like.

| Field | What it does |
| :--- | :--- |
| Sentence | The sentence to check, for example “remind me tomorrow at 8 about the bins”. |
| Read it as | **Automatic** reads a sentence starting with “remind” as a reminder, everything else as a spoken note. Pick **Typed** to check the quick input of the card. From 2.0, **Tick off** shows what a sentence like “bought milk” would tick off: ✅ at once, ❓ with a question or ❌ nothing found, with the candidates and how well they fit. Nothing is ticked off. |

If the reason reads “nothing found, default category”, add a keyword of your own under **Categories**. The AI polishing of spoken entries only runs after saving and is not part of this test. Since v1.25.0 **⚠️ Device command** warns when the Alexa skill would intercept a spoken note like “kitchen cupboard on” as a switch command; with “note” in front it is stored.

### Brainstorm › Delete done entries

The page shows how many done (ticked off or archived) entries there are. Deleted entries cannot be brought back, export them first if you want to keep them.

| Field | What it does |
| :--- | :--- |
| Delete done entries after (days) | Entries done for this many days are deleted by themselves, checked every six hours and once right when saving. 0 (default) keeps them. Open subtasks stay as main tasks, attachments go with them. |
| Delete all done entries now | Deletes every done entry when saving, no matter how long ago it was done. The menu then shows how many went. |

### Brainstorm › Link To-do Lists

One field per category. Pick a to-do list of another integration, such as Bring!, Google Tasks, Todoist or a local to-do list, and both stay the same:

| What happens | On the list | In Brainstorm |
| :--- | :--- | :--- |
| Something is added | becomes a note in the category | an active note is added to the list |
| Something is renamed or ticked off | the note follows | the item follows |
| Something is deleted | removing an item ticks off its note | deleting a note removes its item |

- **When:** at once after a change in Brainstorm or a new item on the list, and every 5 minutes for renames, which lists do not announce.
- **Both changed:** If the same entry was renamed on both sides between two syncs, the name on the list wins.
- **First link:** Open items with the same text are linked instead of doubled, and the spelling on the list wins. Notes that are done already are not added.
- **Due times** go to the list if it supports them, as a date and time or as a date. Changes of due dates on the list are not taken over.
- **Privacy:** With privacy on, only notes shared with everyone are synced, as everyone with access to the other list sees them. Items from the list are shared with everyone.
- **Unlinking:** Clearing a field unlinks the list. Its items stay where they are.
- Each list can be linked to one category only, and Brainstorm's own lists cannot be chosen.
- Lists of Local To-do are linked under *🔗 Connected integrations › 📋 Local To-do* since v1.13.13 and are not shown here.

#### Alexa lists

Under *Link To-do Lists*, select the Alexa Media Player shopping or to-do list for your category and save. Items you dictate to Alexa appear as notes. New notes and changes sync back to the list. Open items with the same text count once during sync, regardless of capitalization.

Missing a list? In Alexa Media Player 5.25 or later, check that `include_alexa_lists` is enabled for that account (on by default) and enable the corresponding `todo.*` entity in Home Assistant.

### Brainstorm › 🔗 Connected integrations

Since v1.13.3 the integrations Brainstorm works together with have their own page. In the main menu the entry shows 🟢 for each one that is connected (switched on) and ⚪ (grey) for one that is not; since v1.13.22 the logos are only on their own page. It is only shown when at least one of them is installed, and it lists only the installed ones, each with its status (on/off and the main setting).

### Brainstorm › 🔗 Connected integrations › 🏅 ChoreOps

Only shown when [ChoreOps](https://github.com/ccpk1/choreops) is installed. Notes are handed over as one-time chores with points; once a parent approves the chore in ChoreOps, the note is ticked off.

| Field | What it does |
| :--- | :--- |
| Connect ChoreOps | Switches the bridge on or off (default on). Switched off, the cards offer no *🏅 Hand over to ChoreOps* and the mind map shows no ChoreOps tab; chores already handed over stay in ChoreOps. |
| Default points | Preselected in the hand-over dialog (default 10) and used by `brainstorm.send_to_choreops` when no points are given. |
| Points in the briefing | On by default (v1.13.11): the [daily briefing](Reminders), on the Echos as well, ends with the points of every ChoreOps person, such as *Points: Jonathan 80 and Lenja 120.* |
| Streak bonus | Bonus points (v1.13.11, default 0 = off) when the streak of a habit reaches 7, 30 or 100 days. They go to the ChoreOps person the habit is assigned to, through `choreops.manual_adjust_points` with the reason *7-day streak: …*. Each milestone counts once per streak; after a break, a new streak earns it again. A habit nobody is assigned to earns nothing. |

### Brainstorm › 🔗 Connected integrations › 📋 Local To-do

Since v1.13.13. Local To-do is built into Home Assistant, so this page is always shown. It links lists of Local To-do to categories, with the same two-way sync as *Link To-do Lists*. Local To-do lists are linked only here and are no longer offered there.

| Field | What it does |
| :--- | :--- |
| *Name of every list* | One choice per Local To-do list: *— not linked —*, *➕ Take over as a new category* (creates a category named after the list, or takes the one of that name; its items become notes) or a category. Categories already linked to another list (such as Google Tasks) are not offered. |
| New local list for | Optional: creates a new Local To-do list named after the chosen category, as if you had set it up under *Add integration*, and links it right away. Handy when someone should use the list in the Home Assistant app, through a voice assistant or in automations. A list of that name that exists already is linked instead. |

- **Subtasks (v1.13.14):** Local To-do has none. Subtasks of a note become items of their own on the same list, with the text of their note in front, e.g. *Party › Cake*. In Brainstorm the subtask is still called just *Cake*; renaming the note changes the prefix too. Adding *Party › Candles* on the list makes *Candles* a subtask of *Party*. The same goes for lists under *Link To-do Lists*.
- **Display:** the list card shows *📋 Linked to the local to-do list “…”* above the notes of a linked category (🔗 for other linked lists). The logo strip shows *Local To-do* in colour once a list is linked, and the menu entry names the pairs *list ↔ category*. Since v1.13.15 a linked category also carries a sign everywhere it is named: 📋 for a Local To-do list, 🔗 for another list, on the category tabs of both cards, on the label of every note, in the category dialogs and in the dropdowns. Its tooltip names the list and the entity.
- **Unlinking:** *— not linked —* unlinks the list. Its items and the notes stay.

### Brainstorm › 🔗 Connected integrations › 🗑️ Waste calendar

Since v1.13.16. Shown once [Waste Collection Schedule](https://github.com/mampfes/hacs_waste_collection_schedule) is set up. On the evening before every pickup, Brainstorm adds a task at the chosen time, such as *🟡 Put out: Yellow bin*, and ticks it off itself once the pickup day is over.

| Field | What it does |
| :--- | :--- |
| Tasks for pickups | Switches the tasks on (default off). |
| Waste calendars | The calendars with the pickups. Empty means all calendars of Waste Collection Schedule. Any other calendar works as well. An unavailable calendar is skipped (v1.13.17). |
| Category | The category the tasks go to. |
| Time on the evening before | When the task appears (default 18:00); its due time as well. |
| In turn for (ChoreOps) | Only with ChoreOps: the tasks of a pickup day go together to one of these people, the next pickup day to the next one, as ChoreOps chores with points. |
| Points per task | Only with ChoreOps: points per chore. Empty uses the default points of the ChoreOps page. |

- **Texts:** *Collection: Recycling (fortnightly)* becomes *🟡 Put out: Recycling*. Words like *Pickup* or *Collection* at the start and remarks in brackets are dropped. The sign follows the waste type: 🟡 recycling/packaging, 🟤 organic, 🔵 paper, 🟢 glass, 🌿 garden, 🎄 tree, 🛋️ bulky, ☣️ hazardous, 🔌 electronic, 👕 textiles, 🔩 metal, ⚫ residual, otherwise 🗑️. The new standard labels of Waste Collection Schedule 3.0 (e.g. *Food and beverage cartons*, *Hazardous Waste*) are covered. An entry like *Paper, Organic* becomes two tasks.
- **Ticking off:** after midnight of the pickup day an open task ticks itself off. Ticked off earlier, it is not added again.
- **Restart:** if Home Assistant was off at the time, tomorrow's tasks come about a minute after the start.
- As source the card shows *🗑️ Waste calendar* with the name of the calendar.

### Brainstorm › 🔗 Connected integrations › 🔋 Battery Notes

Since v1.13.18. Shown when [Battery Notes](https://github.com/andrew-codechimp/HA-Battery-Notes) is installed, and only works together with *Batteries*.

| Field | What it does |
| :--- | :--- |
| Show the battery type | Battery tasks name the type and number, such as *Replace the battery: Hallway sensor (8 %) · 2× AA* (default on). |
| Report the battery as replaced | Ticking off a battery task by hand calls `battery_notes.set_battery_replaced` for its device (default on). A task that closes because the level rose reports nothing. |
| Put the batteries on Bring! now | Only with Bring!: once, on saving, puts the batteries of all open battery tasks on the default Bring list. |

- **Bring! button in the card:** in the category of the battery tasks the card shows *🛒 Batteries to Bring!*. It puts e.g. *Batteries AA* with *4×* on the default list; types already open there are left out. The action `brainstorm.batteries_to_bring` does the same (optionally with `list`).
- Only devices whose battery type Battery Notes knows are counted.

### Brainstorm › 🔗 Connected integrations › 🍲 Mealie

Since v1.28.0. Shown when the [Mealie integration](https://www.home-assistant.io/integrations/mealie/) is set up. Brainstorm takes over the meal plan as a note *Meal plan 11/23 – 11/29*: every meal becomes a subtask like *11/24 · Lasagne* with servings and recipe steps in its description, and its ingredients subtasks below. Mealie itself is not changed.

| Field | What it does |
| :--- | :--- |
| Days | How many days from today the meal plan covers, 1 to 14 (7 by default). |
| Category | Where the meal plan goes; without one the default category. The Bring category is not offered, as its notes cannot be sent to Bring!. |
| Take over the meal plan now | Once on saving: reads the meal plan and adds it. |

- **Ingredients to Bring!:** Like with any recipe, 🛒 on a meal sends its ingredients to a Bring list.
- **Every week by itself:** The action `brainstorm.import_mealplan` (optional `days`, `category`, `config_entry_id`) can go into an automation, for example on Sundays at 6 pm.
- Meals without a recipe (only a title or note in Mealie) appear without ingredients.

### Brainstorm › 🔗 Connected integrations › 💬 WhatsApp

Since v1.14.0. Always shown, as WhatsApp bridges work in many ways. A WhatsApp bridge, such as the integration [ha-whatsapp](https://github.com/FaserF/ha-whatsapp), fires an event for every message it receives. Brainstorm adds every line of a message from an allowed number as a note of the person the number belongs to, and confirms it with a reply.

| Field | What it does |
| :--- | :--- |
| Notes by WhatsApp | Switches it on (default off). |
| Allowed numbers | One number per line with its person, such as `+49 171 1234567 = person.jan`; the person may also be written by name (*Jan*). `+49…`, `0049…`, `0171…` and bridge ids like `491711234567@c.us` all mean the same number. Messages from other numbers are ignored. |
| Category | Empty sorts the notes like typed ones, a category named at the start of the text included. |
| Keyword | Optional: only messages starting with this word become notes, such as *Note: milk*. The word is left out. |
| Confirm with a reply | Sends back *✅ Noted in Shopping: Milk* (default on). |
| Event of the bridge | Default `whatsapp_message_received` (ha-whatsapp). *Developer tools › Events* shows what another bridge fires. |
| Field of the text | Optional, a dot leads into a nested field (`message.text`). Empty tries the usual fields `content`, `body`, `text` and `message`. |
| Field of the sender | Optional, like the text. Empty tries the usual fields `from`, `sender`, `phone` and `chat_id`. |
| Action for the reply | Called with `target` and `message`; default `whatsapp.send_message`. A missing action only leaves out the reply. |

- **Several lines** become several notes (at most 20), list signs like `-` or `•` are dropped.
- **Own messages** (fields like `fromMe`) are ignored, so a reply never becomes a note.
- The note belongs to the Home Assistant user of the person, so privacy works as for notes typed in by them. As source the card shows the original WhatsApp logo with *WhatsApp* and the name of the person (v1.14.1).

### Brainstorm › 🔗 Connected integrations › ✈️ Telegram

Since v1.15.0. Shown once the [Telegram bot](https://www.home-assistant.io/integrations/telegram_bot/) integration is set up. Every line of a message from an allowed Telegram user to your bot becomes a note of the person the user belongs to, and the bot confirms it as a reply in the same chat.

| Field | What it does |
| :--- | :--- |
| Notes by Telegram | Switches it on (default off). |
| Allowed Telegram users | One Telegram user id per line with its person, such as `123456789 = person.jan`; the person may also be written by name. The id of a group (with a minus, such as `-1001234567890`) allows everyone in it. Messages from others are ignored. |
| Category | Empty sorts the notes like typed ones, a category named at the start of the text included. |
| Keyword | Optional: only messages starting with this word become notes, such as *Note: milk*. Commands always work. |
| Confirm with a reply | The bot answers *✅ Noted in Shopping: Milk* (default on), through the same bot when several are set up. |

- **Commands:** `/note`, `/notiz`, `/idea` and `/idee` add a note without the keyword, such as `/notiz Milch kaufen`; `/note@my_bot` works in groups. Other commands are left alone, so your own automations keep them.
- **Finding the id:** write to the bot once. Brainstorm leaves the message out and the page then shows *ℹ️ Last wrote without being allowed: `123456789 (Jan)`*, ready to copy. The same works on the WhatsApp page.
- The bot itself only takes messages from the chats allowed in the Telegram bot integration. As source the card shows the Telegram logo with *Telegram* and the name of the person.

### Brainstorm › 🔗 Connected integrations › 📧 Mail

Since v1.16.0. Shown once the [IMAP](https://www.home-assistant.io/integrations/imap/) integration is set up. A new mail from an allowed address becomes one note of the person the address belongs to: the subject is its text, the body its description.

| Field | What it does |
| :--- | :--- |
| Notes by mail | Switches it on (default off). |
| Allowed addresses | One address per line with its person, such as `jan@example.com = person.jan`; `Jan <jan@example.com>` works as well. Mails from other addresses are left alone. |
| Category | Empty sorts the notes like typed ones, a category named at the start of the subject included. |
| Recognise mails by | Which mails become a note in the list and the mind map (v1.16.0): *Keyword at the start of the subject* (default, such as *Note: tyres*), *Keyword anywhere in the subject* (such as *Tyres (note)*), *Keyword anywhere in the mail* (subject or text) or *Every mail of the allowed addresses*. |
| Keyword | The word a mail is recognised by, such as *Note*; recommended, so ordinary mails of the same sender stay mails. It is left out of the note. Empty counts every mail. |
| Mark the mail as read | Marks a mail that became a note as read (default on), through `imap.seen`. |
| Action for the reply | Optional: a notify action such as the one of [SMTP](https://www.home-assistant.io/integrations/smtp/). It gets `message`, `title` *Brainstorm* and the sender as `target`. Empty sends no reply. |

- **Subject:** *Re:*, *AW:*, *Fwd:* and *WG:* in front are dropped. A mail without a subject takes the first line of its body as the note.
- **Body:** quoted lines (`>`), everything after the signature (`-- `), after *On … wrote:* or *-----Original Message-----* is left out; at most 2000 characters. **Forwarded mails** keep only what you wrote above them: everything from *Forwarded message*, *Begin forwarded message*, *From:*/*Sent:* (also in bold as Outlook writes it) is cut off (since v1.18.2). Mails that only come as HTML become plain text. If the IMAP integration does not send the text with its event, Brainstorm reads it with `imap.fetch`.
- The IMAP integration only reports mails matching its search (such as *UnSeen UnDeleted*) in its folder. A mail reported again is not noted twice. As source the card shows *📧 Mail* with the name of the person.

### Brainstorm › 🔗 Connected integrations › 🛒 Bring!

Only shown when the [Bring!](https://www.home-assistant.io/integrations/bring/) integration is set up. All your Bring lists land in one category: each list becomes a main note, and its items become its subtasks.

```
🛒 Einkauf
├─ 🏠 Zu Hause
│   ├─ Milch
│   └─ Brot
└─ 🚐 Camper
    └─ Gas
```

| Field | What it does |
| :--- | :--- |
| Sync Bring! | Switches the sync on or off. Switched off, notes and items stay where they are. |
| Category | Pick a category or type a new name, which is created when you save. |
| Lists | Leave empty to sync all lists, including lists added later. |
| Default list | Notes that land in the category without a list, for example *"we need milk"* by voice, go to this list and hang under its note. |
| Hide bought items after (days) | Ticked off items leave the completed view after this many days (default 3) and are archived. In Bring they stay in the recent list for buying again. 0 keeps them. |
| Share the category with everyone | Only shown with privacy on. Only notes shared with everyone are synced, as everyone with access to Bring sees them. |

- **Both ways:** New items, ticks and deletions travel between Brainstorm and Bring. Ticking off moves the item to *Recently used* in Bring.
- **Moving:** Hang a subtask under another list note, and the item moves to that list.
- **Bought before:** A note with the name of an item in *Recently used* brings that item back instead of adding it twice, as Bring allows each name only once per list.
- **From other categories (v1.13.4):** *🛒 Send to Bring!* in the ⋯ menu puts any other note, or its open subtasks, on a list; the default list is preselected.
- **Amounts:** The specification of a Bring item, such as *1.5 l*, is kept with the note (field `spec`).
- **List notes** take their name from Bring. A deleted list note comes back with its items, and the note of a list that is no longer synced is archived.
- **Fast:** Changes by others are picked up through Bring's activity events, and everything is compared every 5 minutes as well.

### Brainstorm › Reminders › Lock times per Echo

Keeps single Echos silent for Brainstorm at set times, such as nights in the children's room (v1.7.7). Up to three lock times, each for one or more Echos, and they may span midnight.

| Field | What it does |
| :--- | :--- |
| Echos 1 | The Echos of lock time 1. Empty removes it. |
| From 1 | Start of lock time 1. |
| Until 1 | End of lock time 1. Earlier than the start means the next morning. |
| Also Do not disturb 1 | Switches Do not disturb of these Echos on at the start and off at the end, so Alexa itself is silent too. Needs Alexa Media Player. |
| Echos 2 | The Echos of lock time 2. Empty removes it. |
| From 2 | Start of lock time 2. |
| Until 2 | End of lock time 2. Earlier than the start means the next morning. |
| Also Do not disturb 2 | Switches Do not disturb of these Echos on at the start and off at the end, so Alexa itself is silent too. Needs Alexa Media Player. |
| Echos 3 | The Echos of lock time 3. Empty removes it. |
| From 3 | Start of lock time 3. |
| Until 3 | End of lock time 3. Earlier than the start means the next morning. |
| Also Do not disturb 3 | Switches Do not disturb of these Echos on at the start and off at the end, so Alexa itself is silent too. Needs Alexa Media Player. |

- **Other Echos keep speaking:** A reminder still goes to the Echos of the reminder that are not locked.
- **Phone as fallback:** If no Echo is left, the reminder goes to the phone right away instead of after the waiting time.
- **Test:** *Test channels now* speaks in a lock time too, as you start it yourself.

### Brainstorm › Batteries

Turns low batteries into tasks (v1.7.5). Every battery sensor counts: a level in percent, or a sensor that only reports a weak battery.

| Field | What it does |
| :--- | :--- |
| Create battery tasks | Switches battery tasks on or off. Switched off, no new tasks are made and existing ones stay. |
| Threshold | A task is created at this level or below (default 20 %). |
| Category | Pick a category or type a new name, which is created when you save. Suggested is *Smarthome*. |
| Leave out | Batteries that should never create a task, such as a home battery. Leaving out one sensor leaves out its whole device. |
| Include phones and tablets | Devices of the Companion app are charged every day, so they are left out unless switched on. |

- **One task per device**, even if integrations like Battery Notes add more sensors for the same battery. It is named after its device, e.g. *Replace the battery: Motion sensor hall (18 %)*.
- **Only after 3 hours:** A task is only created once the device has reported a low battery for 3 hours in a row (since v1.18.1). A single wrong level between good ones, which some sensors send now and then, creates no task.
- **New battery only from the level:** If a device has a level sensor, only a good level ticks the task off, never a weak flag alone (since v1.20.2). Some flags say “not weak” on an empty battery and come back before the level after a radio gap.
- **Ticks itself off:** Once no sensor of the device reports a weak battery and the level is 10 points above the threshold, the task is ticked off. The gap keeps a battery around the threshold from creating and closing tasks. Since v1.30.3 the good level also has to last 3 hours; only a level of 90 % or more counts as a new battery at once. So a sensor that jumps between two values (say 19 % and 42 %) no longer ticks off its task after a few minutes. Devices that only report weak or not weak also wait 3 hours after a change.
- **Sensor jumps:** If the level of a device with an open task goes from low to good and back several times, Brainstorm adds a hint to the description once, such as *"⚠️ The sensor keeps jumping between 18 % and 42 %"* (since v1.30.5). Usually the battery really is close to empty.
- **Ticked off by hand** before the battery is replaced, the task does not come back. The next weak battery makes a new one.
- **After a restart**, all batteries are checked once.

### Brainstorm › Sensor tasks

Turns a sensor value into a task (v1.11.10), such as *Change the water filter* after 300 operating hours, *Water the monstera* when soil moisture falls below 20 %, or *Empty the washing machine* once it has finished. The first page lists your rules:

| Field | What it does |
| :--- | :--- |
| Rule | Choose a rule to change or delete it, or *➕ New rule*. |

A rule has these fields:

| Field | What it does |
| :--- | :--- |
| Entity | Any entity, such as a sensor, a counter, a number helper or a binary sensor. |
| Condition | *Reaches or exceeds* and *Reaches or falls below* compare numbers, *Is exactly (state)* compares the state as text, ignoring upper and lower case. |
| Value | A number for limits, such as `300` or `19.5`, or a state, such as `off` or `finished`. |
| Task | The text of the task. Its description names the sensor and its value, such as *Triggered by Water filter operating hours: 300 h*. |
| Category | Choose a category or type a new name, it is created on saving. *Smarthome* is suggested. |
| Tick off by itself | Ticks the task off once the sensor is back to normal (on by default). |
| Back to normal at | Optional, numbers only: only this value counts as back to normal, such as `0` for a counter you reset after changing the filter. It must lie on the normal side of the limit. Without it, anything beyond the limit counts as normal. |
| Set back when ticked off | Optional (v1.11.11): when you tick the task off by hand, this entity is set back. A counter (`counter`) is reset, a button (`button`, `input_button`) is pressed, a number (`input_number`, `number`) goes to 0 or its minimum, a script runs. One tap closes the maintenance loop: filter changed, ticked off, counter back at 0. Nothing happens when the task ticks itself off. |
| ChoreOps person | Optional, only with ChoreOps (v1.13.11): the task goes to ChoreOps for this person as soon as it is created. A parent approves it there, and it is ticked off here. If the hand-over fails, the task stays in Brainstorm and the log names the reason. |
| ChoreOps points | Optional: points of that chore. Empty means the *Default points* of the ChoreOps settings. |
| Delete this rule | Only when editing: removes the rule. Its open task stays. |

- **One task per occurrence:** while the condition stays met, no second task is created. Only once the sensor has been back to normal and the condition is met again is there a new one.
- **Ticked off by hand** before the sensor is back to normal, the task does not come straight back.
- **Without *Tick off by itself*** the task stays open until you tick it off, and also stands for the next occurrence until then.
- **After a restart** and after saving, every rule is checked once; a rule already met creates its task at once. *Unavailable* and *Unknown* are skipped.
- The task carries the source 📟 *Sensor* with the name of the entity and reaches reminders and automations like any new note.

### Brainstorm › Privacy & Users

| Field | What it does |
| :--- | :--- |
| Keep ideas private | Each person then sees only their own entries and what is shared with them. |
| Main user | Owns all existing ideas, and everything said to an Echo. Voice, briefing and review only mention this person's ideas. |
| Keep exporting to Markdown files | These files contain all ideas and can be read by anyone with access to the config folder. |
| Offer these users for sharing | Leave empty to offer everyone. Use this to hide technical accounts such as MQTT. |

### Brainstorm › Assign Echos & Apps

| Field | What it does |
| :--- | :--- |
| Echo or Alexa app | The Echo or Alexa app you want to assign. You can also type a name. |
| Person | Leave empty to remove the assignment. |

## Operating level

Under **Configure ➔ General Settings & Export ➔ Operating level** you choose how much Brainstorm shows. The level applies to everyone, to both cards and to the configure menu. New installations start with *Normal*, existing ones keep *Pro*, so everything stays as before.

| Level | List card and edit dialog | Mind map | Configure menu |
|---|---|---|---|
| **Beginner** | input, microphone, categories, ticking off, search; in the dialog title, description, category, priority and due date | only *Around the center*, New idea, zoom, full screen | without batteries, sensor tasks, lock times, rules per list, Echos & apps and AI text cleanup |
| **Normal** | also subtasks, multi-select, markers, repeating, attachments, sharing, AI suggestions | also *Tree*, *Outline*, *Kanban*, focus, levels, search and filter, multi-select, export as picture, PDF and Markdown | like Beginner |
| **Pro** | everything: progress, numbering and sorting, callout, frame, shape, remind on Echos, original text, "in progress" | everything: *Org chart*, *Timeline*, *Matrix*, rules, cross links, frames, brainstorm and presentation mode, OPML/FreeMind, summing up a branch, all shortcuts | everything |

Hiding deletes nothing: markers, progress or frames that are set stay visible on the cards. In the edit dialog **More fields …** brings the hidden fields back. Each card can have its own level with `level: beginner`, `normal` or `pro`, for example a kitchen tablet that always shows *Beginner*.

## Integration

[**Settings ➔ Devices & Services ➔ Brainstorm Hub ➔ Configure**](https://my.home-assistant.io/redirect/integration/?domain=brainstorm) opens a menu. Every field is described [above](#during-setup).

| Menu | Typical setting |
|---|---|
| **Manage Categories** | add "Holiday", rename "Projects", hide empty ones |
| **Category Design (Color & Icon)** | "Holiday" gets `mdi:beach` and orange |
| **General Settings & Export** | default category, Smart Text Optimization, dates from speech, glossary, Markdown export to `/config/brainstorm.md`, allowed Echos |
| **Alexa Voice Input & Skill** | mode *routines*, *skill* or *both*; skill code and interaction model to copy |
| **Link To-do Lists** | keep *Shopping* in sync with Todoist or Google Tasks, both ways |
| **Reminders ➔ On/Off & Channels** | announcement on the kitchen Echo, push to the phone 5 minutes later, urgent notes at once |
| **Reminders ➔ Quiet Hours, Briefing & Weekly Review** | quiet 22–7, briefing at 7:30 only when someone is home, review on Sundays at 18:00 |
| **Reminders ➔ Rules per List** | announce "Shopping" only at the store (zone), "Daily Life" on Mondays at 8 |
| **Reminders ➔ Places & Coming Home** | "don't forget screws at the hardware store" fires when you enter that zone |
| **Reminders ➔ People** | Alex's reminders go to Alex's phone and the office Echo |
| **Reminders ➔ Calendar & Alexa Reminders** | put due dates into `calendar.family`, also set a real Alexa reminder |
| **Reminders ➔ Lock times per Echo** | kids' room Echo silent 19–7, optionally with Do Not Disturb |
| **Reminders ➔ Test channels now** | test announcement and test push |
| **AI** | let an AI service clean up spoken text |
| **Privacy & Users** | everyone sees only their own notes, share lists on purpose |
| **Assign Echos & Apps to People** | the bedroom Echo belongs to Anna |
| **🛒 Bring!** | Bring lists as main notes, items as subtasks, both ways (only with the Bring integration) |
| **Batteries** | below 20 % the task *Change battery: hallway motion sensor (18 %)*, completes itself after the change |
| **Sensor tasks** | from 300 operating hours the task *Change the water filter*, completes itself once the counter is reset |
| **Delete done entries** | remove done notes after 30 days automatically |
