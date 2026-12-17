import time

import psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

from cevapla import (
    CEVAP_DOSYASI,
    DB,
    cevapla,
    cevabi_kaydet,
    csv_oku,
    yaz,
    yazilan_idler,
)


def main():
    sorular = [r for r in csv_oku("data/test_seti_v1.csv") if r["set"] == "test"]
    if len(sorular) != 40:
        raise SystemExit(f"40 test sorusu bekleniyordu, {len(sorular)} bulundu.")
    biten = yazilan_idler(CEVAP_DOSYASI)
    kalan = [r for r in sorular if r["id"] not in biten]
    yaz(f"Test sorusu: {len(sorular)}. Kalan: {len(kalan)}. Dosya: {CEVAP_DOSYASI}")
    if not kalan:
        yaz("BITTI")
        return

    model = SentenceTransformer("intfloat/multilingual-e5-base", device="cpu")
    with psycopg.connect(DB) as conn:
        register_vector(conn)
        for r in kalan:
            t0 = time.time()
            cevap, _satirlar = cevapla(r["soru"], conn, model)
            sn = time.time() - t0
            cevabi_kaydet(CEVAP_DOSYASI, {
                "id": r["id"],
                "set": r["set"],
                "tur": r["tur"],
                "soru": r["soru"],
                "beklenen_davranis": r["beklenen_davranis"],
                "beklenen_madde": r["beklenen_madde"],
                "cevap": cevap,
                "sure_sn": f"{sn:.1f}",
            })
            yaz(f"{r['id']} {sn:.1f} sn")
    yaz("BITTI")


if __name__ == "__main__":
    main()
