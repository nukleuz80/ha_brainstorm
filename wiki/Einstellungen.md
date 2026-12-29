🏠 [Start](Home) · 🇬🇧 [English version](Settings)

Eine Übersicht mit typischen Beispielen pro Menü steht [weiter unten](#integration). Was Ereignisse, Sensor und Dienste angeht, siehe [Dienste & Ereignisse](Dienste-und-Ereignisse) und [Entitäten & Attribute](Entitäten-und-Attribute).

## Bei der Einrichtung

Du kannst sie später unter **Neu konfigurieren** ändern. Keine davon ist Pflicht, die Vorgaben funktionieren für alle.

| Feld | Was es bewirkt |
| :--- | :--- |
| Kategorien ohne Notizen (0) ausblenden | Blendet Kategorien ohne Notizen auf den Karten aus. |
| Ideen automatisch als Markdown-Dateien exportieren | Schreibt bei jeder Änderung pro Kategorie eine Markdown-Datei in den unten genannten Ordner. |
| Dateipfad für Markdown-Dateien | Ordner für die Markdown-Dateien, zum Beispiel /config/brainstorm. |

Neu konfigurieren bietet zusätzlich:

| Feld | Was es bewirkt |
| :--- | :--- |
| Intelligente Text-Optimierung | Korrigiert Groß-/Kleinschreibung und Grammatik neuer Ideen und entfernt Füllwörter. |

## Nach der Einrichtung

Du findest sie unter [**Einstellungen ➔ Geräte & Dienste ➔ Brainstorm Hub ➔ Konfigurieren**](https://my.home-assistant.io/redirect/integration/?domain=brainstorm).

### Brainstorm › Kategorien

| Feld | Was es bewirkt |
| :--- | :--- |
| ➕ Neue Kategorie anlegen (optional) | Name einer neuen Kategorie. Leer lassen, um keine anzulegen. |
| 🗑️ Kategorie löschen (optional) | Die Ideen einer gelöschten Kategorie wandern in die Inbox. |
| ✏️ Komplette Liste anpassen (durch Komma getrennt) | Alle Kategorien, durch Komma getrennt. Ändere die Liste, um mehrere auf einmal umzubenennen, umzusortieren oder zu entfernen. Seit v1.30.10 behält eine umbenannte Kategorie ihre Notizen, Symbol, Farbe, Freigaben und alle Einstellungen, die sie nennen; ab 2.0 auch ihre To-do-Liste und ihren Zähler mit derselben Entitäts-ID. Als Umbenennen gilt ein Name, der an seiner Stelle geändert wird, oder genau ein Name weg und genau einer neu. Eine entfernte Kategorie gibt ihre Notizen an die Inbox. |
| Kategorien ohne Notizen (0) ausblenden | Blendet Kategorien ohne Notizen auf den Karten aus. |

### Brainstorm › Kategorie-Design

| Feld | Was es bewirkt |
| :--- | :--- |
| Kategorie auswählen | Die Kategorie, deren Icon und Farbe du ändern möchtest. |

### Brainstorm › Kategorie-Design

| Feld | Was es bewirkt |
| :--- | :--- |
| Kategorie-Icon (Home Assistant / MDI) | Wird für diese Kategorie auf den Karten angezeigt. |
| Kategorie-Farbe | Farbe dieser Kategorie auf den Karten. |
| Auf Standard-Icon und -Farbe zurücksetzen | Entfernt Icon und Farbe dieser Kategorie und ignoriert die beiden Felder darüber. |

### Brainstorm › Allgemein

| Feld | Was es bewirkt |
| :--- | :--- |
| Bedienstufe | Wie viele Bedienelemente die Karten und diese Einstellungen zeigen: Einsteiger, Normal oder Profi. Neue Installationen starten mit Normal, bestehende behalten Profi. Ausblenden löscht nichts, und jede Karte kann mit `level` ihre eigene Stufe haben. Details [unten](#bedienstufe). |
| Standard-Kategorie für neue Ideen | Wird genutzt, wenn eine Idee keiner Kategorie zugeordnet werden kann. |
| Intelligente Text-Optimierung (Grammatik, Groß-/Kleinschreibung, Infinitiv) | Korrigiert Groß-/Kleinschreibung und Grammatik neuer Ideen und entfernt Füllwörter. |
| Datum aus gesprochenem Text als Termin übernehmen | Ein gesprochenes „morgen“ oder „am 25.11.“ wandert aus dem Text in den Termin. Ein Termin löst zu dieser Zeit eine Erinnerung aus, ohne Uhrzeit um 9 Uhr. |
| Mehrere Artikel als einzelne Einträge anlegen | Auf einer Einkaufsliste wird ein gesprochenes „Butter, Eier und Milch“ zu drei Einträgen, die du einzeln abhaken und an Bring! schicken kannst. Als Einkaufsliste gilt die Bring!-Kategorie, eine eigene Kategorie, zu der der Name der Einkaufsliste führt (etwa *Einkauf*), und jede Notiz, deren Satz die Einkaufsliste nennt. Paare wie „Salz und Pfeffer“ bleiben ein Artikel, ein Dezimalkomma wie „1,5 kg“ trennt nicht, und getippte Notizen, Notizen mit Termin und Unteraufgaben werden nie aufgeteilt. Standardmäßig an. |
| Kategorien aus verschobenen Notizen lernen | Verschiebst du eine Notiz von Hand in eine andere Kategorie, merkt sich Brainstorm ihre Wörter (ohne Füllwörter wie „noch“ oder „bitte“). Eine neue Notiz mit diesen Wörtern landet dann gleich dort; ein gelerntes Wort zählt doppelt so viel wie ein eingebautes Stichwort, ein genannter Kategoriename bleibt aber stärker. Wer zuletzt verschiebt, gewinnt. Ein Verschieben in die Inbox oder die Standard-Kategorie vergisst die Wörter wieder. Gemerkt werden höchstens 500 Wörter, die ältesten fallen zuerst heraus. Der Satz-Tester zeigt „gelernte Wörter“, wenn sie den Ausschlag gaben. Ausschalten vergisst alles Gelernte. Standardmäßig an. |
| Notizen nicht doppelt anlegen | Steht eine Notiz schon offen in derselben Kategorie, etwa „Milch“ auf der Einkaufsliste, legt Brainstorm sie nicht noch einmal an, sondern holt die vorhandene nach oben. Groß-/Kleinschreibung, Satzzeichen und Tags zählen nicht. Bei „Butter und Milch“ kommt nur die Butter neu dazu. Alexa sagt dann „Milch steht schon unter Einkauf“, die Listenkarte zeigt einen Hinweis. Eine Erinnerung, die du gleich noch einmal sagst, zählt ebenfalls als dieselbe, wenn ihr Termin weniger als eine Minute abweicht und sie für dieselbe Person gilt; Alexa stellt dann keine zweite Alexa-Erinnerung (v1.30.21). Unteraufgaben, Notizen mit anderem Termin oder Beschreibung und Einträge aus Bring!, To-do-Listen und Automatik-Regeln werden immer angelegt; Notizen, die du nicht bearbeiten darfst, zählen nicht. Standardmäßig an. |
| Eigene Begriffe für gesprochenen Text | Ein Begriff pro Zeile, zum Beispiel Lenia, oder eine Korrektur, zum Beispiel fehler = Richtig. Namen von Personen und Kategorien sind automatisch bekannt. |
| Ideen automatisch als Markdown exportieren | Schreibt bei jeder Änderung pro Kategorie eine Markdown-Datei in den unten genannten Ordner. |
| Dateipfad für Markdown-Dateien | Ordner für die Markdown-Dateien, zum Beispiel /config/brainstorm. |
| Echo-Geräte für die Spracheingabe | Nur diese Echos können Ideen per Sprache erfassen und Brainstorm öffnen. Leer lassen, um alle Echos zu nutzen. |

### Brainstorm › Alexa

| Feld | Was es bewirkt |
| :--- | :--- |
| Spracheingabe | Nativ nutzt den Satz über Alexa Media ohne Skill. Skill und Beide nutzen deinen eigenen Alexa-Skill. |

### Brainstorm › Alexa › Skill

| Feld | Was es bewirkt |
| :--- | :--- |
| Skill-Code (lambda_function.py) | Kopiere das in die lambda_function.py deines Skills. Halte es geheim, es enthält deine geheime Adresse. |
| Sprachmodell (JSON-Editor) | Füge das im JSON-Editor der Alexa Developer Console ein. |
| Neue geheime Adresse erzeugen und Skill-Kopplung entfernen | Nutze das, wenn die Adresse bekannt wurde oder du einen neuen Skill gebaut hast. Kopiere danach den neuen Skill-Code. |
| Name für dieses unbekannte Gerät | Zum Beispiel Alexa App iPhone. Home Assistant kann die Alexa-App nicht selbst erkennen. Der Name gilt für den letzten Eintrag und alle späteren von diesem Gerät. |

### Brainstorm › Erinnerungen › Ein/Aus & Kanäle

| Feld | Was es bewirkt |
| :--- | :--- |
| Erinnerungen nutzen | Aus stoppt alle Erinnerungen, das Briefing, den Rückblick und alles andere in diesem Menü. |
| Alexa-Ansage | Welcher Echo eine Erinnerung ansagt. Aus bedeutet keine Ansage. |
| Echos für Ansagen | Für feste Echos, als Ersatz sowie für Briefing und Rückblick. |
| Benachrichtigungen senden | Aus stoppt die Benachrichtigungen, die gewählten Dienste bleiben erhalten. |
| Benachrichtigungsdienste | Diese Dienste erhalten Erinnerungen, zum Beispiel dein Handy. |
| Wartezeit vor Benachrichtigungen (Minuten) | Nur mit Alexa: Du hast Zeit zu reagieren, bevor das Handy benachrichtigt wird. Bei 0 kommt beides sofort. |
| Wichtige offene Einträge erneut senden | Sendet Einträge mit hoher oder dringender Priorität erneut, solange sie offen sind. |
| Dienste für wichtige Einträge | Diese Dienste erhalten die wiederholte Nachricht. |
| Erneut senden nach (Minuten) | Gilt für noch offene Einträge mit hoher oder dringender Priorität. |

### Brainstorm › Erinnerungen › Ruhezeit, Briefing & Rückblick

| Feld | Was es bewirkt |
| :--- | :--- |
| Ruhezeit nutzen | Aus ignoriert die Zeiten darunter, sie bleiben aber erhalten. |
| Ruhezeit von | Erinnerungen warten bis zum Ende der Ruhezeit. Dringende Einträge erreichen die Benachrichtigungsdienste trotzdem, aber kein Echo spricht. |
| Ruhezeit bis | Zu dieser Zeit werden wartende Erinnerungen gesendet. |
| Tägliches Briefing | Sendet einmal täglich eine Übersicht des Tages. |
| Uhrzeit des Briefings | Wann das Briefing gesendet wird. |
| Nur wenn hier jemand erkannt wird | Optional: Das Briefing wartet nach seiner Uhrzeit bis zu 6 Stunden, bis ein Sensor oder eine Person hier jemanden meldet. |
| Wochenrückblick | Sendet einmal pro Woche eine Übersicht älterer offener Einträge. |
| Tag des Rückblicks | Der Wochentag des Rückblicks. |
| Uhrzeit des Rückblicks | Wann der Rückblick gesendet wird. |
| Einträge nennen, die länger offen sind als (Tage) | Einträge, die länger offen sind, erscheinen im Rückblick. |

### Brainstorm › Erinnerungen › Regeln pro Liste

| Feld | Was es bewirkt |
| :--- | :--- |
| Regeln pro Liste nutzen | Aus lässt alle Listen die normalen Einstellungen nutzen, die Regeln bleiben erhalten. |
| Liste bearbeiten | Wähle eine Liste, um ihre Regel auf der nächsten Seite zu bearbeiten. |

### Brainstorm › Erinnerungen › Regeln › …

| Feld | Was es bewirkt |
| :--- | :--- |
| Erinnerungen dieser Liste gehen an | Normale Kanäle folgen den allgemeinen Einstellungen der Erinnerungen. |
| Eigene Benachrichtigungsdienste für diese Liste | Ersetzen die normalen Dienste für diese Liste. Leer nutzt die normalen. |
| Offene Einträge an bestimmten Tagen senden | Sendet die offenen Einträge dieser Liste an den Tagen und zur Uhrzeit darunter. |
| Tage | Die Tage, an denen die Liste gesendet wird. |
| Uhrzeit | Wann die Liste an diesen Tagen gesendet wird. |
| Offene Einträge an einem Ort senden | Wird einmal am Tag gesendet, wenn jemand dort ankommt. Braucht den Schalter für Orte. |
| Ort | Die Zone, in der die offenen Einträge dieser Liste gesendet werden. |

### Brainstorm › Erinnerungen › Orte & Heimkommen

| Feld | Was es bewirkt |
| :--- | :--- |
| Beim Heimkommen erinnern | Damit kannst du sagen, dass eine Erinnerung beim Heimkommen kommen soll. |
| An Orten (Zonen) erinnern | Damit kannst du für eine Erinnerung eine Zone nennen, zum Beispiel einen Supermarkt. |
| Wer mit "ich" gemeint ist | Ohne Person löst jeder aus, der dort ankommt. |

### Brainstorm › Erinnerungen › Personen

| Feld | Was es bewirkt |
| :--- | :--- |
| Erinnerungen für andere Personen nutzen | Damit kann eine Erinnerung für jemand anderen sein, zum Beispiel: erinnere Alex. |
| Person bearbeiten | Wähle eine Person, um ihre Kanäle auf der nächsten Seite einzustellen. |

### Brainstorm › Erinnerungen › Personen › …

| Feld | Was es bewirkt |
| :--- | :--- |
| Benachrichtigungsdienste | Die Benachrichtigungsdienste dieser Person. |
| Echos | Die Echos, die die Erinnerungen dieser Person ansagen. |

### Brainstorm › Erinnerungen › Kalender & Alexa

| Feld | Was es bewirkt |
| :--- | :--- |
| Aufgaben mit Uhrzeit in einen Kalender eintragen | Seit v1.13.19: Jede offene Aufgabe mit Termin und Uhrzeit bekommt einen Kalendereintrag (30 Minuten). Ändern sich Text, Termin oder Kategorie, zieht der Eintrag mit; wird die Aufgabe gelöscht, verschwindet er. Abgehakt bleibt er stehen. Nur in Richtung Kalender. |
| Kalender | Der Standardkalender für alle Kategorien ohne eigenen Kalender. |
| Kategorie mit eigenem Kalender | Wähle eine Kategorie und darunter ihren Kalender, z. B. *Arbeit* → `calendar.privat`. Die gewählten Paare stehen oben auf der Seite. |
| Kalender dieser Kategorie | Leer lassen setzt die gewählte Kategorie zurück auf den Standardkalender. |
| Zusätzlich echte Alexa-Erinnerungen anlegen | Schalte in der Alexa-Konsole zusätzlich Reminders unter Build ➔ Permissions ein. Alexa klingelt dann selbst, und Home Assistant spricht nicht zusätzlich. |

- **Ohne Uhrzeit:** Brainstorm speichert einen Termin ohne Uhrzeit als 09:00. Solche Aufgaben kommen nur in den Kalender, wenn ihr Schalter **📅 Kalender** im Notizdialog auf *Immer eintragen* steht. *Nicht eintragen* hält eine Aufgabe heraus und entfernt einen vorhandenen Eintrag. Per Aktion: `brainstorm.update_idea` mit `calendar: true/false` (oder `null` für die Regel).
- **Kalender, die nicht ändern können** (z. B. Google): Verschieben heißt löschen und neu anlegen. Kann ein Kalender nicht löschen (manche CalDAV-Kalender), bleibt der alte Eintrag stehen.
- Aufgaben mit einem Eintrag zeigen 📅 in der Karte. Für überfällige Aufgaben wird kein Eintrag mehr angelegt.

### Brainstorm › KI

Brainstorm nutzt eine KI-Aufgaben-Entität von Home Assistant, etwa Google Gemini, OpenAI oder Ollama. Ohne Entität bleibt alles aus.

| Feld | Was es bewirkt |
| :--- | :--- |
| KI-Aufgaben-Entität | Ist sie gewählt, schlägt ✨ an einer Notiz der Mindmap Unteraufgaben vor. Gesendet werden nur diese Notiz, ihre Kategorie und ihre Unteraufgaben, und nur, wenn du den Knopf drückst. |
| Gesprochene Einträge per KI verbessern | Jeder gesprochene Eintrag wird zuerst gespeichert und wenige Sekunden später verbessert. Das Ergebnis wird verworfen, wenn es Wörter hinzufügt oder eine Verneinung ändert. Der Text geht an den Anbieter der gewählten KI. |
| Briefing und Rückblick per KI kürzen | Morgen-Briefing und Wochenrückblick der Erinnerungen werden gekürzt. Deine Einträge gehen dafür an den Anbieter der gewählten KI. |

### Brainstorm › Satz-Tester

_Seit v1.19.0._

Tippe einen Satz so, wie du ihn Alexa, Assist oder Siri sagen würdest. Brainstorm zeigt darunter, was daraus würde: Titel, Kategorie und warum, Termin, Priorität, Tags, Person und Ort. Gespeichert wird nichts, du kannst also beliebig ausprobieren.

| Feld | Was es bewirkt |
| :--- | :--- |
| Satz | Der Satz, den du prüfen willst, zum Beispiel „erinnere mich morgen um 8 an die Mülltonnen“. |
| Lesen als | **Automatisch** liest einen Satz, der mit „erinnere“ beginnt, als Erinnerung, alles andere als gesprochene Notiz. Wähle **Getippt**, um die Schnelleingabe der Karte zu prüfen. Ab 2.0 zeigt **Erledigen**, was ein Satz wie „Milch gekauft“ abhaken würde: ✅ sofort, ❓ mit Rückfrage oder ❌ nichts gefunden, mit den Kandidaten und wie gut sie passen. Abgehakt wird dabei nichts. |

Steht als Grund „nichts erkannt, Standardkategorie“, lohnt sich ein eigenes Stichwort unter **Kategorien**. Die KI-Verbesserung gesprochener Einträge läuft erst nach dem Speichern und ist hier nicht enthalten. Seit v1.25.0 warnt **⚠️ Gerätebefehl**, wenn der Alexa-Skill eine gesprochene Notiz wie „Küche Schrank an“ als Schaltbefehl abfangen würde; mit „notiere“ davor wird sie gespeichert.

### Brainstorm › Erledigte Einträge löschen

Die Seite zeigt, wie viele erledigte (abgehakte oder archivierte) Einträge es gibt. Gelöschte Einträge lassen sich nicht zurückholen, exportiere sie vorher, wenn du sie behalten willst.

| Feld | Was es bewirkt |
| :--- | :--- |
| Erledigte Einträge löschen nach (Tagen) | Einträge, die so viele Tage erledigt sind, werden von selbst gelöscht, geprüft alle sechs Stunden und einmal direkt beim Speichern. 0 (Standard) behält sie. Offene Unteraufgaben bleiben als Hauptaufgaben, Anhänge gehen mit. |
| Alle erledigten Einträge jetzt löschen | Löscht beim Speichern jeden erledigten Eintrag, egal wie lange er schon erledigt ist. Das Menü zeigt danach, wie viele es waren. |

### Brainstorm › To-do-Listen koppeln

Ein Feld pro Kategorie. Wähle eine To-do-Liste einer anderen Integration, etwa Bring!, Google Tasks, Todoist oder eine lokale To-do-Liste, und beide bleiben gleich:

| Was passiert | Auf der Liste | In Brainstorm |
| :--- | :--- | :--- |
| Etwas kommt dazu | wird zur Notiz in der Kategorie | eine aktive Notiz landet auf der Liste |
| Etwas wird umbenannt oder abgehakt | die Notiz zieht mit | der Eintrag zieht mit |
| Etwas wird gelöscht | ein entfernter Eintrag hakt seine Notiz ab | eine gelöschte Notiz entfernt ihren Eintrag |

- **Wann:** sofort nach einer Änderung in Brainstorm oder einem neuen Eintrag auf der Liste, und alle 5 Minuten für Umbenennungen, die Listen nicht melden.
- **Beide geändert:** Wurde derselbe Eintrag zwischen zwei Abgleichen auf beiden Seiten umbenannt, gewinnt der Name auf der Liste.
- **Erstes Koppeln:** Offene Einträge mit gleichem Text werden verbunden statt verdoppelt, und die Schreibweise der Liste gewinnt. Erledigte Notizen kommen nicht auf die Liste.
- **Fälligkeiten** gehen auf die Liste, wenn sie welche kennt, als Datum mit Uhrzeit oder als Datum. Geänderte Fälligkeiten auf der Liste werden nicht übernommen.
- **Privatsphäre:** Ist sie an, werden nur Notizen abgeglichen, die mit allen geteilt sind, denn jeder mit Zugriff auf die andere Liste sieht sie. Einträge von der Liste sind mit allen geteilt.
- **Entkoppeln:** Ein geleertes Feld entkoppelt die Liste. Ihre Einträge bleiben, wo sie sind.
- Jede Liste lässt sich nur mit einer Kategorie koppeln, und die eigenen Listen von Brainstorm stehen nicht zur Wahl.
- Listen von Local To-do werden seit v1.13.13 unter *🔗 Verbundene Integrationen › 📋 Lokale To-do* verbunden und erscheinen hier nicht.

#### Alexa-Listen

Wähle unter *To-do-Listen koppeln* bei der gewünschten Kategorie die Einkaufs- oder Aufgabenliste aus Alexa Media Player aus und speichere. Einträge, die du Alexa diktierst, erscheinen als Notizen. Neue Notizen und Änderungen werden auch zurück zur Liste übertragen. Gleichlautende offene Einträge zählen beim Abgleich einmal, unabhängig von Groß- und Kleinschreibung.

Fehlt die Liste? Prüfe in Alexa Media Player ab 5.25 für das jeweilige Konto die standardmäßig aktive Option `include_alexa_lists` und aktiviere die zugehörige `todo.*`-Entität in Home Assistant.

### Brainstorm › 🔗 Verbundene Integrationen

Seit v1.13.3 haben die Integrationen, mit denen Brainstorm zusammenarbeitet, eine eigene Seite. Im Hauptmenü zeigt der Eintrag für jede 🟢, wenn sie verbunden (eingeschaltet) ist, und ⚪ (grau), wenn nicht; die Logos stehen seit v1.13.22 nur noch auf ihrer eigenen Seite. Sie erscheint nur, wenn mindestens eine davon installiert ist, und zeigt nur die installierten, jeweils mit Status (an/aus und wichtigste Einstellung).

### Brainstorm › 🔗 Verbundene Integrationen › 🏅 ChoreOps

Erscheint nur, wenn [ChoreOps](https://github.com/ccpk1/choreops) installiert ist. Notizen werden als einmalige Aufgaben mit Punkten übergeben; sobald ein Elternteil die Aufgabe in ChoreOps freigibt, wird die Notiz abgehakt.

| Feld | Was es bewirkt |
| :--- | :--- |
| ChoreOps verbinden | Schaltet die Brücke ein oder aus (Standard: an). Ausgeschaltet bieten die Karten kein *🏅 An ChoreOps übergeben* an und die Mindmap zeigt keinen ChoreOps-Tab; bereits übergebene Aufgaben bleiben in ChoreOps. |
| Standardpunkte | Vorauswahl im Übergabe-Dialog (Standard 10) und Wert für `brainstorm.send_to_choreops`, wenn keine Punkte angegeben sind. |
| Punktestand im Briefing | Standard an (v1.13.11): Das [tägliche Briefing](Erinnerungen), auch auf den Echos, nennt am Ende die Punkte jeder ChoreOps-Person, etwa *Punktestand: Jonathan 80 und Lenja 120.* |
| Serien-Bonus | Bonuspunkte (v1.13.11, Standard 0 = aus), wenn die Serie einer Gewohnheit 7, 30 oder 100 Tage erreicht. Sie gehen an die ChoreOps-Person, der die Gewohnheit zugewiesen ist, über `choreops.manual_adjust_points` mit dem Grund *7 Tage Serie: …*. Jeder Meilenstein zählt einmal pro Serie; nach einer Pause verdient eine neue Serie ihn wieder. Eine Gewohnheit ohne Zuständige bekommt nichts. |

### Brainstorm › 🔗 Verbundene Integrationen › 📋 Lokale To-do

Seit v1.13.13. Local To-do ist in Home Assistant eingebaut, deshalb erscheint diese Seite immer. Sie verbindet Listen von Local To-do mit Kategorien, mit demselben Abgleich in beide Richtungen wie unter *To-do-Listen koppeln*. Local-To-do-Listen werden nur hier verbunden und stehen dort nicht mehr zur Wahl.

| Feld | Was es bewirkt |
| :--- | :--- |
| *Name jeder Liste* | Eine Auswahl pro Local-To-do-Liste: *— nicht verbunden —*, *➕ Als neue Kategorie übernehmen* (legt eine Kategorie mit dem Namen der Liste an, gibt es sie schon, wird sie genommen; ihre Einträge werden Notizen) oder eine Kategorie. Kategorien, die schon mit einer anderen Liste gekoppelt sind (etwa Google Tasks), stehen nicht zur Wahl. |
| Neue lokale Liste für | Optional: legt eine neue Local-To-do-Liste mit dem Namen der gewählten Kategorie an, so als hättest du sie unter *Integration hinzufügen* eingerichtet, und verbindet sie sofort. Praktisch, wenn jemand die Liste in der Home-Assistant-App, über einen Sprachassistenten oder in Automationen nutzen soll. Gibt es schon eine Liste mit diesem Namen, wird sie verbunden. |

- **Unteraufgaben (v1.13.14):** Local To-do kennt keine. Unteraufgaben einer Notiz werden eigene Einträge derselben Liste und tragen den Text ihrer Notiz davor, z. B. *Party › Kuchen*. In Brainstorm heißt die Unteraufgabe weiter nur *Kuchen*; benennst du die Notiz um, ändert sich das Präfix mit. Legst du auf der Liste *Party › Kerzen* an, wird *Kerzen* eine Unteraufgabe von *Party*. Das gilt genauso für Listen unter *To-do-Listen koppeln*.
- **Anzeige:** Die Listenkarte zeigt über den Notizen einer verbundenen Kategorie *📋 Verbunden mit der lokalen To-do-Liste „…“* (bei anderen gekoppelten Listen 🔗). Die Logo-Leiste zeigt *Lokale To-do* farbig, sobald eine Liste verbunden ist, der Menüeintrag nennt die Paare *Liste ↔ Kategorie*. Seit v1.13.15 trägt eine verbundene Kategorie außerdem überall, wo sie genannt wird, ein Zeichen: 📋 für eine Liste von Local To-do, 🔗 für eine andere Liste, an den Kategorie-Reitern beider Karten, am Etikett jeder Notiz, in den Kategorie-Dialogen und in den Auswahllisten. Der Tooltip nennt die Liste und die Entität.
- **Trennen:** *— nicht verbunden —* trennt die Liste. Ihre Einträge und die Notizen bleiben.

### Brainstorm › 🔗 Verbundene Integrationen › 🗑️ Abfallkalender

Seit v1.13.16. Erscheint, wenn [Waste Collection Schedule](https://github.com/mampfes/hacs_waste_collection_schedule) eingerichtet ist. Am Vorabend jeder Abholung legt Brainstorm zur gewählten Uhrzeit eine Aufgabe an, z. B. *🟡 Gelbe Tonne rausstellen*, und hakt sie selbst ab, sobald der Abholtag vorbei ist.

| Feld | Was es bewirkt |
| :--- | :--- |
| Aufgaben für Abholungen | Schaltet die Aufgaben ein (Standard aus). |
| Abfallkalender | Die Kalender mit den Abholungen. Leer heißt: alle Kalender von Waste Collection Schedule. Jeder andere Kalender geht auch. Ein nicht verfügbarer Kalender wird übersprungen (v1.13.17). |
| Kategorie | Die Kategorie, in die die Aufgaben kommen. |
| Uhrzeit am Vorabend | Wann die Aufgabe erscheint (Standard 18:00), zugleich ihr Fälligkeitszeitpunkt. |
| Im Wechsel für (ChoreOps) | Nur mit ChoreOps: Die Aufgaben eines Abholtags gehen zusammen an eine dieser Personen, der nächste Abholtag an die nächste, als ChoreOps-Aufgabe mit Punkten. |
| Punkte pro Aufgabe | Nur mit ChoreOps: Punkte pro Aufgabe. Leer nimmt die Standardpunkte der ChoreOps-Seite. |

- **Texte:** Aus *Abfuhr Restabfall (14tägige Abfuhr)* wird *⚫ Restabfall rausstellen*. Wörter wie *Abfuhr* oder *Abholung* am Anfang und Bemerkungen in Klammern fallen weg. Das Zeichen richtet sich nach der Abfallart: 🟡 Gelbe Tonne/Verpackung, 🟤 Bio, 🔵 Papier, 🟢 Glas, 🌿 Grünschnitt, 🎄 Weihnachtsbaum, 🛋️ Sperrmüll, ☣️ Schadstoffe, 🔌 Elektroschrott, 👕 Altkleider, 🔩 Metall, ⚫ Restmüll, sonst 🗑️. Die neuen einheitlichen Bezeichnungen von Waste Collection Schedule 3.0 (z. B. *Lebensmittel- und Getränkekartons*, *Problemstoff*) sind dabei. Ein Eintrag wie *Abfuhr Altpapier, Abfuhr Bioabfall* wird zwei Aufgaben.
- **Abhaken:** Nach Mitternacht des Abholtags hakt sich eine offene Aufgabe selbst ab. Hakst du sie vorher ab, entsteht sie nicht neu.
- **Neustart:** War Home Assistant zur Uhrzeit aus, kommen die Aufgaben für morgen etwa eine Minute nach dem Start.
- Als Quelle zeigt die Karte *🗑️ Abfallkalender* mit dem Namen des Kalenders.

### Brainstorm › 🔗 Verbundene Integrationen › 🔋 Battery Notes

Seit v1.13.18. Erscheint, wenn [Battery Notes](https://github.com/andrew-codechimp/HA-Battery-Notes) installiert ist, und wirkt nur zusammen mit *Batterien*.

| Feld | Was es bewirkt |
| :--- | :--- |
| Batterietyp anzeigen | Batterie-Aufgaben nennen Typ und Anzahl, z. B. *Batterie wechseln: Bewegungsmelder Flur (8 %) · 2× AA* (Standard an). |
| Batteriewechsel melden | Hakst du eine Batterie-Aufgabe von Hand ab, ruft Brainstorm `battery_notes.set_battery_replaced` für ihr Gerät auf (Standard an). Schließt sich die Aufgabe, weil der Stand gestiegen ist, wird nichts gemeldet. |
| Batterien jetzt auf Bring! setzen | Nur mit Bring!: einmalig beim Speichern die Batterien aller offenen Batterie-Aufgaben auf die Standard-Bring-Liste setzen. |

- **Bring!-Knopf in der Karte:** In der Kategorie der Batterie-Aufgaben zeigt die Karte *🛒 Batterien auf Bring!*. Der Knopf setzt z. B. *Batterien AA* mit *4×* auf die Standardliste; Typen, die dort schon offen sind, bleiben weg. Dasselbe macht die Aktion `brainstorm.batteries_to_bring` (optional mit `list`).
- Nur Geräte, für die Battery Notes einen Batterietyp kennt, zählen mit.

### Brainstorm › 🔗 Verbundene Integrationen › 🍲 Mealie

Seit v1.28.0. Erscheint, wenn die [Mealie-Integration](https://www.home-assistant.io/integrations/mealie/) eingerichtet ist. Brainstorm übernimmt den Essensplan als Notiz *Essensplan 23.11. – 29.11.*: jedes Gericht wird eine Unteraufgabe wie *24.11. · Lasagne* mit Portionen und Rezeptschritten in der Beschreibung, seine Zutaten Unteraufgaben darunter. Mealie selbst bleibt unverändert.

| Feld | Was es bewirkt |
| :--- | :--- |
| Tage | Wie viele Tage ab heute der Essensplan umfasst, 1 bis 14 (Standard 7). |
| Kategorie | Wohin der Essensplan kommt; ohne Angabe die Standard-Kategorie. Die Bring-Kategorie wird nicht angeboten, weil ihre Notizen nicht an Bring! geschickt werden können. |
| Essensplan jetzt übernehmen | Einmalig beim Speichern: liest den Essensplan und legt ihn an. |

- **Zutaten auf Bring!:** Wie bei jedem Rezept schickt 🛒 an einem Gericht seine Zutaten auf eine Bring-Liste.
- **Automatisch jede Woche:** Die Aktion `brainstorm.import_mealplan` (optional `days`, `category`, `config_entry_id`) lässt sich in eine Automation einbauen, etwa sonntags um 18 Uhr.
- Gerichte ohne Rezept (nur Titel oder Notiz in Mealie) erscheinen ohne Zutaten.

### Brainstorm › 🔗 Verbundene Integrationen › 💬 WhatsApp

Seit v1.14.0. Immer sichtbar, da WhatsApp-Bridges ganz unterschiedlich laufen. Eine WhatsApp-Bridge, etwa die Integration [ha-whatsapp](https://github.com/FaserF/ha-whatsapp), löst für jede empfangene Nachricht ein Ereignis aus. Brainstorm legt jede Zeile einer Nachricht von einer erlaubten Nummer als Notiz der Person an, der die Nummer gehört, und bestätigt das mit einer Antwort.

| Feld | Was es bewirkt |
| :--- | :--- |
| Notizen per WhatsApp | Schaltet es ein (Standard aus). |
| Erlaubte Nummern | Eine Nummer pro Zeile mit ihrer Person, etwa `+49 171 1234567 = person.jan`; die Person darf auch mit Namen dastehen (*Jan*). `+49…`, `0049…`, `0171…` und Bridge-IDs wie `491711234567@c.us` sind dieselbe Nummer. Nachrichten anderer Nummern werden ignoriert. |
| Kategorie | Leer ordnet die Notizen wie getippte ein, auch nach einer Kategorie am Anfang des Textes. |
| Stichwort | Optional: Nur Nachrichten, die mit diesem Wort beginnen, werden zu Notizen, etwa *Notiz: Milch*. Das Wort fällt weg. |
| Mit einer Antwort bestätigen | Schickt *✅ Notiert in Einkauf: Milch* zurück (Standard an). |
| Ereignis der Bridge | Standard `whatsapp_message_received` (ha-whatsapp). Was eine andere Bridge auslöst, zeigt *Entwicklerwerkzeuge › Ereignisse*. |
| Feld des Textes | Optional, ein Punkt führt in ein verschachteltes Feld (`message.text`). Leer probiert die üblichen Felder `content`, `body`, `text` und `message`. |
| Feld des Absenders | Optional, wie beim Text. Leer probiert die üblichen Felder `from`, `sender`, `phone` und `chat_id`. |
| Aktion für die Antwort | Wird mit `target` und `message` aufgerufen; Standard `whatsapp.send_message`. Fehlt die Aktion, entfällt nur die Antwort. |

- **Mehrere Zeilen** werden mehrere Notizen (höchstens 20), Aufzählungszeichen wie `-` oder `•` fallen weg.
- **Eigene Nachrichten** (Felder wie `fromMe`) werden ignoriert, eine Antwort wird also nie zur Notiz.
- Die Notiz gehört dem Home-Assistant-Benutzer der Person, die Privatsphäre wirkt also wie bei selbst getippten Notizen. Als Quelle zeigt die Karte das Original-WhatsApp-Logo mit *WhatsApp* und dem Namen der Person (v1.14.1).

### Brainstorm › 🔗 Verbundene Integrationen › ✈️ Telegram

Seit v1.15.0. Erscheint, sobald die Integration [Telegram bot](https://www.home-assistant.io/integrations/telegram_bot/) eingerichtet ist. Jede Zeile einer Nachricht von einem erlaubten Telegram-Benutzer an deinen Bot wird eine Notiz der Person, der der Benutzer gehört, und der Bot bestätigt sie als Antwort im selben Chat.

| Feld | Was es bewirkt |
| :--- | :--- |
| Notizen per Telegram | Schaltet es ein (Standard aus). |
| Erlaubte Telegram-Benutzer | Eine Telegram-Benutzer-ID pro Zeile mit ihrer Person, etwa `123456789 = person.jan`; die Person darf auch mit Namen dastehen. Die ID einer Gruppe (mit Minus, etwa `-1001234567890`) erlaubt alle darin. Nachrichten anderer werden ignoriert. |
| Kategorie | Leer ordnet die Notizen wie getippte ein, auch nach einer Kategorie am Anfang des Textes. |
| Stichwort | Optional: Nur Nachrichten, die mit diesem Wort beginnen, werden zu Notizen, etwa *Notiz: Milch*. Befehle gehen immer. |
| Mit einer Antwort bestätigen | Der Bot antwortet *✅ Notiert in Einkauf: Milch* (Standard an), bei mehreren Bots über denselben. |

- **Befehle:** `/notiz`, `/note`, `/idee` und `/idea` legen eine Notiz auch ohne Stichwort an, etwa `/notiz Milch kaufen`; in Gruppen geht `/notiz@mein_bot`. Andere Befehle bleiben unberührt, deine eigenen Automationen behalten sie.
- **ID finden:** Schreib dem Bot einmal. Brainstorm lässt die Nachricht weg, und die Seite zeigt danach *ℹ️ Zuletzt geschrieben, aber nicht erlaubt: `123456789 (Jan)`* zum Kopieren. Dasselbe gilt auf der WhatsApp-Seite.
- Der Bot selbst nimmt nur Nachrichten aus den Chats an, die in der Telegram-Bot-Integration erlaubt sind. Als Quelle zeigt die Karte das Telegram-Logo mit *Telegram* und dem Namen der Person.

### Brainstorm › 🔗 Verbundene Integrationen › 📧 Mail

Seit v1.16.0. Erscheint, sobald die Integration [IMAP](https://www.home-assistant.io/integrations/imap/) eingerichtet ist. Eine neue Mail von einer erlaubten Adresse wird eine Notiz der Person, der die Adresse gehört: Der Betreff ist ihr Text, der Inhalt ihre Beschreibung.

| Feld | Was es bewirkt |
| :--- | :--- |
| Notizen per Mail | Schaltet es ein (Standard aus). |
| Erlaubte Adressen | Eine Adresse pro Zeile mit ihrer Person, etwa `jan@example.com = person.jan`; `Jan <jan@example.com>` geht auch. Mails anderer Adressen bleiben unberührt. |
| Kategorie | Leer ordnet die Notizen wie getippte ein, auch nach einer Kategorie am Anfang des Betreffs. |
| Mails erkennen an | Welche Mails eine Notiz in Liste und Mindmap werden (v1.16.0): *Stichwort am Anfang des Betreffs* (Standard, etwa *Notiz: Reifen*), *Stichwort irgendwo im Betreff* (etwa *Reifen (Notiz)*), *Stichwort irgendwo in der Mail* (Betreff oder Text) oder *Jede Mail der erlaubten Adressen*. |
| Stichwort | Das Wort, an dem eine Mail erkannt wird, etwa *Notiz*; empfohlen, damit normale Mails desselben Absenders Mails bleiben. Es fällt aus der Notiz weg. Leer zählt jede Mail. |
| Mail als gelesen markieren | Markiert eine Mail, die zur Notiz wurde, als gelesen (Standard an), über `imap.seen`. |
| Aktion für die Antwort | Optional: eine Benachrichtigungs-Aktion, etwa die von [SMTP](https://www.home-assistant.io/integrations/smtp/). Sie bekommt `message`, `title` *Brainstorm* und den Absender als `target`. Leer schickt keine Antwort. |

- **Betreff:** *AW:*, *Re:*, *WG:* und *Fwd:* davor fallen weg. Eine Mail ohne Betreff nimmt die erste Zeile ihres Inhalts als Notiz.
- **Inhalt:** Zitierte Zeilen (`>`), alles nach der Signatur (`-- `), nach *Am … schrieb …:* oder *-----Ursprüngliche Nachricht-----* fällt weg; höchstens 2000 Zeichen. **Weitergeleitete Mails** behalten nur, was du darüber geschrieben hast: Ab *Weitergeleitete Nachricht*, *Anfang der weitergeleiteten Nachricht*, *Von:*/*Gesendet:* (auch fett wie bei Outlook) wird abgeschnitten (seit v1.18.2). Reine HTML-Mails werden zu normalem Text. Schickt die IMAP-Integration den Text nicht im Ereignis mit, liest Brainstorm ihn mit `imap.fetch`.
- Die IMAP-Integration meldet nur Mails, die zu ihrer Suche (etwa *UnSeen UnDeleted*) in ihrem Ordner passen. Eine erneut gemeldete Mail wird nicht doppelt notiert. Als Quelle zeigt die Karte *📧 Mail* mit dem Namen der Person.

### Brainstorm › 🔗 Verbundene Integrationen › 🛒 Bring!

Erscheint nur, wenn die Integration [Bring!](https://www.home-assistant.io/integrations/bring/) eingerichtet ist. Alle Bring-Listen landen in einer Kategorie: Jede Liste wird eine Hauptnotiz, ihre Artikel werden zu Unteraufgaben.

```
🛒 Einkauf
├─ 🏠 Zu Hause
│   ├─ Milch
│   └─ Brot
└─ 🚐 Camper
    └─ Gas
```

| Feld | Was es bewirkt |
| :--- | :--- |
| Bring! synchronisieren | Schaltet den Abgleich ein oder aus. Ausgeschaltet bleiben Notizen und Artikel, wo sie sind. |
| Kategorie | Wähle eine Kategorie oder tippe einen neuen Namen, sie wird beim Speichern angelegt. |
| Listen | Leer lassen, um alle Listen abzugleichen, auch später hinzugefügte. |
| Standardliste | Notizen, die ohne Liste in die Kategorie kommen, etwa *„wir brauchen Milch“* per Sprache, landen auf dieser Liste und hängen unter ihrer Notiz. |
| Gekauftes ausblenden nach (Tagen) | Abgehakte Einträge verschwinden nach so vielen Tagen (Standard 3) aus der Erledigt-Ansicht und werden archiviert. In Bring bleiben sie in den zuletzt gekauften Einträgen zum erneuten Kaufen. 0 behält sie. |
| Kategorie mit allen teilen | Nur mit Privatsphäre sichtbar. Abgeglichen werden nur Notizen, die mit allen geteilt sind, denn jeder mit Zugriff auf Bring sieht sie. |

- **Beide Richtungen:** Neue Artikel, Abhaken und Löschen gehen zwischen Brainstorm und Bring hin und her. Abhaken schiebt den Artikel in Bring unter *Zuletzt verwendet*.
- **Verschieben:** Hängst du eine Unteraufgabe unter eine andere Listen-Notiz, wandert der Artikel auf diese Liste.
- **Schon mal gekauft:** Eine Notiz mit dem Namen eines Artikels aus *Zuletzt verwendet* holt diesen zurück, statt ihn doppelt anzulegen, denn Bring erlaubt jeden Namen nur einmal pro Liste.
- **Aus anderen Kategorien (v1.13.4):** *🛒 An Bring! senden* im ⋯-Menü setzt jede andere Notiz oder ihre offenen Unteraufgaben auf eine Liste; die Standardliste ist vorausgewählt.
- **Mengen:** Die Spezifikation eines Bring-Artikels, etwa *1,5 l*, wird an der Notiz gespeichert (Feld `spec`).
- **Listen-Notizen** übernehmen ihren Namen von Bring. Eine gelöschte Listen-Notiz kommt mit ihren Artikeln zurück, die Notiz einer nicht mehr abgeglichenen Liste wird archiviert.
- **Schnell:** Änderungen anderer werden über die Aktivitäts-Ereignisse von Bring erkannt, zusätzlich wird alle 5 Minuten verglichen.

### Brainstorm › Erinnerungen › Sperrzeiten pro Echo

Hält einzelne Echos zu festen Zeiten für Brainstorm still, etwa nachts im Kinderzimmer (v1.7.7). Bis zu drei Sperrzeiten, jede für ein oder mehrere Echos, auch über Mitternacht.

| Feld | Was es bewirkt |
| :--- | :--- |
| Echos 1 | Die Echos von Sperrzeit 1. Leer entfernt sie. |
| Von 1 | Beginn von Sperrzeit 1. |
| Bis 1 | Ende von Sperrzeit 1. Früher als der Beginn heißt am nächsten Morgen. |
| Auch „Nicht stören“ 1 | Schaltet „Nicht stören“ dieser Echos zu Beginn ein und am Ende aus, dann ist auch Alexa selbst still. Braucht Alexa Media Player. |
| Echos 2 | Die Echos von Sperrzeit 2. Leer entfernt sie. |
| Von 2 | Beginn von Sperrzeit 2. |
| Bis 2 | Ende von Sperrzeit 2. Früher als der Beginn heißt am nächsten Morgen. |
| Auch „Nicht stören“ 2 | Schaltet „Nicht stören“ dieser Echos zu Beginn ein und am Ende aus, dann ist auch Alexa selbst still. Braucht Alexa Media Player. |
| Echos 3 | Die Echos von Sperrzeit 3. Leer entfernt sie. |
| Von 3 | Beginn von Sperrzeit 3. |
| Bis 3 | Ende von Sperrzeit 3. Früher als der Beginn heißt am nächsten Morgen. |
| Auch „Nicht stören“ 3 | Schaltet „Nicht stören“ dieser Echos zu Beginn ein und am Ende aus, dann ist auch Alexa selbst still. Braucht Alexa Media Player. |

- **Andere Echos sprechen weiter:** Eine Erinnerung geht weiter an die Echos der Erinnerung, die nicht gesperrt sind.
- **Handy als Ersatz:** Ist kein Echo mehr übrig, geht die Erinnerung sofort aufs Handy statt erst nach der Wartezeit.
- **Test:** *Kanäle jetzt testen* spricht auch in einer Sperrzeit, weil du ihn selbst startest.

### Brainstorm › Batterien

Macht aus schwachen Batterien Aufgaben (v1.7.5). Jeder Batterie-Sensor zählt: ein Stand in Prozent oder ein Sensor, der nur „Batterie schwach“ meldet.

| Feld | Was es bewirkt |
| :--- | :--- |
| Batterie-Aufgaben anlegen | Schaltet die Batterie-Aufgaben ein oder aus. Ausgeschaltet entstehen keine neuen, vorhandene bleiben. |
| Schwelle | Bei diesem Stand oder darunter entsteht eine Aufgabe (Standard 20 %). |
| Kategorie | Wähle eine Kategorie oder tippe einen neuen Namen, sie wird beim Speichern angelegt. Vorgeschlagen wird *Smarthome*. |
| Auslassen | Batterien, die nie eine Aufgabe anlegen sollen, etwa ein Hausakku. Ein ausgelassener Sensor lässt sein ganzes Gerät aus. |
| Handys und Tablets einbeziehen | Geräte der Companion-App werden täglich geladen und bleiben deshalb außen vor, außer du schaltest es ein. |

- **Eine Aufgabe pro Gerät**, auch wenn Integrationen wie Battery Notes weitere Sensoren für dieselbe Batterie anlegen. Sie ist nach dem Gerät benannt, z. B. *Batterie wechseln: Bewegungsmelder Flur (18 %)*.
- **Erst nach 3 Stunden:** Eine Aufgabe entsteht erst, wenn das Gerät 3 Stunden am Stück schwach meldet (seit v1.18.1). Ein einzelner falscher Stand zwischen guten Werten, wie ihn manche Sensoren ab und zu senden, legt so keine Aufgabe an.
- **Neue Batterie nur über den Stand:** Hat ein Gerät einen Prozentsensor, hakt erst ein guter Stand die Aufgabe ab, kein Schwach-Melder allein (seit v1.20.2). Manche Melder sagen bei leerer Batterie „nicht schwach“ und melden sich nach einem Funkaussetzer vor dem Stand zurück.
- **Hakt sich selbst ab:** Meldet kein Sensor des Geräts mehr eine schwache Batterie und liegt der Stand 10 Punkte über der Schwelle, wird die Aufgabe abgehakt. Der Abstand verhindert, dass eine Batterie an der Schwelle ständig Aufgaben anlegt und schließt. Seit v1.30.3 muss der gute Stand außerdem 3 Stunden halten; nur ein Stand ab 90 % gilt sofort als neue Batterie. So hakt ein Sensor, der zwischen zwei Werten springt (etwa 19 % und 42 %), seine Aufgabe nicht mehr nach wenigen Minuten ab. Geräte, die nur „schwach/nicht schwach“ melden, warten nach dem Wechsel ebenfalls 3 Stunden.
- **Sensor springt:** Wechselt der Stand bei offener Aufgabe mehrmals zwischen schwach und gut, schreibt Brainstorm einmal einen Hinweis in die Beschreibung, etwa *„⚠️ Der Sensor springt zwischen 18 % und 42 %“* (seit v1.30.5). Meist ist die Batterie dann wirklich bald leer.
- **Von Hand abgehakt**, bevor die Batterie gewechselt ist, kommt die Aufgabe nicht wieder. Erst die nächste schwache Batterie legt eine neue an.
- **Nach einem Neustart** werden alle Batterien einmal geprüft.

### Brainstorm › Sensor-Aufgaben

Macht aus einem Sensorwert eine Aufgabe (v1.11.10), etwa *Wasserfilter wechseln* nach 300 Betriebsstunden, *Monstera gießen*, wenn die Bodenfeuchte unter 20 % fällt, oder *Waschmaschine ausräumen*, sobald sie fertig ist. Die erste Seite listet deine Regeln:

| Feld | Was es bewirkt |
| :--- | :--- |
| Regel | Wähle eine Regel, um sie zu ändern oder zu löschen, oder *➕ Neue Regel*. |

Eine Regel hat diese Felder:

| Feld | Was es bewirkt |
| :--- | :--- |
| Entität | Jede Entität, etwa ein Sensor, ein Zähler, ein Zahlen-Helfer oder ein Binärsensor. |
| Bedingung | *Erreicht oder übersteigt* und *Erreicht oder unterschreitet* vergleichen Zahlen, *Ist genau (Zustand)* vergleicht den Zustand als Text, ohne auf Groß- und Kleinschreibung zu achten. |
| Wert | Eine Zahl für Grenzen, etwa `300` oder `19,5`, oder ein Zustand, etwa `off` oder `Fertig`. |
| Aufgabe | Der Text der Aufgabe. Ihre Beschreibung nennt Sensor und Wert, etwa *Ausgelöst von Wasserfilter Betriebsstunden: 300 h*. |
| Kategorie | Wähle eine Kategorie oder tippe einen neuen Namen, sie wird beim Speichern angelegt. Vorgeschlagen wird *Smarthome*. |
| Selbst abhaken | Hakt die Aufgabe ab, sobald der Sensor wieder im Normalbereich ist (Standard an). |
| Wieder normal ab | Optional, nur für Zahlen: Erst dieser Wert gilt als wieder normal, etwa `0` für einen Zähler, den du nach dem Filterwechsel zurücksetzt. Er muss auf der normalen Seite der Grenze liegen. Ohne ihn gilt alles jenseits der Grenze als normal. |
| Beim Abhaken zurücksetzen | Optional (v1.11.11): Hakst du die Aufgabe von Hand ab, wird diese Entität zurückgesetzt. Ein Zähler (`counter`) wird auf Anfang gesetzt, ein Knopf (`button`, `input_button`) gedrückt, eine Zahl (`input_number`, `number`) auf 0 oder ihr Minimum gestellt, ein Skript gestartet. So schließt ein Tipp den Wartungskreis: Filter gewechselt, abgehakt, Zähler wieder bei 0. Hakt sich die Aufgabe selbst ab, passiert nichts. |
| ChoreOps-Person | Optional, nur mit ChoreOps (v1.13.11): Die Aufgabe geht beim Anlegen sofort für diese Person an ChoreOps. Ein Elternteil gibt sie dort frei, dann wird sie hier abgehakt. Klappt die Übergabe nicht, bleibt die Aufgabe in Brainstorm und das Protokoll nennt den Grund. |
| ChoreOps-Punkte | Optional: Punkte dieser Aufgabe. Leer bedeutet die *Standardpunkte* aus den ChoreOps-Einstellungen. |
| Diese Regel löschen | Nur beim Bearbeiten: entfernt die Regel. Ihre offene Aufgabe bleibt stehen. |

- **Eine Aufgabe pro Fall:** Solange die Bedingung erfüllt bleibt, entsteht keine zweite Aufgabe. Erst wenn der Sensor wieder normal war und die Bedingung erneut erfüllt ist, kommt eine neue.
- **Von Hand abgehakt**, bevor der Sensor wieder normal ist, kommt die Aufgabe nicht sofort wieder.
- **Ohne *Selbst abhaken*** bleibt die Aufgabe offen, bis du sie abhakst, und steht dann auch für den nächsten Fall.
- **Nach einem Neustart** und nach dem Speichern werden alle Regeln einmal geprüft; ist eine schon erfüllt, entsteht die Aufgabe sofort. *Nicht verfügbar* und *Unbekannt* werden übergangen.
- Die Aufgabe trägt die Quelle 📟 *Sensor* mit dem Namen der Entität und kommt wie jede neue Notiz in Erinnerungen und Automationen an.

### Brainstorm › Privatsphäre & Benutzer

| Feld | Was es bewirkt |
| :--- | :--- |
| Einträge privat halten | Dann sieht jede Person nur ihre eigenen Einträge und was mit ihr geteilt wurde. |
| Hauptbenutzer | Besitzt alle vorhandenen Einträge und alles, was an einem Echo gesagt wird. Sprache, Briefing und Rückblick nennen nur die Einträge dieser Person. |
| Weiter in Markdown-Dateien exportieren | Diese Dateien enthalten alle Einträge und sind für alle mit Zugriff auf den Config-Ordner lesbar. |
| Diese Benutzer für Freigaben anbieten | Leer bedeutet alle. Damit blendest du technische Konten wie MQTT aus. |

### Brainstorm › Echos & Apps zuordnen

| Feld | Was es bewirkt |
| :--- | :--- |
| Echo oder Alexa-App | Der Echo oder die Alexa-App, die du zuordnen möchtest. Du kannst auch einen Namen eintippen. |
| Person | Leer lassen, um die Zuordnung zu entfernen. |

## Bedienstufe

Unter **Konfigurieren ➔ Allgemeine Einstellungen & Export ➔ Bedienstufe** wählst du, wie viel Brainstorm zeigt. Die Stufe gilt für alle Personen, für beide Karten und für das Konfigurieren-Menü. Neue Installationen starten mit *Normal*, bestehende behalten *Profi*, also alles wie bisher.

| Stufe | Listenkarte und Bearbeiten-Dialog | Mindmap | Konfigurieren-Menü |
|---|---|---|---|
| **Einsteiger** | Eingabe, Mikrofon, Kategorien, Abhaken, Suche; im Dialog Titel, Beschreibung, Kategorie, Priorität und Termin | nur *Rund um die Mitte*, Neue Idee, Zoom, Vollbild | ohne Batterien, Sensor-Aufgaben, Sperrzeiten, Regeln pro Liste, Echos & Apps und KI-Textaufräumen |
| **Normal** | zusätzlich Unterpunkte, Mehrfachauswahl, Marker, Wiederholen, Anhänge, Freigeben, KI-Vorschläge | zusätzlich *Baum*, *Gliederung*, *Kanban*, Fokus, Ebenen, Suche und Filter, Mehrfachauswahl, Export als Bild, PDF und Markdown | wie Einsteiger |
| **Profi** | alles: Fortschritt, Nummerierung und Sortieren, Callout, Rahmen, Form, Erinnern auf Echos, Originaltext, „In Arbeit“ | alles: *Organigramm*, *Zeitleiste*, *Matrix*, Regeln, Querverbindungen, Rahmen, Brainstorm- und Präsentationsmodus, OPML/FreeMind, Ast zusammenfassen, alle Tastenkürzel | alles |

Ausblenden löscht nichts: Gesetzte Marker, Fortschritt oder Rahmen bleiben auf den Karten sichtbar. Im Bearbeiten-Dialog holt **Mehr Felder …** die ausgeblendeten Felder zurück. Jede Karte kann mit `level: beginner`, `normal` oder `pro` ihre eigene Stufe haben, zum Beispiel ein Küchentablet immer *Einsteiger*.

## Integration

[**Einstellungen ➔ Geräte & Dienste ➔ Brainstorm Hub ➔ Konfigurieren**](https://my.home-assistant.io/redirect/integration/?domain=brainstorm) öffnet ein Menü. Alle Felder sind [oben](#bei-der-einrichtung) einzeln beschrieben.

| Menü | Typische Einstellung |
|---|---|
| **Kategorien verwalten** | Kategorie „Urlaub“ anlegen, „Projekte“ umbenennen, leere ausblenden |
| **Kategorie-Design** | „Urlaub“ bekommt ☀️ `mdi:beach` und Orange |
| **Allgemeine Einstellungen & Export** | Standardkategorie, Intelligente Formatierung, Gesprochene Termine, Glossar, Markdown-Export nach `/config/brainstorm.md`, erlaubte Echos |
| **Alexa-Spracheingabe & Skill** | Modus *Routinen*, *Skill* oder *Beide*; Skill-Code und Sprachmodell zum Kopieren |
| **To-do-Listen koppeln** | Kategorie *Einkauf* mit Todoist oder Google Tasks abgleichen, in beide Richtungen |
| **Erinnerungen ➔ Ein/Aus & Kanäle** | Ansage auf Echo Küche, Push aufs Handy 5 Min. später, dringende Notizen sofort |
| **Erinnerungen ➔ Ruhezeit, Briefing & Wochenrückblick** | Ruhe 22–7 Uhr, Briefing 7:30 nur wenn jemand zu Hause ist, Rückblick sonntags 18 Uhr |
| **Erinnerungen ➔ Regeln pro Liste** | „Einkaufen“ nur im Laden (Zone) ansagen, „Alltag“ montags 8 Uhr |
| **Erinnerungen ➔ Orte & Heimkommen** | „Vergiss nicht, beim Baumarkt Schrauben“ meldet sich beim Betreten der Zone Baumarkt |
| **Erinnerungen ➔ Personen** | Olafs Erinnerungen auf Olafs Handy und den Echo im Büro |
| **Erinnerungen ➔ Kalender & Alexa-Erinnerungen** | Termine in `calendar.familie` eintragen, zusätzlich echte Alexa-Erinnerung stellen |
| **Erinnerungen ➔ Sperrzeiten pro Echo** | Kinderzimmer-Echo 19–7 Uhr stumm, optional mit Nicht stören |
| **Erinnerungen ➔ Kanäle jetzt testen** | Probeansage und Probe-Push |
| **KI** | Gesprochenes von einem KI-Dienst aufräumen lassen |
| **Privatsphäre & Benutzer** | Jeder sieht nur eigene Notizen, Listen gezielt teilen |
| **Echos & Apps Personen zuordnen** | Echo Schlafzimmer gehört zu Anna |
| **🛒 Bring!** | Bring-Listen als Hauptnotizen, Einträge als Unteraufgaben, in beide Richtungen (nur mit Bring-Integration) |
| **Batterien** | unter 20 % die Aufgabe *Batterie wechseln: Bewegungsmelder Flur (18 %)*, hakt sich nach dem Wechsel selbst ab |
| **Sensor-Aufgaben** | ab 300 Betriebsstunden die Aufgabe *Wasserfilter wechseln*, hakt sich nach dem Zurücksetzen des Zählers selbst ab |
| **Erledigte Einträge löschen** | Erledigte nach 30 Tagen automatisch entfernen |
