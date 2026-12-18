# UX-Spec: fussball-cli (`fussball`)

`fussball` macht das öffentliche DFB-Portal FUSSBALL.DE im Terminal nutzbar:
Vereine per Name suchen, Mannschaften auflisten, kommende und vergangene
Spiele mit dekodierten Anstoßzeiten und Ergebnissen anzeigen, den Spielplan als
iCal exportieren, die aktuelle Ligatabelle zeigen und gespeicherte Suchen per
Watch beobachten. Das Tool ist read-only, benötigt kein Login und verlangt vom
Menschen Namen statt interner IDs. Alle Sitzungen unten sind so abtippbar, wie
sie im Terminal eingegeben werden; die Antworten stammen aus echten
Live-Antworten von fussball.de (gekürzt und anonymisiert).

## Meta

```ux-meta
{"tool": "fussball",
 "install": "pipx install git+https://github.com/smlfg/fussball-cli",
 "base_url_env": "FUSSBALL_BASE_URL",
 "env": {"FUSSBALL_HEUTE": "2026-12-18"},
 "credential_env": []}
```

`FUSSBALL_BASE_URL` überschreibt die Basis-URL (Fake-Server in Tests).
`FUSSBALL_HEUTE` setzt für deterministische Tests das heutige Datum
(`JJJJ-MM-TT`); im Alltag gilt das Systemdatum. Es gibt kein Login und keine
Zugangsdaten.

## Sitzungen

### Installation und Vereinssuche nach Ortsname

Die Installation per `pipx` landet als Befehl `fussball` im PATH. Der Suchbegriff
ist positional; die Ausgabe nummeriert die Vereinstreffer mit dem Namen, den
ein Mensch eintippen würde. Ein `--limit` begrenzt die Trefferzahl.

```ux-session
$ pipx install git+https://github.com/smlfg/fussball-cli
$ fussball suche Heilbronn --limit 5
< 1) Aramäer Heilbronn
< 2) ASV Heilbronn
< 3) DJK-SB Heilbronn
< 4) FC International Heilbronn
< 5) FC Kirchhausen
! exit 0
```

### Gezielte Vereinssuche per Name

Ein vollständiger Vereinsname wird direkt gefunden. Die Suche liefert die
Vereinsnamen; interne Club-IDs muss niemand kennen.

```ux-session
$ fussball suche "ASV Heilbronn"
< 1) ASV Heilbronn
! exit 0
```

### Mannschaften eines Vereins

Der Verein wird per Name übergeben, nicht als Club-ID. Die Ausgabe listet die
Mannschaften des Vereins mit ihrer Bezeichnung (Altersklasse und Name).

```ux-session
$ fussball mannschaften "ASV Heilbronn"
< Mannschaften von ASV Heilbronn:
< 1) Herren - ASV Heilbronn
< 2) D-Junioren - ASV Heilbronn I
< 3) D-Junioren - ASV Heilbronn
! exit 0
```

### Kommende Spiele eines Vereins

Ohne `--vergangene` werden kommende Spiele gezeigt; `--limit 5` begrenzt die
Ausgabe. Datum, Anstoßzeit, Heim- und Gastmannschaft sowie Wettbewerb stehen in
einer lesbaren Zeile. Die Anstoßzeiten und Ergebnisfelder werden sauber
dekodiert (keine PUA-Zeichen).

```ux-session
$ fussball spiele "ASV Heilbronn" --limit 5
< Kommende Spiele von ASV Heilbronn:
< 1) 19.12.2026 09:11  ASV Heilbronn 1 - SV Heilbronn am Leinbach I  [E-Junioren | Hallen-Bezirksturnier]
< 2) 19.12.2026 09:44  FC Kirchhausen - ASV Heilbronn 1  [E-Junioren | Hallen-Bezirksturnier]
< 3) 19.12.2026 10:17  TSV Heinsheim - ASV Heilbronn 1  [E-Junioren | Hallen-Bezirksturnier]
< 4) 19.12.2026 10:39  ASV Heilbronn 1 - TG Offenau 1  [E-Junioren | Hallen-Bezirksturnier]
< 5) 20.12.2026 11:31  ASV Heilbronn 3 - SGM Dahenfeld / Oedheim III  [D-Junioren | Hallen-Bezirksturnier]
! exit 0
```

### Vergangene Spiele einer Mannschaft mit Ergebnissen

Die Mannschaft wird per menschlichem Namen aus der Mannschaftsliste gewählt
(`--mannschaft "Herren"`). Mit `--vergangene` erscheinen vergangene Spiele samt
dekodiertem Ergebnis (z. B. `2:2`).

```ux-session
$ fussball spiele "ASV Heilbronn" --mannschaft "Herren" --vergangene --limit 3
< Vergangene Spiele von ASV Heilbronn (Herren):
< 1) 29.11.2026 12:30  ASV Heilbronn - NK Croatia Heilbronn  2:2  [Kreisliga B]
< 2) 21.11.2026 14:30  FC Kirchhausen - ASV Heilbronn  2:3  [Kreisliga B]
< 3) 15.11.2026 12:30  ASV Heilbronn - SGM MassenbachHausen / SV Schluchtern II  8:0  [Kreisliga B]
! exit 0
```

### Aktuelle Ligatabelle einer Mannschaft

Der Verein wird per Name übergeben. Ohne `--mannschaft` wird die 1. Herren-
Mannschaft bzw. die erste Mannschaft mit Tabelle gewählt; hier die Herren von
Aramäer Heilbronn. Die Tabelle erscheint als lesbare Terminal-Tabelle.

