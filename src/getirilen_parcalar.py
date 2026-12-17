import csv
from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

from cevapla import DB, csv_oku, parcalari_getir


CIKTI = Path("data/getirilen_parcalar.csv")
ALANLAR = [
    "id",
    "soru",
    "sira",
    "belge",
    "belge_adi",
    "madde_no",
    "fikra",
    "parca_no",
    "skor",
    "icerik",
]


def main():
    sorular = [r for r in csv_oku("data/test_seti_v1.csv") if r["set"] == "test"]
    print(f"Test sorusu: {len(sorular)}", flush=True)
    if len(sorular) != 40:
        raise SystemExit(f"40 test sorusu bekleniyordu, {len(sorular)} bulundu.")

    model = SentenceTransformer("intfloat/multilingual-e5-base", device="cpu")
    satirlar = []
    with psycopg.connect(DB) as conn:
        register_vector(conn)
        for r in sorular:
            bulunan = parcalari_getir(conn, model, r["soru"])
            if len(bulunan) != 3:
                raise SystemExit(f"{r['id']} icin {len(bulunan)} parca geldi.")
            for i, (icerik, belge_adi, belge, madde, parca, fikra, skor) in enumerate(bulunan, start=1):
                satirlar.append({
                    "id": r["id"],
                    "soru": r["soru"],
                    "sira": i,
                    "belge": belge or "",
                    "belge_adi": belge_adi or "",
                    "madde_no": madde or "",
                    "fikra": fikra or "",
                    "parca_no": parca or "",
                    "skor": f"{skor:.3f}",
                    "icerik": icerik or "",
                })
            print(r["id"], flush=True)

    with CIKTI.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ALANLAR, delimiter=";", lineterminator="\r\n")
        w.writeheader()
        w.writerows(satirlar)
    print(f"Yazildi: {CIKTI} satir={len(satirlar)}", flush=True)


if __name__ == "__main__":
    main()
