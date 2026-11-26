import psycopg, requests

conn = psycopg.connect("postgresql://okul:okul_sifre@localhost:5432/okul_asistani")
tablolar = [r[0] for r in conn.execute("select tablename from pg_tables where schemaname='public'")]
print("DB tablolari:", tablolar)
print("pgvector surumu:", conn.execute("select extversion from pg_extension where extname='vector'").fetchone()[0])

r = requests.post(
    "http://localhost:11434/api/generate",
    json={"model": "gemma3:4b", "prompt": "Staj nedir? Tek cumleyle acikla.", "stream": False},
    timeout=300,
)
d = r.json()
print("Model cevabi:", d["response"])
print("Toplam sure (sn):", round(d["total_duration"] / 1e9, 1))
print("Uretim hizi (token/sn):", round(d["eval_count"] / (d["eval_duration"] / 1e9), 2))
