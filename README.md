# Für dich · Ein Album

Statisches Aquarellalbum für GitHub Pages unter `/royal-invitation/`. Der Browser öffnet das Album nur mit dem vollständigen Link. **Wer den Link oder den QR-Code besitzt, kann sämtliche Inhalte lesen und weitergeben.**

[Szenenplan](SZENEN.md) · [Fiktive Vorlage](examples/fiktiv/) · [Fiktive Screenshots des Gestaltungsreviews](docs/review/)

## Fiktives Beispiel lokal ausprobieren

Die folgenden Schritte sind für eine lokale, vertrauenswürdige Umgebung mit Python 3.12 und POSIX-Shell gedacht. Alle Eingaben bleiben außerhalb des Checkouts. Für einen Probelauf eine frische Arbeitskopie verwenden. Der Packbefehl ersetzt `site/album.bin` in dieser Kopie mit einem neu verschlüsselten Paket. Er ändert weder Git noch Pages.

Einmal im Projektverzeichnis vorbereiten. Die Installation benötigt Internetzugriff. Danach funktionieren Packen und QR-Erstellung offline.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
umask 077
work=$(mktemp -d)
cp -R examples/fiktiv "$work/eingabe"
```

Der folgende **eine Befehl** verarbeitet einen vollständigen Eingabeordner und einen noch nicht vorhandenen Ausgabeordner. Dessen übergeordneter Ordner muss schon existieren.

```sh
python pack.py "$work/eingabe" "$work/ausgabe"
```

Das Skript schreibt nur die verschlüsselte Datei nach `site/album.bin`. Im privaten Ausgabeordner liegen die identische Sicherung `album.bin`, der vollständige Link in `link.txt` und der druckbare QR-Code `qr.png`. Für eigene Inhalte dafür einen dauerhaft gesicherten Ordner außerhalb von Git und Cloud-Synchronisierung wählen. Temporäre Ordner eignen sich nur zum Testen.

Zum Prüfen in derselben Shell starten.

```sh
sh build.sh
python3 -m http.server 3000 --bind 127.0.0.1 --directory dist/royal-invitation
```

1. Unter `http://127.0.0.1:3000/` erscheint der versiegelte Umschlag. Web Crypto erfordert einen sicheren Kontext wie HTTPS oder Loopback.
2. `link.txt` lokal im Editor öffnen. Für den lokalen Aufruf in der Adresszeile nur den Teil vor dem Rautezeichen durch `http://127.0.0.1:3000/` ersetzen. Das Fragment vollständig übernehmen. Den Link weder in eine Shell noch in ein Online-Tool einfügen. Für den produktionsgleichen Unterpfad alternativ den frisch gebauten Ordner `dist` servieren und `http://127.0.0.1:3000/royal-invitation/` verwenden.
3. Das Siegel der ersten Erinnerung antippen. Fotos lassen sich per Tipp oder Wischgeste durchblättern. Pfeiltasten und Browser-Zurück funktionieren ebenfalls. Neuladen erhält den Link. Das Teilen am Schluss übergibt den aktuellen vollständigen Link an den Systemdialog, ersatzweise an die Zwischenablage oder ein markiertes Textfeld.
4. Der QR-Code verweist auf `https://bwoester.github.io/royal-invitation/`. Er funktioniert dort erst, wenn genau sein Paket veröffentlicht wurde. Jeder lokale Probelauf erzeugt ein anderes Paar aus Paket und Schlüssel.

## Inhalte sicher wechseln

- Nur die externe Kopie bearbeiten. Die Vorlage im öffentlichen Repo, Tests und Screenshots bleiben fiktiv. Keine privaten Daten in Issues, PRs, CI, Logs oder Dateinamen einfügen. Vor dem Packen unnötige EXIF-Daten entfernen. Empfänger erhalten die vollständigen Bilddateien.
- Im Eingabeordner liegen `story.json` und `art/`. Die Liste in der JSON-Datei legt die Reihenfolge fest. Jede Szene hat eine eindeutige `id`, ein Layout `type`, `title` und `next`. Die weiteren Pflichtfelder stehen in [pack.py](pack.py) und der Vorlage. Mindestens eine Erinnerung verwenden oder die Szene entfernen. Bei einem anderen Namen in `signature` die optionale Zeichnung `handwriting` entfernen. Ohne passenden Schriftzug erscheint die lokale Handschrift.
- Jedes `image` enthält `file` relativ zu `art/`, einen Alternativtext `alt` und optional `focus` als Prozentpaar. Möglich sind JPEG, PNG und WebP. Die Prüfung umfasst auch alle Fotos in `memories.photos`. Keine absoluten Pfade, URLs, Rückwärtsschritte oder symbolischen Links. Nur referenzierte Bilder werden verpackt. Kleine, fürs Display vorbereitete Dateien sparen Speicher auf dem Mobilgerät.
- Für `object.position` und `focus` gilt X von links, Y von oben. Beim Schwan zählt die Karte, beim Schlüssel der Spalt zwischen den Billetten. Die Route verwendet ein SVG-Koordinatensystem von 0 bis 100. Nach dem Austausch Tipp, Positionen, Lesbarkeit und beide Bildformate prüfen.
- Vor jedem neuen Paket die bisherige Kombination aus Eingaben, Paket und QR-Code geschützt sichern. Für die nächste Ausgabe einen **neuen Ordner** wählen. Das Packen bricht bei unvollständiger Eingabe ab. Zum Wiederherstellen eines bestehenden Links das passende gesicherte `album.bin` verwenden. Erneutes Packen ergibt einen anderen Schlüssel.
- Erst nach gesonderter Freigabe ausschließlich `git add -- site/album.bin` verwenden und `git diff --cached --name-only` kontrollieren. Die Liste darf beim persönlichen Austausch nur diese Datei enthalten. Kein pauschales Staging. Die Ignorierregeln sind ein Zusatzschutz und gelten nicht für bereits versionierte Dateien.

