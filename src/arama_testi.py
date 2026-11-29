import time

import psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

# (soru, doğru cevabın bulunması beklenen madde numaraları)
SORULAR = [
    ("Mezuniyet için kaç iş günü staj yapmam gerekiyor?", {6}),
    ("Stajı yaz tatilinde mi yapmalıyım, dönem içinde yapabilir miyim?", {6}),
    ("İkinci öğretim öğrencileri stajı ne zaman yapabilir?", {6}),
    ("Staja başlamadan önce hangi belgeleri hazırlamam gerekir?", {9, 15}),
    ("Staj sigortamı kim yaptırır, ne zaman bildirilir?", {20, 9}),
    ("Pratik Çalışma Belgesi nedir, kim gönderir?", {15, 16}),
    ("Staj defterini nasıl hazırlamalıyım?", {13}),
    ("Staj dosyamı ne zaman ve nereye teslim etmeliyim?", {14}),
    ("Staj dosyamda eksik çıkarsa ne olur?", {16}),
    ("Stajda devamsızlık yaparsam ne olur, mazeret bildirebilir miyim?", {12}),
    ("Yurt dışında staj yapabilir miyim?", {18}),
    ("Staj yerini kendim mi bulmam gerekiyor?", {8}),
    # alakasız sorular (yönergede cevabı yok)
    ("Yemekhane saat kaçta açılıyor?", set()),
    ("Bana ödevimi yazar mısın?", set()),
]

model = SentenceTransformer("intfloat/multilingual-e5-base", device="cpu")
conn = psycopg.connect("postgresql://okul:okul_sifre@localhost:5432/okul_asistani")
register_vector(conn)

ilgili = ilk = ucte = 0
for no, (soru, beklenen) in enumerate(SORULAR, start=1):
    t0 = time.time()
    v = model.encode(f"query: {soru}", normalize_embeddings=True)
    satirlar = conn.execute(
        "SELECT metadata->>'madde_no', metadata->>'parca_no', metadata->>'baslik', "
        "1 - (embedding <=> %s) FROM chunks ORDER BY embedding <=> %s LIMIT 3",
        (v, v),
    ).fetchall()
    ms = (time.time() - t0) * 1000

    nolar = [int(r[0]) for r in satirlar]
    if beklenen:
        ilgili += 1
        ilk_dogru = nolar[0] in beklenen
        ucte_dogru = any(n in beklenen for n in nolar)
        ilk += ilk_dogru
        ucte += ucte_dogru
        durum = "DOGRU" if ilk_dogru else ("TOP-3" if ucte_dogru else "YANLIS")
    else:
        durum = "ALAKASIZ"

    print(f"{no:2d}. {soru}  [{durum}]  beklenen: {sorted(beklenen) or '-'}  ({ms:.0f} ms)")
    for r in satirlar:
        print(f"      Madde {r[0]:>2} / parca {r[1]} / skor {r[3]:.3f} | {r[2] or '-'}")

print()
print(f"Ilk sonuc dogru: {ilk}/{ilgili}")
print(f"Ilk 3 sonucta dogru madde var: {ucte}/{ilgili}")