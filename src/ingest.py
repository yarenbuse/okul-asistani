import json
import time
from collections import defaultdict
from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector
from psycopg.types.json import Jsonb
from sentence_transformers import SentenceTransformer

parcalar = json.loads(Path("data/parcalar.json").read_text(encoding="utf-8"))

model = SentenceTransformer("intfloat/multilingual-e5-base", device="cpu")
t0 = time.time()
vektorler = model.encode([f"passage: {p['icerik']}" for p in parcalar],
                         normalize_embeddings=True, batch_size=8, show_progress_bar=False)
print(f"{len(parcalar)} parca vektorlestirildi, sure (sn): {time.time() - t0:.1f}")

belgeler = defaultdict(list)
for p, v in zip(parcalar, vektorler):
    belgeler[p["belge"]].append((p, v))

with psycopg.connect("postgresql://okul:okul_sifre@localhost:5432/okul_asistani") as conn:
    register_vector(conn)
    conn.execute("DELETE FROM documents")  # eski kayitlar silinir (chunks CASCADE ile gider)
    for kod, liste in belgeler.items():
        ilk = liste[0][0]
        doc_id = conn.execute(
            "INSERT INTO documents (source, title) VALUES (%s, %s) RETURNING id",
            (ilk["kaynak"], ilk["belge_adi"]),
        ).fetchone()[0]
        for idx, (p, v) in enumerate(liste):
            conn.execute(
                "INSERT INTO chunks (document_id, chunk_index, page, content, embedding, metadata) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (doc_id, idx, None, p["icerik"], v, Jsonb({
                    "belge": p["belge"], "belge_adi": p["belge_adi"],
                    "bolum_kapsami": p["bolum_kapsami"], "madde_no": p["madde_no"],
                    "baslik": p["baslik"], "bolum": p["bolum"],
                    "parca_no": p["parca_no"], "fikra": p.get("fikra"),
                    "erisim_tarihi": p["erisim_tarihi"],
                })),
            )
    ozet = conn.execute(
        "SELECT d.title, count(c.id) FROM documents d JOIN chunks c ON c.document_id = d.id "
        "GROUP BY d.title ORDER BY d.title"
    ).fetchall()
    boyut = conn.execute("SELECT DISTINCT vector_dims(embedding) FROM chunks").fetchall()

print("Veritabaninda:", ozet)
print("Vektor boyutu:", boyut)