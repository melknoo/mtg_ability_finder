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

## Release bauen

Aktueller Stand und nächste Schritte für Google Play: [RELEASE.md](RELEASE.md).

Vor jedem Play-Upload `versionCode` in `app/build.gradle.kts` erhöhen.

### Variante A: GitHub Actions (von jedem PC aus)

GitHub → **Actions** → **Release AAB** → **Run workflow** (oder einen Tag wie
`v1.2` pushen). Nach dem Lauf das Artefakt `app-release-aab` herunterladen und
in der Play Console hochladen. Den Upload-Key holt sich der Workflow aus den
Repository-Secrets `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD` und
`ANDROID_KEY_PASSWORD` (Alias `upload`).

### Variante B: lokal

```bash
./gradlew bundleRelease      # Play: app/build/outputs/bundle/release/app-release.aab
./gradlew assembleRelease    # APK:  app/build/outputs/apk/release/app-release.apk
```

Gradle findet den Upload-Key automatisch unter
`~/.android-keys/abilityfinder/` (`upload.jks` + `keystore.properties`, Vorlage:
`keystore.properties.example`). Auf einem weiteren PC einfach diesen Ordner an
dieselbe Stelle kopieren. Alternativ gehen `keystore.properties` im Projekt-Root
oder die Umgebungsvariablen `ANDROID_KEYSTORE_PATH` / `ANDROID_KEYSTORE_PASSWORD` /
`ANDROID_KEY_ALIAS` / `ANDROID_KEY_PASSWORD`.

> **Upload-Key sichern!** Der Ordner `~/.android-keys/abilityfinder/` gehört in
> einen Passwortmanager o. ä. Er ist absichtlich **nicht** im Git (sonst könnte
> jeder Updates signieren). Geht er verloren, hilft nur ein Upload-Key-Reset in
> der Play Console (App-Signatur → „Zurücksetzung anfordern“).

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
