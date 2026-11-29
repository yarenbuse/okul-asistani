import json
from collections import defaultdict
from pathlib import Path

parcalar = json.loads(Path("data/parcalar.json").read_text(encoding="utf-8"))
maddeler = defaultdict(list)
for p in parcalar:
    if p["belge"] == "ime_yonergesi":
        maddeler[p["madde_no"]].append(p)
for no, liste in maddeler.items():
    p = liste[0]
    toplam = sum(len(x["icerik"]) for x in liste)
    print(f"Madde {no:2d} | {len(liste)} parca | {p['bolum']} | {p['baslik']} | {toplam} kr")