## Paketformat RIA1

| Bereich in Bytes | Bedeutung |
|---|---|
| 0–3 | ASCII `RIA1`, zugleich authentifizierte Zusatzdaten (AAD) |
| 4–15 | Frischer zufälliger 96-Bit-IV |
| 16 bis vor die letzten 16 | AES-256-GCM-Chiffrat |
| letzte 16 | 128-Bit-Authentifizierungstag |

Der Klartext ist UTF-8-JSON mit `scenes` (vollständige Szenen samt Metadaten) und `images` (relativer Dateiname auf Base64-Bilddaten-URL). Die Bibliothek `cryptography` erzeugt pro Paket einen zufälligen 256-Bit-Schlüssel. Das URL-Fragment nach `#` enthält genau diese 32 Bytes als Base64url ohne Padding. Es gibt keine Schlüsseldatei im Build. Der Browser authentifiziert vor dem Rendern das gesamte Paket mit Web Crypto. Ohne gültiges Fragment, bei unbekannter Version oder fehlgeschlagener Authentifizierung bleibt die neutrale Ansicht stehen. Es gibt keinen Klartext-Fallback.

## Öffentliche Dateien und Grenzen

Der Pages-Build kopiert nur die in [build.sh](build.sh) benannten Programmdateien, Schriften samt Lizenzen, neutrale Dekoration, optionale öffentliche Audiodateien und `album.bin`. Er braucht weder Schlüssel, private Eingaben noch Drive-Zugriff. Die Formatprüfung im Build ersetzt keine Authentifizierung. Diese ist nur mit Schlüssel möglich.

- Alle Dateien außerhalb der Verschlüsselung sind öffentlich. Für optionale Musik und Effekte sind nur unpersönliche, lizenzierte Dateien unter `site/audio/` geeignet. Der Build wählt pro Name (`music`, `seal`, `page`, `fold`, `key`) die erste nicht leere Datei aus MP3, OGG und WAV. Ohne Audiodateien entfällt der Tonschalter.
- Das Fragment wird bei HTTP-Anfragen nicht übertragen. Die App verwendet keine Telemetrie, keine externe Bildquelle und keinen persistenten Klartextspeicher. Die Seite setzt eine Ressourcenrichtlinie und unterdrückt die Dokument-URL als Referrer. Bei Schrift- und Dekorationsabrufen kann der Browser die öffentliche CSS-Datei als Referrer mitsenden. Der Host sieht unter anderem Zugriff, IP-Adresse und Paketgröße.
- Link, QR-Code, Browserverlauf, Synchronisierung, Zwischenablage, Messenger, Screenshots und entsperrte Geräte können den Zugang offenlegen. Ein manipuliertes Gerät, eine Erweiterung oder geänderter JavaScript-Code des Hosts kann den Schlüssel lesen. Es gibt keine Empfängerprüfung und keinen sicheren Widerruf bereits geteilter Inhalte.
- Ein Schlüsselwechsel macht gedruckte QR-Codes für **das neue Paket** unbrauchbar. Alte Pakete können im öffentlichen Git-Verlauf, in Caches und in Kopien erhalten bleiben. Wer den alten Link hat, kann das alte Paket weiterhin entschlüsseln. Bei Verlust des Schlüssels ist eine Wiederherstellung aus dem Paket allein nicht vorgesehen.

## Musik und Geräusche

[Hörprobe mit fiktiven Daten](docs/review/albumklang.mp4) · [Klavierstück in voller Länge](site/audio/music.mp3)

Musik und Geräusche sind standardmäßig eingeschaltet. Erst nach erfolgreicher Entschlüsselung lädt das Album die fünf lokalen MP3-Dateien (zusammen 1,19 MB) vor und versucht, die Musik sanft einzublenden. Blockiert der Browser den automatischen Start, genügt die erste normale Bedienung per Berührung, Mausklick oder Tastatur. Ein Tipp auf „Umblättern“ öffnet also die nächste Seite und startet zugleich den Ton. Ein gesperrtes Album lädt keine Audiodateien.

