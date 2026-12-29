# HomeView Rahmen in Home Assistant

Mit dieser Erweiterung wird dein HomeView-Rahmen ein Gerät in deinem Smart Home. Du kannst ihn dann in
Automationen einbauen, ohne dass irgendjemand außerhalb deines Netzes etwas davon mitbekommt.

## Was du davon hast

- **Bildschirm** nachts oder wenn niemand zu Hause ist ausschalten, und morgens wieder an.
- **Helligkeit** zur Tageszeit oder nach einem Lichtsensor anpassen.
- **Nächstes Foto** auf Knopfdruck, zum Beispiel per Taster oder Sprachbefehl.
- **Vorheriges Foto und Pause:** Gäste wollen das Foto von eben noch einmal sehen, oder du willst, dass es stehen bleibt, solange
  ihr darüber redet. Die Pause endet nach 60 Minuten von selbst, damit der Rahmen nicht tagelang auf einem Foto hängt.
- **Nachtruhe** ein- und ausschalten, auf „Gedimmt“ oder „Bildschirm aus“ stellen und die Zeiten ändern: im Urlaub bleibt der Rahmen hell,
  am Wochenende beginnt die Ruhe später.
- **Raumhelligkeit** als Messwert für deine Automationen, zum Beispiel „Licht an, wenn es im Wohnzimmer dunkel wird“ (nur bei Rahmen mit Lichtsensor).
- **Nachrichten auf den Rahmen schicken:** Es erscheint die Karte „Nachricht von …“ mit dem Text, den du schreibst. Sie bleibt,
  bis jemand sie antippt. Praktisch für „Wir sind gleich da“ oder „Essen ist fertig“.
- Du siehst, ob der Rahmen an ist, ob er seine Fotos bekommt und wie viel Platz noch frei ist.

## Was dabei privat bleibt

- Nur Geräte in deinem eigenen WLAN erreichen den Rahmen, und nur mit dem Code, den du am Rahmen siehst.
- Home Assistant sieht Version, Bildschirm, Helligkeit und Speicher. **Nicht** dein WLAN-Passwort oder Zugangsdaten.
- Außerdem sieht Home Assistant ein **kleines Bild dessen, was der Rahmen gerade zeigt**, also das aktuelle Foto, solange der
  Bildschirm an ist. Wer in deinem Home Assistant Zugriff auf Bilder und Dashboards hat, sieht es auch. Willst du das nicht,
  deaktiviere den Eintrag „Aktuelle Anzeige“ unter *Einstellungen → Geräte & Dienste → HomeView Rahmen*.
- Die Schnittstelle ist am Rahmen **standardmäßig aus**. Du schaltest sie ein und kannst sie jederzeit ausschalten
  oder mit „Neuer Code“ den alten Code ungültig machen.

## Einrichten

Du brauchst Home Assistant ab Version **2026.2** und einen Rahmen mit der neuesten App. Welche Version du hast, steht in Home Assistant
unter *Einstellungen → System → Info*.

### 1. Am Rahmen einschalten

Einstellungen → „Über deinen Rahmen“ → „Smart Home (Home Assistant)“ auf **An**. Es erscheint ein Code, den brauchst du in Schritt 3.

### 2. Erweiterung installieren (nur einmal, auch bei mehreren Rahmen)