```ux-session
$ fussball tabelle "Aramäer Heilbronn"
< Tabelle für Aramäer Heilbronn (Herren):
< Pl. | Mannschaft | Sp. | G | U | V | Tore | Diff. | Pkt.
< 1. Aramäer Heilbronn | 15 | 12 | 0 | 3 | 65:21 | +44 | 36
< 2. SGM Krumme Ebene am Neckar | 15 | 10 | 3 | 2 | 37:22 | +15 | 33
< 3. TSV Botenheim | 15 | 9 | 2 | 4 | 44:38 | +6 | 29
! exit 0
```

## Lesende Routen

Alle Routen, die die Sitzungen gegen den Fake-Server brauchen. `path` wird ohne
Querystring exakt verglichen; die Antworten sind gekürzte echte Live-Antworten
von fussball.de (Fixtures unter `tests/fixtures/ux/`). Es gibt keine
schreibenden Aktionen und kein Login.

```ux-routes
[{"method":"GET","path":"/suche/-/text/Heilbronn","response":"tests/fixtures/ux/suche_heilbronn.html","status":200,"content_type":"text/html; charset=utf-8"},
 {"method":"GET","path":"/suche/-/text/ASV%20Heilbronn","response":"tests/fixtures/ux/suche_asv_heilbronn.html","status":200,"content_type":"text/html; charset=utf-8"},
 {"method":"GET","path":"/suche/-/text/Aram%C3%A4er%20Heilbronn","response":"tests/fixtures/ux/suche_aramaer_heilbronn.html","status":200,"content_type":"text/html; charset=utf-8"},
 {"method":"GET","path":"/verein/asv-heilbronn-wuerttemberg/-/id/\u0030\u0030ES8GNAUG0000BKVV0AG08LVUPGND5I","response":"tests/fixtures/ux/verein_asv.html","status":200,"content_type":"text/html; charset=utf-8"},
 {"method":"GET","path":"/verein/aramaeer-heilbronn-wuerttemberg/-/id/00K479PRAS000000VTVG0001VTILPTLE","response":"tests/fixtures/ux/verein_aram.html","status":200,"content_type":"text/html; charset=utf-8"},
 {"method":"GET","path":"/ajax.club.teams/-/action/search/id/\u0030\u0030ES8GNAUG0000BKVV0AG08LVUPGND5I","response":"tests/fixtures/ux/mannschaften_asv.html","status":200,"content_type":"text/html; charset=utf-8"},
 {"method":"GET","path":"/ajax.club.teams/-/action/search/id/00K479PRAS000000VTVG0001VTILPTLE","response":"tests/fixtures/ux/mannschaften_aram.html","status":200,"content_type":"text/html; charset=utf-8"},
 {"method":"GET","path":"/ajax.club.next.games/-/id/\u0030\u0030ES8GNAUG0000BKVV0AG08LVUPGND5I/mode/PAGE","response":"tests/fixtures/ux/spiele_asv_kommend.html","status":200,"content_type":"text/html; charset=utf-8"},
 {"method":"GET","path":"/ajax.club.prev.games/-/id/\u0030\u0030ES8GNAUG0000BKVV0AG08LVUPGND5I/mode/PAGE","response":"tests/fixtures/ux/spiele_asv_vergangen.html","status":200,"content_type":"text/html; charset=utf-8"},
 {"method":"GET","path":"/ajax.team.next.games/-/mode/PAGE/team-id/011MIA89E8000000VTVG0001VTR8C1K7","response":"tests/fixtures/ux/spiele_asv_herren_kommend.html","status":200,"content_type":"text/html; charset=utf-8"},
 {"method":"GET","path":"/ajax.team.prev.games/-/mode/PAGE/team-id/011MIA89E8000000VTVG0001VTR8C1K7","response":"tests/fixtures/ux/spiele_asv_herren_vergangen.html","status":200,"content_type":"text/html; charset=utf-8"},
 {"method":"GET","path":"/mannschaft/asv-heilbronn-asv-heilbronn-wuerttemberg/-/saison/2627/team-id/011MIA89E8000000VTVG0001VTR8C1K7","response":"tests/fixtures/ux/mannschaft_asv_herren.html","status":200,"content_type":"text/html; charset=utf-8"},
 {"method":"GET","path":"/mannschaft/aramaeer-heilbronn-aramaeer-heilbronn-wuerttemberg/-/saison/2627/team-id/011MIET0MO000000VTVG0001VTR8C1K7","response":"tests/fixtures/ux/mannschaft_aram_herren.html","status":200,"content_type":"text/html; charset=utf-8"},
 {"method":"GET","path":"/ajax.team.table/-/saison/2627/staffel/031990GCKK000006VS5489BUVV628VP4-G/team-id/011MIET0MO000000VTVG0001VTR8C1K7","response":"tests/fixtures/ux/tabelle_aram.html","status":200,"content_type":"text/html; charset=utf-8"},
 {"method":"GET","path":"/export.fontface/-/format/ttf/id/4kl5xxrp/type/font","response":"tests/fixtures/ux/font_4kl5xxrp.ttf","status":200,"content_type":"font/ttf"},
 {"method":"GET","path":"/export.fontface/-/format/ttf/id/dmavvrn3/type/font","response":"tests/fixtures/ux/font_dmavvrn3.ttf","status":200,"content_type":"font/ttf"},
 {"method":"GET","path":"/export.fontface/-/format/ttf/id/tol40qvj/type/font","response":"tests/fixtures/ux/font_tol40qvj.ttf","status":200,"content_type":"font/ttf"},
 {"method":"GET","path":"/export.fontface/-/format/ttf/id/0osfvfac/type/font","response":"tests/fixtures/ux/font_0osfvfac.ttf","status":200,"content_type":"font/ttf"}]
```

## Schreibende Aktionen

`fussball` ist vollständig read-only (kein Login, kein `ux-formsteps`).