Über den Lautsprecher oben rechts lässt sich der Ton jederzeit aus- und wieder einschalten, auch mit der Leertaste oder Eingabetaste. Wer zuerst auf stumm schaltet, bleibt beim Weiterblättern und beim Tabwechsel ohne Ton. Im selben Tab bleibt diese Wahl auch beim Neuladen erhalten. Dafür speichert das Album ausschließlich die Stummschaltung im Sitzungsspeicher des Browsers. Ist dieser gesperrt, gilt die Wahl bis zum Neuladen.

Beim Tabwechsel pausiert Web Audio. Die Musik setzt an derselben Stelle wieder ein, abgebrochene Geräusche bleiben stumm. Beim Brief sinkt der Musikpegel um rund 8 dB. Fehlt eine Datei oder ist sie beim Auslösen noch nicht bereit, entfällt der jeweilige Klang.

Die Hörprobe zeigt die unveränderte Mischung. Sie wurde noch mit manuellem Tonstart aufgenommen.

„Winterlicht“ ist eine eigene instrumentale Komposition für dieses Album. Die 24 Takte im Dreivierteltakt dauern 80 Sekunden. Der Nachhall reicht in den ersten Takt der nächsten Wiederholung. Die dezenten Spieluhrtöne und der Schlüsselklang sind aus einzelnen Teiltönen aufgebaut. Für Papier, Kartenfalten und Siegel wurden gefiltertes Rauschen, kurze Impulse und leise Resonanzen synthetisiert. Die Effekte enthalten ihre zeitlichen Abstände bereits in der Audiodatei. Beim Anpassen der CSS-Animationen deshalb auch die Einsätze prüfen.

**Klavier in Musik und Hörprobe**
[Salamander Grand Piano V3](https://archive.org/details/SalamanderGrandPianoV3) von Alexander Holm, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Verwendet wurden die OGG-Einzeltöne aus [@audio-samples/piano-velocity2](https://www.npmjs.com/package/@audio-samples/piano-velocity2/v/1.0.5), [velocity4](https://www.npmjs.com/package/@audio-samples/piano-velocity4/v/1.0.5) und [velocity6](https://www.npmjs.com/package/@audio-samples/piano-velocity6/v/1.0.5). Sie wurden transponiert, in Dynamik, Ausklang und Stereobreite bearbeitet, gefiltert, mit Hall gemischt und komprimiert. Die Quellenangabe steht auch in den Metadaten von Musik und Video. Es gibt keine Musical-Aufnahmen oder externen Audioabrufe.

## Automatisierte Abnahme

```sh
python -m pip install -r requirements-test.txt
python -m playwright install chromium
python tests/check.py
```

Die Tests bauen in einem temporären Verzeichnis aus `examples/fiktiv` eigene Pakete und starten einen Loopback-Server unter dem Projektpfad. Sie verwenden ein vorhandenes `chromium` oder die Playwright-Installation. Kein privater Link und kein veröffentlichter Server werden benötigt. QR-Rücklesen, Eingabe- und Build-Prüfungen, Fehlerfälle, Netzwerk, Neuladen, Teilen, reduzierte Bewegung, Touch-Navigation und Desktop werden geprüft. Die Audiotests decken Builds ohne Audiodateien, mit stillen WAVs und mit den echten MP3s ab. Mit den Chromium-Richtlinien für erlaubtes und blockiertes Autoplay prüfen sie den automatischen Start, die erste Bedienung per Touch und Tastatur sowie die Stummschaltung vor der ersten Wiedergabe. Sie messen das Ausgangssignal und prüfen unter anderem die Schleifengrenze, schnelle Navigation, verzögerte Antworten und ausbleibende Audioabrufe beim gesperrten Album. Tab-Sichtbarkeit und Systemdialog werden simuliert. Die Testbilder und Screenshots bleiben temporär.

## Veröffentlichung

Der [Pages-Workflow](.github/workflows/pages.yml) wird ausschließlich manuell ausgelöst. Als Quelle in **Settings → Pages** GitHub Actions wählen. Nach Review zunächst das verschlüsselte fiktive Paket unter `/royal-invitation/` mit dem zugehörigen lokalen QR-Code und ohne Fragment prüfen. Erst danach echte Inhalte lokal separat paketieren und nach neuer Freigabe veröffentlichen. Das Repository selbst bleibt öffentlich.

## Quellen

Die Aquarelle und Schmuckelemente wurden für die fiktive Vorlage mit OpenAI-Bildgenerierung erstellt. Die SVG-Zeichnungen wurden für das Album angelegt. Great Vibes, Caveat und Crimson Pro stammen aus Fontsource und stehen unter der SIL Open Font License 1.1. Die vollständigen [Lizenztexte](site/fonts/) liegen den lokalen Webfonts bei.
