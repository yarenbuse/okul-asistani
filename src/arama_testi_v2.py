import csv
import re
import time
from collections import defaultdict
from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

K = 5
def csv_oku(yol):
    with open(yol, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


satirlar = csv_oku("data/test_seti_v1.csv")
print("Okunan soru sayisi:", len(satirlar))


def beklenenleri_oku(metin):
    """'staj_yonergesi:6; bm_staj_kurallari:1' -> {('staj_yonergesi', 6), ...}"""
    sonuc = set()
    for parca in (metin or "").split(";"):
        if ":" in parca:
            belge, nolar = parca.split(":", 1)
            for n in re.findall(r"\d+", nolar):
                sonuc.add((belge.strip(), int(n)))
    return sonuc


model = SentenceTransformer("intfloat/multilingual-e5-base", device="cpu")
conn = psycopg.connect("postgresql://okul:okul_sifre@localhost:5432/okul_asistani")
register_vector(conn)

sonuclar = []
for r in satirlar:
    v = model.encode(f"query: {r['soru']}", normalize_embeddings=True)
    t0 = time.time()
    rows = conn.execute(
        "SELECT metadata->>'belge', (metadata->>'madde_no')::int, metadata->>'parca_no', "
        "1 - (embedding <=> %s) FROM chunks ORDER BY embedding <=> %s LIMIT %s",
        (v, v, K),
    ).fetchall()
    ms = (time.time() - t0) * 1000
    beklenen = beklenenleri_oku(r["beklenen_madde"])
    anahtarlar = [(b, m) for b, m, _, _ in rows]
    sira = next((i + 1 for i, a in enumerate(anahtarlar) if a in beklenen), None) if beklenen else None
    sonuclar.append({"id": r["id"], "tur": r["tur"], "set": r["set"], "soru": r["soru"],
                     "beklenen": beklenen, "sira": sira, "skor1": rows[0][3],
                     "ilk": f"{rows[0][0]}:{rows[0][1]}", "ms": ms,
                     "davranis": r["beklenen_davranis"]})


def ozet(liste):
    olc = [x for x in liste if x["beklenen"]]
    if not olc:
        return None
    n = len(olc)
    r1 = sum(1 for x in olc if x["sira"] == 1)
    r3 = sum(1 for x in olc if x["sira"] and x["sira"] <= 3)
    r5 = sum(1 for x in olc if x["sira"])
    mrr = sum(1 / x["sira"] for x in olc if x["sira"]) / n
    return n, r1, r3, r5, mrr


print(f"\n=== Basarisiz sorular (ilk {K} icinde beklenen madde yok) ===")
for x in sonuclar:
    if x["beklenen"] and not x["sira"]:
        print(f"{x['id']} [{x['tur']}] {x['soru']}")
        print(f"     beklenen: {sorted(x['beklenen'])} | ilk sonuc: {x['ilk']} ({x['skor1']:.3f})")

print("\n=== Ilk sirada olmayan ama ilk 5'te bulunanlar ===")
for x in sonuclar:
    if x["sira"] and x["sira"] > 1:
        print(f"{x['id']} sira {x['sira']} | {x['soru']}")

print("\n=== Soru turune gore (n / R@1 / R@3 / R@5 / MRR) ===")
turler = defaultdict(list)
for x in sonuclar:
    turler[x["tur"]].append(x)
for tur, liste in turler.items():
    o = ozet(liste)
    if o:
        print(f"{tur:<26} n={o[0]:2d}  R@1={o[1]/o[0]:.2f}  R@3={o[2]/o[0]:.2f}  R@5={o[3]/o[0]:.2f}  MRR={o[4]:.2f}")
    else:
        print(f"{tur:<26} (beklenen madde yok, {len(liste)} soru)")

print("\n=== Geliştirme / test ayrimi ===")
for ad in ("geliştirme", "test"):
    o = ozet([x for x in sonuclar if x["set"] == ad])
    if o:
        print(f"{ad:<12} n={o[0]:2d}  R@1={o[1]/o[0]:.2f}  R@3={o[2]/o[0]:.2f}  R@5={o[3]/o[0]:.2f}  MRR={o[4]:.2f}")

o = ozet(sonuclar)
print(f"\nGENEL: n={o[0]}  R@1={o[1]/o[0]:.2f}  R@3={o[2]/o[0]:.2f}  R@5={o[3]/o[0]:.2f}  MRR={o[4]:.2f}")

print("\n=== Beklenen maddesi olmayan sorularin en iyi skoru (reddetme esigi icin) ===")
for x in sonuclar:
    if not x["beklenen"]:
        print(f"{x['id']} [{x['davranis']}] skor {x['skor1']:.3f} | {x['soru'][:70]}")
ilgili = [x["skor1"] for x in sonuclar if x["beklenen"]]
print(f"Ilgili sorularda en iyi skor: min {min(ilgili):.3f} / ort {sum(ilgili)/len(ilgili):.3f}")
print(f"Ortalama sorgu suresi: {sum(x['ms'] for x in sonuclar)/len(sonuclar):.0f} ms")

with open("data/arama_sonuc_v1.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["id", "tur", "set", "beklenen_sira", "ilk_sonuc", "ilk_skor"])
    for x in sonuclar:
        w.writerow([x["id"], x["tur"], x["set"], x["sira"] or "", x["ilk"], f"{x['skor1']:.3f}"])