🏠 [Start](Home) · 🇬🇧 [English version](Entities-and-Attributes)

## 🧩 Entitäten

| Entität | Was sie zeigt |
|---|---|
| `sensor.brainstorm_ideen_ubersicht` | Anzahl offener Ideen. Attribute: `active_count`, `completed_count`, `snoozed_count`, `category_counts`, `priority_counts`, `categories`, `active_categories`, `latest_idea`, `recent_ideas`, `ideas`, `speech_overview`, `voice_mode`, `allowed_echos`. Mit eingeschalteter Privatsphäre sind nur Zahlen zu sehen. |
| `todo.<kategorie>` | Eine To-do-Liste pro Kategorie. Einträge lassen sich in der To-do-Ansicht anlegen, umbenennen, erledigen, mit Termin versehen und löschen; die Karten zeigen das sofort. Neue Kategorien bekommen gleich eine Liste, gelöschte verlieren ihre. |
| `sensor.brainstorm_hub_<kategorie>_offen` | Seit 2.0 ein Zähler pro Kategorie: offene Einträge ohne die zurückgestellten, Attribute `category` und `urgent` (wie viele dringend sind). Er zählt auch private Einträge, zeigt aber keine Texte; die Anzahl (auch die der dringenden) kann jeder Home-Assistant-Benutzer lesen, nur die Texte bleiben privat. Wer das nicht will, deaktiviert die Entität; die To-do-Listen lassen private Einträge weg und zeigen darum mit Privatsphäre weniger. Gut für Verlaufsgrafen und Automationen, etwa „Einkauf hat mehr als 10 Einträge“. Kommt und geht mit der Kategorie. |

Alle Entitäten gehören zum Gerät **Brainstorm Hub**. Unter [**Einstellungen > Geräte & Dienste > Brainstorm Hub > ⋮ > Diagnose herunterladen**](https://my.home-assistant.io/redirect/integration/?domain=brainstorm) gibt es eine Datei für Fehlerberichte. Sie enthält Zahlen und Einstellungen, aber keine Ideen-Texte, Personen oder Echos.

## 🔄 Wie die Daten aktualisiert werden

Brainstorm Hub speichert alle Ideen lokal in `.storage/brainstorm.storage` und fragt nichts in Abständen ab. Jede Änderung, ob von einer Karte, Alexa, Assist, einer Aktion oder einer To-do-Liste, aktualisiert Sensor und To-do-Listen im selben Moment und geht über die WebSocket-API an alle offenen Karten.

## Sensor-Attribute

`sensor.brainstorm_ideen_ubersicht` zählt offene Notizen. In den Attributen stehen u. a. alle Notizen, Kategorien, `allowed_echos`, `voice_mode` und `ui_level` (Bedienstufe).

```yaml
{{ state_attr('sensor.brainstorm_ideen_ubersicht', 'ideas')
   | selectattr('category', 'eq', 'Einkaufen') | list | count }}
```
