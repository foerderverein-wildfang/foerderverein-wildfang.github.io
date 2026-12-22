import json
import re
import urllib.request
from html.parser import HTMLParser
from datetime import datetime, timezone


URL = "https://wordpress.nibis.de/gsgronau/im-jahr-geplante-veranstaltungen/"


class TabellenLeser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.zeilen = []
        self.zeile = []
        self.zelle = None
        self.in_tabelle = False

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.in_tabelle = True
        elif self.in_tabelle and tag == "tr":
            self.zeile = []
        elif self.in_tabelle and tag in ("td", "th"):
            self.zelle = []

    def handle_data(self, data):
        if self.zelle is not None:
            self.zelle.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.zelle is not None:
            self.zeile.append(" ".join(self.zelle).strip())
            self.zelle = None
        elif tag == "tr" and self.in_tabelle:
            if len(self.zeile) >= 2:
                self.zeilen.append(self.zeile)
        elif tag == "table":
            self.in_tabelle = False


def main():
    request = urllib.request.Request(
        URL,
        headers={"User-Agent": "FV-GSAW/1.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        html = response.read().decode("utf-8", errors="replace")

    parser = TabellenLeser()
    parser.feed(html)

    veranstaltungen = []

    for zeile in parser.zeilen:
        datum_text = zeile[0]
        titel = zeile[1]

        if not titel:
            continue

        datum = None

        treffer = re.search(
            r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b",
            datum_text
        )

        if treffer:
            tag, monat, jahr = map(int, treffer.groups())

            try:
                datum = datetime(jahr, monat, tag).date().isoformat()
            except ValueError:
                continue

        veranstaltungen.append({
            "titel": titel,
            "datum": datum,
            "datumsangabe": datum_text,
            "uhrzeit": None,
            "ort": None,
            "link": URL
        })

    if not veranstaltungen:
        raise RuntimeError(
            "Keine Veranstaltungstabelle erkannt. "
            "Die vorhandenen Daten bleiben unverändert."
        )

    daten = {
        "quelle": URL,
        "aktualisiert": datetime.now(timezone.utc).isoformat(),
        "veranstaltungen": veranstaltungen
    }

    with open("veranstaltungen.json", "w", encoding="utf-8") as datei:
        json.dump(daten, datei, ensure_ascii=False, indent=2)

    print(f"{len(veranstaltungen)} Veranstaltungen übernommen")


if __name__ == "__main__":
    main()
