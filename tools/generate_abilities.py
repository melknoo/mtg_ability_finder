#!/usr/bin/env python3
"""
Generate app/src/main/assets/abilities.json from Scryfall (build-time only).

The shipped Android app reads the produced JSON offline. This script needs
internet access. If Scryfall cannot be reached, it falls back to the curated
SEED list below so the app still has data.

Usage: python3 tools/generate_abilities.py
"""

import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

API = "https://api.scryfall.com"
HEADERS = {"User-Agent": "AbilityFinder/1.0", "Accept": "application/json"}
PAUSE = 0.08  # respect Scryfall rate limit (~10 req/s)

OUT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "app", "src", "main", "assets", "abilities.json",
)

PAREN = re.compile(r"\(([^)]*)\)")

# Curated EN->DE keyword name map + aliases. German keyword names are not in
# the Scryfall catalog, so this provides reliable display names / search terms.
# Reminder texts themselves are pulled from real cards by the script.
DE_NAMES = {
    "Flying": ("Fliegend", ["fly"]),
    "Trample": ("Trampelschaden", ["trample over"]),
    "Deathtouch": ("Todesberührung", []),
    "Lifelink": ("Lebensverknüpfung", []),
    "Vigilance": ("Wachsamkeit", []),
    "Haste": ("Eile", []),
    "Reach": ("Reichweite", []),
    "Defender": ("Verteidiger", []),
    "First strike": ("Erstschlag", []),
    "Double strike": ("Doppelschlag", []),
    "Menace": ("Bedrohlich", []),
    "Hexproof": ("Fluchsicher", []),
    "Ward": ("Schutz", []),
    "Flash": ("Aufblitzen", []),
    "Indestructible": ("Unzerstörbar", []),
    "Protection": ("Schutz vor", []),
    "Prowess": ("Tatkraft", []),
    "Scry": ("Hellsicht", []),
    "Explore": ("Erkunden", []),
    "Fight": ("Kämpfen", []),
    "Surveil": ("Überwachen", []),
    "Waterbend": ("Wasserbändigen", []),
    "Firebend": ("Feuerbändigen", []),
    "Earthbend": ("Erdbändigen", []),
    "Airbend": ("Luftbändigen", []),
}

# Minimal offline fallback used only when Scryfall is unreachable.
SEED = [
    {"type": "ability", "name_en": "Flying", "name_de": "Fliegend",
     "reminder_en": "This creature can't be blocked except by creatures with flying or reach.",
     "reminder_de": "Diese Kreatur kann nur von Kreaturen mit Flugfähigkeit oder Reichweite geblockt werden.",
     "aliases": ["fly"]},
    {"type": "ability", "name_en": "Trample", "name_de": "Trampelschaden",
     "reminder_en": "This creature can deal excess combat damage to the player or planeswalker it's attacking.",
     "reminder_de": "Diese Kreatur kann überschüssigen Kampfschaden dem angegriffenen Spieler oder Planeswalker zufügen.",
     "aliases": []},
    {"type": "ability", "name_en": "Deathtouch", "name_de": "Todesberührung",
     "reminder_en": "Any amount of damage this deals to a creature is enough to destroy it.",
     "reminder_de": "Jeglicher Schaden, den dies einer Kreatur zufügt, reicht aus, um sie zu zerstören.",
     "aliases": []},
    {"type": "ability", "name_en": "Lifelink", "name_de": "Lebensverknüpfung",
     "reminder_en": "Damage dealt by this creature also causes you to gain that much life.",
     "reminder_de": "Schaden, der von dieser Kreatur zugefügt wird, bewirkt auch, dass du so viele Lebenspunkte dazubekommst.",
     "aliases": []},
    {"type": "ability", "name_en": "Vigilance", "name_de": "Wachsamkeit",
     "reminder_en": "Attacking doesn't cause this creature to tap.",
     "reminder_de": "Das Angreifen führt nicht dazu, dass diese Kreatur getappt wird.",
     "aliases": []},
    {"type": "ability", "name_en": "Haste", "name_de": "Eile",
     "reminder_en": "This creature can attack and tap as soon as it comes under your control.",
     "reminder_de": "Diese Kreatur kann angreifen und tappen, sobald sie unter deine Kontrolle kommt.",
     "aliases": []},
    {"type": "action", "name_en": "Scry", "name_de": "Hellsicht",
     "reminder_en": "Look at the top card of your library. You may put that card on the bottom of your library.",
     "reminder_de": "Schau dir die oberste Karte deiner Bibliothek an. Du darfst diese Karte unter deine Bibliothek legen.",
     "aliases": []},
]

# Curated, verified reminder texts for flagship keywords. German evergreen
# reminders are sparse/inconsistent on Scryfall, so these override the scraped
# values to guarantee correct text for the keywords people search most.
OVERRIDES = {e["name_en"]: e for e in SEED}


