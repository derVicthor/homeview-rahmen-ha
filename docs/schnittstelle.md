# Die Schnittstelle des Rahmens

Die Rahmen-App von HomeView hat eine kleine Schnittstelle für Home Assistant (und alles andere im Heimnetz, das den Code hat).
Sie ist am Rahmen **standardmäßig aus** und wird in den Einstellungen („Smart Home (Home Assistant)“) eingeschaltet. Diese Erweiterung
ist ihr Gegenstück. Die Schnittstelle selbst ist Teil der Rahmen-App und steht dort im Quelltext (`HaServer.java`).

## Grundlagen

- Einfaches HTTP, Port **8767**. Es ist ein Heimnetz, deshalb keine Verschlüsselung.
- Der Rahmen antwortet nur Geräten im lokalen Netz (private und Link-Local-Adressen, Adressen von VPNs wie 100.64.0.0/10, ULA-IPv6).
  Alle anderen Verbindungen werden ohne Antwort geschlossen.
- Der **Code** (16 Zeichen, in der App in Vierergruppen angezeigt) kommt in den Kopf `Authorization: Bearer <Code>` oder
  `X-HV-Key: <Code>`. Groß- und Kleinschreibung und Striche sind egal.
- **10 falsche Codes** in einer Minute sperren den Absender für eine Minute (Antwort 429). Andere Absender sind nicht betroffen.
- Der Rahmen meldet sich per mDNS als `_homeview._tcp` (Dienstname `HomeView-<uid>`, Textfelder `uid` und `v`).

## Wege

| Weg | Code nötig | Antwort |
|---|---|---|
| `GET /info` | nein | `{"app": "homeview-rahmen", "uid": "<8 Zeichen>", "v": "<App-Version>"}` |
| `GET /status` | ja | JSON, Felder siehe unten |
| `GET /view.jpg` | ja | JPEG dessen, was der Rahmen zeigt. `503`, wenn der Bildschirm aus ist |
| `POST /cmd` | ja | `{"ok": true}` oder `{"error": "…"}` mit Status 400 |

Weitere Statuscodes: `401` Code fehlt oder falsch, `404` unbekannter Weg, `405` falsche Methode, `429` gesperrt.

### Status (`GET /status`)

| Feld | Bedeutung |
|---|---|
| `v` | App-Version |
| `uid` | Zufällige Kennung dieses Rahmens (nicht die Kennung im Server der Familie) |
| `view` | `true`, wenn `GET /view.jpg` da ist. Ältere Apps haben das Feld nicht |
| `screen` | Bildschirm an |
| `brightness` | Helligkeit 1 bis 100. **Fehlt**, wenn die Lichtsensor-Automatik läuft |
| `auto` | `true`, wenn die Lichtsensor-Automatik läuft (dann fehlt `brightness`) |
| `up` | Sekunden seit dem Start der App |
| `battery`, `charging` | Nur bei Rahmen mit Akku |
| `sync`, `photos`, `errs`, `down` | Die Zahlen der Seite: Sekunden seit dem letzten Abgleich (-1: noch nie), Fotos in der Runde, Ausfälle in 24 Stunden, Fotoserver gerade nicht erreichbar (0/1). Fehlen in den ersten etwa 15 Sekunden nach dem Start |
| `paused` | `true`, wenn die Diashow angehalten ist (`pause`). Ältere Apps haben das Feld nicht |
| `night` | Nachtruhe: `none` (keine), `dim` (gedimmt) oder `off` (Bildschirm aus). Ältere Apps haben das Feld nicht |
| `night_from`, `night_to` | Beginn und Ende der Nachtruhe in Minuten nach Mitternacht (0 bis 1439). **Fehlen**, wenn am Rahmen „Je Wochentag“ eingestellt ist |
| `lux` | Raumhelligkeit in Lux (geglättet, eine Nachkommastelle). Kommt auch bei Helligkeit von Hand. Die Sensoren sind grob (beim kleinen Rahmen etwa 0 bis 3 im Zimmer). **Fehlt** ohne Lichtsensor oder vor der ersten Messung |
| `store_mb`, `videos_mb`, `free_mb` | Gespeicherte Fotos, gespeicherte Videos, freier Platz |

### Befehle (`POST /cmd`, JSON mit `cmd`)

| `cmd` | Felder | Wirkung |
|---|---|---|
| `next` | – | Zeigt sofort das nächste Foto |
| `prev` | – | Zeigt das Foto davor (wie Wischen nach rechts, bis zu 30 zurück). Es passiert nichts, wenn es keins davor gibt |
| `pause` | `on` (bool, Pflicht), `minutes` 1 bis 720 (Standard 60) | Hält die Diashow an (`on: true`) oder lässt sie weiterlaufen (`on: false`). Die Pause endet nach `minutes` von selbst, ein Neustart der App beendet sie auch. „Nächstes Foto“ und „Vorheriges Foto“ gehen währenddessen, die Pause bleibt. Ein Live-Foto läuft zu Ende, danach bleibt das Bild stehen |
| `night` | `mode` (`none`, `dim`, `off`), `from`, `to` (Minuten nach Mitternacht, 0 bis 1439). Mindestens eins der drei Felder, gegeben ist nur das, was geändert wird | `dim` und `off` schalten die Nachtruhe ein, `none` aus. Die Zeiten bleiben dabei gespeichert. Gemeinsame Zeiten ändern nichts an Zeiten je Wochentag. Von `off` auf `dim` oder `none` kommt der von der Nachtruhe ausgeschaltete Bildschirm zurück. Die Zeiten gelten auch dafür, wann die App sich selbst aktualisiert. Hat der Rahmen Zeiten je Wochentag, antwortet `from`/`to` mit `400` (nur `mode` geht dann) |
| `screen` | `on` (bool, Pflicht), `seconds` (nur bei `on: false`, Standard 8 Stunden) | Bildschirm ein oder aus. Die Taste am Rahmen weckt ihn jederzeit |
| `brightness` | `percent` 1 bis 100 | Setzt die Helligkeit und beendet die Lichtsensor-Automatik. Die Automatik schaltet man am Rahmen wieder ein |
| `message` | `text` (Pflicht, höchstens 280 Zeichen), `from` (höchstens 40), `line` (höchstens 80), `sound` (Standard `true`), `minutes` 1 bis 720 (Standard 120) | Zeigt die Karte „Nachricht“. Sie wartet, bis der Bildschirm an ist, bleibt bis zum Antippen und kommt höchstens dreimal wieder |

### Das Bild (`GET /view.jpg`)

- Größe wie der Bildschirm, höchstens 1920 Pixel an der längsten Seite, JPEG-Qualität 85.
- Der Rahmen macht höchstens einmal pro Minute ein neues Bild, kurz nach dem Minutenwechsel, und nur, wenn in den letzten
  10 Minuten danach gefragt wurde. Sofort neu entsteht es nach `next`, `message` und `screen` mit `on: true`. Eine Anfrage bekommt
  immer das letzte fertige Bild.
- Läuft ein Video, nimmt die App auf Rahmen mit Root ein echtes Bildschirmfoto, sonst bleibt das letzte Bild stehen.
