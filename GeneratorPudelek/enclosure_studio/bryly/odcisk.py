"""Odcisk części do porównania z wcześniejszym wydrukiem; samo porównanie robi `rdzen.wydruki`."""

import hashlib
import json

from .prymitywy import granice, odetchnij


def z_bryly(bryla, faktura=None):
    odetchnij()
    b = granice(bryla)
    punkty = [(v.X - b.XMin, v.Y - b.YMin, v.Z - b.ZMin) for v in bryla.Vertexes]
    # Same położenia nie wykryłyby dwóch otworów odsuniętych symetrycznie, dlatego są tu także kwadraty i iloczyny.
    sumy = [sum(q[i] for q in punkty) for i in range(3)] + [sum(q[i] * q[j] for q in punkty) / 100 for i, j in ((0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2))]
    return {"wymiary": [round(v, 3) for v in (b.XLength, b.YLength, b.ZLength)], "objetosc": round(bryla.Volume, 2), "pole": round(bryla.Area, 2),
            "wierzcholki": len(punkty), "sumy": [round(v, 3) for v in sumy], "faktura": faktura or ""}


def z_zespolu(zespol):
    """{klucz części: odcisk}; faktura jest siatką na gładkiej bryle, więc opisuje ją skrót jej ustawień."""
    faktury = zespol.plan.projekt.get("faktury") or {}
    skrot = hashlib.sha256(json.dumps(faktury, sort_keys=True).encode()).hexdigest()[:12]
    return {k: z_bryly(b, skrot if k in zespol.faktury else None) for k, b in zespol.czesci.items()}
