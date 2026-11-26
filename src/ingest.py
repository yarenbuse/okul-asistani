import json
import time
from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector
from psycopg.types.json import Jsonb
from sentence_transformers import SentenceTransformer

parcalar = json.loads(Path("data/parcalar.json").read_text(encoding="utf-8"))
kaynak = parcalar[0]["kaynak"]

model = SentenceTransformer("intfloat/multilingual-e5-base", device="cpu")

t0 = time.time()
metinler = [f"passage: {p['icerik']}" for p in parcalar]
vektorler = model.encode(metinler, normalize_embeddings=True, batch_size=8, show_progress_bar=False)
print(f"{len(parcalar)} parca vektorlestirildi, sure (sn): {time.time() - t0:.1f}")

with psycopg.connect("postgresql://okul:okul_sifre@localhost:5432/okul_asistani") as conn:
    register_vector(conn)
    conn.execute("DELETE FROM documents WHERE source = %s", (kaynak,))  # tekrar calistirilabilsin
    doc_id = conn.execute(
        "INSERT INTO documents (source, title) VALUES (%s, %s) RETURNING id",
        (kaynak, "Staj Yönergesi"),
    ).fetchone()[0]

    for idx, (p, v) in enumerate(zip(parcalar, vektorler)):
        conn.execute(
            "INSERT INTO chunks (document_id, chunk_index, page, content, embedding, metadata) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (doc_id, idx, None, p["icerik"], v,
             Jsonb({"madde_no": p["madde_no"], "baslik": p["baslik"],
                    "bolum": p["bolum"], "parca_no": p["parca_no"]})),
        )

    toplam = conn.execute("SELECT count(*) FROM chunks WHERE document_id = %s", (doc_id,)).fetchone()[0]
    boyut = conn.execute("SELECT DISTINCT vector_dims(embedding) FROM chunks").fetchall()
    ornek = conn.execute(
        "SELECT metadata->>'madde_no', metadata->>'parca_no', length(content) "
        "FROM chunks ORDER BY chunk_index LIMIT 5"
    ).fetchall()

print("Kaydedilen parca:", toplam)
print("Vektor boyutu (veritabaninda):", boyut)
print("Ilk 5 kayit (madde, parca, uzunluk):", ornek)