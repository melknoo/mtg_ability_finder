# Ability Finder

Leichtgewichtige Android-App, die zu einer Magic-the-Gathering-Fähigkeit den
Erinnerungstext (den Text „in Klammern") anzeigt — auf Englisch **und** Deutsch.
Suche funktioniert in beiden Sprachen; die Daten liegen offline in der App.

## Projektüberblick

- `app/src/main/java/com/abilityfinder/app/` — App-Code (eine Activity,
  RecyclerView-Suche, EN/DE-Umschalter).
- `app/src/main/assets/abilities.json` — die Datenbasis (Keyword-Fähigkeiten,
  Keyword-Aktionen, Ability Words; jeweils EN/DE-Name + Erinnerungstext).
- `tools/generate_abilities.py` — erzeugt die JSON aus Scryfall (Build-Zeit).
- `tools/publish.sh` — neue Daten generieren + veröffentlichen (siehe unten).

## APK bauen

```bash
./gradlew assembleRelease
# Ergebnis: app/build/outputs/apk/release/app-release.apk
```

Für Google Play wird ein App Bundle hochgeladen:

```bash
./gradlew bundleRelease
# Ergebnis: app/build/outputs/bundle/release/app-release.aab
```

Vor jedem Play-Upload `versionCode` in `app/build.gradle.kts` erhöhen.

> **Keystore:** Signiert wird mit `app/release.keystore` (Passwort
> `abilityfinder`). Diese Datei ist absichtlich **nicht** im Git (sonst könnte
> jeder gefälschte Updates signieren). Lege eine Sicherungskopie an — ohne sie
> kannst du keine kompatiblen Updates mehr bauen.

## Neue Sets / neue Keywords

Die installierte App lädt beim Start automatisch die neueste
`abilities.json` von einer festen URL (`AbilityRepository.REMOTE_URL`) und
nutzt sie ab dann. Offline bleibt die zuletzt geladene Version aktiv.

Wenn ein neues Set neue Fähigkeiten bringt:

```bash
./tools/publish.sh
```

Das Skript generiert die Daten neu aus Scryfall, committet die geänderte
`abilities.json` und pusht sie. **Kein App-Neubau, keine Neuinstallation nötig.**

Für brandneue Mechaniken kannst du in `tools/generate_abilities.py` einen
deutschen Namen/Alias (`DE_NAMES`) oder einen geprüften Text (`OVERRIDES`)
ergänzen, falls Scryfall noch nichts Brauchbares liefert.
