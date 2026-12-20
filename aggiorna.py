
import json
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup

API = "https://www.sportintvoggi.it/wp-json/wp/v2"
OUTPUT = Path("docs/palinsesto.json")

HEADERS = {
    "User-Agent": "PalinsestoSportivo/1.0 (personal project)"
}

CHANNELS = [
    "Rai 1", "Rai 2", "Rai 3", "Rai Sport",
    "RaiPlay", "Eurosport 1", "Eurosport 2",
    "Discovery+", "DAZN", "DAZN 1", "DAZN 2",
    "Sky Sport Uno", "Sky Sport Calcio",
    "Sky Sport 4K", "NOW", "VBTV",
    "Sportitalia", "Cielo", "YouTube Lega Volley",
    "Mediaset", "Italia 1"
]

def sport_of(text):
    t = text.lower()

    categories = {
        "Calcio": ["calcio", "serie a", "premier league", "liga"],
        "Tennis": ["tennis", "atp", "wta"],
        "Motori": ["formula 1", "motogp", "superbike"],
        "Basket": ["basket", "nba", "eurolega"],
        "Volley": ["volley", "pallavolo"],
        "Rugby": ["rugby"],
        "Ciclismo": ["ciclismo", "ciclocross"],
        "Sci": ["sci alpino", "sci di fondo", "sci"],
        "Bob": ["bob", "skeleton", "slittino"],
        "Atletica": ["atletica"],
        "Nuoto": ["nuoto", "pallanuoto"]
    }

    for category, words in categories.items():
        if any(word in t for word in words):
            return category

    return "Altri sport"


def get_channels(text):
    found = []

    for channel in CHANNELS:
        if re.search(
            r"(?<!\w)" + re.escape(channel) + r"(?!\w)",
            text,
            re.IGNORECASE
        ):
            found.append(channel)

    return list(dict.fromkeys(found))


def find_article(session, today):
    search_url = API + "/search"

    response = session.get(
        search_url,
        params={
            "search": "Sport in TV oggi",
            "per_page": 20
        },
        timeout=30
    )
    response.raise_for_status()

    results = response.json()

    date_label = today.strftime("%-d %B %Y")
    months = [
        "gennaio", "febbraio", "marzo", "aprile",
        "maggio", "giugno", "luglio", "agosto",
        "settembre", "ottobre", "novembre", "dicembre"
    ]

    date_label = (
        f"{today.day} {months[today.month - 1]} {today.year}"
    )

    candidates = [
        item for item in results
        if date_label.lower() in item.get("title", "").lower()
    ]

    if not candidates:
        raise RuntimeError("Articolo del giorno non trovato.")

    article_id = candidates[0]["id"]

    response = session.get(
        f"{API}/posts/{article_id}",
        params={"_fields": "id,date,link,title,content"},
        timeout=30
    )
    response.raise_for_status()

    return response.json()


def parse_article(html):
    soup = BeautifulSoup(html, "html.parser")
    events = []
    in_calendar = False

    for element in soup.find_all(["h2", "ul"]):

        if element.name == "h2":
            heading = element.get_text(" ", strip=True).lower()

            if "sport in tv oggi" in heading:
                in_calendar = True
                continue

            if heading == "link utili":
                break

            continue

        if not in_calendar:
            continue

        for li in element.find_all("li", recursive=False):
            full_text = li.get_text(" ", strip=True)

            match = re.match(
                r"^(\d{1,2}:\d{2})\s*[–—-]\s*(.+)$",
                full_text
            )

            if not match:
                continue

            time = match.group(1)
            description = match.group(2)

            events.append({
                "time": time,
                "title": description,
                "sport": sport_of(description),
                "channels": get_channels(description),
                "details": full_text
            })

    return events


def main():
    today = datetime.now(ZoneInfo("Europe/Rome")).date()

    with requests.Session() as session:
        session.headers.update(HEADERS)

        article = find_article(session, today)

        html = article["content"]["rendered"]
        events = parse_article(html)

    if not events:
        raise RuntimeError(
            "Nessun evento estratto: verifica la struttura dell'articolo."
        )

    data = {
        "date": today.isoformat(),
        "updated": datetime.now(
            ZoneInfo("Europe/Rome")
        ).isoformat(),
        "source": article["link"],
        "events": sorted(
            events,
            key=lambda item: item["time"]
        )
    }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    OUTPUT.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"Articolo: {article['link']}")
    print(f"Eventi estratti: {len(events)}")


if __name__ == "__main__":
    main()

