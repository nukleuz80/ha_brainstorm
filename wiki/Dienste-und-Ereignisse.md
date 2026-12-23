🏠 [Start](Home) · 🇬🇧 [English version](Services-and-Events)

## 📋 Überblick

Alle Parameter stehen [weiter unten](#brainstormadd_idea) und unter [**Entwicklerwerkzeuge ➔ Aktionen**](https://my.home-assistant.io/redirect/tools_actions/).

| Dienst | Kurzbeispiel |
|---|---|
| `brainstorm.add_idea` | `text: "Filter tauschen"`, `category: Smarthome`, `priority: high`, `due: "2026-12-01 18:00"` |
| `brainstorm.send_to_choreops` | `id: …`, `points: 20` macht die Notiz zur ChoreOps-Aufgabe |
| `brainstorm.send_reward_to_choreops` | `id: …`, `cost: 100` macht die Notiz zur ChoreOps-Belohnung |
| `brainstorm.add_from_speech` | `text: "Morgen um zehn den Klempner anrufen, Anna kauft am Freitag Milch"` legt pro Aufgabe eine Notiz an |
| `brainstorm.update_idea` | `id: …`, `status: completed`, `in_progress: true`, `markers: [question, money]`, `progress: 50`, `links: [{to: …, label: braucht, blocks: true}]`, `frame: Phase 1` oder `callout: Farbe offen` |
| `brainstorm.delete_idea` | `id: …` |
| `brainstorm.save_template` / `create_from_template` / `delete_template` | Notiz mit Unteraufgaben als Vorlage speichern, frisch anlegen (`template: Packliste Urlaub`) oder löschen |
| `brainstorm.delete_done` | erledigte löschen, optional nur ältere (`older_than_days`) |
| `brainstorm.restore_idea` | gelöschte Notiz zurückholen |
| `brainstorm.get_ideas` | Liste als Antwort, z. B. `category: Einkaufen` |
| `brainstorm.get_announcement` | fertiger Vorlesetext (`speech`) |
| `brainstorm.done_by_text` | `text: "Milch gekauft"` hakt einen klaren Treffer ab (ab 2.0) |
| `brainstorm.test_sentence` | `text: "erinnere mich morgen um 8 an den Müll"` zeigt, was daraus würde, ohne zu speichern |
| `brainstorm.add_category` / `rename_category` / `remove_category` | Kategorie anlegen, umbenennen oder entfernen |
| `brainstorm.set_category_style` | Icon und Farbe |
| `brainstorm.export_markdown` / `export_json` / `import_json` | Sichern und Übertragen |
| `brainstorm.bring_message` | Nachricht an Bring! |
| `brainstorm.send_to_bring` | `id: …`, `list: todo.camper` setzt die Notiz oder gewählte Unteraufgaben auf eine Bring-Liste |
| `brainstorm.reorder_ideas` | Reihenfolge setzen |
| `brainstorm.import_outline` | Gliederung anlegen: `text: …`, `category: …` oder `parent_id: …`, `format: auto` |
| `brainstorm.import_recipe` | Rezept von einer Webseite anlegen: `url: …`, `category: …` |
| `brainstorm.import_mealplan` | Mealie-Essensplan anlegen: `days: 7`, `category: …` |
| `brainstorm.move_branch` | Ast als eigene Map auslagern: `id: …`, `category: Camping`, optional `parent_id: …` |
| `brainstorm.sort_children` | Unterpunkte sortieren: `parent_id: …`, `by: text`, `priority`, `due`, `created` oder `votes` |
| `brainstorm.track_time` | Stoppuhr: `id: …`, `action: start`, `stop` oder `toggle` |
| `brainstorm.react` | Reaktion umschalten: `id: …`, `reaction: heart` |
| `brainstorm.add_comment` / `delete_comment` | Kommentar: `id: …`, `text: "@Frida bringst du Salat?"`; löschen mit `comment_id` |
| `brainstorm.start_voting` / `vote` / `end_voting` | Abstimmung: `category: Urlaub`, `votes: 5`, `hidden: true`; `vote` mit `id`, `delta`; `end_voting` antwortet mit der Rangliste |
| `brainstorm.start_round` / `end_round` | Verdeckte Runde: `category: Urlaub`, `minutes: 10`; `end_round` deckt auf und antwortet mit `revealed` |
| `brainstorm.share` | Liste mit Personen teilen |

Mit `parse_due: true` wertet `add_idea` einen Zeitpunkt im Text aus wie bei Sprache:

```yaml
action: brainstorm.add_idea
data:
  text: "Erinnere mich morgen um 8 an den Müll"
  parse_due: true
```

Jede Aktion bleibt verfügbar, solange die Integration nicht geladen ist, und erklärt dann, warum sie nicht ausgeführt werden kann.

## `brainstorm.add_idea`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.add_idea)

Fügt blitzschnell eine neue Brainstorm-Idee hinzu. Erkennt automatisch Kategorien im Text (z.B. 'Garten: Blumen pflanzen' oder '#smarthome').

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `text` | Ja | Der Inhalt des Gedankens oder der Idee. |
| `category` | Nein | Thema/Kategorie. Bleibt dies leer, wird sie aus dem Text ermittelt oder 'Inbox' zugewiesen. |
| `priority` | Nein | Dringlichkeit der Idee (low, medium, high, urgent). Wird andernfalls automatisch erkannt. |
| `source` | Nein | Woher die Idee stammt (z.B. alexa, assist, dashboard). Ohne Quelle gilt der Text als getippt und behält seinen Wortlaut. Jede andere Quelle außer `dashboard` und `todo_list` gilt als Sprache: Sätze werden gekürzt, und eine Zeitangabe darin wird zum Termin. |
| `device` | Nein | Das auslösende Gerät (z.B. "Echo Show Küche", "Wohnzimmer Echo Dot", "Olaf (Handy)"). |
| `tags` | Nein | Zusätzliche Schlagworte. |
| `parent_id` | Nein | ID der übergeordneten Idee für Unteraufgaben/Einrückung (optional). |
| `due` | Nein | Wann Brainstorm an diese Idee erinnern soll. |
| `parse_due` | Nein | Erkennt Angaben wie "morgen um 8" im Text und nimmt sie als Termin. |
| `verbatim` | Nein | Übernimmt Text und Kategorie genau so, egal welche Quelle (v1.30.20): kein Datum, keine Kategorie, kein Tag und keine Umformulierung wird herausgelesen. Gedacht für KI-Agenten und Skripte, die eine Quelle angeben. |
| `assignee` | Nein | Wer erinnert werden soll. |
| `zone` | Nein | Erinnert beim Betreten dieser Zone. |
| `snoozed_until` | Nein | Stellt die Idee bis zu diesem Tag zurück (v1.29.0): ausgeblendet, zählt nicht, wird nicht vorgelesen und steht an dem Tag wieder oben in ihrer Liste. Gesprochene Notizen wie „Hecke schneiden ab März“ setzen das selbst. |
| `language` | Nein | Sprache des Textes (z.B. "de" oder "en"). Ohne Angabe gilt die Sprache von Home Assistant. |

## `brainstorm.add_from_speech`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.add_from_speech)

Zerlegt frei gesprochenen Text in einzelne Notizen mit Termin und Person (v1.12.4), mit der KI-Aufgaben-Entität unter *Konfigurieren ➔ KI*, falls gewählt, sonst Satz für Satz. Gibt `ai` (ob die KI zerlegt hat) und die angelegten `ideas` zurück.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `text` | Ja | Was gesagt wurde, bis 4000 Zeichen. |
| `category` | Nein | Kategorie der neuen Notizen. Leer wird sie je Notiz erkannt. |
| `device` | Nein | Der Echo oder das Gerät, von dem der Text kommt. |
| `language` | Nein | Sprache des Textes, z. B. `de` oder `en`. |

## `brainstorm.send_to_choreops`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.send_to_choreops)

Übergibt eine Notiz als einmalige Aufgabe mit Punkten an [ChoreOps](https://github.com/ccpk1/choreops) (v1.13.1). Sobald ein Elternteil die Aufgabe in ChoreOps freigibt, wird die Notiz abgehakt; meldet das Kind „erledigt“, zeigt sie ✋. Gibt `chore_id` und `user` zurück. Braucht die ChoreOps-Integration und die in den Einstellungen eingeschaltete Brücke (sonst Fehler `choreops_off`); ob der Aufrufer Aufgaben anlegen darf, prüft ChoreOps.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `id` | Ja | ID der Notiz. |
| `points` | Nein | Punkte in ChoreOps; ohne Angabe die Standardpunkte aus *🔗 Verbundene Integrationen › 🏅 ChoreOps* (10, solange nicht geändert). |
| `user` | Nein | Person in ChoreOps. Leer nimmt die zuständige Person der Notiz (Name oder eindeutiger Vorname). |

## `brainstorm.send_reward_to_choreops`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.send_reward_to_choreops)

Legt aus einer Notiz eine Belohnung in ChoreOps an, zum Beispiel den Gewinner einer Abstimmung auf einer Wunsch-Map. Die Belohnung kostet Punkte, die sich die Familie mit Aufgaben verdient; die Notiz zeigt 🎁 mit dem Preis. Eine Notiz wird nur einmal zur Belohnung. Braucht die Integration [ChoreOps](https://github.com/ccpk1/choreops). Antwortet mit `reward_id` und `cost`.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `id` | Ja | ID der Notiz. |
| `cost` | Ja | So viele Punkte kostet die Belohnung (0–100000). |
| `users` | Nein | ChoreOps-Personen, die sie einlösen dürfen; leer heißt alle. |
| `name` | Nein | Name der Belohnung; leer nimmt den Text der Notiz. |

## `brainstorm.update_idea`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.update_idea)

Aktualisiert Text, Kategorie oder Status einer bestehenden Idee.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `id` | Ja | Eindeutige ID der Idee. |
| `text` | Nein | Geänderter Text. |
| `category` | Nein | Neue Kategorie. |
| `priority` | Nein | Neue Priorität (low, medium, high, urgent). |
| `status` | Nein | Neuer Status (active, completed, archived). |
| `device` | Nein | Gerät aktualisieren. |
| `parent_id` | Nein | ID der übergeordneten Idee für Unteraufgaben/Einrückung (leer = Hauptaufgabe). |
| `order` | Nein | Benutzerdefinierter Sortierindex. |
| `due` | Nein | Wann Brainstorm an diese Idee erinnern soll. |
| `assignee` | Nein | Wer erinnert werden soll. |
| `zone` | Nein | Erinnert beim Betreten dieser Zone. |
| `echos` | Nein | Die Echos, die die Erinnerung an diesen Eintrag sprechen, als Liste. `null` gilt wieder die Erinnerungs-Einstellungen. |
| `result` | Nein | Was aus dem Eintrag geworden ist, meist beim Abhaken notiert (höchstens 1000 Zeichen). Beide Karten zeigen es unter dem Text. Bleibt beim Wiederöffnen erhalten, leer oder `null` entfernt es. |
| `shape` | Nein | Form der Notiz auf der Mindmap: `card`, `cloud`, `bubble`, `thought`, `pill`, `rect`, `ellipse`, `hexagon`, `note` oder `underline`. Leer oder `null` nimmt wieder das Aussehen der Map. |
| `markers` | Nein | Marker als Liste: `question`, `idea`, `warning`, `money`, `star`, `flag`, `check`, `blocked`, `waiting`, `heart`. Ersetzt die bisherigen, eine leere Liste oder `null` entfernt sie. |
| `progress` | Nein | Fortschritt einer Notiz ohne Unteraufgaben: `0`, `25`, `50`, `75` oder `100`. `0` oder `null` entfernt ihn. Notizen mit Unteraufgaben berechnen ihn selbst. |
| `links` | Nein | Querverbindungen zu anderen Notizen als Liste von `{to: <id>, label: <Text, bis 40>, blocks: true/false}`, höchstens 20. `blocks: true` lässt das Ziel warten, bis diese Notiz erledigt ist. Ersetzt die bisherigen, eine leere Liste oder `null` entfernt sie. |
| `frame` | Nein | Name eines Rahmens in der Mindmap, bis 40 Zeichen. Notizen mit demselben Namen teilen sich einen Rahmen. Leer oder `null` entfernt ihn. |
| `callout` | Nein | Kurze Anmerkung in einer Sprechblase über der Notiz, bis 200 Zeichen. Leer oder `null` entfernt sie. |
| `repeat` | Nein | Lässt die Idee nach dem Abhaken wiederkommen: `daily`, `weekdays`, `weekly`, `biweekly`, `monthly` oder `yearly`. Die neue Idee ist zum nächsten Termin nach jetzt fällig, mit gleichen Angaben und wieder offenen Unteraufgaben. Leer oder `null` beendet es. |
| `my_day` | Nein | Nimmt die Idee für heute vor (v1.12.2): `morning`, `day` oder `evening`. Gilt nur am heutigen Tag, erscheint in den Karten unter ☀️ Mein Tag und im Briefing. Leer oder `null` nimmt sie heraus. |
| `snoozed_until` | Nein | Stellt die Idee bis zu diesem Tag zurück (v1.29.0). Ein vergangener Tag, leer oder `null` holt sie sofort zurück; Abhaken beendet das Zurückstellen. |
| `habit` | Nein | Macht die Idee zur täglichen Gewohnheit (v1.12.3) oder wieder zur normalen Notiz (`false`; die Tage bleiben fürs Wiedereinschalten erhalten). Eine Gewohnheit wird nie erledigt: Abhaken (`status: completed`) zählt den heutigen Tag, `status: active` nimmt ihn zurück. |
| `habit_done` | Nein | Hakt einen Tag der Gewohnheit ab (`true`) oder nimmt ihn zurück (`false`), heute, wenn `habit_date` fehlt. |
| `habit_date` | Nein | Der Tag für `habit_done`, z. B. `2026-11-13`. Nicht in der Zukunft und höchstens 400 Tage zurück. |
| `rotation` | Nein | Wechselnde Zuständigkeit einer wiederkehrenden Idee (v1.12.0): `{mode: turn, people: [person.anna, person.ben]}`. `mode` ist `turn` (reihum), `fewest` (wer in den letzten 30 Tagen am wenigsten eigene Notizen erledigt hat, bei Gleichstand die nächste in der Reihe) oder `random` (zufällig, nie zweimal dieselbe Person). `people` sind 2 bis 10 Personen-Entitäten. Gehört die Idee keiner davon, geht sie sofort an die erste; jede neue Runde geht an die nächste, samt ihren Unteraufgaben und einer Erinnerung beim Ankommen. `null` beendet den Wechsel. |
| `numbering` | Nein | Nummeriert die Unteraufgaben der Notiz und deren Unteraufgaben: `decimal` (1., 1.1), `alpha` (a), b)) oder `roman` (I., II.). Leer oder `null` entfernt sie. |

## `brainstorm.delete_idea`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.delete_idea)

Entfernt eine Idee. Sie liegt dann 30 Tage im Papierkorb, `brainstorm.restore_idea` holt sie zurück.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `id` | Ja | ID der zu löschenden Idee. |

## `brainstorm.delete_done`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.delete_done)

Löscht erledigte (abgehakte oder archivierte) Einträge auf einmal. Mit eingeschalteter Privatsphäre nur die eigenen. Gelöschte Einträge lassen sich nicht zurückholen. Die Antwort nennt die Anzahl (`deleted`).

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `older_than_days` | Nein | Nur Einträge, die mindestens so viele Tage erledigt sind. `0` (Standard) löscht alle erledigten. |

## `brainstorm.restore_idea`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.restore_idea)

Holt eine Idee aus dem Papierkorb zurück, samt der Verbindung zu ihren Unteraufgaben. Gelöschte Ideen bleiben 30 Tage im Papierkorb, auch über einen Neustart. Das kann, wer sie gelöscht hat oder sie bearbeiten darf. Die Mindmap-Karte nutzt das für „Rückgängig“, beide Karten für den 🗑️ Papierkorb. Die Karten lesen den Papierkorb über die WebSocket-Befehle `brainstorm/trash`, `brainstorm/trash/restore` und `brainstorm/trash/delete`.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `id` | Ja | ID der gelöschten Idee. |

## `brainstorm.get_ideas`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.get_ideas)

Gibt eine Liste gespeicherter Ideen zurück (für Templates oder Automationen).

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `category` | Nein | Optional nach Kategorie filtern. |
| `priority` | Nein | Optional nach Priorität filtern (low, medium, high, urgent). |
| `status` | Nein | Status-Filter (active, completed oder all). |

## `brainstorm.get_announcement`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.get_announcement)

Erzeugt einen flüssigen, gesprochenen Ansagetext für Alexa oder Assist über alle oder eine bestimmte Kategorie.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `category` | Nein | Optional nach einer bestimmten Kategorie filtern (z.B. Smarthome). Ohne Angabe werden alle aktiven Kategorien vorgelesen. |
| `device` | Nein | Das Gerät, das gefragt hat. Bei eingeschalteter Privatsphäre bestimmt es, wessen Einträge genannt werden. |

## `brainstorm.done_by_text`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.done_by_text)

Ab 2.0. Hakt den Eintrag ab, den ein Satz nennt, mit demselben unscharfen Abgleich wie [Erledigen per Sprache](Sprachsteuerung#-erledigen-per-sprache-ab-20). Gedacht für Siri-Kurzbefehle, NFC-Tags und Automationen, bei denen niemand eine Rückfrage beantworten kann: Abgehakt wird nur ein klarer Treffer. Sonst ändert sich nichts. Die Antwort enthält `result` (`done`, `ask` oder `none`), `speech` (der Satz, den Alexa sagen würde, bei `ask` die Rückfrage), bei `done` den Eintrag `idea` und bei `ask` die `candidates` mit `id`, `text`, `category` und `score` sowie `lists`. Mit Privatsphäre zählen nur Einträge, die die aufrufende Person bearbeiten darf. Ein Kurzbefehl der Companion-App läuft als die angemeldete Person; eine Automation ohne Person gilt wie bei den übrigen Aktionen als System und sieht alle Einträge.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `text` | Ja | Der Satz, etwa „Milch gekauft“ oder „Liste Alltag Zahnarzt erledigt“, höchstens 500 Zeichen. Ein einzelnes „erledigt“ ändert nichts und bekommt als `speech` einen Hinweis, wie es geht. |
| `language` | Nein | Sprache, sonst die von Home Assistant. |

**Privatsphäre:** Ruft ein Benutzer die Aktion auf, gelten seine Rechte. Ohne Benutzer (Automation, NFC-Tag) handelt sie als Sprach-Besitzer der Privatsphäre: private Einträge anderer werden weder abgehakt noch in `candidates` genannt.

## `brainstorm.test_sentence`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.test_sentence)

Zeigt, was Brainstorm aus einem Satz machen würde, ohne etwas zu speichern. Die Antwort enthält `text`, `category`, `category_reason` (warum diese Kategorie), `priority`, `due`, `tags`, `assignee` und `zone`. Dasselbe gibt es zum Klicken unter **Einstellungen › Satz-Tester**.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `text` | Ja | Der Satz, höchstens 500 Zeichen. |
| `mode` | Nein | `auto` (Standard), `voice` (gesprochene Notiz), `reminder` („erinnere mich …“) oder `typed` (Schnelleingabe). |
| `language` | Nein | Sprache, sonst die von Home Assistant. |

## `brainstorm.add_category`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.add_category)

Erstellt eine neue Brainstorm-Kategorie und die dazugehörige To-do-Liste.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `name` | Ja | Name der neuen Kategorie. |
| `icon` | Nein | Optionales Home Assistant / MDI Icon. |
| `color` | Nein | Optionale Akzentfarbe (Hexadezimal wie #ff7800). |

## `brainstorm.set_category_style`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.set_category_style)

Legt ein benutzerdefiniertes Icon und/oder eine Akzentfarbe für eine Kategorie fest.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `category` | Ja | Name der zu formatierenden Kategorie. |
| `icon` | Nein | Home Assistant / MDI Icon. |
| `color` | Nein | Akzentfarbe für Notizen und Filter (Hexadezimal wie #06b6d4). |
| `reset` | Nein | Falls aktiviert, werden benutzerdefiniertes Icon und Farbe entfernt und auf Standard zurückgesetzt. |

## `brainstorm.rename_category`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.rename_category)

Benennt eine Kategorie um (ab 2.0). Notizen, Symbol, Farbe, Freigaben und alle Einstellungen, die sie nennen, ziehen mit um; To-do-Liste und Zähler behalten ihre Entitäts-IDs. Mit Privatsphäre dürfen nur Admins, Automationen und Skripte umbenennen. Die Karte macht dasselbe im 🎨-Design-Dialog einer Kategorie.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `category` | Ja | Bisheriger Name der Kategorie. |
| `name` | Ja | Der neue Name, noch nicht vergeben. Die Inbox lässt sich nicht umbenennen. |

## `brainstorm.remove_category`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.remove_category)

Entfernt eine Kategorie (verbleibende Ideen werden nach 'Inbox' verschoben).

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `name` | Ja | Name der Kategorie. |

## `brainstorm.export_markdown`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.export_markdown)

Schreibt alle Kategorien und Ideen als Markdown-Dateien ins Dateisystem.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `path` | Nein | Zielordner (Standard: der Markdown-Ordner aus den Optionen, `/config/brainstorm`). Nur Admins dürfen einen Ordner wählen; er muss in `/config/brainstorm`, im Markdown-Ordner aus den Optionen oder in `allowlist_external_dirs` liegen. |

## `brainstorm.export_json`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.export_json)

Gibt die Ideen, die du sehen darfst, samt Kategorien, Icons und Farben als JSON zurück. Zum Sichern, für den Umzug auf ein anderes Home Assistant oder zum Teilen einer Kategorie.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `category` | Nein | Nur diese Kategorie exportieren. Standard: alle Kategorien. |
| `path` | Nein | Den Export zusätzlich in diese Datei schreiben, etwa `brainstorm/sicherung.json` (relativ zu `/config`). Der Name muss auf `.json` enden. Erlaubt sind nur `/config/brainstorm`, der Markdown-Ordner aus den Optionen und `allowlist_external_dirs`. Nur Admins dürfen Dateien schreiben. |

```yaml
action: brainstorm.export_json
data:
  path: brainstorm/sicherung.json
response_variable: sicherung
```

## `brainstorm.import_json`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.import_json)

Fügt die Ideen eines JSON-Exports hinzu, die es hier noch nicht gibt. Ideen mit vorhandener ID werden übersprungen, zweimal dieselbe Datei zu importieren ändert also nichts. Fehlende Kategorien werden angelegt, Icons und Farben übernommen, wo eine Kategorie noch keine hat.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `data` | Eins von beiden | Die Antwort von `brainstorm.export_json`. |
| `path` | Eins von beiden | Eine von `brainstorm.export_json` geschriebene Datei, relativ zu `/config`, aus denselben Ordnern wie beim Export. Nur Admins dürfen Dateien lesen. |

Besitzer und Freigaben bleiben nur für Benutzer dieses Home Assistant erhalten, Besitzer nur, wenn ein Admin importiert. Sonst gehören die Ideen dem, der importiert. Die Antwort nennt, wie viele Ideen hinzugefügt (`added`) und übersprungen (`skipped`) wurden und welche Kategorien neu sind.

## `brainstorm.bring_message`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.bring_message)

Sagt allen auf einer Bring-Liste etwas, über die Benachrichtigungen von Bring selbst. In der Karte bietet der 🛒-Knopf einer Listen-Notiz *Ich gehe einkaufen*, *Einkauf erledigt* und *Liste geändert*; das Menü eines Eintrags auf einer Liste bietet *Dringend in Bring melden*.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `id` | Ja | ID einer Bring-Listen-Notiz oder eines Eintrags auf so einer Liste. |
| `message` | Ja | `going_shopping`, `changed_list`, `shopping_done` oder `urgent_message`. Eine dringende Nachricht braucht einen Eintrag, dessen Text Bring mitschickt. |

## `brainstorm.send_to_bring`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.send_to_bring)

Setzt eine Notiz aus einer beliebigen anderen Kategorie oder einige ihrer offenen Unteraufgaben als Artikel auf eine Bring-Liste (v1.13.4). Die Artikel werden Unteraufgaben der Listen-Notiz, der Abgleich bringt sie zu Bring; was dort schon offen ist, kommt nicht doppelt dazu. Die Notiz zeigt danach *🛒 offen/gesamt*. Gibt `entity_id`, `added` und die übersprungenen Texte (`skipped`) zurück. Fehler: `bring_off` (Bring ausgeschaltet), `bring_list_unknown` (Liste nicht abgeglichen), `bring_send_own` (Notiz liegt schon in der Bring-Kategorie), `bring_send_nothing` (keine der Unteraufgaben offen).

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `id` | Ja | ID der Notiz. |
| `list` | Nein | Bring-To-do-Liste wie `todo.camper`; ohne Angabe die Standardliste aus den Einstellungen. |
| `items` | Nein | IDs offener Unteraufgaben der Notiz, die statt der Notiz selbst gesendet werden. |

## `brainstorm.reorder_ideas`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.reorder_ideas)

Aktualisiert die benutzerdefinierte Sortierreihenfolge der Notizen anhand einer Liste von IDs.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `idea_ids` | Ja | Geordnete Liste der Notiz-IDs. |

## `brainstorm.import_outline`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.import_outline)

Legt einen Baum von Notizen aus einer Markdown-Gliederung, eingerücktem Text, OPML, einer FreeMind-/Freeplane-Map (`.mm`), einem Trello-Board (JSON) oder einer CSV-Tabelle (Todoist, Miro, Excel) an, höchstens 300 Notizen. Gibt `added` und die neuen `ids` zurück.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `text` | Ja | Die Gliederung: Überschriften, Listen mit `-`/`*`/`1.` oder eingerückte Zeilen; `- [x]` legt einen Punkt als erledigt an, eine `>`-Zeile unter einem Punkt ist seine Beschreibung. Oder der Inhalt einer OPML-, `.mm`-, Trello-JSON- oder CSV-Datei. |
| `format` | Nein | `auto` (Standard), `markdown`, `opml`, `freemind`, `trello` oder `csv`. `auto` erkennt XML, JSON (Trello) und einen Todoist-Export; andere Tabellen brauchen `csv`. |
| `category` | Nein | Wohin die Notizen kommen; ohne Angabe die Standardkategorie. |
| `parent_id` | Nein | Hängt die Gliederung unter diese Notiz, in deren Kategorie. |

## `brainstorm.import_recipe`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.import_recipe)

Liest die schema.org-Rezeptdaten einer Webseite (Chefkoch, Lecker, EatSmarter, BBC Good Food und die meisten Rezeptseiten) und legt das Rezept als Notiz an: Portionen, Zeit, die nummerierte Zubereitung und der Quell-Link in der Beschreibung, jede Zutat eine Unteraufgabe, mit dem Tag `rezept` (`recipe`, wenn Home Assistant Englisch spricht). Home Assistant lädt die Seite selbst, Adressen im eigenen Netz werden abgelehnt. Gibt `id`, `title` und die Zahl der Zutaten (`ingredients`) zurück. Eine Seite ohne Rezeptdaten ergibt einen Fehler.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `url` | Ja | Die Webadresse des Rezepts. |
| `category` | Nein | Wohin das Rezept kommt; ohne Angabe die Standardkategorie. |

## `brainstorm.import_mealplan`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.import_mealplan)

Seit v1.28.0. Liest über die [Mealie-Integration](https://www.home-assistant.io/integrations/mealie/) den Essensplan ab heute und legt ihn als Notiz *Essensplan 23.11. – 29.11.* an, mit dem Tag `essensplan` (`mealplan`, wenn Home Assistant Englisch spricht). Jedes Gericht wird eine Unteraufgabe wie *24.11. · Lasagne*, Portionen und Rezeptschritte stehen in ihrer Beschreibung, jede Zutat ist eine Unteraufgabe darunter. Gibt `id`, `title` und die Zahl der Gerichte (`meals`) zurück. Ohne geladenes Mealie oder ohne Gerichte in diesem Zeitraum gibt es einen Fehler.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `days` | Nein | Wie viele Tage ab heute, 1 bis 14; ohne Angabe der Wert aus den Einstellungen (Standard 7). |
| `category` | Nein | Wohin der Essensplan kommt; ohne Angabe die Kategorie aus den Einstellungen oder die Standardkategorie. |
| `config_entry_id` | Nein | Welcher Mealie-Eintrag gelesen wird, falls es mehrere gibt. |

## `brainstorm.sort_children`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.sort_children)

Sortiert die Unteraufgaben einer Notiz oder die Hauptnotizen einer Kategorie innerhalb der Plätze, die sie schon haben. Andere Notizen bleiben, wo sie sind.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `parent_id` | Nein | Die Notiz, deren Unteraufgaben sortiert werden. |
| `category` | Nein | Ohne `parent_id`: die Kategorie, deren Hauptnotizen sortiert werden. |
| `by` | Nein | `text` (A–Z), `priority` (dringend zuerst), `due` (früheste zuerst, Notizen ohne Datum am Ende) oder `created` (älteste zuerst), `votes` (meiste Stimmen zuerst). |
| `ids` | Nein | Statt `by`: die Unteraufgaben in fester Reihenfolge, etwa um ein Sortieren rückgängig zu machen. |
| `reverse` | Nein | Sortiert andersherum. |

## `brainstorm.track_time`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.track_time)

Startet oder stoppt die Stoppuhr der aufrufenden Person an einer Notiz (v1.13.23). Jede Person hat höchstens eine laufende Stoppuhr: Ein Start hält ihre andere an. Abhaken und Archivieren halten sie ebenfalls an. Eine vergessene Stoppuhr zählt höchstens 12 Stunden. Antwortet mit `running` und `seconds` (erfasste Zeit der Notiz).

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `id` | Ja | ID der Notiz. |
| `action` | Nein | `start`, `stop` oder `toggle` (Standard). |

## `brainstorm.react`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.react)

Setzt oder entfernt die eigene Reaktion an einer Notiz. Jede Person hat pro Reaktion eine Stimme; wer eine Notiz sehen darf, darf auch reagieren.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `id` | Ja | ID der Notiz. |
| `reaction` | Ja | `like` 👍, `heart` ❤️, `laugh` 😂 oder `important` ❗ |
| `active` | Nein | `true` setzt, `false` entfernt; ohne Angabe wird umgeschaltet. |

## `brainstorm.add_comment`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.add_comment)

Schreibt einen Kommentar an eine Notiz. Wer die Notiz sehen darf, darf kommentieren. Mit `@Name` genannte Personen bekommen eine Nachricht über ihre Kanäle unter *Erinnerungen ➔ Personen*, mit Privatsphäre nur, wenn sie die Notiz sehen dürfen. Antwortet mit `comment` und `notified` (benachrichtigte Personen). Löst das Ereignis `brainstorm_comment_added` aus.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `id` | Ja | ID der Notiz. |
| `text` | Ja | Der Kommentar, bis 2000 Zeichen. `@Frida` oder `@Frida Sommer` benachrichtigt diese Person. |
| `notify` | Nein | `false` schreibt den Kommentar ohne Benachrichtigung. |

## `brainstorm.delete_comment`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.delete_comment)

Entfernt einen Kommentar. Das darf, wer ihn geschrieben hat oder die Notiz ändern darf.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `id` | Ja | ID der Notiz. |
| `comment_id` | Ja | ID des Kommentars. |

## `brainstorm.group_ideas`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.group_ideas)

Hängt Notizen einer Kategorie unter eine neue Notiz mit diesem Titel, zum Beispiel ein Thema, das die KI vorgeschlagen hat. Die neue Notiz nimmt den Platz der ersten Notiz ein, die Notizen behalten Reihenfolge und Unterpunkte. Antwortet mit der ID der neuen Notiz (`id`).

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `title` | Ja | Text der neuen Oberpunkt-Notiz. |
| `ids` | Ja | Die Notizen, die darunter kommen, alle aus derselben Kategorie. |

## `brainstorm.move_branch`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.move_branch)

Zieht eine Notiz mit allen Unteraufgaben in eine andere Kategorie um, zum Beispiel damit ein großer Ast eine eigene Map bekommt. Eine Kategorie, die es noch nicht gibt, wird angelegt. Die verschobenen Notizen verlieren ihre Pinnwand-Plätze und festen Map-Positionen; Tabs auf dem Ast ziehen mit. Antwortet mit der Zahl der verschobenen Notizen (`moved`), der neuen Kategorie und der Herkunft des Asts (`from_category`, `from_parent`), damit er sich zurückholen lässt.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `id` | Ja | ID der Notiz oben am Ast. |
| `category` | Ja | Die Zielkategorie. |
| `parent_id` | Nein | Den Ast unter diese Notiz der Zielkategorie hängen; ohne wird er zur Hauptnotiz. |

## `brainstorm.start_round`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.start_round)

Startet eine verdeckte Brainstorm-Runde in einer Kategorie: Neue Notizen sieht bis zum Aufdecken nur, wer sie geschrieben hat. Läuft schon eine Runde, bleibt sie, wie sie ist. Antwortet mit der Runde (`round`: `since`, `by`, `ends_at`).

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `category` | Ja | Die Kategorie der Runde. |
| `minutes` | Nein | Nach so vielen Minuten deckt die Runde von selbst auf (1–60, 0 = bis zum Aufdecken). |

## `brainstorm.end_round`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.end_round)

Deckt die verdeckte Runde einer Kategorie auf. Antwortet mit der Zahl der aufgedeckten Notizen (`revealed`) und löst das Ereignis `brainstorm_round_ended` aus.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `category` | Ja | Die Kategorie der Runde. |

## `brainstorm.start_voting`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.start_voting)

Startet eine Abstimmung in einer Kategorie. Jede Person bekommt gleich viele Stimmen und verteilt sie auf die Notizen, auch mehrere auf eine.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `category` | Ja | Die Kategorie, über deren Notizen abgestimmt wird. |
| `votes` | Nein | Stimmen pro Person (1–20, Standard 5). |
| `hidden` | Nein | Verdeckt: Jeder sieht bis zum Ende nur die eigenen Stimmen. |
| `clear` | Nein | Löscht die Punkte einer früheren Runde. |

## `brainstorm.vote`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.vote)

Gibt einer Notiz in einer laufenden Abstimmung Stimmen oder nimmt sie zurück. Antwortet mit `votes` (eigene an dieser Notiz), `used` und `allowed`.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `id` | Ja | ID der Notiz. |
| `delta` | Nein | Wie viele Stimmen dazu (Standard 1), negativ nimmt zurück. |

## `brainstorm.end_voting`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.end_voting)

Beendet die Abstimmung einer Kategorie und antwortet mit der Rangliste (`ranking`: `id`, `text`, `points`, `voters`). Die Punkte bleiben an den Notizen, `sort_children` mit `by: votes` sortiert danach.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `category` | Ja | Die Kategorie der Abstimmung. |

## `brainstorm.share`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.share)

Gibt mehrere Einträge oder eine ganze Kategorie für Personen frei. Braucht eingeschaltete Privatsphäre.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `ids` | Nein | IDs der freizugebenden Einträge. |
| `category` | Nein | Alle eigenen Einträge dieser Kategorie freigeben, auch spätere. |
| `shares` | Ja | Benutzer-ID (oder "all") und Stufe, z. B. {"all": "view"}. Stufen sind view und edit; null entfernt die Freigabe. |

## `brainstorm.save_template`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.save_template)

Speichert eine Notiz mit allen Unteraufgaben als Vorlage (seit v1.30.0). Eine Vorlage gleichen Namens wird ersetzt. Mit eingeschalteter Privatsphäre gehört die Vorlage der Person, die sie speichert.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `id` | Ja | ID der Hauptnotiz. |
| `name` | Nein | Name der Vorlage. Ohne Angabe der Text der Notiz. |

## `brainstorm.create_from_template`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.create_from_template)

Legt eine frische Kopie einer Vorlage an, alle Unteraufgaben offen und in derselben Reihenfolge (seit v1.30.0). Die Antwort enthält die neue Hauptnotiz (`idea`).

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `template` | Ja | Name oder ID der Vorlage, Groß- und Kleinschreibung egal. |
| `category` | Nein | Wohin die Kopie kommt. Ohne Angabe die Kategorie der Vorlage. |
| `due` | Nein | Wann Brainstorm an die Hauptnotiz erinnert. |

```yaml
# Einen Tag vor dem Urlaub die Packliste anlegen
actions:
  - action: brainstorm.create_from_template
    data:
      template: Packliste Urlaub
      due: "{{ (states('input_datetime.urlaub') | as_datetime - timedelta(days=1)).isoformat() }}"
```

## `brainstorm.delete_template`

▶️ [In Home Assistant ausprobieren](https://my.home-assistant.io/redirect/tools_perform_action/?service=brainstorm.delete_template)

Entfernt eine Vorlage (seit v1.30.0). Daraus angelegte Notizen bleiben.

| Feld | Pflicht | Bedeutung |
| :--- | :--- | :--- |
| `template` | Ja | Name oder ID der Vorlage. |

## Ereignisse

| Ereignis | Wann |
|---|---|
| `brainstorm_idea_added` | neue Notiz |
| `brainstorm_idea_updated` | Notiz geändert |
| `brainstorm_idea_completed` | Notiz abgehakt |
| `brainstorm_idea_deleted` | Notiz gelöscht |
| `brainstorm_reminder_due` | Erinnerung ist fällig |
| `brainstorm_comment_added` | neuer Kommentar (`idea_id`, `idea_text`, `text`, `by`, `mentions`) |
| `brainstorm_round_ended` | verdeckte Runde aufgedeckt (`category`, `revealed`) |
| `brainstorm_idea_unblocked` | eine Notiz wartet nicht mehr: die letzte offene Notiz, die sie blockierte, ist abgehakt (`id`, `text`, `category`, `assignee`, `by_id`, `by_text`); seit v1.13.7 |
| `brainstorm_idea_woke` | eine zurückgestellte Notiz ist wieder da, weil ihr Tag gekommen ist (`id`, `text`, `category`, `assignee`, `entity_id`); seit v1.29.0 |

In den Ereignisdaten steckt die ganze Notiz (`id`, `text`, `category`, `priority`, `source`, …):

```yaml
triggers:
  - trigger: event
    event_type: brainstorm_idea_added
    event_data:
      priority: urgent
actions:
  - action: light.turn_on
    target:
      entity_id: light.flur
    data:
      color_name: red
```
