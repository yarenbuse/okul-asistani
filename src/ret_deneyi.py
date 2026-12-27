"""Ret ve yonlendirme deneyi (rehber: Elifnur, 2. Adim, madde 2).

Modele, gelen ilk 3 parcanin soruyu cevaplayip cevaplamadigini sorar.
Yalniz GELISTIRME sorularinda calisir; test sorularina dokunmaz.
cevapla.py'deki istemi, K'yi veya modeli DEGISTIRMEZ; oradaki islevleri aynen cagirir.
Bu deney puanlanmis 40 cevabin yerine gecmez.

Calistirma (proje kokunden):
    python -m src.ret_deneyi
Sonuc: data/ret_deneyi.csv (noktali virgul, UTF-8 BOM) ve ekrana ozet.
"""
import csv
import sys
import time

import psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

from src.cevapla import DB, csv_oku, modele_sor, parcalari_getir

SONUC_DOSYASI = "data/ret_deneyi.csv"
ALANLAR = ["id", "tur", "beklenen_davranis", "model_karari", "ham_cevap", "sure_sn"]
OZEL_IDLER = (("S43", "yönlendirme örneği"), ("S48", "ret örneği"))

ISTEM = """Aşağıda bir öğrenci sorusu ve yönergelerden getirilen üç parça var.
Yalnızca bu parçalara bakarak soruyu cevaplamak mümkün mü?

Soru:
{soru}

Parçalar:
{parcalar}

Yalnızca şu iki kelimeden birini yaz: EVET veya HAYIR.
KARAR:
"""


def parca_blogu(satirlar):
    bloklar = []
    for i, (icerik, belge_adi, _belge, madde, _parca, fikra, _skor) in enumerate(satirlar, start=1):
        fikra_ek = f", fıkra {fikra}" if fikra else ""
        bloklar.append(f"[{i}] {belge_adi}, Madde {madde}{fikra_ek}\n{icerik}")
    return "\n\n".join(bloklar)


def karar_oku(ham):
    kucuk = ham.strip().lower().replace("*", "")
    e = kucuk.find("evet")
    h = min([i for i in (kucuk.find("hayır"), kucuk.find("hayir")) if i >= 0], default=-1)
    if e < 0 and h < 0:
        return "belirsiz"
    if h < 0:
        return "EVET"
    if e < 0:
        return "HAYIR"
    return "EVET" if e < h else "HAYIR"


def beklenen_karar(davranis):
    # cevapla -> parcalar yeterli olmali (EVET). reddet / yonlendir -> yetersiz olmali (HAYIR).
    # "cevapla + yonlendir" karisik oldugu icin ozet disinda tutulur.
    if davranis == "cevapla":
        return "EVET"
    if davranis in ("reddet", "yönlendir"):
        return "HAYIR"
    return None


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sorular = [r for r in csv_oku("data/test_seti_v1.csv") if r["set"] == "geliştirme"]
    print(f"Gelistirme sorusu: {len(sorular)}", flush=True)

    model = SentenceTransformer("intfloat/multilingual-e5-base", device="cpu")
    sonuclar = []
    with psycopg.connect(DB) as conn:
        register_vector(conn)
        for r in sorular:
            t0 = time.time()
            satirlar = parcalari_getir(conn, model, r["soru"])
            ham = modele_sor(ISTEM.format(soru=r["soru"], parcalar=parca_blogu(satirlar)))
            sn = time.time() - t0
            karar = karar_oku(ham)
            sonuclar.append({
                "id": r["id"], "tur": r["tur"], "beklenen_davranis": r["beklenen_davranis"],
                "model_karari": karar, "ham_cevap": ham.replace("\n", " ")[:200],
                "sure_sn": f"{sn:.1f}",
            })
            print(f"{r['id']} [{r['beklenen_davranis']}] -> {karar} ({sn:.1f} sn)", flush=True)

    with open(SONUC_DOSYASI, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ALANLAR, delimiter=";")
        w.writeheader()
        w.writerows(sonuclar)

    print("\n=== OZET ===")
    for ad, davranislar in (("cevapla (EVET beklenir)", ("cevapla",)),
                            ("reddet / yonlendir (HAYIR beklenir)", ("reddet", "yönlendir"))):
        grup = [s for s in sonuclar if s["beklenen_davranis"] in davranislar]
        tutan = [s for s in grup if s["model_karari"] == beklenen_karar(s["beklenen_davranis"])]
        print(f"{ad}: {len(tutan)}/{len(grup)} tuttu")
        for s in grup:
            if s["model_karari"] != beklenen_karar(s["beklenen_davranis"]):
                print(f"   tutmadi: {s['id']} ({s['model_karari']})")
    karisik = [s["id"] for s in sonuclar if s["beklenen_davranis"] == "cevapla + yönlendir"]
    print(f"cevapla + yonlendir (ozet disi): {', '.join(karisik)}")
    kararlar = {s["id"]: s["model_karari"] for s in sonuclar}
    for i, aciklama in OZEL_IDLER:
        print(f"{i} ({aciklama}): {kararlar.get(i, 'gelistirme kumesinde yok')}")
    print(f"Dosya: {SONUC_DOSYASI}")


if __name__ == "__main__":
    main()
