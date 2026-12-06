"""Fetch album cover URLs for every song that makes a monthly top 5.

Scoring matches the Tableau viz: each week a song earns 101 - rank points,
summed per (year, month). The top 5 songs per month are kept (plus any tie
for 5th place), then de-duplicated, so each song is looked up only once.

Covers come from the iTunes Search API (free, no key). Results are appended
to covers.csv as they arrive, so the script can be stopped and restarted.

Run:  python fetch_covers.py           fetch songs not yet in covers.csv
      python fetch_covers.py --retry   re-fetch blank or mismatched rows
"""

import csv
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

DATA = Path("hot-100-current.csv")
OUT = Path("covers.csv")
FIELDS = ["song", "title", "performer", "cover_url", "matched_title", "matched_artist"]
DELAY = 3.1  # seconds between requests (iTunes allows roughly 20 per minute)


def parse_date(s):
    m, d, y = [int(x) for x in s.split("/")]
    y = 1900 + y if y > 50 else 2000 + y
    return (y, m, d)


# Billboard spellings that normalising alone cannot turn into the iTunes name.
ALIASES = {
    "4 seasons": "four seasons",
    "awb": "average white band",
    "lady antebellum": "lady a",
    "john ono lennon": "john lennon",
    "? (question mark)": "question mark",
    "jr. walker": "junior walker",
    "98 degrees": "98°",
    "machine gun kelly": "mgk",
    "clarence henry": "clarence frogman henry",
    "chairman of the board": "chairmen of the board",
    "vikki carr": "vicki carr",
    "terence trent d'arby": "sananda maitreya",
    'missy "misdemeanor" elliott': "missy elliott",
}

# Words and symbols that separate the lead artist from everyone else.
SEPARATORS = re.compile(
    r"\s+(?:featuring|feat\.?|with|and|x|duet with|a duet with|starring)\s+"
    r"|\s*[&+/,:(]\s*",
    re.IGNORECASE,
)


def norm(text):
    """Lowercase, strip accents, punctuation, 'the' and 'and': 'The B-52s' -> 'b52s'."""
    text = unicodedata.normalize("NFKD", text.lower().replace("$", "s"))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"[^a-z0-9 ]", "", text.replace("&", " "))
    words = [w for w in text.split() if w not in ("the", "and")]
    return "".join(words)


def apply_aliases(performer):
    name = performer.lower()
    for old, new in ALIASES.items():
        name = name.replace(old, new)
    return name


def lead_artist(performer):
    """'Elvis Presley With The Jordanaires' -> 'elvis presley'."""
    name = apply_aliases(performer)
    parts = [p.strip() for p in SEPARATORS.split(name) if p.strip()]
    return parts[0] if parts else name


def artist_matches(performer, itunes_artist):
    """True if the lead artist (or whole credit) and the iTunes artist overlap."""
    found = norm(itunes_artist)
    for wanted in (norm(lead_artist(performer)), norm(apply_aliases(performer))):
        if len(wanted) >= 2 and len(found) >= 2 and (wanted in found or found in wanted):
            return True
    return False


def title_keys(title):
    """Normalised forms a title may match under: whole, without brackets,
    the bracketed part alone, and each side of an 'A/B' double single."""
    no_brackets = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", title)
    forms = [title, no_brackets]
    forms += re.findall(r"\(([^)]*)\)", title)
    forms += no_brackets.split("/")
    return {k for k in (norm(f) for f in forms) if k}


