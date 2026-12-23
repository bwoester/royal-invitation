# Für dich · Ein Weihnachtsmärchen

Ein interaktives Aquarellalbum in sieben Szenen für GitHub Pages. Alle Figuren, Orte und Reiseangaben sind erfunden. [Szenenplan](SZENEN.md) · [Screenshots](docs/review/)

## Lokal starten

Für die statische Seite reichen eine POSIX-Shell und Python 3. Im Projektverzeichnis ausführen.

```sh
sh build.sh
python3 -m http.server 3000 --bind 127.0.0.1 --directory dist
```

Im Browser `http://127.0.0.1:3000/royal-invitation/` öffnen. Nach Änderungen erneut bauen und neu laden. Der Build ersetzt den Inhalt von `dist/royal-invitation/` durch den aktuellen Stand von `site/`. ES-Module und JSON benötigen einen HTTP-Server.

Tippen oder mit Tab und Eingabe navigieren. Die rechte Pfeiltaste führt zur nächsten Aktion, die linke oder die Zurück-Taste des Browsers einen Schritt zurück. Einmal das Siegel öffnen, dann mit „Nächstes Foto“ oder durch horizontales Wischen auf dem Bild weiterblättern. Nach rechts wischen zeigt die vorherige offene Erinnerung. Vertikale Gesten scrollen die Seite. Beim Rätsel gibt es einen Tipp und eine Abkürzung. Das Album respektiert die Systemeinstellung für reduzierte Bewegung. Es gibt keine Tracker. Die Beispieldaten enthalten keine Audiodateien.

## Inhalte auswechseln

In [site/story.json](site/story.json) entspricht die Reihenfolge der Einträge der Leserichtung. Jede Szene hat eine eindeutige, dauerhafte `id`. Das Feld `type` wählt das Layout. Bei Änderungen auch die Beschriftung `next` anpassen. Die letzte Szene führt zum Anfang zurück.

- Die Layouts `cover`, `photo`, `map` und `tickets` verwenden jeweils ein `image`. Bilder unter `site/art/` ablegen. Dateiname, Bildbeschreibung und Fokuspunkt gehören zusammen, etwa `{"file":"cups.webp","alt":"Zwei dampfende Tassen","focus":[50,62]}`. Der Fokus definiert den Ursprung der Bildbewegung. Das Bild bleibt vollständig im Rahmen. Für die goldenen Ecken rundum etwas Platz im Motiv lassen.
- In `memories.photos` beliebig viele Einträge ab einem Foto anlegen. Jeder braucht `label`, `image` und `text`. Fotos können hoch oder quer sein. Bei null Fotos die Szene entfernen. Der Brief nutzt `text` und `signature`, die Schlussseite die Liste `plan`. Für Absätze im Text zwei Zeilenumbrüche als `\n\n` einfügen. Texte sind reiner Text ohne HTML.
- Für die fiktive Signatur „Dein Lieblingsfuchs“ enthält [signature.js](site/signature.js) gezeichnete SVG-Stiftzüge. Der zugängliche Name stammt immer aus dem Text in `signature`. Bei reduzierter Bewegung ist die Zeichnung sofort sichtbar. Jeder andere Text erscheint automatisch in der lokalen Handschrift, auch über mehrere Zeilen.
- Die Karte enthält einen optionalen SVG-Pfad `route` im Koordinatenraum 0 bis 100. Beim Bildwechsel Route, Tipp und `object.position` prüfen. Das erste Zahlenpaar beginnt links oben, X wächst nach rechts und Y nach unten. Die Prozentwerte beziehen sich beim Schwan auf das Bild und beim Schlüssel auf den Zwischenraum der Billette. Die Motive selbst dürfen diese Objekte nicht schon enthalten. Ohne `object` erscheint die normale Weiter-Schaltfläche.
- Vor der Freigabe den kompletten Ablauf mit den neuen Inhalten prüfen. Die automatischen Tests verwenden gezielt die fiktiven Beispieltexte und deren Reihenfolge.