[![Erweiterung in Home Assistant öffnen](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=derVicthor&repository=homeview-rahmen-ha&category=integration)

**Home Assistant 2026.11 oder neuer:** Der Marketplace ist schon eingebaut, du musst nichts vorbereiten.

1. Auf den Knopf oben tippen und dein Home Assistant öffnen lassen. Beim ersten Mal fragt die Seite nach der Adresse deines Home Assistant.
2. Home Assistant fragt, ob es das benutzerdefinierte Repository hinzufügen soll: bestätigen. Will es vorher mit **GitHub** verbunden werden,
   folge den Schritten und tippe danach **noch einmal auf den Knopf oben**. Dafür brauchst du ein kostenloses GitHub-Konto. Home Assistant
   liest damit nur öffentliche Daten.
3. **Installieren** wählen. Danach öffnet sich gleich die Einrichtung, weiter mit Schritt 3.

Klappt der Knopf nicht: *Einstellungen → Marketplace*, oben rechts **Über Link hinzufügen**, dort
`https://github.com/derVicthor/homeview-rahmen-ha` eintragen und die Erweiterung dann in der Liste öffnen und installieren.

<details>
<summary><b>Home Assistant 2026.2 bis 2026.10</b> (mit HACS)</summary>

Am einfachsten ist es, Home Assistant zu aktualisieren und wie oben vorzugehen. Sonst brauchst du [HACS](https://hacs.xyz). Ist es
eingerichtet, geht der Knopf oben auch hier. Oder von Hand: In HACS oben rechts das Menü (⋮) → *Benutzerdefinierte Repositories* →
`https://github.com/derVicthor/homeview-rahmen-ha`, Kategorie **Integration** → *Hinzufügen*. Dann „HomeView Rahmen“ suchen,
*Herunterladen* wählen und Home Assistant **neu starten**.

</details>

<details>
<summary><b>Ohne GitHub-Konto</b> (Dateien von Hand kopieren)</summary>

Unter [Releases](https://github.com/derVicthor/homeview-rahmen-ha/releases/latest) die Datei `homeview_rahmen.zip` laden und entpacken.
Den Ordner `homeview_rahmen` in den Ordner `custom_components` deiner Home-Assistant-Konfiguration legen (neben `configuration.yaml`; gibt
es `custom_components` noch nicht, lege ihn an). Danach muss es die Datei `custom_components/homeview_rahmen/manifest.json`
geben, nicht einen Ordner zu viel oder zu wenig. Zugriff auf die Konfiguration: bei *Home Assistant OS* über „Samba share“ oder
„Studio Code Server“, bei *Docker* in den Ordner, den du als `/config` eingebunden hast. Dann Home Assistant **neu starten**
(Einstellungen → System → oben rechts → Neu starten; ein Neuladen reicht nicht).

</details>

### 3. Rahmen verbinden

[![Einrichtung in Home Assistant starten](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=homeview_rahmen)

Unter *Einstellungen → Geräte & Dienste* taucht „HomeView Rahmen“ von selbst auf (der Rahmen meldet sich im WLAN an). Wähle ihn aus, gib ihm
einen Namen (zum Beispiel „Wohnzimmer“) und tippe den **Code** vom Rahmen ein.

Wird er nicht gefunden, starte die Einrichtung mit dem Knopf oben oder über **Integration hinzufügen → HomeView Rahmen** und trage die Adresse
von Hand ein. Sie steht am Rahmen unter dem Code.

### Gut zu wissen

Home Assistant weist beim Start darauf hin, dass die Erweiterung nicht von Home Assistant geprüft ist. Das ist bei Erweiterungen
von außen normal.

**Aktualisieren:** Neue Fassungen erscheinen unter *Einstellungen → Updates* (bei älteren Versionen meldet sie HACS). Von Hand den Ordner `homeview_rahmen` ersetzen. Danach Home Assistant neu
starten. Die Einrichtung bleibt bestehen.

**Entfernen:** Unter *Geräte & Dienste* die Integration löschen, dann die Erweiterung im Marketplace (oder in HACS) entfernen, von Hand den Ordner löschen, und neu
starten. Am Rahmen die Schnittstelle auf **Aus** stellen.

Hast du den Code am Rahmen erneuert, fragt Home Assistant von selbst nach dem neuen Code.

## Was Home Assistant dann anzeigt

| Eintrag | Was es ist |
|---|---|
| Bildschirm (Schalter) | Aus: der Bildschirm bleibt dunkel. Die Taste am Rahmen weckt ihn jederzeit. |
| Helligkeit (Regler) | 1 bis 100 Prozent. Stellst du den Regler, gilt dein Wert und die Lichtsensor-Automatik des Rahmens (falls er einen hat) ist aus. Die Automatik schaltest du am Rahmen wieder ein. Solange sie läuft, zeigt der Regler keinen Wert. In der Nachtruhe stellt der Rahmen die Helligkeit auch selbst um. |
| Nächstes Foto (Taste) | Wechselt das Foto sofort |
| Vorheriges Foto (Taste) | Zeigt das Foto davor, bis zu 30 zurück |
| Diashow läuft (Schalter) | Aus: das Foto bleibt stehen. Nach 60 Minuten läuft die Diashow von selbst weiter. Eine andere Dauer stellst du mit dem Dienst „Diashow anhalten“ ein. Bei einer älteren App „nicht verfügbar“. |
| Nachtruhe (Auswahl) | „Keine“: der Rahmen bleibt nachts hell. „Gedimmt“: das Foto ist nachts nur schwach zu sehen. „Bildschirm aus“: nachts ist alles dunkel. Die Zeiten bleiben gespeichert, auch bei „Keine“. |
| Nachtruhe ab, Wieder hell um (Uhrzeit) | Auf die Minute genau. „Nicht verfügbar“, solange am Rahmen „Je Wochentag“ eingestellt ist. Die Auswahl geht dann trotzdem. |
| Raumhelligkeit (Sensor) | Lux, geglättet. Gibt es nur bei Rahmen mit Lichtsensor. Die Sensoren der Rahmen sind grob (beim kleinen Rahmen Werte von etwa 0 bis 3 in einem Zimmer): gut für „hell oder dunkel“, nicht für feine Stufen. Wähle in Automationen eine niedrige Schwelle. |
| Aktuelle Anzeige (Bild) | Ein Bild dessen, was der Rahmen gerade zeigt, in der Größe des Rahmens (höchstens 1920 Pixel an der längsten Seite). Es erneuert sich etwa einmal pro Minute, wenn die Uhr umspringt, und sofort nach „Nächstes Foto“, einer Nachricht oder dem Einschalten des Bildschirms. Ist der Bildschirm aus, bleibt das letzte Bild stehen. Ein laufendes Video ist nur bei Rahmen mit Root im Bild, sonst bleibt das letzte Bild stehen. |
| Fotos in der Runde | Wie viele Fotos der Rahmen zeigt |
| Fotoserver erreichbar | Zeigt, ob der Rahmen seine Fotos bekommt |
| Gespeicherte Fotos / Videos, Freier Speicher | Wie viel auf dem Rahmen liegt und wie viel noch Platz ist |
| App-Version | Welche Version der Rahmen-App läuft |
| Akku, Lädt | Nur bei Rahmen mit Akku |

Ist ein Rahmen aus oder nicht im Netz, werden seine Einträge „nicht verfügbar“. Das ist normal und kein Fehler.

## Nachricht senden

Der Dienst heißt **HomeView Rahmen: Nachricht senden** (`homeview_rahmen.send_message`).

| Feld | Bedeutung |
|---|---|
| `message` | Der Text, höchstens 280 Zeichen (Pflicht) |
| `sender` | Wer schreibt, erscheint als „Nachricht von …“ (höchstens 40 Zeichen) |
| `line` | Eine kurze Zeile unter dem Text (höchstens 80 Zeichen) |
| `sound` | Mit sanftem Ton erscheinen (Standard: ja) |
| `duration` | Wie viele Minuten die Nachricht noch gezeigt werden darf (Standard 120, höchstens 720) |

Als Ziel wählst du einen Rahmen oder mehrere. **Ohne Ziel geht die Nachricht an alle eingerichteten Rahmen.**
Die Nachricht wartet, bis der Bildschirm an ist, und kommt höchstens dreimal wieder, wenn niemand sie antippt.

## Diashow anhalten

Der Dienst heißt **HomeView Rahmen: Diashow anhalten** (`homeview_rahmen.pause_slideshow`). Das Foto bleibt stehen und die Diashow
läuft nach `duration` Minuten von selbst weiter (Standard 60, höchstens 720). Ein Ziel wählst du wie bei der Nachricht, ohne Ziel
gilt es für alle Rahmen. Wieder starten kannst du jederzeit mit dem Schalter „Diashow läuft“. Ein Neustart der App beendet die Pause.

```yaml
actions:
  - action: homeview_rahmen.pause_slideshow
    data:
      duration: 30
```

Raumhelligkeit in einer Automation, zum Beispiel Licht an, wenn es dunkel wird:

```yaml
triggers:
  - trigger: numeric_state
    entity_id: sensor.wohnzimmer_raumhelligkeit
    below: 1   # die Sensoren der Rahmen sind grob: etwa 0 bis 3 in einem Zimmer, also eine niedrige Schwelle
```

### Beispiele

Wenn es klingelt, eine Nachricht auf den Rahmen im Flur:

```yaml
automation:
  - alias: "Rahmen: Es hat geklingelt"
    triggers:
      - trigger: state
        entity_id: binary_sensor.haustuer_klingel
        to: "on"
    actions:
      - action: homeview_rahmen.send_message
        target:
          device_id: DEIN_RAHMEN   # in der Oberfläche einfach das Gerät auswählen
        data:
          message: "Es hat geklingelt!"
          sender: "Haustür"
```

Nachts ausschalten und morgens an:

```yaml
automation:
  - alias: "Rahmen nachts aus"
    triggers:
      - trigger: time
        at: "23:00:00"
    actions:
      - action: switch.turn_off
        target:
          entity_id: switch.wohnzimmer_bildschirm
  - alias: "Rahmen morgens an"
    triggers:
      - trigger: time
        at: "07:00:00"
    actions:
      - action: switch.turn_on
        target:
          entity_id: switch.wohnzimmer_bildschirm
```

## Wenn etwas nicht klappt

- **Der Rahmen wird nicht gefunden:** Ist er an und im selben WLAN wie Home Assistant, und steht „Smart Home“ am Rahmen auf An?
  Manche Netze lassen die automatische Suche nicht durch, dann die Adresse von Hand eintragen.
- **„Der Code stimmt nicht“:** Code am Rahmen noch einmal ablesen (Groß- und Kleinschreibung und Striche sind egal).
- **„Zu oft ein falscher Code“:** Eine Minute warten und neu versuchen.
- **Nichts passiert nach einem Befehl:** Ist der Rahmen gerade im Nachtbetrieb? Bildschirm erst einschalten.

## Für Entwickler

- Wie der Rahmen spricht (Wege, Befehle, Statusfelder): siehe [docs/schnittstelle.md](docs/schnittstelle.md).
- Tests: `pip install -r requirements-test.txt` und `pytest` im Hauptordner. Die Tests nutzen einen nachgebauten Rahmen und
  prüfen nicht die App selbst. Ändert sich die Schnittstelle in der App, müssen `docs/schnittstelle.md`, der Nachbau in
  `tests/conftest.py` und die Erweiterung zusammen angepasst werden.
- Eine neue Fassung veröffentlichen: `version` in `custom_components/homeview_rahmen/manifest.json` anheben und mergen. Der Workflow
  „Release“ legt dann von selbst das Release `vX.Y.Z` mit `homeview_rahmen.zip` an, HACS nutzt es. Ein Tag von Hand ist nicht nötig.
