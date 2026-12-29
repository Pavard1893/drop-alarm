import json
import os
import urllib.request
from pathlib import Path

SUCHWORT = "bundesliga"
SHOPS = {
    "FantasiaSports": ("https://fantasiasports.de", "all"),
    "DutchBreakers": ("https://dutchbreakers.com", "breaks"),
    "OgelCards": ("https://ogelcards.de", "breaks"),
    "Castro Collects": ("https://castrocollects.com", "breaks"),
    "CTRL Cards": ("https://ctrlcards.com/en-de", "breaks"),
    "TradingcardBrothers": ("https://tradingcardbrothers.de", "breaks"),
    "VTBreaks": ("https://vtbreaks.shop", "breaks"),
    "Hall of Collect": ("https://hallofcollect.de", "breaks"),
}
STAND = Path("gesehen.json")
TOPIC = os.environ["NTFY_TOPIC"]


def produkte(basis, sammlung):
    seite = 1
    while True:
        url = f"{basis}/collections/{sammlung}/products.json?limit=250&page={seite}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (DropAlarm)"})
        with urllib.request.urlopen(req, timeout=30) as antwort:
            liste = json.load(antwort)["products"]
        yield from liste
        if len(liste) < 250:
            return
        seite += 1


def melden(titel, text, link=None):
    daten = {"topic": TOPIC, "title": titel, "message": text, "priority": 4}
    if link:
        daten["click"] = link
    req = urllib.request.Request("https://ntfy.sh/", data=json.dumps(daten).encode())
    urllib.request.urlopen(req, timeout=30)


stand = json.loads(STAND.read_text()) if STAND.exists() else {}
fehler = []

for name, (basis, sammlung) in SHOPS.items():
    try:
        treffer = {
            str(p["id"]): p
            for p in produkte(basis, sammlung)
            if SUCHWORT in p["title"].lower()
        }
        if name not in stand:
            # Erster Lauf: nur merken, damit keine Flut alter Produkte kommt
            melden("Drop-Alarm aktiv", f"{name}: {len(treffer)} Bundesliga-Produkte bereits vorhanden")
            stand[name] = sorted(treffer)
            continue
        for pid, p in treffer.items():
            if pid not in stand[name]:
                link = f"{basis}/products/{p['handle']}"
                melden(f"Neu bei {name}", f"{p['title']}\n{link}", link)
                stand[name].append(pid)
    except Exception as e:
        fehler.append(f"{name}: {e}")

STAND.write_text(json.dumps(stand, indent=1))

if fehler:
    # Lauf als fehlgeschlagen markieren, damit GitHub Bescheid gibt
    raise SystemExit("\n".join(fehler))