**Alles unter site/ ist öffentlich.** Keine persönlichen Daten, privaten Bilder oder Schlüssel einchecken. [content.js](site/content.js) lädt die Beispieldaten getrennt von [album.js](site/album.js). Ein späteres geschütztes Paket braucht einen eigenen geprüften Ladevorgang für Texte und Bilder. Aktuell gibt es keine Verschlüsselung. Teilen übergibt die vollständige URL einschließlich Fragment an den Systemdialog, ersatzweise an die Zwischenablage oder ein markiertes Textfeld. Wer den Link bekommt, erhält auch dessen Fragment.

## Optionaler Ton

Unter `site/audio/` lassen sich vier lokale Tonspuren unabhängig voneinander ergänzen. Beim Build wird pro Name die erste vorhandene, nicht leere Datei in der Reihenfolge `.mp3`, `.ogg`, `.wav` eingetragen. Nur Dateien mit geklärten Veröffentlichungsrechten verwenden.

| Dateiname ohne Endung | Verwendung |
|---|---|
| `music` | Hintergrundmusik in Endlosschleife |
| `seal` | Siegel der ersten Erinnerung öffnen |
| `page` | Vor- und Zurückblättern, Foto wechseln, Karte aufklappen |
| `key` | Goldenen Schlüssel antippen |

Nach dem Hinzufügen oder Entfernen erneut `sh build.sh` ausführen. Ohne Dateien gibt es keinen Tonschalter und keine Medienanfragen. Mit Dateien schaltet die Note rechts oben den Ton ein und wieder aus. Erst beim Einschalten lädt der Browser die Audiodateien. Nach einem Neuladen beginnt das Album wieder stumm.

## Browserprüfung

Bei laufendem Server in einem zweiten Terminal mit Python und Playwright ausführen.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install playwright
python -m playwright install chromium
python tests/check.py
```

Der Test bevorzugt ein installiertes `chromium` im Suchpfad. Ein abweichender Serverport lässt sich mit `PORT=3001 python tests/check.py` angeben. Der Test prüft die Beispielgeschichte per Touch bei 360 × 700 und 412 × 820 jeweils mit normaler und reduzierter Bewegung sowie bei 1366 × 900 am Desktop. Er kontrolliert die Coverhöhe, vergrößerte Widmung, Gesten bei einem und sieben Fotos, Unterschrift, Rätsel, Größenwechsel, Tastaturfokus am Schlüssel, Zurück und Neustart. Ein separater temporärer Build mit stummen WAV-Dateien prüft die Tonsteuerung. Für die Linkübergabe simuliert er die Browser-Schnittstellen. Varianten mit kurzen und langen Texten und anderen Bildformaten laufen nur im Browser. Screenshots liegen danach in `dist/screenshots/` außerhalb des Pages-Artefakts.

## GitHub Pages

In den Repository-Einstellungen unter **Pages → Build and deployment → Source** die Option **GitHub Actions** wählen. Sobald der [Workflow](.github/workflows/pages.yml) auf dem Standardbranch liegt, lässt er sich unter **Actions → Album auf GitHub Pages veröffentlichen → Run workflow** manuell starten. Push und Pull Request starten keine Veröffentlichung. Das Artefakt enthält direkt den Inhalt von `dist/royal-invitation/`. Pages stellt den Projektpfad `/royal-invitation/` bereit. Sämtliche Asset-Pfade sind relativ.

## Bild- und Schriftquellen

Die Aquarelle und Schmuckelemente wurden für dieses Beispiel mit OpenAI-Bildgenerierung erstellt und als lokale WebP-Dateien aufbereitet. Die SVG-Zeichnungen wurden für das Album angelegt. Der Konzeptentwurf dient als Stilreferenz. Es werden keine externen Fotos oder Dienste eingebunden.

Die lokalen Latin-Webfonts Great Vibes, Caveat und Crimson Pro stammen aus den jeweiligen Fontsource-Paketen. Sie stehen unter der SIL Open Font License 1.1. Die vollständigen Lizenztexte mit Urheberangaben liegen [neben den Schriftdateien](site/fonts/).
