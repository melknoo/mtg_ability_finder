# Release-Stand (Google Play)

Stand: 15.12.2026

## Erledigt

- **Android 16 / API 36:** `targetSdk`/`compileSdk` 36, `versionCode` 3,
  `versionName` 1.1. Edge-to-Edge-Insets-Fix in `MainActivity`.
  Behebt den Play-Richtlinienverstoß „App muss auf Android 16 (API-Level 36)
  ausgerichtet sein“.
- **Neuer Upload-Key:** Der alte ist verloren gegangen. Der Upload-Key-Reset ist
  in der Play Console beantragt und angenommen. **Der neue Key gilt ab
  17.12.2026, 15:26 Uhr.** Vorher lehnt Play neue Uploads ab.
- **Builds von jedem PC:** GitHub-Actions-Workflow „Release AAB“ baut ein
  signiertes AAB. Lokale Builds finden den Key in `~/.android-keys/abilityfinder/`
  (siehe README → „Release bauen“).

## Nächste Schritte (ab 17.12.2026, 15:26)

1. AAB besorgen:
   - GitHub → Actions → **Release AAB** → Run workflow → Artefakt
     `app-release-aab` herunterladen, **oder**
   - lokal `./gradlew bundleRelease` (nur, wo der Key-Ordner liegt).
2. Play Console → MTG Ability Finder → **Testen → Geschlossener Test** →
   „Neuen Release erstellen“ → AAB hochladen.
3. Release-Notes, z. B. DE: „Unterstützung für Android 16, Layout-Verbesserungen“,
   EN: „Android 16 support, layout improvements“.
4. Release prüfen → **Zur Überprüfung senden**.
5. Unter **Richtlinienstatus** prüfen, ob der API-36-Verstoß verschwunden ist.
   Falls weitere Tracks aktiv sind (z. B. interner Test), dort ebenfalls
   versionCode 3 ausrollen.

## Danach

- **Produktionszugriff** wurde am 10.12.2026 beantragt (Prüfung bis ca. 7 Tage).
  Nach der Freigabe-Mail den Release mit versionCode 3 in die Produktion
  übernehmen.
- **Händlerstatus** muss bis Februar 2027 in der Play Console angegeben werden.
- Vor jedem weiteren Upload `versionCode` in `app/build.gradle.kts` erhöhen.

## Wichtig

GitHub-Secrets lassen sich nicht wieder auslesen. Das einzige Original des
Upload-Keys ist der Ordner `~/.android-keys/abilityfinder/` auf dem PC, auf dem
er erzeugt wurde. **Unbedingt in einem Passwortmanager o. ä. sichern.**