def title_matches(title, itunes_title):
    found = {norm(itunes_title), norm(re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", itunes_title))}
    for k in title_keys(title):
        for f in found - {""}:
            if k == f:
                return True
            # Prefix matches only for longer titles: 'No' must not match 'No Excuses'.
            if min(len(k), len(f)) >= 3 and (f.startswith(k) or k.startswith(f)):
                return True
    return False


def top5_songs(path):
    """Return the set of (title, performer) that are top 5 in any month."""
    points = {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            y, m, _ = parse_date(r["chart_week"])
            key = ((y, m), (r["title"], r["performer"]))
            points[key] = points.get(key, 0) + 101 - int(r["current_week"])

    by_month = {}
    for (ym, song), p in points.items():
        by_month.setdefault(ym, []).append((p, song))

    songs = set()
    for entries in by_month.values():
        entries.sort(reverse=True)
        cutoff = entries[min(4, len(entries) - 1)][0]  # 5th place score
        songs |= {song for p, song in entries if p >= cutoff}
    return songs


def itunes_results(term):
    """Run one iTunes search. Returns a list of results (empty on failure)."""
    query = urllib.parse.urlencode({"term": term, "entity": "song", "limit": 25})
    req = urllib.request.Request(
        f"https://itunes.apple.com/search?{query}",
        headers={"User-Agent": "hot100-cover-fetcher/1.0"},
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.load(resp).get("results", [])
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):  # rate limited: wait, then retry
                print(f"    rate limited, waiting 60s (attempt {attempt + 1}/3)")
                time.sleep(60)
            else:
                raise
        except urllib.error.URLError:
            time.sleep(10)
    return []


def search_itunes(title, performer):
    """Return (cover_url, matched_title, matched_artist), or blanks if no match."""
    artist = lead_artist(performer)
    plain_title = re.sub(r"\([^)]*\)", " ", title).split("/")[0].strip() or title
    plain_title = re.sub(r"\s+(?:part|pt\.?)\s+\w+$", "", plain_title, flags=re.IGNORECASE)
    terms = [f"{title} {artist}"]
    if plain_title != title:
        terms.append(f"{plain_title} {artist}")  # e.g. drop '(From "Cocktail")', 'Part 1'

    # Both the artist and the title must match.
    # Better a blank cover than the wrong one.
    for n, term in enumerate(terms):
        if n:
            time.sleep(DELAY)
        for x in itunes_results(term):
            if artist_matches(performer, x.get("artistName", "")) and title_matches(
                title, x.get("trackName", "")
            ):
                url = x.get("artworkUrl100", "").replace("100x100bb", "600x600bb")
                return (url, x.get("trackName", ""), x.get("artistName", ""))
    return ("", "", "")


def retry():
    """Re-fetch rows with no cover, or whose matched title looks wrong.

    A row is only replaced when the new search finds a match, so a cover
    that was right all along is never lost.
    """
    with open(OUT, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    todo = [
        r for r in rows
        if not r["cover_url"] or not title_matches(r["title"], r["matched_title"])
    ]
    print(f"{len(todo):,} of {len(rows):,} rows to retry\n")

    still = []
    for i, r in enumerate(todo, start=1):
        url, m_title, m_artist = search_itunes(r["title"], r["performer"])
        if url:
            r.update(cover_url=url, matched_title=m_title, matched_artist=m_artist)
            with open(OUT, "w", newline="", encoding="utf-8") as f:  # save progress
                writer = csv.DictWriter(f, fieldnames=FIELDS)
                writer.writeheader()
                writer.writerows(rows)
        else:
            still.append(r)
        print(f"[{i:>4}/{len(todo)}] {'ok' if url else 'NO MATCH':<8} {r['song']}")
        time.sleep(DELAY)

    print(f"\n{len(still)} rows still need a look:")
    for r in still:
        kept = f"kept: {r['matched_title']} — {r['matched_artist']}" if r["cover_url"] else "blank"
        print(f"  {r['song']}  ({kept})")


def main():
    songs = sorted(top5_songs(DATA))
    print(f"{len(songs):,} songs make a monthly top 5")

    done = set()
    if OUT.exists():
        with open(OUT, newline="", encoding="utf-8") as f:
            done = {(r["title"], r["performer"]) for r in csv.DictReader(f)}
        print(f"{len(done):,} already in {OUT}, skipping those")

    todo = [s for s in songs if s not in done]
    minutes = len(todo) * DELAY / 60
    print(f"{len(todo):,} to fetch, about {minutes:.0f} minutes\n")

    new_file = not OUT.exists()
    with open(OUT, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()

        missing = 0
        for i, (title, performer) in enumerate(todo, start=1):
            url, m_title, m_artist = search_itunes(title, performer)
            writer.writerow({
                "song": f"{title} — {performer}",  # same label as hot100_tableau.csv
                "title": title,
                "performer": performer,
                "cover_url": url,
                "matched_title": m_title,
                "matched_artist": m_artist,
            })
            f.flush()  # save each row now, so a crash loses nothing

            status = "ok" if url else "NO MATCH"
            missing += not url
            print(f"[{i:>4}/{len(todo)}] {status:<8} {title} — {performer}")
            time.sleep(DELAY)

    print(f"\nDone. {missing} songs had no match this run (blank cover_url in {OUT}).")
    print("To retry those, run: python fetch_covers.py --retry")


if __name__ == "__main__":
    retry() if "--retry" in sys.argv else main()
