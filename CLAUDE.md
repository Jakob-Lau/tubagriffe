# Tubagriffe üben

Lern-App für die Griffe der Es-Tuba. Aufbau, Start und Einbindung stehen in `README.md`. Oberfläche, Kommentare und Commits sind auf Deutsch.

## Vorgaben

- Es-Tuba mit 3 Ventilen, Bassschlüssel in C (klingend). Deutsche Notennamen: H und B.
- Zielgruppe ist ein kompletter Anfänger. Geübt wird vor allem am iPad, auch an PC und iPhone.
- Stücke immer im Original-Notenbild mit Rhythmus zeigen, nie als herausgeschriebene Notenköpfe. `drawn()` ist nur der Notbehelf für Stücke ohne Bild (MusicXML).
- Die Ventile spiegeln den Tastenzustand: unten, solange Finger oder Taste gehalten wird. Kein Umschalten per Tippen. Geprüft wird mit „Prüfen“, Leertaste oder Enter. Am Handy zusätzlich von selbst, wenn der Griff 0,8 s ruhig liegt, weil eine Hand nicht für Ventile und „Prüfen“ reicht (Kästchen „Beim Halten von selbst prüfen“, an iPad und PC aus).
- Stimmton a¹ = 442 Hz, gleichstufig.
- Fortschritt zwischen Geräten abgleichen ist erlaubt, aber nicht nötig.
- Die App wird hier gepflegt. Die NixOS-Konfiguration des Servers bindet sie nur als Flake-Input ein.
- Das Repository ist öffentlich: keine Notenblätter, Scans oder daraus erkannte Stücke einchecken (Urheberrecht).

## Technik

- `web/index.html` ist die ganze Oberfläche, reines JavaScript ohne Build.
  - `FING` enthält die Griffe chromatisch ab A1 (MIDI 33) bis Es4 (MIDI 63). Sie entsprechen den Trompetengriffen, 21 Halbtöne tiefer. Außerhalb des Bereichs überspringt der Übemodus die Note.
  - `held` und `down` halten den Zustand der Ventile. „Prüfen“ reagiert auf `pointerdown`, weil iOS keinen Klick auslöst, während andere Finger liegen.
  - Tonleitern und Dreiklänge: `leiter()` erzeugt aus `KINDS` und `KEYS` zwei Takte (auf, ab). Sie laufen als `P` mit `skala:1` durch dieselbe Abfrage wie Stücke und werden mit `drawn()` gezeichnet, zählen aber nicht zum Lernstand der Lektionen.
  - Fortschritt liegt in `localStorage` unter `tuba-griffe-v1`, Schlüssel sind Noten-Ids wie `Eb2`. Beides beibehalten, sonst geht der Lernstand verloren.
  - Dieselbe Datei läuft auch als Claude-Artifact. Dort gibt es `window.claude`: Stücke und Fortschritt kommen dann aus dessen Datenbank, Hochladen ist aus. Auf dem Server läuft alles über `/api`.
  - Dieselbe Datei liegt auch auf GitHub Pages (`.github/workflows/pages.yml`, nur `web/`). Ohne `/api` und ohne `window.claude` ist der Reiter „Stücke“ ausgeblendet. Alles in `web/` ist damit öffentlich.
- `server/server.py`: `GET/POST /api/stuecke`, `GET/PUT/DELETE /api/stuecke/<id>`, `GET /api/stuecke/<id>/<seite>.jpg`. Ein Stück ist ein Ordner mit `original`, `<seite>.jpg` und `stueck.json`.
- Ein Takt ist `{p: Seite, r: Notenzeile, n: Noten, f: 1 wenn zu prüfen}`, eine Note `{s, a, o, t: Bindebogen-Ende, x, y}`. `x` und `y` sind Bildpunkte im Seitenbild und stammen aus den `imgpos`-Kommentaren von homr.
- homr liest „Takt wiederholen“ als einzelnen, zu langen Wert. `takte_from_xml` ersetzt ihn durch den vorigen Takt und markiert ihn. Manchmal fehlt so ein Takt ganz.
- Neue homr-Version: in `nix/homr.nix` Version, Hash und die Modellnamen samt Hashes anpassen. Die Namen stehen in homrs `*/config`-Dateien und müssen exakt passen, sonst versucht homr einen Download, den der Dienst nicht darf.

## Testen

- `python3 tests/test_server.py` (braucht kein homr) oder `nix flake check`.
- Für die Oberfläche gibt es keine automatischen Tests. Nach Änderungen im Browser prüfen: Übekarte, Tonleiter, Stück mit Bild, Griffe mit mehreren gehaltenen Ventilen, 375 px Breite.

## Stand (29.12.2026)

Fertig: Lektionen, Tonleitern und Dreiklänge, Grifftabelle, Stücke mit Auswertung und Korrektur, Notenerkennung, NixOS-Modul.
Getestet: Paket gebaut, Erkennung an einer abfotografierten Seite mit 216 Noten (alle Tonhöhen richtig).

Offen:
- Einbindung in die Serverkonfiguration (Flake-Input, Reverse Proxy, Backup) und erster Lauf auf dem Server.
- Halten mehrerer Ventile auf einem echten iPad prüfen, bisher nur simuliert.
- Idee: Modus mit Metronom, der auch das Timing bewertet.
