# Brainstorm 2.0.0 – Entwurf der Release-Notizen

> Entwurf auf dem Zweig `beta`. Wird beim Release als Text für GitHub (Pre-Release bei „Beta raus“, Release bei „Freigeben“) und für CHANGELOG/README genutzt und danach gelöscht.

## ✅ Erledigen per Sprache

Sag einfach, was du erledigt hast, am Echo mit dem eigenen Skill oder mit Home Assistant Assist:

- *„Zahnarzt erledigt“*, *„Milch gekauft“*, *„ich habe die Bank angerufen“*, *„Auto gewaschen“*, *„Müll rausgebracht“*, *„fertig mit der Wäsche“*, *„Liste Einkauf Milch erledigt“*
- Der Abgleich ist unscharf: „Rasenmähen“ findet „Rasen mähen“, „zwei“ findet „2“, eine verhörte Abkürzung wie „t. r. v.“ wird zu „TRV“. Wörter wie gekauft, angerufen oder bezahlt zählen nicht gegen den Eintrag.
- Ein klarer Treffer wird sofort abgehakt, ein wörtlich genannter Eintrag gewinnt („Milch“ statt „Hafermilch“). Ist er unsicher, fragt Brainstorm einmal nach; bei mehreren Treffern nennt es bis zu drei zur Auswahl, steht derselbe Eintrag in mehreren Listen, fragt es nach der Liste. Ein Satz nur aus einer Verbform (*„angerufen“*) oder einer, der nur das Verb des Eintrags trifft (*„Gericht anrufen“* bei „Bank anrufen“), wird nie sofort abgehakt.
- *„Rückgängig“* holt den zuletzt abgehakten Eintrag 5 Minuten lang zurück.
- Ein einzelnes *„erledigt“* hakt die letzte Erinnerung ab. Bei wiederkehrenden Einträgen sagt die Antwort, wann sie wiederkommen.
- Das Logbuch zeigt, wer per Sprache abgehakt hat; „erledigt von“ zählt für Statistik und Zuständigkeit im Wechsel.
- **Assist** braucht nur noch die Satzvorlage `examples/custom_sentences/<sprache>/brainstorm.yaml`, kein `intent_script`. Ein Voice-Satellit hört nach einer Rückfrage weiter zu. *„Liste Einkauf“* allein liest die Liste vor, auch eigene Listen.
- **Satz-Tester:** Modus „Erledigen“ zeigt, was ein Satz abhaken würde oder welche Frage käme, ohne etwas abzuhaken.
- **Aktion `brainstorm.done_by_text`** für Siri-Kurzbefehle, NFC-Tags und Automationen: hakt nur einen klaren Treffer ab, sonst kommen Rückfrage und Kandidaten zurück.

> Für den Alexa-Skill müssen **Sprachmodell und Skill-Code einmal neu kopiert** werden (Konfigurieren › Alexa-Spracheingabe & Skill).

## 🔢 Zähler pro Kategorie

Jede Kategorie hat einen Sensor mit ihren offenen Einträgen (`sensor.brainstorm_hub_<kategorie>_offen`, Attribute `category` und `urgent`), für Verlaufsgrafen und Automationen. Er zählt auch private Einträge, zeigt aber keine Texte.

## 🏷️ Einstellungen

„Kategorien verwalten“ und „Kategorie-Design“ sind unter einem Menüpunkt **🏷️ Kategorien** zusammengefasst. Eine umbenannte Kategorie behält ihre To-do-Liste und ihren Zähler mit derselben Entitäts-ID, Dashboards und Automationen laufen weiter. Umbenennen geht jetzt auch direkt in der Karte: im 🎨-Dialog einer Kategorie steht oben ihr Name. Für Automationen gibt es dazu den Dienst `brainstorm.rename_category`.

## 🗑️ Abfallkalender

Alle Standard-Abfallarten von Waste Collection Schedule 3.0 bekommen ihr Symbol (auch Elektroschrott 🔌, Altkleider 👕, Metall 🔩, Problemstoff ☣️, Getränkekartons 🟡).

## Enthalten aus 1.30.x

1.30.8 (leere Liste bei Reaktionen mit Privatsphäre), 1.30.9 (Uhrzeiten wie „fünf vor eins“, „heute um elf“ am Abend) und 1.30.10 (Umbenennen einer Kategorie behält ihre Notizen und Einstellungen).

---

# Brainstorm 2.0.0 – release notes draft (English)

## ✅ Tick off by voice

Just say what you have done, on an Echo with your own skill or with Home Assistant Assist: *"dentist done"*, *"I bought milk"*, *"list shopping milk done"*. Matching is fuzzy; a clear match is ticked off at once, an entry said word for word wins, an unsure one gets one question, several get a choice of up to three, and an entry on several lists makes Brainstorm ask for the list. A done form alone (*"called"*) or a sentence that only shares the entry's verb is never ticked off at once. *"Undo"* brings it back for 5 minutes. A lone *"done"* ticks off the last reminder; repeating entries say when they come back. The logbook shows who ticked off. Assist needs only the custom sentences, no `intent_script`. The sentence tester has a "Tick off" mode, and the new action `brainstorm.done_by_text` serves shortcuts, NFC tags and automations (clear matches only).

> Copy the voice model and the skill code into the Alexa console once more.

## 🔢 One counter per category

`sensor.brainstorm_hub_<category>_open` with the open entries, attributes `category` and `urgent`.

## 🏷️ Settings

"Manage categories" and "Category design" are now one menu entry **🏷️ Categories**. A renamed category keeps its to-do list and counter with the same entity ID. Renaming now also works right in the card, in the 🎨 dialog of a category, and through the new action `brainstorm.rename_category`.

## 🗑️ Waste calendar

Every standard waste type of Waste Collection Schedule 3.0 gets its sign.
