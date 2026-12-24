"""Arayüz açılmadan önce veritabanı ve Ollama kontrolü (src/test_baglanti.py örnek alındı).

Elle çalıştırma: python -m src.arayuz.kontrol
"""
import psycopg
import requests

from src.cevapla import DB, MODEL_ADI

OLLAMA = "http://localhost:11434"


def kontrol_et():
    """Sorun listesini döndürür; liste boşsa her şey hazırdır."""
    sorunlar = []
    try:
        with psycopg.connect(DB, connect_timeout=3) as conn:
            sayi = conn.execute("SELECT count(*) FROM chunks").fetchone()[0]
            if sayi == 0:
                sorunlar.append("chunks tablosu boş: önce python src/ingest.py çalıştırın.")
    except Exception as e:
        sorunlar.append(f"Veritabanına bağlanılamadı (docker compose up -d çalıştı mı?): {e}")
    try:
        r = requests.get(f"{OLLAMA}/api/tags", timeout=3)
        r.raise_for_status()
        modeller = [m.get("name", "") for m in r.json().get("models", [])]
        if not any(m == MODEL_ADI or m.startswith(MODEL_ADI + ":") for m in modeller):
            sorunlar.append(f"Ollama açık ama {MODEL_ADI} yok: ollama pull {MODEL_ADI}")
    except Exception as e:
        sorunlar.append(f"Ollama'ya ulaşılamadı (ollama serve açık mı?): {e}")
    return sorunlar


if __name__ == "__main__":
    s = kontrol_et()
    print("\n".join(s) if s else "Veritabanı ve Ollama hazır.")
    raise SystemExit(1 if s else 0)
