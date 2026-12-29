# Tubagriffe üben

Web-App zum Lernen der Griffe für die Es-Tuba mit 3 Ventilen, notiert im Bassschlüssel in C.

- **Üben:** Vokabeltrainer in Lektionen. Falsche Töne kommen öfter dran.
- **Tonleitern:** Tonleitern und Dreiklänge in allen Dur- und Molltonarten, eine Oktave auf- und abwärts.
- **Stücke:** Noten als PDF, Foto oder MusicXML hochladen und im Original-Notenbild Note für Note durchgehen.
- **Grifftabelle:** alle Töne vom Kontra-A bis zum es¹, gestimmt auf a¹ = 442 Hz.

Ventile hält man gedrückt: am Tablet mit den Fingern, am PC mit den Tasten 1, 2 und 3. Geprüft wird mit „Prüfen“ oder der Leertaste, am Handy auch von selbst, wenn man den Griff kurz ruhig hält.

## Aufbau

| Pfad | Inhalt |
| --- | --- |
| `web/index.html` | die ganze Oberfläche, ohne Build-Schritt |
| `web/apple-touch-icon.png` | Symbol für den Home-Bildschirm; das Symbol für den Browser-Tab steht als SVG in `index.html` |
| `server/server.py` | Webserver, Ablage der Stücke, Aufruf der Notenerkennung |
| `nix/homr.nix` | Paket der Notenerkennung [homr](https://github.com/liebharc/homr) samt Modellen |
| `nix/package.nix` | Paket der App, führt beim Bauen die Tests aus |
| `nix/module.nix` | NixOS-Modul `services.tubagriffe` |

## Auf NixOS einbinden

```nix
# flake.nix
inputs.tubagriffe.url = "github:Jakob-Lau/tubagriffe";

# Module des Systems
inputs.tubagriffe.nixosModules.default

# Konfiguration
services.tubagriffe.enable = true;
```

Die App lauscht auf `127.0.0.1:8093` und hat keinen Login. Sie ist für einen Reverse Proxy im Heimnetz gedacht. Ohne Proxy: `address = "0.0.0.0"; openFirewall = true;`.
Die Stücke liegen in `/var/lib/tubagriffe`.

Neue Version übernehmen: `nix flake update tubagriffe`, danach neu bauen.

## GitHub Pages

<https://jakob-lau.github.io/tubagriffe/> zeigt Üben, Tonleitern und Grifftabelle, ohne Stücke. Der Fortschritt bleibt im jeweiligen Browser. `.github/workflows/pages.yml` veröffentlicht den Ordner `web/` bei jeder Änderung auf `main`.

## Entwickeln

```bash
nix run .            # startet auf http://127.0.0.1:8093, Daten in ./data
nix flake check      # baut das Paket und führt die Tests aus
```

Mit `TUBA_WEB=web nix run .` kommen Änderungen an `web/index.html` nach einem Neuladen der Seite ohne neuen Build an.

## Grenzen der Notenerkennung

Das Zeichen „Takt wiederholen“ wird nicht immer erkannt. Auffällige Takte markiert die App, korrigieren lassen sie sich unter „Noten korrigieren“.

## Herkunft

Notenschlüssel, Vorzeichen und Notenkopf stammen aus der Schrift [Bravura](https://github.com/steinbergmedia/bravura) (SIL Open Font License 1.1). homr steht unter AGPL-3.0 und wird als eigenes Programm aufgerufen.
