import argparse
import csv
import datetime
import html
import http.server
import random
import re
import shutil
import subprocess
import webbrowser
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
FIGURES_DIR = BASE_DIR / "figures"
TUERCHEN_DIR = BASE_DIR / "tuerchen"
SPRUECHE_CSV = BASE_DIR / "sprueche.csv"
STRAVA_CLAUS_COW = FIGURES_DIR / "strava-claus.cow"

FALLBACK_RUHETAGE = [
    "0 km! Heute hat selbst der Weihnachtsmann Mitleid. Füße hoch und Plätzchen essen!",
    "Jackpot hinter Türchen {tag}: Heute ist Ruhetag (0 km)!",
    "Dein innerer Schweinehund hat gewonnen: 0 km heute. Genieß die Couch!",
    "0 km! Deine Laufschuhe haben heute offiziell frei.",
    "Weihnachtswunder! Heute stehen exakt 0 km auf dem Plan.",
    "Regeneration muss auch sein: 0 km heute. Morgen geht's dafür wieder rund!",
]


def tuerchen_figuren():
    if not FIGURES_DIR.is_dir():
        return []
    return [
        datei
        for datei in sorted(FIGURES_DIR.glob("*.cow"))
        if datei.name != "strava-claus.cow"
    ]


def lade_sprueche():
    sprueche_by_km = {}
    if not SPRUECHE_CSV.is_file():
        return sprueche_by_km

    with SPRUECHE_CSV.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            km_raw = (row.get("km") or "").strip()
            spruch = (row.get("spruch") or "").strip()
            if not km_raw or not spruch:
                continue
            try:
                km_val = int(km_raw)
            except ValueError:
                continue
            sprueche_by_km.setdefault(km_val, []).append(spruch)

    return sprueche_by_km


def render_cow(message, cow_file=None):
    message_clean = message.strip()
    if shutil.which("cowsay"):
        cmd = ["cowsay", "-W", "120"]
        if cow_file and cow_file.exists():
            cmd.extend(["-f", str(cow_file)])
        cmd.append(message_clean)
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if result.returncode == 0 and result.stdout:
            return result.stdout.rstrip()
    return message_clean


def strava_claus(message):
    ausgabe = render_cow(message, cow_file=STRAVA_CLAUS_COW)
    print(ausgabe)
    if not shutil.which("cowsay"):
        print("(Installiere cowsay für die volle Erfahrung!)")


def ruhetag_positionen(ruhetage):
    if ruhetage <= 0:
        return set()
    if ruhetage <= 12:
        lauftage = 24 - ruhetage
        slots = list(range(lauftage + 1))
        chosen = sorted(random.sample(slots, k=ruhetage))
        return {pos + i for i, pos in enumerate(chosen)}
    positions = []
    for i in range(ruhetage):
        pos = round(i * 24 / ruhetage)
        positions.append(min(23, pos))
    return set(positions)


def kilometer_verteilen(gesamt_km, ruhetage):
    gesamt_km = max(0, gesamt_km)
    lauftage = 24 - ruhetage
    max_tages_km = 15
    if gesamt_km > lauftage * max_tages_km:
        max_tages_km = (gesamt_km + lauftage - 1) // lauftage
    strecken = [0] * lauftage
    rest_km = gesamt_km
    while rest_km > 0:
        idx = random.randrange(lauftage)
        if strecken[idx] < max_tages_km:
            strecken[idx] += 1
            rest_km -= 1
    random.shuffle(strecken)
    ruhe_idx = ruhetag_positionen(ruhetage)
    eintraege = []
    lauf_iter = iter(strecken)
    for tag_idx in range(24):
        if tag_idx in ruhe_idx:
            eintraege.append(("ruhe", 0))
        else:
            eintraege.append(("lauf", next(lauf_iter)))
    return eintraege


def tuerchen_generieren(gesamt_km, ruhetage):
    TUERCHEN_DIR.mkdir(parents=True, exist_ok=True)
    plan = kilometer_verteilen(gesamt_km, ruhetage)
    sprueche_map = lade_sprueche()

    ruhetag_pool = sprueche_map.get(0) or FALLBACK_RUHETAGE
    verfuegbare_ruhesprueche = random.sample(ruhetag_pool, k=min(ruhetage, len(ruhetag_pool)))
    figuren = tuerchen_figuren()

    for tag, (typ, km) in enumerate(plan, start=1):
        if typ == "ruhe":
            vorlage = verfuegbare_ruhesprueche.pop() if verfuegbare_ruhesprueche else random.choice(ruhetag_pool)
            text = vorlage.format(km=km, tag=tag)
        else:
            capped_km = max(1, min(24, km))
            kandidaten = sprueche_map.get(capped_km) or [f"Heute stehen {km} km auf dem Plan!"]
            vorlage = random.choice(kandidaten)
            text = vorlage.format(km=km, tag=tag)

        figur = random.choice(figuren) if figuren else None
        cow_block = render_cow(text, cow_file=figur)
        inhalt = f"```\n{cow_block}\n```\n"
        (TUERCHEN_DIR / f"{tag}.md").write_text(inhalt, encoding="utf-8")

    strava_claus(f"MUHAHA! 24 Türchen erstellt! Insgesamt erwarten dich {sum(km for _, km in plan)} km (inkl. {ruhetage} Ruhetagen).")


