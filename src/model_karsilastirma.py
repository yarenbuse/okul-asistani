"""Büşra'nın laboratuvar çalıştırmaları (2. ve 3. Adım).

Arama yapmaz, veritabanı ve embedding modeli istemez. Parçalar
data/getirilen_parcalar.csv dosyasından okunur. İstem, src/cevapla.py içindeki
dondurulmuş ISTEM metninin kendisidir; cevap da aynı mektup_yaz() ile
"Sayın öğrenci, ... / Kaynak: ..." biçimine konur.

Kullanım (proje kökünden):
  python src/model_karsilastirma.py dene      gemma3:27b qwen3:14b gemma3:4b
  python src/model_karsilastirma.py rag       gemma3:27b qwen3:14b gemma3:4b
  python src/model_karsilastirma.py tum_belge gemma3:27b

  dene      : S02 sorusunu her modele bir kez sorar, cevabı ve süreyi ekrana yazar.
  rag       : 40 test sorusu, ilk 3 parça  -> data/model_cevaplari_v1.csv
  tum_belge : 20 soru, üç belgenin tamamı  -> data/tum_belge_cevaplari_v1.csv

Ollama adresi OLLAMA_URL, yoksa OLLAMA_HOST ortam değişkeninden okunur
(varsayılan http://localhost:11434). Anahtar OPENAI_API_KEY'den eklenir. Laboratuvar adresi ve şifresi koda yazılmaz.
Biten (soru, model) satırları atlanır; yarıda kesilirse aynı komutla devam edilir.
"""
import ast
import csv
import os
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

import requests

KOK = Path(__file__).resolve().parent.parent
DATA = KOK / "data"
OLLAMA_URL = (os.environ.get("OLLAMA_URL") or os.environ.get("OLLAMA_HOST")
              or "http://localhost:11434").rstrip("/")
if "://" not in OLLAMA_URL:
    OLLAMA_URL = "http://" + OLLAMA_URL
_ANAHTAR = os.environ.get("OLLAMA_API_KEY") or os.environ.get("OPENAI_API_KEY")
BASLIK = {"Authorization": f"Bearer {_ANAHTAR}"} if _ANAHTAR else {}

RAG_DOSYA = DATA / "model_cevaplari_v1.csv"
RAG_ALANLAR = ["soru_no", "model", "saniye", "cevap"]
TUM_DOSYA = DATA / "tum_belge_cevaplari_v1.csv"
TUM_ALANLAR = ["soru_no", "duzen", "saniye", "cevap"]

BELGELER = [
    ("Staj Yönergesi", "staj_yonergesi.txt"),
    ("İME Yönergesi", "ime_yonergesi.txt"),
    ("Bilgisayar Mühendisliği Staj Kuralları", "bm_staj_kurallari.txt"),
]

RAG_NUM_CTX = 8192
TUM_NUM_CTX = 65536


def _cevapla_py_den_al():
    """cevapla.py'yi import etmeden (psycopg, sentence_transformers gerekmesin)
    ISTEM metnini ve alan_al/mektup_yaz fonksiyonlarını aynen alır."""
    kaynak = (KOK / "src" / "cevapla.py").read_text(encoding="utf-8")
    agac = ast.parse(kaynak)
    gerekli = {"ISTEM", "alan_al", "mektup_yaz"}
    secilen = []
    for dugum in agac.body:
        if isinstance(dugum, ast.Assign) and any(
            isinstance(h, ast.Name) and h.id == "ISTEM" for h in dugum.targets
        ):
            secilen.append(dugum)
        elif isinstance(dugum, ast.FunctionDef) and dugum.name in gerekli:
            secilen.append(dugum)
    ad_alani = {}
    exec(compile(ast.Module(body=secilen, type_ignores=[]), "cevapla.py", "exec"), ad_alani)
    eksik = gerekli - ad_alani.keys()
    if eksik:
        sys.exit(f"cevapla.py içinde bulunamadı: {', '.join(sorted(eksik))}")
    return ad_alani["ISTEM"], ad_alani["mektup_yaz"]


ISTEM, mektup_yaz = _cevapla_py_den_al()


