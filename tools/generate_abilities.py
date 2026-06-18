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
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.scryfall.com"
HEADERS = {"User-Agent": "AbilityFinder/1.0", "Accept": "application/json"}
PAUSE = 0.1  # respect Scryfall rate limit (max 10 req/s)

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


def fetch(url, tries=4):
    """GET + parse JSON, retrying on HTTP 429 so a transient rate-limit doesn't
    silently zero out results (search_cards swallows errors to [])."""
    req = urllib.request.Request(url, headers=HEADERS)
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < tries - 1:
                wait = int((e.headers.get("Retry-After") or "5")) + 1
                print(f"  rate-limited; waiting {wait}s", file=sys.stderr)
                time.sleep(wait)
                continue
            raise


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


def card_texts(card, printed=True):
    """Yield every candidate text body of a card in a stable order.

    Top-level first, then each entry in card_faces (split/transform/DFC/modal
    cards leave the top-level text empty and put the real text on the faces).
    `printed=True` prefers printed_text (language-localized, includes reminder
    text) and falls back to oracle_text per body.
    """
    def pick(d):
        if printed:
            return d.get("printed_text") or d.get("oracle_text", "")
        return d.get("oracle_text") or d.get("printed_text", "")

    yield pick(card)
    for face in card.get("card_faces") or []:
        yield pick(face)


def _norm(s):
    """Normalize text for token matching: drop {mana} braces and turn all
    punctuation (dashes, periods, apostrophes, …) into spaces so keyword + cost
    forms tokenize cleanly. "Escape—{4}{B}{B}" -> "escape", "dungeon." ->
    "dungeon". Applied to both keyword and card text, so they stay consistent.
    Word chars (incl. German umlauts) and digits are kept."""
    s = re.sub(r"\{[^}]*\}", " ", s)   # strip mana-cost symbols
    s = re.sub(r"[^\w\s]", " ", s)     # punctuation/dashes -> space
    return s.lower()


def parentheticals(text):
    """Return list of (chunk, reminder) for each parenthetical.

    `chunk` is the raw text preceding the parenthesis (back to the previous one).
    Matching scopes to the chunk's last line, since MTG prints each ability on
    its own line and a reminder belongs to the ability on that same line.
    """
    out = []
    last = 0
    for m in PAREN.finditer(text or ""):
        out.append((text[last:m.start()], m.group(1).strip()))
        last = m.end()
    return out


def reminder_for(card_text, name):
    """Reminder for `name` in card_text; returns (reminder, ordinal_index).

    Scopes to the line immediately preceding the parenthesis (each MTG ability
    is on its own line). Matches when the keyword leads that line (cost forms
    like "Escape—{4}{B}{B}, ..." / "Boast — ..."), or — for single-word keywords
    — appears in / ends that line (preserves "Scry 1.", verb forms like "it
    explores"). Line-scoping prevents matching a paren that belongs to a
    different ability further down the card.
    """
    parens = parentheticals(card_text)
    nl_tokens = _norm(name).split()
    n = len(nl_tokens)
    if n == 0:
        return "", -1
    for i, (chunk, rem) in enumerate(parens):
        line = chunk.rsplit("\n", 1)[-1]  # same line as the parenthesis
        toks = _norm(line).split()
        if not toks:
            continue
        # (A) keyword leads the line -> keyword-ability form
        if toks[:n] == nl_tokens:
            return rem, i
        # (B) keyword phrase appears as a contiguous run of tokens in the line
        #     (e.g. "...you may collect evidence 6. (reminder)"). Multi-word
        #     phrases are specific; single words need length to avoid matching
        #     short common words.
        if (n >= 2 or len(nl_tokens[0]) >= 4) and \
                any(toks[j:j + n] == nl_tokens for j in range(len(toks) - n + 1)):
            return rem, i
        # (C) single-word verb form: last word starts with the keyword
        if n == 1 and len(nl_tokens[0]) >= 4 and toks[-1].startswith(nl_tokens[0]):
            return rem, i
    return "", -1


def reminder_for_card(card, name, printed=True):
    """Scan all bodies (top-level + faces) in stable order.

    Returns (reminder, body_index, paren_index) so EN and DE printings can be
    aligned by the same composite ordinal.
    """
    for bi, text in enumerate(card_texts(card, printed)):
        r, pi = reminder_for(text, name)
        if r:
            return r, bi, pi
    return "", -1, -1


# An ability-word line: "<label> — <rules text>" (em/en dash with optional spaces).
DASH_LINE = re.compile(r"^\s*.+?\s*[—–]\s*(.+)$")