def tuerchen_loeschen():
    geloescht = 0
    for tag in range(1, 25):
        datei = TUERCHEN_DIR / f"{tag}.md"
        if datei.exists() and datei.is_file():
            datei.unlink()
            geloescht += 1
    strava_claus(f"{geloescht} Türchen wurden vernichtet!")


UI_PORT = 3000

UI_HTML_DATEI = BASE_DIR / "ui.html"


def bestimme_tag(day_arg):
    """Ermittelt das anzuzeigende Türchen: --day gewinnt, sonst der aktuelle Dezember-Tag."""
    if day_arg is not None:
        return max(1, min(24, day_arg)), None
    heute = datetime.date.today()
    if heute.month == 12 and 1 <= heute.day <= 24:
        return heute.day, None
    return 1, (
        "Heute ist kein Türchen-Tag (1.–24. Dezember) –\n"
        "du bekommst vorab Türchen 1 zu sehen!"
    )


def tuerchen_inhalt(tag):
    """Liefert den ASCII-Block aus tuerchen/<tag>.md oder None, falls die Datei fehlt."""
    datei = TUERCHEN_DIR / f"{tag}.md"
    if not datei.is_file():
        return None
    text = datei.read_text(encoding="utf-8")
    match = re.search(r"```[^\n]*\n(.*?)```", text, re.DOTALL)
    return (match.group(1) if match else text).strip()


def baue_ui_seite(tag, hinweis):
    inhalt = tuerchen_inhalt(tag)
    if inhalt is None:
        inhalt = (
            "MUHAHA! Türchen {} fehlt!\n"
            "Führe zuerst aus: python3 adventskalender.py".format(tag)
        )
    ersatz = {
        "__TAG__": str(tag),
        "__INHALT__": html.escape(inhalt),
        "__HINWEIS__": html.escape(hinweis or ""),
        "__HINWEIS_HIDDEN__": "" if hinweis else "hidden",
    }
    seite = UI_HTML_DATEI.read_text(encoding="utf-8")
    for schluessel, wert in ersatz.items():
        seite = seite.replace(schluessel, wert)
    return seite


class UIHandler(http.server.BaseHTTPRequestHandler):
    seite = ""

    def do_GET(self):
        if self.path != "/":
            self.send_error(404)
            return
        body = UIHandler.seite.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass


def starte_ui(day_arg):
    tag, hinweis = bestimme_tag(day_arg)
    UIHandler.seite = baue_ui_seite(tag, hinweis)
    url = f"http://localhost:{UI_PORT}"
    try:
        server = http.server.HTTPServer(("localhost", UI_PORT), UIHandler)
    except OSError:
        print(f"Port {UI_PORT} ist belegt – läuft der Kalender schon? ({url})")
        raise SystemExit(1)
    print(f"Adventskalender-UI läuft auf {url} (Türchen {tag}) – Strg+C zum Beenden.")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nAdventskalender-UI beendet.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Der krasseste Adventskalender")
    parser.add_argument("-d", "--delete", action="store_true", help="Löscht alle 24 Türchen.")
    parser.add_argument("-k", "--kilometer", type=int, default=100, help="Gesamtkilometer (Standard: 100).")
    parser.add_argument("-r", "--ruhetage", type=int, default=6, help="Anzahl Ruhetage (Standard: 6).")
    parser.add_argument("--ui", action="store_true", help="Öffnet die Lootbox-UI auf Port 3000 im Browser.")
    parser.add_argument("--day", type=int, default=None, help="Türchen 1–24 statt des aktuellen Tags anzeigen (nur mit --ui).")
    args = parser.parse_args()
    if args.ui:
        starte_ui(args.day)
    elif args.delete:
        tuerchen_loeschen()
    else:
        ruhetage = max(0, min(23, args.ruhetage))
        tuerchen_generieren(args.kilometer, ruhetage)
