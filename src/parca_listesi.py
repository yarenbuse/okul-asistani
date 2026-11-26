import json
from pathlib import Path

parcalar = json.loads(Path("data/parcalar.json").read_text(encoding="utf-8"))

for i, p in enumerate(parcalar, start=1):
    baslik_satiri, *govde = p["icerik"].split("\n", 1)
    govde = govde[0] if govde else ""
    print(f"{i:2d}. Madde {p['madde_no']:2d} / parca {p['parca_no']} / {len(p['icerik']):4d} kr | {baslik_satiri}")
    if p["madde_no"] in (5, 6, 9):
        print("      basi :", govde[:90].replace("\n", " "))
        print("      sonu :", govde[-90:].replace("\n", " "))