def ability_word_en(card, name):
    """Extract an ability word's rules text from a card: "Landfall — <text>".

    Ability words have no parenthetical reminder; the explanation is the text
    after the italic label. Requires the label at the start of a line followed
    by a dash so substrings don't match (e.g. "Coven" must not hit "Covenant").
    Returns (text, body_index, dash_ordinal) where dash_ordinal is the index of
    this line among dash-lines in that body (used to align the German printing).
    """
    pat = re.compile(rf"^\s*{re.escape(name)}\s*[—–]\s*(.+)$", re.I)
    for bi, text in enumerate(card_texts(card)):
        do = -1
        for line in (text or "").split("\n"):
            if DASH_LINE.match(line):
                do += 1
                m = pat.match(line)
                if m:
                    return m.group(1).strip(), bi, do
    return "", -1, -1


def ability_word_de(de_bodies, body_index, dash_ordinal):
    """German rules text for an ability word, aligned to the EN extraction.

    The German label is unknown, so pick the dash-line at the same ordinal in
    the same body (falling back to the first dash-line). Returns "" if none.
    """
    if not de_bodies or not (0 <= body_index < len(de_bodies)):
        return ""
    found = []
    for line in (de_bodies[body_index] or "").split("\n"):
        m = DASH_LINE.match(line)
        if m:
            found.append(m.group(1).strip())
    if not found:
        return ""
    if 0 <= dash_ordinal < len(found):
        return found[dash_ordinal]
    return found[0]


def ability_word_de_search(name, query_template):
    """Fallback German rules text for an ability word from any recent German
    printing. Used when the EN-picked card has no labeled German printing
    (e.g. it's an old or promo-only card). Takes the first dash-line found.
    """
    for card in search_cards(query_template.format(name=name) + " lang:de",
                             multilingual=True, dir="desc")[:60]:
        for line in (card.get("printed_text", "") or "").split("\n"):
            m = DASH_LINE.match(line)
            if m:
                return m.group(1).strip()
    return ""


def german_bodies(card):
    """German text bodies for the same printing, in card_texts() order.

    Returns [top-level, face0, face1, ...] so a composite (body_index,
    paren_index) maps 1:1 between the EN card and its /de printing. None on
    failure (missing set/collector number or fetch error).
    """
    set_code = card.get("set")
    cn = card.get("collector_number")
    if not set_code or not cn:
        return None
    try:
        time.sleep(PAUSE)
        de = fetch(f"{API}/cards/{set_code}/{urllib.parse.quote(str(cn))}/de")
        return list(card_texts(de, printed=True))
    except Exception:
        return None


def build(kind, names, query_template):
    results = []
    for name in names:
        time.sleep(PAUSE)
        rem_en, body_i, paren_i, picked = "", -1, -1, None
        aw_ordinal = -1  # dash-line ordinal (ability words only)

        if kind == "ability_word":
            # No parenthetical reminder exists; extract "Label — <rules text>".
            # Labels only appear on modern templating, so scan recent-first and
            # use ONE card for both languages (so EN/DE describe the same example).
            for card in search_cards(query_template.format(name=name), dir="desc")[:60]:
                t, bi, do = ability_word_en(card, name)
                if t:
                    rem_en, body_i, aw_ordinal, picked = t, bi, do, card
                    break
        else:
            # Scan printings (incl. card faces) until one shows the reminder.
            for card in search_cards(query_template.format(name=name))[:90]:
                r, bi, pi = reminder_for_card(card, name, printed=True)
                if r:
                    rem_en, body_i, paren_i, picked = r, bi, pi, card
                    break

        rem_de = ""
        name_de = DE_NAMES.get(name, ("", []))[0]
        if picked is not None and body_i >= 0:
            de_bodies = german_bodies(picked)
            if kind == "ability_word":
                rem_de = ability_word_de(de_bodies, body_i, aw_ordinal)
                if not rem_de:
                    rem_de = ability_word_de_search(name, query_template)
            else:
                # 1) German text of the same printing, aligned by (body, paren).
                if de_bodies and body_i < len(de_bodies):
                    de_parens = parentheticals(de_bodies[body_i])
                    if 0 <= paren_i < len(de_parens):
                        chunk, rem_de = de_parens[paren_i]
                        if not name_de and chunk:
                            pieces = [p.strip() for p in re.split(r"[\n,;.:]", chunk) if p.strip()]
                            if pieces:
                                name_de = pieces[-1]
                # 2) Fallback: if we know the German keyword name, search German
                #    printings and match it by name (more reliable than ordinal).
                if not rem_de and name_de and name_de != name:
                    for d in ("desc", "asc"):
                        for card in search_cards(query_template.format(name=name) + " lang:de",
                                                 multilingual=True, dir=d)[:90]:
                            r, _bi, _pi = reminder_for_card(card, name_de, printed=True)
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