def csv_oku(yol):
    with open(yol, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def satir_ekle(yol, alanlar, satir):
    yeni = not yol.exists()
    with open(yol, "a", encoding="utf-8-sig" if yeni else "utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";", lineterminator="\r\n")
        if yeni:
            w.writerow(alanlar)
        w.writerow([satir[a] for a in alanlar])


def biten_ciftler(yol, ikinci_alan):
    if not yol.exists():
        return set()
    return {(r["soru_no"], r[ikinci_alan]) for r in csv_oku(yol)}


def test_sorulari():
    sorular = [r for r in csv_oku(DATA / "test_seti_v1.csv") if r["set"] == "test"]
    if len(sorular) != 40:
        sys.exit(f"40 test sorusu bekleniyordu, {len(sorular)} bulundu.")
    return sorular


def alt_kume():
    yol = DATA / "alt_kume_20.csv"
    if not yol.exists():
        sys.exit("data/alt_kume_20.csv yok. Önce: python src/alt_kume_sec.py")
    idler = [r["id"] for r in csv_oku(yol)]
    if len(idler) != 20:
        sys.exit(f"Alt kümede 20 soru bekleniyordu, {len(idler)} var.")
    return idler


def parca_istemleri():
    """Her test sorusu için cevapla.istem_kur ile aynı biçimde istem kurar."""
    gruplar = defaultdict(list)
    for r in csv_oku(DATA / "getirilen_parcalar.csv"):
        gruplar[r["id"]].append(r)
    istemler = {}
    for sid, satirlar in gruplar.items():
        satirlar.sort(key=lambda r: int(r["sira"]))
        if [int(r["sira"]) for r in satirlar] != [1, 2, 3]:
            sys.exit(f"{sid} için parça sırası 1,2,3 değil.")
        bloklar = []
        for i, r in enumerate(satirlar, start=1):
            fikra_ek = f", fıkra {r['fikra']}" if r["fikra"] else ""
            bloklar.append(f"[{i}] {r['belge_adi']}, Madde {r['madde_no']}{fikra_ek}\n{r['icerik']}")
        istemler[sid] = ISTEM.format(soru=satirlar[0]["soru"], parcalar="\n\n".join(bloklar))
    return istemler


def tum_belge_istemi(soru):
    bloklar = []
    for i, (ad, dosya) in enumerate(BELGELER, start=1):
        metin = (DATA / dosya).read_text(encoding="utf-8-sig").strip()
        bloklar.append(f"[{i}] {ad}\n{metin}")
    return ISTEM.format(soru=soru, parcalar="\n\n".join(bloklar))


DUSUNCE = re.compile(r"<think>.*?</think>", re.S)


def modele_sor(model, metin, num_ctx):
    govde = {
        "model": model,
        "prompt": metin,
        "stream": False,
        "keep_alive": "15m",
        "options": {"temperature": 0, "num_ctx": num_ctx},
    }
    t0 = time.perf_counter()
    r = requests.post(f"{OLLAMA_URL}/api/generate", json=govde, headers=BASLIK, timeout=1800)
    sn = time.perf_counter() - t0
    r.raise_for_status()
    js = r.json()
    ham = DUSUNCE.sub("", js["response"]).split("</think>")[-1].strip()
    istem_token = js.get("prompt_eval_count")
    if istem_token and istem_token >= num_ctx - 8:
        print(f"  UYARI: istem {istem_token} token, num_ctx {num_ctx}. Metin kesilmiş olabilir.",
              flush=True)
    return ham, sn


def isit(model):
    """Modeli belleğe yükler; bu çağrının süresi ölçüme girmez."""
    print(f"[{model}] yükleniyor...", flush=True)
    modele_sor(model, "Merhaba", 512)


def dene(modeller):
    istem = parca_istemleri()["S02"]
    for m in modeller:
        isit(m)
        ham, sn = modele_sor(m, istem, RAG_NUM_CTX)
        print("=" * 70)
        print(f"{m}  {sn:.1f} sn")
        print(mektup_yaz(ham))


def rag(modeller):
    sorular = test_sorulari()
    istemler = parca_istemleri()
    eksik = [r["id"] for r in sorular if r["id"] not in istemler]
    if eksik:
        sys.exit(f"getirilen_parcalar.csv içinde olmayan sorular: {eksik}")
    biten = biten_ciftler(RAG_DOSYA, "model")
    for m in modeller:
        kalan = [r for r in sorular if (r["id"], m) not in biten]
        print(f"[{m}] kalan {len(kalan)}/40", flush=True)
        if not kalan:
            continue
        isit(m)
        for r in kalan:
            ham, sn = modele_sor(m, istemler[r["id"]], RAG_NUM_CTX)
            satir_ekle(RAG_DOSYA, RAG_ALANLAR,
                       {"soru_no": r["id"], "model": m, "saniye": f"{sn:.1f}",
                        "cevap": mektup_yaz(ham)})
            print(f"  {r['id']} {sn:.1f} sn", flush=True)
    print(f"BITTI -> {RAG_DOSYA.relative_to(KOK)}")


def tum_belge(modeller):
    if len(modeller) != 1:
        sys.exit("tum_belge tek modelle çalışır (büyük Gemma).")
    m = modeller[0]
    sorular = {r["id"]: r for r in test_sorulari()}
    idler = alt_kume()
    biten = {sid for sid, _ in biten_ciftler(TUM_DOSYA, "duzen")}
    kalan = [sid for sid in idler if sid not in biten]
    print(f"[{m}] tum_belge kalan {len(kalan)}/20", flush=True)
    if not kalan:
        print("BITTI")
        return
    isit(m)
    for sid in kalan:
        ham, sn = modele_sor(m, tum_belge_istemi(sorular[sid]["soru"]), TUM_NUM_CTX)
        satir_ekle(TUM_DOSYA, TUM_ALANLAR,
                   {"soru_no": sid, "duzen": "tum_belge", "saniye": f"{sn:.1f}",
                    "cevap": mektup_yaz(ham)})
        print(f"  {sid} {sn:.1f} sn", flush=True)
    print(f"BITTI -> {TUM_DOSYA.relative_to(KOK)}  (model: {m})")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 3 or sys.argv[1] not in ("dene", "rag", "tum_belge"):
        sys.exit(__doc__)
    {"dene": dene, "rag": rag, "tum_belge": tum_belge}[sys.argv[1]](sys.argv[2:])


if __name__ == "__main__":
    main()
