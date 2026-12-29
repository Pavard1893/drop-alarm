import json
import os
import re
import urllib.request
from pathlib import Path

SUCHWORT = "bundesliga"
SHOPS = {
    "FantasiaSports": ("https://fantasiasports.de", "all"),
    "DutchBreakers": ("https://dutchbreakers.com", "breaks"),
    "OgelCards": ("https://ogelcards.de", "breaks"),
    "Castro Collects": ("https://castrocollects.com", "breaks"),
    "CTRL Cards": ("https://ctrlcards.com/en-de", "breaks"),
}
TTC_NAME = "TopTradingCards"
TTC_SEITE = "https://www.toptradingcards.com/shop/pyt-pyp-livestream/"
STAND = Path("gesehen.json")
TOPIC = os.environ["NTFY_TOPIC"]


def laden(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (DropAlarm)"})
    with urllib.request.urlopen(req, timeout=30) as antwort:
        return antwort.read().decode("utf-8")


def shopify(basis, sammlung):
    ergebnis = {}
    seite = 1
    while True:
        url = f"{basis}/collections/{sammlung}/products.json?limit=250&page={seite}"
        liste = json.loads(laden(url))["products"]
        for p in liste:
            if SUCHWORT in p["title"].lower():
                ergebnis[str(p["id"])] = (p["title"], f"{basis}/products/{p['handle']}")
        if len(liste) < 250:
            return ergebnis
        seite += 1


def toptradingcards():
    namen = re.findall(r'href="[^"]*?/shop/pyt-pyp-livestream/([^"/?#]+)/?"', laden(TTC_SEITE))
    if not namen:
        raise ValueError("Keine Produkte auf der Seite gefunden")
    return {
        n: (n.replace("-", " ").title(), f"{TTC_SEITE}{n}/")
        for n in namen
        if SUCHWORT in n
    }


def melden(titel, text, link=None):
    daten = {"topic": TOPIC, "title": titel, "message": text, "priority": 4}
    if link:
        daten["click"] = link
    req = urllib.request.Request("https://ntfy.sh/", data=json.dumps(daten).encode())
    urllib.request.urlopen(req, timeout=30)


quellen = {
    name: (lambda b=basis, s=sammlung: shopify(b, s))
    for name, (basis, sammlung) in SHOPS.items()
}
quellen[TTC_NAME] = toptradingcards

stand = json.loads(STAND.read_text()) if STAND.exists() else {}
fehler = []

for name, abrufen in quellen.items():
    try:
        treffer = abrufen()
        if name not in stand:
            melden("Drop-Alarm aktiv", f"{name}: {len(treffer)} Bundesliga-Produkte bereits vorhanden")
            stand[name] = sorted(treffer)
            continue
        for pid, (titel, link) in treffer.items():
            if pid not in stand[name]:
                melden(f"Neu bei {name}", f"{titel}\n{link}", link)
                stand[name].append(pid)
        if name == TTC_NAME:
            # Entfernte Angebote vergessen, damit ein neu eingestelltes wieder gemeldet wird
            stand[name] = sorted(treffer)
    except Exception as e:
        fehler.append(f"{name}: {e}")

STAND.write_text(json.dumps(stand, indent=1))

if fehler:
    raise SystemExit("\n".join(fehler))
