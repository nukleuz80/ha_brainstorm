# Brainstorm 2.0.0 – Entwurf der Release-Notizen

> Entwurf auf dem Zweig `beta`. Wird beim Release als Text für GitHub (Pre-Release bei „Beta raus“, Release bei „Freigeben“) und für CHANGELOG/README genutzt und danach gelöscht.

## ✅ Erledigen per Sprache

Sag einfach, was du erledigt hast, am Echo mit dem eigenen Skill oder mit Home Assistant Assist:

- *„Zahnarzt erledigt“*, *„Milch gekauft“*, *„ich habe die Bank angerufen“*, *„Auto gewaschen“*, *„Müll rausgebracht“*, *„fertig mit der Wäsche“*, *„Liste Einkauf Milch erledigt“*
- Der Abgleich ist unscharf: „Rasenmähen“ findet „Rasen mähen“, „zwei“ findet „2“, eine verhörte Abkürzung wie „t. r. v.“ wird zu „TRV“. Wörter wie gekauft, angerufen oder bezahlt zählen nicht gegen den Eintrag.
- Ein klarer Treffer wird sofort abgehakt, ein wörtlich genannter Eintrag gewinnt („Milch“ statt „Hafermilch“). Ist er unsicher, fragt Brainstorm einmal nach; bei mehreren Treffern nennt es bis zu drei zur Auswahl, steht derselbe Eintrag in mehreren Listen, fragt es nach der Liste. Ein Satz nur aus einer Verbform (*„angerufen“*) oder einer, der nur das Verb des Eintrags trifft (*„Gericht anrufen“* bei „Bank anrufen“), wird nie sofort abgehakt.
- Hält Alexa einen Erledigt-Satz für eine neue Notiz (*„Zahnarzt anrufen soll erledigt werden“*), hakt der Skill trotzdem ab, wenn es den Eintrag gibt. *„… muss erledigt werden“* bleibt eine neue Aufgabe.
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

„Kategorien verwalten“ und „Kategorie-Design“ sind unter einem Menüpunkt **🏷️ Kategorien** zusammengefasst. Eine umbenannte Kategorie behält ihre To-do-Liste und ihren Zähler mit derselben Entitäts-ID, Dashboards und Automationen laufen weiter. Offene Karten auf anderen Geräten springen mit auf den neuen Namen. Umbenennen geht jetzt auch direkt in der Karte: im 🎨-Dialog einer Kategorie steht oben ihr Name. Für Automationen gibt es dazu den Dienst `brainstorm.rename_category`.

## 🗑️ Abfallkalender

Alle Standard-Abfallarten von Waste Collection Schedule 3.0 bekommen ihr Symbol (auch Elektroschrott 🔌, Altkleider 👕, Metall 🔩, Problemstoff ☣️, Getränkekartons 🟡).

## 🗂️ Listenkarte neu

- „Alle“ zeigt ein Raster mit einer Liste je Kategorie, Tabs je Kategorie öffnen die volle Breite; am Handy stehen die Listen untereinander. Spracheingabe und Statistik sitzen im Kopf.

## 🎙️ Sprechen in Dialogen

Neue Unteridee und Beschreibung einer Notiz lassen sich jetzt einsprechen: 🎙️ im Dialog *🌿 Neue Unteridee* und an der Beschreibung im Dialog *✏️ Notiz bearbeiten*, in Liste und Mindmap. Der Bearbeiten-Dialog hat oben einen zweiten *Speichern*-Knopf. Die 📊 Statistik sitzt jetzt als Knopf oben im Kartenkopf.

## Enthalten aus 1.30.x

1.30.8 (leere Liste bei Reaktionen mit Privatsphäre), 1.30.9 (Uhrzeiten wie „fünf vor eins“, „heute um elf“ am Abend), 1.30.10 (Umbenennen einer Kategorie behält ihre Notizen und Einstellungen), 1.30.11 (eine gelöschte Kategorie vergisst ihre Freigaben), 1.30.12 (nach dem Löschen bleibt keine Notiz verdeckt), 1.30.13 (eine Kategorie pro Name, egal wie geschrieben), 1.30.14 (Import behält das Erledigt-Datum) und 1.30.15 („1.12. 10 Uhr“ ist zehn Uhr, nicht 2010), 1.30.16 (Englisch: „on 12/1“ ist ein Datum), 1.30.17 (seltsame Mengen).

---

# Brainstorm 2.0.0 – release notes draft (English)

## 🗂️ Redesigned list card

- “All” shows a grid with one list per category, category tabs open the full width; on phones the lists are stacked. Voice input and statistics sit in the header.

## ✅ Tick off by voice

Just say what you have done, on an Echo with your own skill or with Home Assistant Assist: *"dentist done"*, *"I bought milk"*, *"list shopping milk done"*. Matching is fuzzy; a clear match is ticked off at once, an entry said word for word wins, an unsure one gets one question, several get a choice of up to three, and an entry on several lists makes Brainstorm ask for the list. A done form alone (*"called"*) or a sentence that only shares the entry's verb is never ticked off at once. *"Undo"* brings it back for 5 minutes. A lone *"done"* ticks off the last reminder; repeating entries say when they come back. The logbook shows who ticked off. Assist needs only the custom sentences, no `intent_script`. The sentence tester has a "Tick off" mode, and the new action `brainstorm.done_by_text` serves shortcuts, NFC tags and automations (clear matches only).

> Copy the voice model and the skill code into the Alexa console once more.

## 🔢 One counter per category

`sensor.brainstorm_hub_<category>_open` with the open entries, attributes `category` and `urgent`.

## 🏷️ Settings

"Manage categories" and "Category design" are now one menu entry **🏷️ Categories**. A renamed category keeps its to-do list and counter with the same entity ID. Open cards on other devices follow the new name. Renaming now also works right in the card, in the 🎨 dialog of a category, and through the new action `brainstorm.rename_category`.

## 🗑️ Waste calendar

Every standard waste type of Waste Collection Schedule 3.0 gets its sign.

## 🎙️ Speaking in dialogs

You can now speak a new subidea and the description of a note: 🎙️ in the *🌿 New subidea* dialog and at the description in the *✏️ Edit note* dialog, in the list and on the mind map. The edit dialog has a second *Save* button on top. The 📊 statistics now sit as a button in the card header.

## Included from 1.30.x

1.30.8 (empty list with reactions under privacy), 1.30.9 (times like "five to one", "today at eleven" in the evening), 1.30.10 (renaming a category keeps its notes and settings), 1.30.11 (a removed category forgets its shares), 1.30.12 (no note stays hidden after removing), 1.30.13 (one category per name, whatever the capitals), 1.30.14 (import keeps the done date) and 1.30.15 ("1.12. 10 Uhr" is ten o'clock, not 2010), 1.30.16 (English: "on 12/1" is a date), 1.30.17 (odd quantities).
