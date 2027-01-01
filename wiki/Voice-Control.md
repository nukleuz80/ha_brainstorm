🏠 [Home](Home) · 🇩🇪 [Deutsche Version](Sprachsteuerung)

## 🗣️ Voice Commands

Which language applies depends on where you speak: the skill follows the language of your Echo, everything else the language of Home Assistant. The German commands are in the [German documentation](https://github.com/nukleuz80/ha_brainstorm).

### Alexa Skill (Recommended)

Your own skill is the most reliable way. The setup is in the chapter *Optional: Your Own Alexa Skill* below. Start each sentence with *"Alexa, ask Brainstorm to"*:

| You say | What happens |
| :--- | :--- |
| *"note dim the basement light"* | Saves a note. Also: *idea*, *remember*, *add*, *write down* |
| *"remind me tomorrow at 8 to take out the bins"* | Saves a note with a reminder |
| *"done take out the bins"* or *"done"* | Completes a note, or the last reminder |
| *"later"* | Moves the last reminder by one hour |
| *"read"* or *"read daily life"* | Gives the overview, or reads a category |
| *"read everything"* | Reads all notes |
| *"show my lists"* or *"show daily life"* | Shows the lists on an Echo with a screen |

### Alexa Dialog

Say *"Alexa, brainstorm"*, Alexa asks for your note and confirms the category. It needs the Alexa Actionable Notifications skill. Copy the script and automation from [`examples/alexa_dialog.en.yaml`](https://github.com/nukleuz80/ha_brainstorm/blob/main/examples/alexa_dialog.en.yaml) and create a routine in the Alexa app with the script as its scene, because **Brainstorm** is also the name of a band and Alexa would otherwise try to play music. Routines take priority over music search.

### Alexa Direct Commands

Say everything in one sentence: *"Alexa, note dim the basement light"*, *"Alexa, idea repair the sprinkler"*, *"Alexa, remember to fertilize the tomatoes"*. An automation stops any skill or music that started and confirms the entry. Copy it from [`examples/alexa_direct_commands.en.yaml`](https://github.com/nukleuz80/ha_brainstorm/blob/main/examples/alexa_direct_commands.en.yaml). Alexa does not know these commands, so it may answer with an error first.

### Home Assistant Assist

**Brainstorm sentences** need your own custom sentences. Copy [`examples/custom_sentences/en/brainstorm.yaml`](https://github.com/nukleuz80/ha_brainstorm/blob/main/examples/custom_sentences/en/brainstorm.yaml) to `/config/custom_sentences/en/`, add [`examples/intent_script.en.yaml`](https://github.com/nukleuz80/ha_brainstorm/blob/main/examples/intent_script.en.yaml) to your `intent_script`, and restart Home Assistant:

- 🗣️ *"Add mow the lawn to Brainstorm"*
- 🗣️ *"New idea water the flowers"*
- 🗣️ *"Note create a database backup"*
- 🗣️ *"Remember to change the tires"*
- 🗣️ *"What is in daily life in Brainstorm?"*

**To-do list sentences** use Home Assistant's built-in commands:

- 🗣️ *"Add milk to the Brainstorm Hub Inbox list"*
- 🗣️ *"Check off milk on the Brainstorm Hub Inbox list"*

## 🎙️ Using Only Selected Echos

By default, every Echo can capture ideas. To limit this, go to [**Settings ➔ Devices & Services ➔ Brainstorm Hub ➔ Configure ➔ General Settings & Export**](https://my.home-assistant.io/redirect/integration/?domain=brainstorm) and select the Echos under **Echo devices for voice input**. An empty list means all Echos.

The Alexa voice flows run as automations and scripts in your own Home Assistant configuration, so each entry point needs this condition (`echo_device` holds the calling Echo):

```yaml
- condition: template
  value_template: >-
    {% set allowed = state_attr('sensor.brainstorm_ideen_ubersicht', 'allowed_echos') %}
    {{ not allowed or echo_device in allowed }}
```

## 🎙️ Optional: Your Own Alexa Skill (One Sentence, One Answer)

Without a skill, Alexa often reports an error first when you say *"Alexa, note ..."*, because it does not know that command. Your own skill gives a single answer: *"Alexa, ask Brainstorm to note dim the basement light."* ➔ *"Saved under Smart Home."*

The skill belongs to you and only talks to your own Home Assistant. **Requirements:** a free [Amazon developer account](https://developer.amazon.com/alexa/console/ask) on the same account as your Echos and a Home Assistant reachable over public HTTPS (for example through Home Assistant Cloud). Home Assistant offers the voice model in its own language. German and English exist, and other languages get the English one. The skill answers in the language of the request.

<a href="https://github.com/nukleuz80/ha_brainstorm/releases/download/v1.30.6/brainstorm-alexa-skill-en.mp4"><img src="https://raw.githubusercontent.com/nukleuz80/ha_brainstorm/main/docs/video/poster-alexa-skill-en.jpg" width="480" alt="Video"></a>

> 🎬 **Prefer to watch?** The [setup video](https://github.com/nukleuz80/ha_brainstorm/blob/main/docs/videos_en.md#your-own-alexa-skill-6-minutes) shows every setting in its own chapter (6 minutes, English narration). A [German version](https://github.com/nukleuz80/ha_brainstorm/blob/main/docs/video-alexa-skill.md) is available too.

1. In Home Assistant, go to **Brainstorm Hub ➔ Configure ➔ Alexa Voice Input & Skill**, choose **Skill** or **Both** and continue. Keep this window open, it shows the two fields to copy.
2. In the [Alexa developer console](https://developer.amazon.com/alexa/console/ask), click **Create Skill** and choose: name `Brainstorm`, the language of your Echo, such as **English (US)**, type **Custom**, hosting **Alexa-hosted (Python)**, template **Start from Scratch**.
3. Open **Build ➔ Interaction Model ➔ JSON Editor**, replace the content with the **Voice model** field, click **Save**, then **Build**, and wait for the success message.
4. In the **Code** tab, replace `lambda_function.py` with the **Skill code** field and click **Deploy**.
5. In the **Test** tab, set the stage to **Development**.
6. Click **Submit** in Home Assistant and say *"Alexa, ask Brainstorm to note test idea."* The first request links your skill, other skills are rejected afterwards. **Configure** shows the link and the last request.

**Offline buffer (since v1.21.0):** If Home Assistant cannot be reached, for example during a restart or a Nabu Casa outage, the skill keeps new ideas and reminders. Alexa then says *"Home Assistant cannot be reached right now. I kept it …"*. With the next sentence to Brainstorm, the skill hands the kept entries over. Home Assistant recognises each sentence by its id and stores it only once, even if it arrives twice after a timeout. This works with an **Alexa-hosted** skill, which uses its own S3 storage for it. A self-hosted skill still says that nothing was saved. Questions such as *"what's due"* are not kept. Relative times such as *"tomorrow"* count from the moment of delivery. This needs the skill code to be copied once more.

**Notes:** Keep the skill code private, it contains your secret address. If it leaks, create a new one there and copy the skill code again. The Echo selection and device display apply to the skill too. For this, Home Assistant learns each Echo from the Alexa history on its first sentence (this needs the Alexa Media integration), which can take up to 3.5 seconds longer. If the history entry arrives later, the idea is still saved and the Echo is added afterwards. In the menu you need a command word such as *"note ..."*. Alexa does not pass **free sentences without a command word** to a skill. Since v1.6.20, Home Assistant takes such sentences from the Echo's Alexa history (through Alexa Media) and saves them anyway. Alexa answers right away with *"Okay, noted"*. Alexa writes the sentence to its history only together with this answer, so the idea appears a few seconds later. Home Assistant finds the right history entry by exactly this answer. If none arrives within a minute, Home Assistant shows a notification instead of losing the sentence silently. The Alexa app reports no history, so it keeps asking for a command word. This needs the skill code to be copied once more. For **Skill** mode to turn off the existing capture, your automation has to check the `voice_mode` attribute:

```yaml
- condition: template
  value_template: "{{ state_attr('sensor.brainstorm_ideen_ubersicht', 'voice_mode') != 'skill' }}"
```

**Troubleshooting:** *"I don't know how to help with that"* usually means the **Build** is missing, the **Test** tab is not set to **Development**, or the console and Echo use different Amazon accounts. Try the sentence in the **Test** tab first. If Alexa says the idea was not saved, check the mode and whether Home Assistant is reachable.

## 📱 iPhone: Shortcut with Siri, Action Button or Back Tap

The fastest way from an iPhone: trigger, speak, done, without opening an app. It needs the Home Assistant companion app.

<a href="https://github.com/nukleuz80/ha_brainstorm/releases/download/v1.30.6/brainstorm-iphone-en.mp4"><img src="https://raw.githubusercontent.com/nukleuz80/ha_brainstorm/main/docs/video/poster-iphone-en.jpg" width="480" alt="Video"></a>

> 🎬 **Prefer to watch?** The [iPhone video](https://github.com/nukleuz80/ha_brainstorm/blob/main/docs/videos_en.md#iphone-shortcut-2-minutes) builds the shortcut step by step.

1. In the **Shortcuts** app, create a shortcut named **Brainstorm**. The name is also your Siri phrase.
2. Add **Dictate Text**, choose your language, and stop listening **After Pause**.
3. Add the Home Assistant action **Perform Action** and choose `brainstorm.add_idea`.
4. Paste this JSON into the data field and put the **Dictated Text** variable between the quotes after `"text":`:
   ```json
   {"text": "", "source": "siri", "device": "iPhone"}
   ```
5. Choose a trigger: **Settings ➔ Action Button ➔ Shortcut**, **Settings ➔ Accessibility ➔ Touch ➔ Back Tap ➔ Double Tap**, or *"Hey Siri, Brainstorm"*.

The note appears as **Siri (iPhone)** with an Apple logo. You can choose any device name in the JSON. If the shortcut reports that the data could not be read, the field is not valid JSON, often because the iPhone typed curly quotes. Paste the text or temporarily turn off **Settings ➔ General ➔ Keyboard ➔ Smart Punctuation**.

**Tick off by shortcut (from 2.0):** Build a second shortcut **Done** the same way, but in step 3 choose **Tick off by text** (`brainstorm.done_by_text`) with the data field `{"text": ""}` and the variable **Dictated Text**. Add **Show Notification** with the result to see *"Done: milk."* or, for an unclear match, the question. Only a clear match is ticked off; otherwise nothing changes.

## 🎙️ Microphone in the Quick Input

The list card has a **🎙️** next to the quick input. Tap, speak, and the text appears in the field for checking. Recording ends on a pause, on another tap or after 30 seconds. It uses your preferred Assist pipeline, which needs a speech-to-text engine. The microphone only appears over HTTPS, so in the companion app or through an HTTPS address such as Home Assistant Cloud. Turn it off in the card settings or with `show_mic: false`.

## ✅ Tick off by voice (from 2.0)

Just say what you have done. It works with your own Alexa skill (*"Alexa, tell Brainstorm …"*) and with Assist, there without `intent_script`: Brainstorm brings the commands itself, you only need the custom sentences [`examples/custom_sentences/en/brainstorm.yaml`](https://github.com/nukleuz80/ha_brainstorm/blob/main/examples/custom_sentences/en/brainstorm.yaml).

| You say | What happens |
|---|---|
| "dentist **done**", "**complete** mow the lawn", "**cross off** milk" | The matching entry is ticked off |
| "I **bought** milk", "I **called** the dentist", "bathroom **cleaned**" | the same, also with bought, paid, called, cleaned, fixed |
| "**list shopping** milk done" | looks only in that list |
| "**undo**" | brings back the entry last ticked off (for 5 minutes) |

**How Brainstorm decides:** Matching is fuzzy. "two" finds "2", and a misheard abbreviation like "t. r. v." becomes "TRV". If exactly one entry clearly fits, it is ticked off at once and Alexa says which one. If the match is unsure, Brainstorm asks once (*"Do you mean call the dentist?"*); with several matches it offers up to three (*"the second"* or the name is enough). If the entry is on several lists and you named none, Brainstorm asks for the list. *"No"* cancels. With Assist the microphone stays open for the answer. If you name only a list in Assist while no question is open, Brainstorm reads that list.

**Try it first:** In the **sentence tester** of the settings, the mode **Tick off** shows what a sentence would tick off, which question would come and how well the candidates fit in percent. Nothing is ticked off.

> [!NOTE]
> For the skill, copy the voice model and skill code once more. You can only tick off what you may edit; with privacy, an Assist speaker counts as the person it is assigned to.

## 💬 Examples


### Alexa without a skill

This needs the Alexa Media integration and the automations in [`examples/`](https://github.com/nukleuz80/ha_brainstorm/tree/main/examples/).

**Dialog** ([`alexa_dialog.en.yaml`](https://github.com/nukleuz80/ha_brainstorm/blob/main/examples/alexa_dialog.en.yaml))

> 🗣️ "Alexa, brainstorm"
> 🤖 "Brainstorm is ready. Speak your note."
> 🗣️ "The roses in the garden need cutting."
> 🤖 "Saved under House & Garden."

**Direct, in one sentence** ([`alexa_direct_commands.en.yaml`](https://github.com/nukleuz80/ha_brainstorm/blob/main/examples/alexa_direct_commands.en.yaml))

| You say | Result |
|---|---|
| "Alexa, **idea** repair the sprinkler" | House & Garden |
| "Alexa, **note** dim the basement light" | Smart Home |
| "Alexa, **remember to** fertilize the tomatoes" | House & Garden |

Alexa does not know these commands, so it may answer with an error first. The skill avoids that.

### Alexa with your own skill

With the skill Alexa answers only once. The setup is [above](#️-optional-your-own-alexa-skill-one-sentence-one-answer). A 🎬 [video walkthrough](https://github.com/nukleuz80/ha_brainstorm/blob/main/docs/videos_en.md#your-own-alexa-skill-6-minutes) has one chapter per setting. Start each sentence with **"Alexa, ask Brainstorm to …"**.

| Goal | Examples |
|---|---|
| Add a note | "… **note** dim the basement light", "… **idea** build a raised bed", "… **remember** to change the tires", "… **add** milk", "… **write down** printer ink". A comma or colon after the command word does not matter (German *„Merke dir, dass …“*, *„Notiere: …“*); *„Schreib auf die Einkaufsliste …“* picks the shopping category |
| Reminder | "… **remind me** tomorrow at 8 to take out the bins" |
| Complete | "… **done** take out the bins"; just "… **done**" completes the last reminder |
| Postpone | "… **later**" moves the last reminder by one hour |
| Cancel | End the sentence with "… **no stop**", "… **stop stop**", "… **no cancel**" or "… **no, forget it**" to cancel (since v1.30.23), also with "please" or "thanks" after it (since v1.30.24). Since v1.30.30, "**never mind**" cancels on its own or after punctuation in Alexa's transcript. "… **no never mind**" also works without punctuation. |
| Read out | "… **read**" (overview), "… **read** daily life" or "… **read everything**". Since v1.30.30 the Alexa interaction model also includes "… **what's on my list** daily life", "… **what's on** daily life" and "… **what is on** daily life". |
| Show (Echo Show) | "… **show my lists**", "… **show** daily life" |
| Show the mind map (Echo Show) | "… **show the mind map** house and garden", "… **show the mind map**" (since v1.17.0) |
| Free sentence | "… we are out of shower gel" → Alexa says "Okay, noted", the note follows a few seconds later from the Alexa history |

> [!TIP]
> Free sentences without a command word only work on an Echo, not in the Alexa app, because the app reports no history. They need the Alexa Media integration.

#### Mind map on the Echo Show

Since v1.17.0 every page on the Echo Show has a **Mind map** button on top. It switches between list and mind map right on the device, without asking Alexa again. The category sits in the middle, the main tasks branch out to both sides and subtasks further out; urgent and high priority get a coloured border. Up to three levels and seven branches per node are drawn, the rest is shown as "+ n". The Echo draws the map itself (Alexa Vector Graphics), so it needs no picture address and no new skill code. "Show the mind map …" opens it right away. Like the list, it stays until the Echo returns to its home screen after a while without a touch. Since v1.20.3, long titles wrap onto two lines instead of being cut off, and a flat mind map uses the full screen height. Since v1.20.6 the voice model has its own command for it, so "show me the mind map" without a category is recognised reliably; copy the voice model and skill code once more for it. A show command Alexa cannot place is not stored as an idea. Since v1.20.7 the same goes for device commands like "kitchen light on" said while the skill is still listening: Brainstorm does not store them and asks you to say the command without Brainstorm. A device command is a short sentence ending in "on" or "off" that names exactly one device in Home Assistant or starts with "turn"/"switch"; with "note …" in front it is stored anyway. Since v1.25.0 intercepted sentences are listed in the 📊 Statistics of the list card, where you can still save a mistaken catch as a note, and the sentence tester in the settings warns about a sentence the skill would intercept.

### Home Assistant Assist

The custom sentences are in [`examples/custom_sentences/en/brainstorm.yaml`](https://github.com/nukleuz80/ha_brainstorm/blob/main/examples/custom_sentences/en/brainstorm.yaml), the script in [`examples/intent_script.en.yaml`](https://github.com/nukleuz80/ha_brainstorm/blob/main/examples/intent_script.en.yaml).

| You say | Effect |
|---|---|
| "Add mow the lawn to Brainstorm" | new note |
| "New idea water the flowers" | new note |
| "Note create a database backup" | new note, category Smart Home |
| "Remember to change the tires" | new note |
| "What is in daily life in Brainstorm?" | reads the category |
| "Add milk to the Brainstorm Hub Inbox list" | note through the to-do list |
| "Check off milk on the Brainstorm Hub Inbox list" | completed |

Every category is also a to-do list (`todo.brainstorm_…`), so Assist's built-in list commands work without custom sentences.

### iPhone and Siri

A shortcut with **Dictate Text** and the Home Assistant action `brainstorm.add_idea`:

```json
{"text": "<Dictated Text>", "source": "siri", "device": "iPhone"}
```

> 🗣️ "Hey Siri, Brainstorm" → "buy a bike lock, very urgent" → note with priority **Urgent**.

The Action button or a back tap can start it too. The steps are [above](#-iphone-shortcut-with-siri-action-button-or-back-tap).

### Microphone in the card

Tap 🎙️ next to the quick input and speak. The text then appears in the field for checking. Recording ends on a pause, on another tap or after 30 seconds. It only works over HTTPS and with an Assist pipeline that has speech-to-text.

## What Brainstorm reads from a sentence

Category, leading words and `!` tags work for any text, spoken or typed. Priority words in the middle of a sentence and due dates are only read from spoken sentences. Typed text is otherwise only corrected for spelling.

### Category

Brainstorm checks in this order:

| Rule | Example | Category |
|---|---|---|
| Prefix with a colon | "Smart Home: replace the bathroom sensor" | Smart Home |
| Square brackets | "[Daily Life] call grandma" | Daily Life |
| "Project / Topic / Area …" | "Project workshop build a shelf" | Projects |
| Starts with "for / in the …" | "for the garden buy mulch", "for daily life buy descaler" | House & Garden, Daily Life |
| Hashtag (kept as a tag) | "Scarify the lawn #garden" | House & Garden |
| Keywords in the sentence | "test the zigbee motion sensor" | Smart Home |
| otherwise | "call grandma" | default category |

Built-in keywords per category, for example:

- **House & Garden:** garden, yard, house, lawn, patio, …
- **Smart Home:** smart home, home assistant, iot, zigbee, sensor, …
- **Projects:** project, diy, workshop, crafts, …
- **Daily Life:** household, errands, chores, …
- **Brainstorm:** mindmap, …

Add your own categories under **Configure ➔ Manage Categories**. Their name then counts as a keyword too.

### Priority

| Priority | At the start (spoken and typed) | Anywhere in a spoken sentence | Tag (anywhere) |
|---|---|---|---|
| 🔥 Urgent | "Urgent: …", "ASAP …", "Immediately …", "Top priority …" | "urgent", "very urgent", "asap", "right away", "immediately" | `!urgent` |
| 🔴 High | "Important: …", "High priority …", "Priority 1 …" | "important", "very important", "definitely" | `!high` |
| 🟡 Medium | "Normal priority …" | – | `!medium`, `!normal` |
| 🟢 Low | "Someday …", "Eventually …", "No rush, …", "Low priority …" | "someday", "eventually", "whenever there's time", "no rush" | `!low` |

Without any of these, **Medium** applies. Negations and questions do not count: *"not that urgent"* or *"is it important?"* leave the priority alone. The word found is removed from the text: *"Urgent: fix the tap"* becomes *Fix tap* with 🔥.

### Reminders and due dates

**Same dialog everywhere:** the edit dialog of the list and of the mind map has the same fields in the same order, so callout, frame, shape, numbering and sorting can be set from the list as well, and the parent task from the mind map.

**Repeating:** *Repeat* in the edit dialog lets a note come back every day, weekday, week, 2 weeks, month or year. When you tick it off, the next round appears at once with the next due date and its subtasks open again; the done one stays under *Done*. Ticked off late, it skips the dates that passed. Reopening the done one removes the new round while it is still open. 🔁 marks such notes. With *Changing assignee* every new round goes to someone else: taking turns, whoever did the least, or at random.

**Repeating by voice (from 2.0):** Say the rhythm in the sentence and the note repeats: *„jeden Montag Müll raus“* (every Monday, first round the coming Monday 9:00), *„jeden Abend Tabletten“* (daily at 19:00), *„jeden Montagabend Training“*, *„erinnere mich jeden Freitag um 8 Uhr an …“* or *„jede Woche“*. The rhythm leaves the text. A sentence of only the rhythm (*„jeden Montag“*) is not saved as a note. Alexa and Assist then say when the next round comes. On Alexa, say *„jede Woche“* as an answer to the question for a due date as well.

**Daily overview (from 2.0):** *„Was steht heute an?“*, *„Was liegt heute an?“* or *„Tagesübersicht“* (Alexa and Assist; in English *"what's on today"*) reads what is due today with the time, what is overdue, and the waste pickup of today or tomorrow. Only entries the speaking person may see are read, and nothing is changed. Action: `brainstorm.daily_overview` (optional `category`, `date: today` or `tomorrow`), answers with `speech`. For Alexa, copy the voice model and the skill code once more.

**Place reminders (from 2.0):** *„erinnere mich an Milch beim Supermarkt“* or *„… wenn ich im Büro bin“* gives the note a place when the name fits one of your zones clearly (never a guess between similar zones). When the person arrives, Brainstorm reminds once, then rests for 6 hours; done or put-off notes never remind. You can also pick or clear the zone in the edit dialog (📍) or with `place` in `brainstorm.add_idea` and `update_idea`.

A spoken sentence with a point in time gets a due date, for example after **"remind me (to)"**, **"don't forget (to)"** or **"remember to"**. Turn this off under **General Settings ➔ Take dates from spoken text as a due date**. A time that has already passed leaves the sentence unchanged.

| You say | Due |
|---|---|
| "… tonight" | today 19:00 |
| "… tomorrow" | tomorrow 09:00 |
| "… the day after tomorrow in the morning" | in two days 08:00 |
| "… on Friday at half past eight" | Friday 08:30 |
| "… next week" | Monday next week 09:00 |
| German *„übernächste Woche“*, *„nächste Woche Freitag“* | Monday in two weeks 09:00, Friday next week 09:00 (since v1.30.30) |
| German *„am Montagabend“*, *„Freitagnachmittag“*, *„Sonntagmorgen“* (one word) | Monday 19:00, Friday 15:00, Sunday 08:00 (since v1.30.30) |
| German *„heute/morgen in einer Woche“*, *„in 2 Wochen am Freitag“* | in 7 or 8 days, the Friday of that week (since v1.30.30) |
| "… on the weekend", "… this/next weekend" | coming Saturday 09:00, today when said on a weekend (since v1.30.25) |
| "… around eight", "… shortly before/after eight" | 08:00, 07:55 / 08:05 (since v1.30.26) |
| German *„übernächsten Freitag“*, *„diesen / an diesem Freitag“* | the Friday after next 09:00, the coming Friday 09:00 (today when said on a Friday) (since v1.30.29) |
| German *„heute Nacht um drei“* | the coming night 03:00, even when it is past three already (since v1.30.29) |
| German *„in einer halben Stunde“*, *„in einer Viertelstunde“*, *„in anderthalb Stunden“* | now + 30 / 15 / 90 minutes (since v1.30.29) |
| "… in 20 minutes", "in 2 hours", "in 3 days" | now + that time |
| German *„heute in 2 Stunden“*, *„in 3 Tagen am Freitag“* | now + 2 hours, the Friday in 3 days; *heute* and a weekday that only repeats the date leave the text (since v1.30.33) |

| German *„in einem Monat“*, *„in 2 Jahren“*, *„übernächsten Monat“*, *„Ende des nächsten Monats“*, *„Mitte Januar“*, *„Ende Februar“* | rough dates are read as a date; *„Anfang des Jahres“* said in December means the next year; *„diese Nacht“* counts like *„heute Nacht“* (from 2.0) |
| German *„bis/ab (dem) Freitag“*, *„Kuchen für Samstag backen, morgen“* | Friday 09:00 and *bis/ab (dem)* leaves the text; a weekday that is not the date keeps its *für* in the note (since v1.30.34) |
| German *„Kuchen für Freitag backen bis Freitag“* | Friday 09:00, text *„Kuchen für Freitag backen“*: when the same weekday comes twice, *für Freitag* belongs to the note and the other one is the date (since v1.30.36) |
| German *„Kuchen für Freitag und Brot für Montag backen bis Freitag“* | Friday 09:00, text *„Kuchen für Freitag und Brot für Montag backen“*: when a weekday stands on its own as the date, every *für <weekday>* belongs to the note (since v1.30.37) |
| "… on November 25 at 2 pm" | 25 Nov 14:00 |
| "… tomorrow afternoon" | tomorrow 15:00 |
| "call grandma on Christmas Eve" | 24 Dec 09:00 |
| "… on the first Sunday of Advent at 3 pm" | next first Advent 15:00 |
| "… on the 24th at 2 pm", "by the 1st" | next 24th or 1st (since v1.30.4) |

Without any time, **9:00** applies; if that has already passed today (*"today"*, or on the holiday itself *"on Christmas Eve …"* at 12:20), it is the next full hour, here 13:00 (since v1.30.5). In German, a time from **1 to 5 o'clock** without a part of the day counts as the afternoon (since v1.28.2): *„um halb drei“* is 14:30, *„um 3 Uhr“* 15:00. *Früh*, *morgens* or *nachts* keep the night (*„um 3 Uhr nachts“* 03:00), as does a written time like *„03:00“* or *„4:45“*; *„12 Uhr nachts“* is midnight. From 6 o'clock on the time stays as it is. *Halb* and *viertel* also work for an appointment (*Termin*) without a day. **Holidays** (since v1.30.2): the first to fourth Sunday of Advent, St. Nicholas Day, Christmas Eve, Christmas (Day), Boxing Day, New Year's Eve, New Year's Day, Valentine's Day, Halloween, Good Friday, Easter, Easter Monday, Pentecost and Whit Monday count as a day after **"on", "at", "by" or "until"**. Without them the holiday stays in the text: *"buy presents for Christmas"* gets no due date. In German this works the same with *„an“, „am“* or *„bis“* (*„an Heiligabend“, „am ersten Advent“*). A holiday that has passed this year means next year's. **A day without a month** (since v1.30.4): *"on the 24th"* or *"by the 15th"* means the next day with that number, today included; a month without that day (the 31st in November) moves on to the next one that has it. In German *„am 24.“*, *„bis zum 15.“* or *„am vierundzwanzigsten um 14 Uhr“* work the same; the day only counts before a time, *"to"*/*„an“*, a part of the day, a punctuation mark or the end, so *"on the 3rd floor"* or *„zum 2. Mal“* get no due date. A time already past today means next month; *tomorrow* or a weekday in the same sentence wins. How and where you are reminded is set under [Reminders](Settings#integration).

### Templates

Create a saved [template](List-Card) by voice (since v1.30.0): *"create packing list holiday"*, *"template BBQ"* or *"BBQ from template"*. This only works when a template of exactly that name exists; otherwise the sentence becomes a note as before.

### Putting off

Say from when something is due and Brainstorm puts the note off until then (since v1.29.0): it is hidden, not counted, not read out, and back at the top of its list on that day. This works for spoken notes only; typed text keeps its words.

| You say | Put off until |
|---|---|
| "trim hedge from March" | 1 March |
| "open pool not before summer" | 1 June (spring 1 March, autumn/fall 1 September, winter 1 December) |
| "call dentist from next week" | Monday next week |

A month that has started or passed means next year. *"from 5 pm"* stays a time.
