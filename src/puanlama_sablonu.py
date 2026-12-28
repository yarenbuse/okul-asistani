"""Puanlama tablosunu hazırlar ve eksik satırları ekler (Büşra, 4. Adım).

Kullanım (proje kökünden):
  python src/puanlama_sablonu.py
  python src/puanlama_sablonu.py gpt-oss:20b qwen3:4b gemma4:e4b

  Argümansız: yalnız Gemma 3 4B'nin 40 cevabı (data/cevaplar_v1.csv).
  Argüman olarak model adları verilirse (model_cevaplari_v1.csv içindeki
  "model" sütunuyla aynı), alt kümedeki 20 soru için o modellerin ve
  tum_belge düzeninin cevapları da eklenir. Boş tum_belge cevapları eklenmez.

data/puanlama_v1.csv zaten varsa yazılmış puanlara dokunulmaz; yalnız henüz
olmayan satırlar eklenir. Cevabı henüz üretilmemiş satırlar atlanır, sonra
aynı komutla eklenir.

Doldurulacak sütunlar (ölçüt için README_puanlama.md):
  dogruluk       : 0, 1 veya 2
  dogru_madde    : 1 / 0. beklenen_madde boşsa boş bırakılır.
  davranis_tuttu : 1 / 0
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
CIKTI = DATA / "puanlama_v1.csv"
ALANLAR = ["soru_no", "duzen", "tur", "beklenen_davranis", "beklenen_madde", "soru",
           "dogru_cevap", "dayanak", "getirilen_maddeler", "cevap",
           "dogruluk", "dogru_madde", "davranis_tuttu", "not"]
REFERANS = "gemma3:4b_rag"


def csv_oku(yol):
    try:
        with open(yol, encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f, delimiter=";"))
    except UnicodeDecodeError:  # Excel'de kaydedilmişse
        with open(yol, encoding="cp1254", newline="") as f:
            return list(csv.DictReader(f, delimiter=";"))


def main():
    modeller = sys.argv[1:]

    sorular = {r["id"]: r for r in csv_oku(DATA / "test_seti_v1.csv") if r["set"] == "test"}
    alt = [r["id"] for r in csv_oku(DATA / "alt_kume_20.csv")]

    getirilen = defaultdict(list)
    for r in csv_oku(DATA / "getirilen_parcalar.csv"):
        getirilen[r["id"]].append((int(r["sira"]), f"[{r['sira']}] {r['belge']}:{r['madde_no']}"))
    getirilen = {k: "; ".join(m for _, m in sorted(v)) for k, v in getirilen.items()}

    cevaplar = {}  # (soru_no, duzen) -> cevap
    for r in csv_oku(DATA / "cevaplar_v1.csv"):
        cevaplar[(r["id"], REFERANS)] = r["cevap"]
    istenen = [(sid, REFERANS) for sid in sorular]
    sira = {REFERANS: 0}

    if modeller:
        mc, tb = DATA / "model_cevaplari_v1.csv", DATA / "tum_belge_cevaplari_v1.csv"
        for r in csv_oku(mc) if mc.exists() else []:
            if r["model"] in modeller:
                cevaplar[(r["soru_no"], f"{r['model']}_rag")] = r["cevap"]
        for r in csv_oku(tb) if tb.exists() else []:
            if r["cevap"].split("\n")[0].strip() != "Sayın öğrenci,":  # boş cevap eklenmez
                cevaplar[(r["soru_no"], "tum_belge")] = r["cevap"]
        for sid in alt:
            istenen += [(sid, f"{m}_rag") for m in modeller] + [(sid, "tum_belge")]
        sira.update({f"{m}_rag": i for i, m in enumerate(modeller, start=1)})
        sira["tum_belge"] = len(modeller) + 1

    eski = csv_oku(CIKTI) if CIKTI.exists() else []
    var = {(r["soru_no"], r["duzen"]) for r in eski}
    eksik_cevap = [f"{s}/{d}" for s, d in istenen if (s, d) not in var and (s, d) not in cevaplar]
    yeni = []
    for sid, duzen in istenen:
        if (sid, duzen) in var or (sid, duzen) not in cevaplar:
            continue
        q = sorular[sid]
        yeni.append({
            "soru_no": sid, "duzen": duzen, "tur": q["tur"],
            "beklenen_davranis": q["beklenen_davranis"],
            "beklenen_madde": q["beklenen_madde"], "soru": q["soru"],
            "dogru_cevap": q["dogru_cevap"], "dayanak": q["dayanak"],
            "getirilen_maddeler": "" if duzen == "tum_belge" else getirilen.get(sid, ""),
            "cevap": cevaplar[(sid, duzen)],
            "dogruluk": "", "dogru_madde": "", "davranis_tuttu": "", "not": "",
        })

    hepsi = eski + yeni
    hepsi.sort(key=lambda r: (r["soru_no"], sira.get(r["duzen"], 9)))
    with CIKTI.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ALANLAR, delimiter=";", lineterminator="\r\n",
                           extrasaction="ignore")
        w.writeheader()
        w.writerows(hepsi)
    print(f"{CIKTI.name}: {len(eski)} eski + {len(yeni)} yeni = {len(hepsi)} satır")
    if eksik_cevap:
        print(f"Cevabı henüz olmayan {len(eksik_cevap)} satır atlandı (sonra eklenir): "
              f"{', '.join(eksik_cevap[:6])}{' ...' if len(eksik_cevap) > 6 else ''}")


if __name__ == "__main__":
    main()