def fetch(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def catalog(name):
    return fetch(f"{API}/catalog/{name}").get("data", [])


def search_cards(query, multilingual=False, dir="asc"):
    # unique=prints so we can scan individual printings: reminder text lives in
    # each printing's printed_text, not in the reminder-stripped oracle_text.
    q = urllib.parse.quote(query)
    url = f"{API}/cards/search?q={q}&order=released&dir={dir}&unique=prints"
    if multilingual:
        url += "&include_multilingual=true"
    try:
        return fetch(url).get("data", [])
    except Exception:
        return []


def parentheticals(text):
    """Return list of (preceding_chunk, reminder) for each parenthetical."""
    out = []
    last = 0
    for m in PAREN.finditer(text or ""):
        chunk = text[last:m.start()]
        # last non-empty piece before the parenthesis (handles "Scry 1. (…)")
        pieces = [p.strip() for p in re.split(r"[\n,;.:]", chunk) if p.strip()]
        piece = pieces[-1] if pieces else ""
        out.append((piece, m.group(1).strip()))
        last = m.end()
    return out


def reminder_for(card_text, name):
    """Reminder for `name` in card_text; returns (reminder, ordinal_index).

    Strict: the text right before the parenthesis must be the keyword itself
    (optionally followed by a cost/number, e.g. "Ward {2}", "Scry 2").
    """
    parens = parentheticals(card_text)
    nl = name.lower()
    for i, (chunk, rem) in enumerate(parens):
        cl = chunk.lower()
        tokens = cl.split()
        if not tokens:
            continue
        # exact, keyword + cost/number, or keyword as first/last word
        # (incl. verb forms like "it explores" / "Scry 1.")
        if cl == nl or cl.startswith(nl + " ") or nl in tokens or \
                (len(nl) >= 4 and (tokens[0].startswith(nl) or tokens[-1].startswith(nl))):
            return rem, i
    return "", -1


def german_text(card):
    """Fetch the German printed_text for the exact same printing, if any."""
    set_code = card.get("set")
    cn = card.get("collector_number")
    if not set_code or not cn:
        return None
    try:
        time.sleep(PAUSE)
        de = fetch(f"{API}/cards/{set_code}/{urllib.parse.quote(str(cn))}/de")
        return de.get("printed_text", "")
    except Exception:
        return None


def build(kind, names, query_template):
    results = []
    for name in names:
        time.sleep(PAUSE)
        # Scan printings until one printed the reminder text (printed_text).
        rem_en, ordinal, picked = "", -1, None
        for card in search_cards(query_template.format(name=name))[:90]:
            text = card.get("printed_text") or card.get("oracle_text", "")
            r, o = reminder_for(text, name)
            if r:
                rem_en, ordinal, picked = r, o, card
                break

        rem_de = ""
        name_de = DE_NAMES.get(name, ("", []))[0]
        if picked is not None and ordinal >= 0:
            # 1) German text of the exact same printing, aligned by ordinal.
            de_text = german_text(picked)
            de_parens = parentheticals(de_text) if de_text else []
            if ordinal < len(de_parens):
                chunk, rem_de = de_parens[ordinal]
                if not name_de and chunk:
                    name_de = chunk
            # 2) Fallback: if we know the German keyword name, search German
            #    printings and match it by name (more reliable than ordinal).
            if not rem_de and name_de and name_de != name:
                for d in ("desc", "asc"):
                    for card in search_cards(query_template.format(name=name) + " lang:de",
                                             multilingual=True, dir=d)[:90]:
                        r, _ = reminder_for(card.get("printed_text", ""), name_de)
                        if r:
                            rem_de = r
                            break
                    if rem_de:
                        break

        if not name_de:
            name_de = name
        aliases = DE_NAMES.get(name, ("", []))[1]

        ov = OVERRIDES.get(name)
        if ov:
            name_de = ov["name_de"]
            rem_en = ov["reminder_en"]
            rem_de = ov["reminder_de"]

        results.append({
            "type": kind,
            "name_en": name,
            "name_de": name_de,
            "reminder_en": rem_en,
            "reminder_de": rem_de,
            "aliases": aliases,
        })
        print(f"  {kind:12} {name:22} EN={'y' if rem_en else '-'} DE={'y' if rem_de else '-'}",
              file=sys.stderr)
    return results


def main():
    try:
        abilities = catalog("keyword-abilities")
        actions = catalog("keyword-actions")
        words = catalog("ability-words")
    except Exception as e:
        print(f"Scryfall unreachable ({e}); writing SEED fallback.", file=sys.stderr)
        write(SEED)
        return

    # Make sure curated extras (e.g. brand-new mechanics) are present.
    for extra in DE_NAMES:
        if extra not in abilities and extra not in actions and extra not in words:
            abilities.append(extra)

    data = []
    data += build("ability", sorted(set(abilities)), 'keyword:"{name}"')
    data += build("action", sorted(set(actions)), 'oracle:"{name}"')
    data += build("ability_word", sorted(set(words)), 'oracle:"{name}"')

    # Keep only entries that have at least a name; prefer those with reminders first.
    data.sort(key=lambda d: d["name_en"].lower())
    write(data)


def write(data):
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    with_rem = sum(1 for d in data if d["reminder_en"] or d["reminder_de"])
    print(f"Wrote {len(data)} entries ({with_rem} with reminder text) -> {OUT}",
          file=sys.stderr)


if __name__ == "__main__":
    main()
