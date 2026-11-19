"""Wikidata: a few hard specs for phones released since 2019 (coverage is thin, ~100 phones)."""
import re

from . import http

ENDPOINT = "https://query.wikidata.org/sparql"

QUERY = """
SELECT ?p ?label ?mfrLabel ?date ?mass ?height ?width ?thick ?storage ?cpuLabel ?osLabel ?gsm ?image WHERE {
  ?p wdt:P31 wd:Q19723451 ; wdt:P577 ?date .
  FILTER(?date >= "2019-01-01T00:00:00Z"^^xsd:dateTime)
  OPTIONAL { ?p wdt:P176 ?mfr . }
  OPTIONAL { ?p wdt:P2067 ?mass . }
  OPTIONAL { ?p wdt:P2048 ?height . }
  OPTIONAL { ?p wdt:P2049 ?width . }
  OPTIONAL { ?p wdt:P2610 ?thick . }
  OPTIONAL { ?p wdt:P3730 ?storage . }
  OPTIONAL { ?p wdt:P880 ?cpu . }
  OPTIONAL { ?p wdt:P306 ?os . }
  OPTIONAL { ?p wdt:P6949 ?gsm . }
  OPTIONAL { ?p wdt:P18 ?image . }
  ?p rdfs:label ?label . FILTER(LANG(?label) = "en")
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
}
"""


from .names import norm  # noqa: E402  (shared across sources)


def _v(b, k):
    return b[k]["value"] if k in b else None


def parse(bindings):
    """Map normalised phone name -> {'wikidata_id': 'Q..', 'specs': {group: {field: value}}}."""
    out = {}
    for b in bindings:
        qid = b["p"]["value"].rsplit("/", 1)[-1]
        name = _v(b, "label")
        if not name:
            continue
        body, hw, general = {}, {}, {}
        if _v(b, "height") and _v(b, "width"):
            body["Dimensions"] = f"{float(_v(b, 'height')):g} x {float(_v(b, 'width')):g}" + (
                f" x {float(_v(b, 'thick')):g} mm" if _v(b, "thick") else " mm")
        if _v(b, "mass"):
            body["Weight"] = f"{float(_v(b, 'mass')):g} g"
        if _v(b, "cpuLabel") and not re.fullmatch(r"Q\d+", _v(b, "cpuLabel")):
            hw["Chipset"] = _v(b, "cpuLabel")
        if _v(b, "storage"):
            hw["Storage (bytes)"] = _v(b, "storage")
        if _v(b, "osLabel") and not re.fullmatch(r"Q\d+", _v(b, "osLabel")):
            hw["OS"] = _v(b, "osLabel")
        if _v(b, "date"):
            general["Released"] = _v(b, "date")[:10]
        specs = {k: v for k, v in {"General": general, "Body": body, "Platform": hw}.items() if v}
        entry = out.setdefault(norm(name), {"wikidata_id": qid, "specs": {}, "name": name})
        for group, fields in specs.items():
            entry["specs"].setdefault(group, {}).update(fields)
    return out


def fetch():
    r = http.get(ENDPOINT, params={"query": QUERY}, headers={"Accept": "application/json"}, timeout=120)
    return parse(r.json()["results"]["bindings"])
