"""Okul Asistanı web arayüzü.

Çalıştırma (repo kökünden): python -m uvicorn src.arayuz.app:app --port 8000

Cevap üretimi tamamen src/cevapla.py içindeki cevapla(soru, conn, model) ile yapılır.
İstem, K, model ve temperature orada sabittir; burada hiçbirine dokunulmaz.
"""
import csv
import logging
import re
import threading
from contextlib import asynccontextmanager
from pathlib import Path

import psycopg
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pgvector.psycopg import register_vector
from pydantic import BaseModel
from sentence_transformers import SentenceTransformer

from src.cevapla import DB, cevapla
from src.arayuz.kontrol import kontrol_et

KOK = Path(__file__).resolve().parents[2]
STATIC = Path(__file__).resolve().parent / "static"
TEST_SETI = KOK / "data" / "test_seti_v1.csv"
EMBED_MODELI = "intfloat/multilingual-e5-base"  # src/cevapla.py main() ile aynı

# Örnek düğmeler: yalnızca geliştirme kümesinden. S43 = yönlendirme, S48 = ret (kapsam dışı).
ORNEK_IDLER = ["S01", "S10", "S23", "S26", "S43", "S48"]

HATA_METNI = "Şu an cevap üretilemedi, lütfen tekrar deneyin."
YONLENDIRME_METNI = "Cevap bulunamadı. Lütfen bölüm staj komisyonuna veya ilgili birime sorun."
KAYNAK_AYRACI = "\n\nKaynak:"  # src/cevapla.py mektup_yaz() çıktısındaki ayraç
# Model bazen cevabın içine **KAYNAK:** / KAYNAK: yazar; cevap kartında yalnızca asıl metin kalır.
KAYNAK_ETIKETI = re.compile(r"(?is)(?:\s+|^)(?:\*{1,2}\s*)?kaynak(?:\s*\*{1,2})?\s*:")

log = logging.getLogger("uvicorn.error")
durum = {"model": None, "conn": None}
kilit = threading.Lock()


def baglan():
    conn = psycopg.connect(DB, autocommit=True)
    register_vector(conn)
    return conn


def cevap_kartina_ayikla(cevap):
    """Cevap kartında kaynak etiketini ve sonrasını göstermez."""
    m = KAYNAK_ETIKETI.search(cevap)
    if not m:
        return cevap
    return cevap[: m.start()].rstrip()


def ornekleri_oku():
    with open(TEST_SETI, encoding="utf-8-sig", newline="") as f:
        satirlar = {r["id"]: r for r in csv.DictReader(f, delimiter=";")}
    ornekler = []
    for i in ORNEK_IDLER:
        r = satirlar.get(i)
        if r and r["set"] == "geliştirme":  # test sorusu asla düğme olmaz
            ornekler.append({"id": i, "soru": r["soru"]})
    return ornekler


@asynccontextmanager
async def lifespan(app):
    for s in kontrol_et():
        log.warning("KONTROL: %s", s)
    log.info("Embedding modeli yükleniyor: %s", EMBED_MODELI)
    durum["model"] = SentenceTransformer(EMBED_MODELI, device="cpu")
    try:
        durum["conn"] = baglan()
    except Exception as e:
        log.error("Veritabanı bağlantısı kurulamadı: %s", e)
    app.state.ornekler = ornekleri_oku()
    yield
    if durum["conn"] is not None:
        durum["conn"].close()


app = FastAPI(title="Okul Asistanı", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


class Soru(BaseModel):
    soru: str


@app.get("/")
def ana_sayfa():
    return FileResponse(STATIC / "index.html")


@app.get("/api/ornekler")
def ornekler():
    return app.state.ornekler


@app.post("/api/sor")
def sor(girdi: Soru):  # def: FastAPI bunu iş parçacığı havuzunda çalıştırır
    soru = girdi.soru.strip()
    if not soru:
        return JSONResponse({"durum": "hata", "hata": "Lütfen bir soru yazın."}, status_code=400)
    try:
        with kilit:
            if durum["conn"] is None or durum["conn"].closed or durum["conn"].broken:
                durum["conn"] = baglan()
            metin, satirlar = cevapla(soru, durum["conn"], durum["model"])
    except Exception:
        log.exception("Cevap üretilemedi")
        return JSONResponse({"durum": "hata", "hata": HATA_METNI}, status_code=503)

    # İki karta bölmek için mektup_yaz() ayracı kullanılır; ham metin "metin" alanında durur.
    i = metin.find(KAYNAK_AYRACI)
    cevap, kaynak = (metin[:i], metin[i + 2:]) if i >= 0 else (metin, "")
    cevap_goster = cevap_kartina_ayikla(cevap)

    # Yönlendirme yalnızca: arama hiç parça getirmediyse ya da model cevap üretmediyse.
    # Model cevap yazıp KAYNAK satırını boş bıraktıysa (kayıtlı 40 cevabın 12'si) cevap
    # yönlendirmeye çevrilmez; boş "Kaynak:" satırı olduğu gibi gösterilir.
    parca_yok = not satirlar
    cevap_bos = cevap_goster.strip() in ("", "Sayın öğrenci,")
    if parca_yok or cevap_bos:
        # Yönlendirmede madde gösterilmez (yanıltıcı olmasın); ham metin "metin" alanında durur.
        return {"durum": "yonlendirme", "cevap": YONLENDIRME_METNI, "kaynak": "", "metin": metin}
    return {"durum": "cevap", "cevap": cevap_goster, "kaynak": kaynak, "metin": metin}
