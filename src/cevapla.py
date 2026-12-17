import csv
import sys
import time

import psycopg
import requests
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer


def csv_oku(yol):
    with open(yol, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))

K = 3
MODEL_ADI = "gemma3:4b"
DB = "postgresql://okul:okul_sifre@localhost:5432/okul_asistani"

ISTEM = """Soru:
{soru}

Parçalar:
{parcalar}

CEVAP:
KAYNAK:
"""


def parcalari_getir(conn, model, soru):
    v = model.encode(f"query: {soru}", normalize_embeddings=True)
    return conn.execute(
        "SELECT content, metadata->>'belge_adi', metadata->>'belge', "
        "metadata->>'madde_no', metadata->>'parca_no', metadata->>'fikra', "
        "1 - (embedding <=> %s) FROM chunks ORDER BY embedding <=> %s LIMIT %s",
        (v, v, K),
    ).fetchall()


def istem_kur(soru, satirlar):
    bloklar = []
    for i, (icerik, belge_adi, _belge, madde, _parca, fikra, _skor) in enumerate(satirlar, start=1):
        fikra_ek = f", fıkra {fikra}" if fikra else ""
        bloklar.append(f"[{i}] {belge_adi}, Madde {madde}{fikra_ek}\n{icerik}")
    return ISTEM.format(soru=soru, parcalar="\n\n".join(bloklar))


def modele_sor(metin):
    r = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": MODEL_ADI,
            "prompt": metin,
            "stream": False,
            "keep_alive": "15m",
            "options": {"temperature": 0},
        },
        timeout=600,
    )
    r.raise_for_status()
    return r.json()["response"].strip()


def alan_al(ham, ad):
    bulunan = []
    yakala = False
    parcalar = []
    for satir in ham.splitlines():
        s = satir.strip().replace("*", "")
        etiket = s.split(":", 1)[0].strip().lower() if ":" in s else ""
        if etiket in ("cevap", "kaynak"):
            if yakala:
                bulunan.append(" ".join(p for p in parcalar if p).strip())
            yakala = etiket == ad.lower()
            parcalar = [s.split(":", 1)[1].strip()] if yakala else []
        elif yakala and s:
            parcalar.append(s)
    if yakala:
        bulunan.append(" ".join(p for p in parcalar if p).strip())
    dolu = [x for x in bulunan if x]
    return dolu[-1] if dolu else ""


def mektup_yaz(ham):
    cevap = alan_al(ham, "CEVAP")
    kaynak = alan_al(ham, "KAYNAK")
    if not cevap:
        satirlar = []
        for satir in ham.splitlines():
            s = satir.strip()
            if not s or s.lower().startswith(("konu:", "saygı", "saygilar", "madde ")):
                continue
            if s.lower().startswith("sayın öğrenci"):
                s = s.split(",", 1)[-1].strip()
            satirlar.append(s)
        cevap = " ".join(satirlar).strip() or ham.strip()
    return f"Sayın öğrenci, {cevap}\n\nKaynak: {kaynak}"


def cevapla(soru, conn, model):
    satirlar = parcalari_getir(conn, model, soru)
    ham = modele_sor(istem_kur(soru, satirlar))
    return mektup_yaz(ham), satirlar


def yaz(metin=""):
    print(metin, flush=True)


CEVAP_DOSYASI = "data/cevaplar_v1.csv"
CEVAP_ALANLARI = ["id", "set", "tur", "soru", "beklenen_davranis", "beklenen_madde", "cevap", "sure_sn"]


def yazilan_idler(yol):
    from pathlib import Path
    if not Path(yol).exists():
        return set()
    return {r["id"] for r in csv_oku(yol) if r.get("id")}


def cevabi_kaydet(yol, satir):
    from pathlib import Path
    yeni = not Path(yol).exists()
    kod = "utf-8-sig" if yeni else "utf-8"
    with open(yol, "a", encoding=kod, newline="") as f:
        w = csv.writer(f, delimiter=";")
        if yeni:
            w.writerow(CEVAP_ALANLARI)
        w.writerow([satir[a] for a in CEVAP_ALANLARI])


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    hepsi = len(sys.argv) == 2 and sys.argv[1] == "hepsi"
    if hepsi:
        sorular = csv_oku("data/test_seti_v1.csv")
        biten = yazilan_idler(CEVAP_DOSYASI)
        sorular = [r for r in sorular if r["id"] not in biten]
        yaz(f"Kalan soru: {len(sorular)}. Dosya: {CEVAP_DOSYASI}")
    elif len(sys.argv) > 1:
        sorular = [{"id": "-", "set": "tek", "tur": "", "soru": " ".join(sys.argv[1:]),
                    "beklenen_davranis": "", "beklenen_madde": ""}]
    else:
        sorular = [r for r in csv_oku("data/test_seti_v1.csv") if r["set"] == "geliştirme"]
        yaz(f"Gelistirme sorulari: {len(sorular)}")

    if not sorular:
        yaz("BITTI")
        return

    model = SentenceTransformer("intfloat/multilingual-e5-base", device="cpu")
    with psycopg.connect(DB) as conn:
        register_vector(conn)
        for r in sorular:
            t0 = time.time()
            cevap, satirlar = cevapla(r["soru"], conn, model)
            sn = time.time() - t0
            yaz("=" * 70)
            yaz(f"{r['id']} [{r.get('beklenen_davranis') or '-'}] beklenen: {r.get('beklenen_madde') or '-'}")
            yaz(f"Soru: {r['soru']}")
            for i, (_icerik, belge_adi, belge, madde, parca, _fikra, skor) in enumerate(satirlar, start=1):
                yaz(f"  {i}. {belge_adi} / {belge}:{madde} / parca {parca} / skor {skor:.3f}")
            yaz("Cevap:")
            yaz(cevap)
            yaz(f"Sure: {sn:.1f} sn")
            if hepsi:
                cevabi_kaydet(CEVAP_DOSYASI, {
                    "id": r["id"], "set": r["set"], "tur": r["tur"], "soru": r["soru"],
                    "beklenen_davranis": r["beklenen_davranis"],
                    "beklenen_madde": r["beklenen_madde"],
                    "cevap": cevap, "sure_sn": f"{sn:.1f}",
                })
    yaz("BITTI")


if __name__ == "__main__":
    main()
