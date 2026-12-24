# Okul Asistanı

Staj yönergesine dayanarak öğrenci sorularını otomatik yanıtlayan, tamamen yerel çalışan RAG tabanlı yapay zekâ asistanı (bitirme projesi).

## Kullanılan araçlar
- PostgreSQL 16 + pgvector (Docker Compose)
- Ollama (Gemma 3 4B)
- multilingual-e5-base (embedding)
- Python 3.12

## Kurulum
1. `docker compose up -d` ile veritabanını başlat.
2. `ollama pull gemma3:4b` ile modeli indir.
3. `python -m venv venv`, `venv\Scripts\activate`, `pip install -r requirements.txt`
4. `python src\parcala.py` ile yönergeyi parçala.
5. `python src\ingest.py` ile parçaları veritabanına kaydet.

## Durum
- Faz 1 (altyapı): tamamlandı
- Faz 2 (doküman hazırlama): arama testi hariç tamamlandı
- Faz 3–8: planlanıyor

## Web arayüzü
1. `docker compose up -d` ve `ollama serve` açık olsun; `python -m src.arayuz.kontrol` ile kontrol edin.
2. Repo kökünden: `python -m uvicorn src.arayuz.app:app --port 8000`
3. Tarayıcıda http://localhost:8000 açın (logo için `src/arayuz/static/nku-logo.png` koyun).
