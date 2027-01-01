🏠 [Start](Home) · 🇬🇧 [English version](Voice-Control)

## ✨ Was Brainstorm versteht

- 🗣️ **Zwei-Wege-Spracherfassung:**
  - **Amazon Alexa:** Interaktiver Dialog-Modus (über Alexa Actionable Notifications Skill) und schnelle Direktbefehle ohne Musikunterbrechung oder ungewollte Einkaufslisten-Einträge.
  - **Home Assistant Assist:** Vollständige Unterstützung via lokaler Spracherkennung (Custom Sentences mit Wildcard-Support) und nativer Home Assistant Listen-Befehle.
- 🏷️ **Intelligente, automatische Kategorisierung:**
  - Mehrstufige semantische Heuristik: Erkennung von Präfixen (*„Garten: …“*), Präpositionen (*„im Garten …“*, *„für das Smarthome …“*) und Kontext-Schlagwörtern (Pool, Rasen, Heizung, ESPHome, Lampe etc.).
  - Standard-Kategorien: *Haus & Garten*, *Smarthome*, *Projekte*, *Alltag*, *Inbox*.

## Amazon Alexa

### Nur ausgewählte Echos nutzen
Standardmäßig kann jeder Echo Ideen erfassen. Zum Einschränken gehst du auf [**Einstellungen ➔ Geräte & Dienste ➔ Brainstorm Hub ➔ Konfigurieren ➔ Allgemeine Einstellungen & Export**](https://my.home-assistant.io/redirect/integration/?domain=brainstorm) und wählst die Echos unter **Echo-Geräte für die Spracheingabe** aus. Eine leere Liste bedeutet: alle Echos.

Die Alexa-Sprachabläufe laufen als Automationen und Skripte in deiner eigenen Home-Assistant-Konfiguration. Jeder Einstieg braucht deshalb diese Bedingung (`echo_device` enthält den aufrufenden Echo):

```yaml
- condition: template
  value_template: >-
    {% set allowed = state_attr('sensor.brainstorm_ideen_ubersicht', 'allowed_echos') %}
    {{ not allowed or echo_device in allowed }}
```

### Variante A: Interaktiver Dialog-Modus (Empfohlen)
Triggere den Dialog per Sprachbefehl, Szene oder Alexa-Routine:
> 🗣️ *„Alexa, Neue Idee“* oder *„Alexa, Brainstorm“*  
> 🤖 **Alexa:** *„Brainstorm bereit. Sprich deine Notiz oder sage Ansage.“*  
> 🗣️ **Du:** *„Im Garten müssen die Rosen geschnitten werden.“*  
> 🤖 **Alexa:** *„Gespeichert unter Haus & Garten.“*

#### 📱 Einrichtung der Alexa-Routinen (Wichtig gegen Musik-Konflikte)
Da **„Brainstorm“** auch der Name einer bekannten Rockband und diverser Songs ist, versucht Alexa bei Einzelwörtern ohne Routine standardmäßig, Musik über Amazon Music / Spotify abzuspielen. In Home Assistant fängt zwar ein unbedingter Stopp-Befehl anlaufende Streams ab – für ein absolut sauberes und lautloses Nutzererlebnis empfiehlt sich die Einrichtung von **zwei separaten Alexa-Routinen** in der Smartphone-App (da Amazon pro Routine immer nur genau **einen** Sprachauslöser erlaubt):

1. **Routine 1: Vollständiger Aufruf**
   * **Wenn Folgendes passiert:** Stimme ➔ `Alexa, öffne brainstorm`
   * **Aktion hinzufügen:** Smart Home ➔ Szenen ➔ **`Brainstorm Hauptmenü`** *(in Alexa werden Home Assistant Skripte als Szenen bereitgestellt)*
2. **Routine 2: Kurzer Direktaufruf**
   * **Wenn Folgendes passiert:** Stimme ➔ `Alexa, brainstorm`
   * **Aktion hinzufügen:** Smart Home ➔ Szenen ➔ **`Brainstorm Hauptmenü`**

> [!TIP]
> **Warum zwei getrennte Routinen?**  
> Alexa-Routinen haben bei Amazon immer oberste Priorität vor der allgemeinen Musik- und Websuche. Sobald beide Varianten als separate Routinen angelegt sind, unterdrückt Alexa die Musiksuche vollständig und startet unmittelbar und lautlos die Brainstorm-Sprachabfrage.

### Variante B: Schnelle Direktbefehle
Direkt in einem Satz sprechen (Automation sendet automatisch einen internen Stopp-Befehl für eventuell gestartete Skills/Musik und bestätigt direkt):
- 🗣️ *„Alexa, **Idee** Rasensprenger reparieren.“* ➔ `Haus & Garten`
- 🗣️ *„Alexa, **Notiere** Kellerlicht dimmen.“* ➔ `Smarthome`
- 🗣️ *„Alexa, **Merke dir für den Garten** Tomaten düngen.“* ➔ `Haus & Garten`
- 🗣️ *„Alexa, **Brainstorm** Balkonkraftwerk Ertrag auswerten.“* ➔ `Smarthome`
- 🗣️ *„Alexa, **Neue Idee für Projekte** Smart Mirror bauen.“* ➔ `Projekte`

### Variante C: Eigener Alexa-Skill (optional, ein Satz, eine Antwort)
Ohne Skill antwortet Alexa auf *„Alexa, notiere …“* oft zuerst mit einer Fehlermeldung, weil sie den Befehl nicht kennt. Mit deinem eigenen Skill gibt es nur eine einzige Antwort:

> 🗣️ *„Alexa, sage Brainstorm notiere Kellerlicht dimmen.“*  
> 🤖 **Alexa:** *„Gespeichert unter Smarthome.“*

Der Skill gehört dir allein und spricht nur mit deinem eigenen Home Assistant. **Voraussetzungen:** ein kostenloses [Amazon-Entwicklerkonto](https://developer.amazon.com/alexa/console/ask) mit demselben Konto wie deine Echos und ein aus dem Internet per HTTPS erreichbares Home Assistant (z. B. über Home Assistant Cloud). Home Assistant zeigt das Sprachmodell in seiner eigenen Sprache an. Es gibt Deutsch und Englisch, andere Sprachen bekommen das englische. Der Skill antwortet in der Sprache der Anfrage.

<a href="https://github.com/nukleuz80/ha_brainstorm/releases/download/v1.30.6/brainstorm-alexa-skill.mp4"><img src="https://raw.githubusercontent.com/nukleuz80/ha_brainstorm/main/docs/video/poster-alexa-skill.jpg" width="480" alt="Video"></a>

> 🎬 **Lieber zuschauen?** Das [Video zur Einrichtung](https://github.com/nukleuz80/ha_brainstorm/blob/main/docs/video-alexa-skill.md) zeigt jede Einstellung in einem eigenen Kapitel (6 Minuten).

1. Gehe in Home Assistant auf **Brainstorm Hub ➔ Konfigurieren ➔ Alexa-Spracheingabe & Skill**, wähle **Skill** oder **Beide** und klicke auf **Weiter**. Lass dieses Fenster offen, es zeigt die beiden Felder zum Kopieren.
2. Klicke in der [Alexa-Entwicklerkonsole](https://developer.amazon.com/alexa/console/ask) auf **Create Skill** und wähle: Name `Brainstorm`, Sprache **German (DE)**, Typ **Custom**, Hosting **Alexa-hosted (Python)**, Vorlage **Start from Scratch**.
3. Öffne **Build ➔ Interaction Model ➔ JSON Editor**, ersetze den Inhalt durch das Feld **Sprachmodell**, klicke auf **Save** und danach auf **Build** und warte auf die Erfolgsmeldung.
4. Ersetze im Tab **Code** den Inhalt von `lambda_function.py` durch das Feld **Skill-Code** und klicke auf **Deploy**.
5. Stelle im Tab **Test** oben **Development** ein.
6. Klicke in Home Assistant auf **Absenden** und sprich am Echo: *„Alexa, sage Brainstorm notiere Testidee.“* Die erste Anfrage koppelt deinen Skill, andere Skills werden danach abgewiesen. Unter **Konfigurieren** siehst du die Kopplung und die letzte Anfrage.

**Offline-Puffer (seit v1.21.0):** Ist Home Assistant gerade nicht erreichbar, etwa während eines Neustarts oder bei einem Aussetzer von Nabu Casa, merkt sich der Skill neue Ideen und Erinnerungen. Alexa sagt dann *„Home Assistant ist gerade nicht erreichbar. Ich habe es mir gemerkt …“*. Beim nächsten Satz an Brainstorm liefert der Skill die gemerkten Einträge nach. Home Assistant erkennt dabei jeden Satz an seiner Kennung und speichert ihn nur einmal, auch wenn er nach einer Zeitüberschreitung doppelt ankommt. Das klappt mit einem **Alexa-hosted** Skill, der dafür seinen eigenen S3-Speicher nutzt. Ein selbst gehosteter Skill sagt wie bisher, dass nichts gespeichert wurde. Fragen wie *„was steht an“* werden nicht gemerkt. Relative Zeiten wie *„morgen“* gelten ab dem Nachliefern. Dafür musst du den Skill-Code einmal neu kopieren.

**Hinweise:** Halte den Skill-Code geheim, er enthält deine geheime Adresse. Wurde sie bekannt, erzeugst du dort eine neue und kopierst den Skill-Code erneut. Die Echo-Auswahl und die Geräteanzeige gelten auch im Skill. Dafür lernt Home Assistant jeden Echo beim ersten Satz aus dem Alexa-Verlauf (das braucht die Integration Alexa Media); dieser erste Satz kann bis zu 3,5 Sekunden länger dauern. Kommt der Eintrag im Verlauf später, wird die Idee trotzdem gespeichert und der Echo nachgetragen. Im Menü brauchst du ein Befehlswort wie *„notiere …“* oder einen Satzanfang wie *„wir brauchen …“*, *„wir müssen …“*, *„ich muss …“*. **Freie Sätze ohne Befehlswort** (*„Alexa, sage Brainstorm Duschgel ist alle“*) gibt Alexa dem Skill nicht weiter. Seit v1.6.20 holt Home Assistant solche Sätze aus dem Alexa-Verlauf des Echos (über Alexa Media) und speichert sie trotzdem. Alexa antwortet sofort mit *„Okay, notiert“*. Den Satz schreibt Alexa erst mit dieser Antwort in den Verlauf, deshalb erscheint der Eintrag wenige Sekunden später. Home Assistant erkennt den passenden Verlaufseintrag an genau dieser Antwort. Kommt innerhalb einer Minute keiner, meldet Home Assistant das als Benachrichtigung, statt den Satz still zu verlieren. Für die Alexa-App, die keinen Verlauf meldet, bleibt der Hinweis auf ein Befehlswort. Dafür musst du den Skill-Code einmal neu kopieren. Im Modus **Skill** solltest du die Alexa-Routinen für *„öffne Brainstorm“* aus Variante A löschen, sonst startet statt des Skills der alte Dialog. Der Modus **Skill** schaltet die bisherige Erfassung ab, wenn deine Automation das Attribut `voice_mode` von `sensor.brainstorm_ideen_ubersicht` prüft:

```yaml
- condition: template
  value_template: "{{ state_attr('sensor.brainstorm_ideen_ubersicht', 'voice_mode') != 'skill' }}"
```

**Falls es nicht klappt:** *„Ich weiß nicht, wie ich dabei helfen soll“* bedeutet meist, dass der **Build** fehlt, im Tab **Test** nicht **Development** eingestellt ist oder Konsole und Echo verschiedene Amazon-Konten nutzen. Teste den Satz zuerst im Tab **Test**. Sagt Alexa, die Idee wurde nicht gespeichert, prüfe den Modus und die Erreichbarkeit von Home Assistant.

---

## Home Assistant Assist

Assist versteht deine Notizen sowohl über dedizierte Sprachmuster als auch über Standard-Listenbefehle:

### Freie Brainstorm-Befehle:
* 🗣️ *„Setze Rasenmähen auf Brainstorm“*
* 🗣️ *„Neue Idee Blumen gießen“*
* 🗣️ *„Notiere Backup der Datenbank erstellen“*
* 🗣️ *„Merke dir Reifen wechseln“*
* 🗣️ *„Brainstorm Zigbee Bewegungsmelder testen“*

Die Vorlagen liegen unter [`examples/custom_sentences/de/brainstorm.yaml`](https://github.com/nukleuz80/ha_brainstorm/blob/main/examples/custom_sentences/de/brainstorm.yaml) und [`examples/intent_script.de.yaml`](https://github.com/nukleuz80/ha_brainstorm/blob/main/examples/intent_script.de.yaml). Kopiere die erste nach `/config/custom_sentences/de/`, ergänze die zweite in deinem `intent_script` und starte Home Assistant neu.

### Native Listenbefehle:
* 🗣️ *„Setze Rasenmähen auf die Liste Brainstorm Haus und Garten“*
* 🗣️ *„Füge Milch zu Brainstorm Inbox hinzu“*
* 🗣️ *„Hake Rasenmähen auf Brainstorm Haus und Garten ab“*

## iPhone: Kurzbefehl mit Siri, Action-Taste oder Rückseite
Der schnellste Weg vom iPhone: auslösen, sprechen, fertig, ganz ohne eine App zu öffnen. Voraussetzung ist die Home Assistant Companion-App.

<a href="https://github.com/nukleuz80/ha_brainstorm/releases/download/v1.30.6/brainstorm-iphone.mp4"><img src="https://raw.githubusercontent.com/nukleuz80/ha_brainstorm/main/docs/video/poster-iphone.jpg" width="480" alt="Video"></a>

> 🎬 **Lieber zuschauen?** Das [iPhone-Video](https://github.com/nukleuz80/ha_brainstorm/blob/main/docs/videos.md#iphone-kurzbefehl) baut den Kurzbefehl Schritt für Schritt.

1. Lege in der App **Kurzbefehle** einen neuen Kurzbefehl namens **Brainstorm** an. Der Name ist auch dein Siri-Satz.
2. Füge **Text diktieren** hinzu, Sprache **Deutsch**, Hören stoppen **Nach einer Pause**.
3. Füge von **Home Assistant** die Aktion **Aktion ausführen** hinzu und wähle **Idee hinzufügen** (`brainstorm.add_idea`).
4. Füge in das Datenfeld dieses JSON ein und setze zwischen die Anführungszeichen hinter `"text":` die Variable **Diktierter Text**:
   ```json
   {"text": "", "source": "siri", "device": "iPhone"}
   ```
5. Lege den Auslöser fest:
   - **Action-Taste:** **Einstellungen ➔ Action-Taste ➔ Kurzbefehl ➔ Brainstorm**
   - **Rückseite:** **Einstellungen ➔ Bedienungshilfen ➔ Tippen ➔ Auf Rückseite tippen ➔ Doppeltippen ➔ Brainstorm**
   - **Siri:** *„Hey Siri, Brainstorm“*

Die Notiz erscheint als **Siri (iPhone)** mit Apfel-Logo. Den Gerätenamen kannst du im JSON frei wählen.

> [!TIP]
> Meldet der Kurzbefehl *„Die Daten konnten nicht gelesen werden“*, ist das Datenfeld kein gültiges JSON. Oft hat das iPhone beim Tippen typografische Anführungszeichen eingesetzt. Füge den Text deshalb per Kopieren ein oder schalte vorübergehend **Einstellungen ➔ Allgemein ➔ Tastatur ➔ Intelligente Interpunktion** aus.

**Abhaken per Kurzbefehl (ab 2.0):** Lege einen zweiten Kurzbefehl **Erledigt** genauso an, wähle in Schritt 3 aber **Per Text erledigen** (`brainstorm.done_by_text`) mit dem Datenfeld `{"text": ""}` und der Variable **Diktierter Text**. Hänge **Mitteilung anzeigen** mit dem Ergebnis an, dann siehst du *„Erledigt: Milch.“* oder bei einem unklaren Treffer die Rückfrage. Abgehakt wird nur, was eindeutig passt; sonst ändert sich nichts.

## Mikrofon in der Schnelleingabe
Neben dem Feld *Blitz-Idee* der Listenkarte gibt es ein **🎙️**. Tippen, sprechen, und der Text steht zum Prüfen im Feld. Die Aufnahme endet bei einer Sprechpause, durch erneutes Tippen oder nach 30 Sekunden. Genutzt wird deine bevorzugte Assist-Pipeline, die dafür eine Spracherkennung braucht. Das Mikrofon erscheint nur über HTTPS, also in der Companion-App oder über eine HTTPS-Adresse wie Home Assistant Cloud. Abschalten kannst du es in den Karteneinstellungen oder mit `show_mic: false`.

## ✅ Erledigen per Sprache (ab 2.0)

Sag einfach, was du erledigt hast. Das klappt mit dem eigenen Alexa-Skill (*„Alexa, sage Brainstorm …“*) und mit Assist, dort ohne `intent_script`: Brainstorm bringt die Befehle selbst mit, du brauchst nur die Satzvorlage [`examples/custom_sentences/de/brainstorm.yaml`](https://github.com/nukleuz80/ha_brainstorm/blob/main/examples/custom_sentences/de/brainstorm.yaml).

| Du sagst | Was passiert |
|---|---|
| „Zahnarzt **erledigt**“, „**hake** Milch **ab**“, „**erledige** Rasen mähen“ | Der passende Eintrag wird abgehakt |
| „Milch **gekauft**“, „ich habe den Zahnarzt **angerufen**“, „Rasen **gemäht**“ | genauso, auch mit gekauft, besorgt, gemacht, bezahlt, angerufen, geputzt, aufgeräumt |
| „**Liste Einkauf** Milch erledigt“ | sucht nur in dieser Liste |
| „**rückgängig**“ | holt den zuletzt abgehakten Eintrag zurück (5 Minuten lang) |

**So entscheidet Brainstorm:** Der Abgleich ist unscharf. „Rasenmähen“ findet „Rasen mähen“, „zwei“ findet „2“, und eine verhörte Abkürzung wie „t. r. v.“ wird zu „TRV“. Passt genau ein Eintrag deutlich, wird er sofort abgehakt, und Alexa sagt, welcher es war. Ist der Treffer unsicher, fragt Brainstorm einmal nach (*„Meinst du Zahnarzt anrufen?“*), bei mehreren Treffern nennt es bis zu drei zur Auswahl (*„die zweite“* oder der Name genügt). Kommt derselbe Eintrag in mehreren Listen vor und du hast keine genannt, fragt Brainstorm nach der Liste. *„Nein“* bricht ab. Bei Assist bleibt das Mikrofon für die Antwort offen. Nennst du in Assist nur eine Liste, ohne dass eine Frage offen ist, liest Brainstorm diese Liste vor.

**Vorher ausprobieren:** Im **Satz-Tester** der Einstellungen zeigt der Modus **Erledigen**, was ein Satz abhaken würde, welche Frage käme und mit wie viel Prozent die Kandidaten passen. Dabei wird nichts abgehakt.

> [!NOTE]
> Für den Skill müssen Sprachmodell und Skill-Code einmal neu kopiert werden. Abhaken kann man nur, was man selbst bearbeiten darf; mit Privatsphäre gilt ein Assist-Lautsprecher als die Person, der er zugeordnet ist.

## 💬 Beispiele


### Alexa ohne Skill

Dafür brauchst du die Integration Alexa Media und eigene Automationen; Vorlagen (englisch, zum Anpassen) liegen in [`examples/`](https://github.com/nukleuz80/ha_brainstorm/tree/main/examples/). Die Einrichtung steht [oben](#amazon-alexa).

**Dialog (Variante A)**

> 🗣️ „Alexa, Brainstorm“
> 🤖 „Brainstorm bereit. Sprich deine Notiz oder sage Ansage.“
> 🗣️ „Im Garten müssen die Rosen geschnitten werden.“
> 🤖 „Gespeichert unter Haus & Garten.“

**Direkt in einem Satz (Variante B)**

| Du sagst | Ergebnis |
|---|---|
| „Alexa, **Idee** Rasensprenger reparieren“ | Haus & Garten |
| „Alexa, **Notiere** Kellerlicht dimmen“ | Smarthome |
| „Alexa, **Merke dir für den Garten** Tomaten düngen“ | Haus & Garten |
| „Alexa, **Neue Idee für Projekte** Smart Mirror bauen“ | Projekte |
| „Alexa, **Brainstorm** Balkonkraftwerk auswerten“ | Smarthome |

### Alexa mit eigenem Skill

Mit dem Skill antwortet Alexa nur einmal. Die Einrichtung steht [oben](#variante-c-eigener-alexa-skill-optional-ein-satz-eine-antwort) und als 🎬 [Video mit einem Kapitel pro Einstellung](https://github.com/nukleuz80/ha_brainstorm/blob/main/docs/video-alexa-skill.md). Alle Sätze beginnen mit **„Alexa, sage Brainstorm …“**, nach *„Alexa, öffne Brainstorm“* auch ohne diesen Anfang.

| Ziel | Beispiele |
|---|---|
| Notiz anlegen | „… **notiere** Kellerlicht dimmen“, „… **neue Idee** Hochbeet bauen“, „… **merke dir** Reifen wechseln“, „… **schreib auf** Druckerpatronen“, „… **setze** Milch auf Einkaufen“, „… **schreib auf die Einkaufsliste** Kaffee“ (Einkauf). Ein Komma oder Doppelpunkt nach dem Befehlswort stört nicht: *„Merke dir, dass …“*, *„Notiere: …“* |
| Satzanfang ohne Befehlswort | „… **wir brauchen** Batterien“, „… **wir müssen** den Keller aufräumen“, „… **ich sollte** den Arzt anrufen“ |
| Erinnerung | „… **erinnere mich** morgen um 8 an den Müll“, „… **termin** Zahnarzt am 25.11. um 14 Uhr“ |
| Abhaken | „… **erledigt** Müll rausbringen“, „… **hake** Milch **ab**“, „… **fertig** Rasen mähen“; nur „… **erledigt**“ hakt die letzte Erinnerung ab |
| Verschieben | „… **später**“ schiebt die letzte Erinnerung um eine Stunde |
| Liste zeigen (Echo Show) | „… **zeige meine Listen**“, „… **zeige** Einkaufen“ |
| Mindmap zeigen (Echo Show) | „… **zeig mir die Mindmap** Haus und Garten“, „… **zeige die Mindmap**“ (seit v1.17.0) |
| Abbrechen | Satz mit „… **nein stopp**“, „… **stopp stopp**“, „… **nein abbrechen**“ oder „… **vergiss es**“ beenden: nichts wird notiert oder abgehakt (seit v1.30.23), auch mit „bitte“ oder „danke“ dahinter (seit v1.30.24) |
| Vorlesen | „… **Ansage**“, „… **lies** Haus und Garten“, „… **Kategorie** Projekte“ oder „… **alles vorlesen**“. Das Alexa-Sprachmodell enthält seit v1.30.30 auch „… **was steht auf meiner Liste** Alltag“, „… **was steht auf** Alltag“ und „… **was ist auf** Alltag“. |
| Freier Satz | „… Duschgel ist alle“ → Alexa sagt „Okay, notiert“, der Eintrag kommt wenige Sekunden später aus dem Alexa-Verlauf |

> [!TIP]
> Freie Sätze ohne Befehlswort klappen nur am Echo, nicht in der Alexa-App, weil die App keinen Verlauf meldet.

#### Mindmap auf dem Echo Show

Seit v1.17.0 hat jede Seite auf dem Echo Show oben einen Knopf **Mindmap**. Er schaltet zwischen Liste und Mindmap um, direkt am Gerät und ohne neue Frage an Alexa. Die Kategorie steht in der Mitte, die Hauptaufgaben verzweigen nach beiden Seiten, Unterpunkte weiter außen; dringende und hohe Priorität haben einen farbigen Rahmen. Gezeichnet werden bis zu drei Ebenen und sieben Zweige pro Knoten, der Rest steht als „+ n“ daneben. Das Echo zeichnet die Mindmap selbst (Alexa Vector Graphics), es braucht also keine Bildadresse und keinen neuen Skill-Code. Mit „zeig mir die Mindmap …“ öffnet sie sich gleich. Wie bei der Liste bleibt die Anzeige stehen, bis das Echo nach einer Weile ohne Berührung zum Startbildschirm zurückkehrt. Seit v1.20.3 stehen lange Titel auf zwei Zeilen statt abgeschnitten, und eine flache Mindmap nutzt die volle Bildschirmhöhe. Seit v1.20.6 hat das Sprachmodell dafür einen eigenen Befehl, so dass auch „zeige mir Mindmap“ ohne Kategorie sicher erkannt wird; dafür Sprachmodell und Skill-Code einmal neu kopieren. Ein Anzeigebefehl, den Alexa nicht zuordnen kann, wird nicht als Idee gespeichert. Seit v1.20.7 gilt das auch für Gerätebefehle wie „Küche Schrank an“, die man sagt, während der Skill noch zuhört: Brainstorm speichert sie nicht und bittet, den Befehl ohne Brainstorm zu sagen. Als Gerätebefehl zählt ein kurzer Satz mit „an“, „aus“ oder „ein“ am Ende, der genau ein Gerät aus Home Assistant nennt oder mit „schalte“ beginnt; mit „notiere …“ davor wird trotzdem gespeichert. Seit v1.25.0 stehen abgefangene Sätze in der 📊 Statistik der Listenkarte, wo du einen Fehlgriff doch als Notiz speichern kannst, und der Satz-Tester in den Einstellungen warnt vor einem Satz, den der Skill abfangen würde.

### Home Assistant Assist

Die Satzvorlagen liegen in [`examples/custom_sentences/de/brainstorm.yaml`](https://github.com/nukleuz80/ha_brainstorm/blob/main/examples/custom_sentences/de/brainstorm.yaml), das Skript in [`examples/intent_script.de.yaml`](https://github.com/nukleuz80/ha_brainstorm/blob/main/examples/intent_script.de.yaml).

| Du sagst | Wirkung |
|---|---|
| „Setze Rasenmähen auf Brainstorm“ | neue Notiz |
| „Neue Idee Blumen gießen“ | neue Notiz |
| „Notiere Backup der Datenbank erstellen“ | neue Notiz, Kategorie Smarthome |
| „Merke dir Reifen wechseln“ | neue Notiz |
| „Füge Milch zu Brainstorm Inbox hinzu“ | Notiz über die To-do-Liste |
| „Setze Rasenmähen auf die Liste Brainstorm Haus und Garten“ | Notiz direkt in der Kategorie |
| „Hake Rasenmähen auf Brainstorm Haus und Garten ab“ | erledigt |

Jede Kategorie ist auch eine To-do-Liste (`todo.brainstorm_…`). Darum funktionieren die normalen Listenbefehle von Assist ohne Vorlagen.

### iPhone und Siri

Ein Kurzbefehl mit **Text diktieren** und der Home-Assistant-Aktion `brainstorm.add_idea`:

```json
{"text": "<Diktierter Text>", "source": "siri", "device": "iPhone"}
```

> 🗣️ „Hey Siri, Brainstorm“ → „Fahrradschloss kaufen, ist dringend“ → Notiz mit Priorität **Dringend**.

Auslösen geht auch mit der Action-Taste oder per Doppeltippen auf die Rückseite. Die Schritte stehen [oben](#iphone-kurzbefehl-mit-siri-action-taste-oder-rückseite).

### Mikrofon in der Karte

Tippe auf 🎙️ neben dem Feld *Blitz-Idee* und sprich. Der Text steht danach zum Prüfen im Feld. Die Aufnahme endet bei einer Pause, durch erneutes Tippen oder nach 30 Sekunden. Das geht nur über HTTPS und mit einer Assist-Pipeline mit Spracherkennung.

## Was Brainstorm aus einem Satz liest

Kategorie, Vorsätze und `!`-Tags gelten für jeden Text, ob gesprochen oder getippt. Prioritätswörter mitten im Satz und Termine werden nur aus gesprochenen Sätzen gelesen. Getippter Text wird sonst nur bei der Rechtschreibung korrigiert.

### Kategorie

Brainstorm prüft der Reihe nach:

| Regel | Beispiel | Kategorie |
|---|---|---|
| Vorsatz mit Doppelpunkt | „Smarthome: Sensor im Bad tauschen“ | Smarthome |
| Eckige Klammern | „[Alltag] Oma anrufen“ | Alltag |
| „Projekt / Thema / Bereich …“ | „Projekt Werkstatt Regal bauen“ | Projekte |
| Satzanfang mit „für / im / beim / zum …“ | „Für den Garten Rindenmulch“, „Im Haushalt Entkalker kaufen“ | Haus & Garten, Alltag |
| Hashtag (bleibt als Tag erhalten) | „Rasen vertikutieren #garten“ | Haus & Garten |
| Schlüsselwörter im Satz | „Zigbee Bewegungsmelder testen“ | Smarthome |
| sonst | „Oma anrufen“ | Standardkategorie (anfangs *Inbox*) |

Mitgelieferte Stichwörter, je nach Kategorie:

- **Haus & Garten:** garten, haus, balkon, terrasse, rasen, …
- **Smarthome:** smart home, home assistant, iot, zigbee, sensor, …
- **Projekte:** projekt, basteln, werkstatt, diy, …
- **Alltag:** haushalt, einkauf, familie, privat, …
- **Brainstorm:** mindmap, …

Eigene Kategorien legst du unter **Konfigurieren ➔ Kategorien verwalten** an. Ihr Name zählt dann auch als Stichwort.

### Priorität

| Priorität | Am Satzanfang (gesprochen und getippt) | Irgendwo im gesprochenen Satz | Tag (überall) |
|---|---|---|---|
| 🔥 Dringend | „Dringend: …“, „Sofort …“, „Eilig, …“, „Notfall …“, „Prio dringend …“ | „dringend“, „ganz dringend“, „eilig“, „sofort“ | `!dringend`, `!urgent`, `!sofort` |
| 🔴 Hoch | „Wichtig: …“, „Prio hoch …“, „Prio 1 …“, „Hohe Priorität …“ | „wichtig“, „sehr wichtig“, „unbedingt“ | `!wichtig`, `!hoch`, `!high` |
| 🟡 Mittel | – | – | `!mittel`, `!normal` |
| 🟢 Niedrig | „Irgendwann …“, „Wenn Zeit ist, …“, „Optional …“, „Prio niedrig …“ | „irgendwann (mal)“, „wenn Zeit ist“ | `!niedrig`, `!low` |

Ohne Angabe gilt **Mittel**. Verneinungen und Fragen zählen nicht: *„nicht so dringend“* oder *„ist das wichtig?“* ändern die Priorität nicht. Das erkannte Wort wird aus dem Text entfernt: *„Dringend: Wasserhahn reparieren“* wird zu *Wasserhahn reparieren* mit 🔥.

### Erinnerung und Termin

**Überall derselbe Dialog:** Der Bearbeiten-Dialog von Liste und Mindmap hat dieselben Felder in derselben Reihenfolge. Callout, Rahmen, Form, Nummerierung und Sortierung gehen also auch aus der Liste, die übergeordnete Aufgabe auch aus der Mindmap.

**Wiederholen:** *Wiederholen* im Bearbeiten-Dialog lässt eine Notiz jeden Tag, Werktag, jede Woche, alle 2 Wochen, jeden Monat oder jedes Jahr wiederkommen. Beim Abhaken erscheint sofort die nächste Runde mit dem nächsten Termin und wieder offenen Unteraufgaben; die erledigte bleibt unter *Erledigt*. Spät abgehakt überspringt sie verpasste Termine. Wird die erledigte wieder aktiviert, verschwindet die neue Runde, solange sie noch offen ist. 🔁 kennzeichnet solche Notizen. Mit *Zuständig im Wechsel* geht jede neue Runde an eine andere Person: reihum, an wen am wenigsten erledigt hat, oder zufällig.

**Wiederholen per Sprache (ab 2.0):** Sag den Rhythmus im Satz, und die Notiz wiederholt sich: *„jeden Montag Müll raus“* (jeden Montag, erste Runde am kommenden Montag 9 Uhr), *„jeden Abend Tabletten“* (täglich 19 Uhr), *„jeden Montagabend Training“*, *„erinnere mich jeden Freitag um 8 Uhr an …“* oder *„jede Woche“*. Der Rhythmus verschwindet aus dem Text. Ein Satz nur aus dem Rhythmus (*„jeden Montag“*) wird nicht als Notiz gespeichert. Alexa und Assist sagen, wann die nächste Runde kommt. Bei Alexa passt *„jede Woche“* auch als Antwort auf die Frage nach einem Termin.

**Tagesübersicht (ab 2.0):** *„Was steht heute an?“*, *„Was liegt heute an?“* oder *„Tagesübersicht“* (Alexa und Assist) liest vor, was heute fällig ist (mit Uhrzeit), was überfällig ist und die Müllabholung von heute oder morgen. Vorgelesen wird nur, was die sprechende Person sehen darf; verändert wird nichts. Aktion: `brainstorm.daily_overview` (optional `category`, `date: today` oder `tomorrow`), die Antwort steht in `speech`. Bei Alexa Sprachmodell und Skill-Code einmal neu kopieren.

**Ortserinnerung (ab 2.0):** *„erinnere mich an Milch beim Supermarkt“* oder *„… wenn ich im Büro bin“* gibt der Notiz einen Ort, wenn der Name eindeutig zu einer deiner Zonen passt (bei ähnlichen Zonen wird nie geraten). Kommt die Person an, erinnert Brainstorm einmal und ruht dann 6 Stunden; erledigte und zurückgestellte Notizen erinnern nie. Die Zone lässt sich auch im Bearbeiten-Dialog wählen oder löschen (📍) oder mit `place` in `brainstorm.add_idea` und `update_idea` setzen.

Ein gesprochener Satz mit einem Zeitpunkt bekommt eine Fälligkeit, z. B. nach **„erinnere mich (daran)“**, **„vergiss nicht“**, **„denk dran“** oder bei einem **„Termin“**. Abschalten kannst du das unter **Allgemeine Einstellungen ➔ Datum aus gesprochenem Text als Termin übernehmen**. Liegt der Zeitpunkt schon in der Vergangenheit, bleibt der Satz unverändert.

| Du sagst | Fällig am |
|---|---|
| „… heute Abend“ | heute 19:00 |
| „… morgen“ | morgen 09:00 |
| „… übermorgen früh“ | übermorgen 08:00 |
| „… am Freitag um halb neun“ | Freitag 08:30 |
| „… nächste Woche“ | Montag nächster Woche 09:00 |
| „… übernächste Woche“, „… nächste Woche Freitag“ | Montag in zwei Wochen 09:00, Freitag nächster Woche 09:00 (seit v1.30.30) |
| „… am Montagabend“, „… Freitagnachmittag“, „… Sonntagmorgen“ | Montag 19:00, Freitag 15:00, Sonntag 08:00 (seit v1.30.30) |
| „… heute/morgen in einer Woche“, „… in 2 Wochen am Freitag“ | in 7 bzw. 8 Tagen, der Freitag in jener Woche (seit v1.30.30) |
| „… am Wochenende“, „… dieses/nächstes Wochenende“ | kommender Samstag 09:00, am Wochenende selbst heute (seit v1.30.25) |
| „… gegen acht“, „… kurz vor/nach acht“ | 08:00, 07:55 / 08:05 (seit v1.30.26) |
| „… übernächsten Freitag“, „… diesen / an diesem Freitag“ | Freitag in 8–14 Tagen 09:00, kommender Freitag 09:00 (am Freitag selbst heute) (seit v1.30.29) |
| „… heute Nacht um drei“ | kommende Nacht 03:00, auch wenn es schon nach drei ist (seit v1.30.29) |
| „… in einer halben Stunde“, „in einer Viertelstunde“, „in anderthalb Stunden“ | jetzt + 30 / 15 / 90 Minuten (seit v1.30.29) |
| „… in 20 Minuten“, „in 2 Stunden“, „in 3 Tagen“ | jetzt + Zeitraum |
| „… heute in 2 Stunden“, „… in 3 Tagen am Freitag“ | jetzt + 2 Stunden, der Freitag in 3 Tagen; *heute* und ein Wochentag, der nur das Datum wiederholt, verschwinden aus dem Text (seit v1.30.33) |

| „… in einem Monat“, „in 2 Jahren“, „übernächsten Monat“, „Ende des nächsten Monats“, „Mitte Januar“, „Ende Februar“ | grobe Angaben werden als Datum gelesen; „Anfang des Jahres“ im Dezember meint das nächste Jahr; „diese Nacht“ gilt wie „heute Nacht“ (ab 2.0) |
| „… bis/ab (dem) Freitag“, „… Kuchen für Samstag backen, morgen“ | Freitag 09:00 und *bis/ab (dem)* verschwindet; ist der Wochentag nicht das Datum, bleibt *für Samstag* in der Notiz (seit v1.30.34) |
| „Kuchen für Freitag backen bis Freitag“ | Freitag 09:00, Text *„Kuchen für Freitag backen“*: Kommt derselbe Wochentag zweimal, gehört *für Freitag* zur Notiz und der andere ist das Datum (seit v1.30.36) |
| „Kuchen für Freitag und Brot für Montag backen bis Freitag“ | Freitag 09:00, Text *„Kuchen für Freitag und Brot für Montag backen“*: Steht ein Wochentag allein als Datum, gehören alle *für <Wochentag>* zur Notiz (seit v1.30.37) |
| „… am 25.11. um 14 Uhr“ | 25.11. 14:00 |
| „… am zweiten Dezember viertel nach drei“ | 02.12. 15:15 |
| „… am Freitag um 3 Uhr nachts“ | Freitag 03:00 |
| „Termin beim Friseur um halb zehn“ | heute 09:30 (ohne Tag) |
| „… am ersten Advent um 15 Uhr“ | nächster 1. Advent 15:00 |
| „an Heiligabend Oma anrufen“, „bis Silvester …“ | 24.12. bzw. 31.12. 09:00 |
| „… am 24. um 14 Uhr“, „am vierundzwanzigsten“, „bis zum 15.“ | nächster 24. bzw. 15. (seit v1.30.4) |

Tageszeiten ohne Uhrzeit: früh/morgens 8:00, vormittags 10:00, mittags 12:00, nachmittags 15:00, abends 19:00, nachts 22:00. Ohne jede Zeit gilt **9:00**; ist das heute schon vorbei (z. B. *„heute“* oder am Feiertag selbst *„an Heiligabend …“* um 12:20), gilt die nächste volle Stunde, hier 13:00 (seit v1.30.5).

Uhrzeiten von **1 bis 5 Uhr** gelten ohne Tageszeit als Nachmittag (seit v1.28.2): *„um halb drei“* ist 14:30, *„um 3 Uhr“* 15:00. Mit *früh*, *morgens* oder *nachts* bleibt es bei der Nacht (*„um 3 Uhr nachts“* 03:00), ebenso bei einer geschriebenen Zeit wie *„03:00“* oder *„4:45“*; *„12 Uhr nachts“* ist Mitternacht. Ab 6 Uhr bleibt die Uhrzeit, wie sie ist. *Halb* und *viertel* gehen auch bei einem *Termin* ohne Tag.

**Feiertage** (seit v1.30.2): *erster* bis *vierter Advent*, *Nikolaus(tag)*, *Heiligabend*, *Weihnachten* bzw. *erster/zweiter Weihnachtsfeiertag*, *Silvester*, *Neujahr*, *Valentinstag*, *Halloween*, *Karfreitag*, *Ostern*, *Ostermontag*, *Pfingsten* und *Pfingstmontag* zählen als Tag, wenn **„an“, „am“ oder „bis“** davorsteht. Ohne diese Wörter bleibt der Feiertag im Text: *„Silvester Raketen kaufen“* oder *„Geschenke zu Weihnachten kaufen“* bekommen keinen Termin. *„An Nikolaus“* kann ein Brief an ihn sein, deshalb zählt dort nur *„am Nikolaus“*. Ist der Feiertag dieses Jahr vorbei, gilt der im nächsten Jahr.

**Tag ohne Monat** (seit v1.30.4): *„am 24.“*, *„zum 15.“* oder *„am vierundzwanzigsten um 14 Uhr“* meint den nächsten Tag mit dieser Zahl, heute eingeschlossen: Am 29.11. ist *„am 24.“* der 24.12. Hat ein Monat den Tag nicht (*„am 31.“* im November), gilt der nächste Monat, der ihn hat. Der Tag zählt nur, wenn danach eine Uhrzeit, *„an“*, eine Tageszeit wie *abends*, ein Satzzeichen oder das Satzende kommt: *„am dritten Fenster Dichtung tauschen“*, *„zum 2. Mal“* oder *„zum 30. Geburtstag“* bleiben ohne Termin. Ist die Uhrzeit heute schon vorbei (*„am 29. um 5:30“* am 29. um 6 Uhr), gilt der nächste Monat. Nennt der Satz zusätzlich *morgen* oder einen Wochentag, gewinnt dieser.

Wie und wo erinnert wird, stellst du unter [Erinnerungen](Einstellungen#integration) ein.

### Vorlagen

Eine gespeicherte [Vorlage](Listenkarte) legst du per Sprache frisch an (seit v1.30.0): *„Packliste Urlaub anlegen“*, *„Vorlage Grillabend“* oder *„Grillabend aus der Vorlage“*. Das klappt nur, wenn es eine Vorlage mit genau diesem Namen gibt; sonst wird wie bisher eine Notiz daraus, *„Konto anlegen“* bleibt also eine Aufgabe.

### Zurückstellen

Sagst du, ab wann etwas dran ist, stellt Brainstorm die Notiz bis dahin zurück (seit v1.29.0): Sie ist ausgeblendet, zählt nicht, wird nicht vorgelesen und steht an dem Tag wieder oben in ihrer Liste. Das gilt nur für gesprochene Notizen; getippt bleibt der Wortlaut.

| Du sagst | Zurückgestellt bis |
|---|---|
| „Hecke schneiden ab März“ | 1. März |
| „Rasen mähen erst im Frühjahr“ | 1. März (Sommer 1. Juni, Herbst 1. September, Winter 1. Dezember) |
| „Spielhaus streichen ab dem 3. April“ | 3. April |
| „Reifen wechseln nicht vor dem 15.3.“ | 15. März |
| „ab nächster Woche Zahnarzt anrufen“ | Montag nächster Woche |
| „Garage aufräumen ab nächsten Monat“ | 1. des nächsten Monats |

Ein Monat, der schon läuft oder vorbei ist, meint das nächste Jahr. *„ab 18 Uhr“* bleibt eine Uhrzeit, *„Müll ab holen“* bleibt, wie es ist.
