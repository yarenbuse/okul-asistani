import time
import numpy as np
from sentence_transformers import SentenceTransformer

t0 = time.time()
model = SentenceTransformer("intfloat/multilingual-e5-base", device="cpu")
print("Model yukleme suresi (sn):", round(time.time() - t0, 1))

parcalar = [
    "passage: Çorlu Mühendislik Fakültesi öğrencilerinin mezuniyete hak kazanabilmeleri için en az 60 iş günü staj yapmaları zorunludur.",
    "passage: Öğrenci staja başlamadan en az 1 gün önce sigortalı işe giriş bildirgesi düzenlenerek SGK'a bildirilir.",
    "passage: Bu yönergeyi Tekirdağ Namık Kemal Üniversitesi Rektörü yürütür.",
]
sorular = [
    "query: Staj kaç iş günü?",
    "query: Sigorta girişini kim yapar?",
    "query: Yemekhane saat kaçta açılıyor?",
]

t0 = time.time()
p_vek = model.encode(parcalar, normalize_embeddings=True)
q_vek = model.encode(sorular, normalize_embeddings=True)
print("Kodlama suresi (sn):", round(time.time() - t0, 2))

print("Vektor boyutu:", p_vek.shape[1])
print("Vektor normu:", round(float(np.linalg.norm(p_vek[0])), 3))

benzerlik = q_vek @ p_vek.T
print("\nKosinus benzerligi (satir = soru, sutun = parca 1-2-3):")
for soru, satir in zip(sorular, benzerlik):
    print(f"{soru[7:]:<36}", np.round(satir, 3))