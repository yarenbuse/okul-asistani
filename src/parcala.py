import json
import re
from collections import defaultdict
from pathlib import Path
from langchain_text_splitters import RecursiveCharacterTextSplitter

ham = Path("data/staj_yonergesi.txt").read_text(encoding="utf-8")
satirlar = [re.sub(r"[ \t\u00a0]+", " ", s).strip() for s in ham.splitlines() if s.strip()]

kaynak_url = satirlar[0].replace("KAYNAK:", "").strip()

# "İKİNCİ BÖLÜM" veya "ÜÇÜNCÜ BÖLÜM Stajlar ve Uygulama" (başlık aynı satırda olabilir)
re_bolum = re.compile(r"^([A-ZÇĞİÖŞÜ]+) BÖLÜM(?: (.+))?$")
re_madde = re.compile(r"^MADDE\s+(\d+)\s*-", re.IGNORECASE)
re_alt = re.compile(r"^(\(\d+\)|[a-zçğıöşü]\))")

basla = next(i for i, s in enumerate(satirlar) if re_bolum.match(s))

maddeler = []
mevcut = None
bolum = bolum_baslik = baslik = None
bolum_basligi_bekle = False

for i in range(basla, len(satirlar)):
    s = satirlar[i]
    sonraki = satirlar[i + 1] if i + 1 < len(satirlar) else ""
    mb = re_bolum.match(s)
    if mb:
        if mevcut:
            maddeler.append(mevcut)
            mevcut = None
        bolum = f"{mb.group(1)} BÖLÜM"
        bolum_baslik = mb.group(2)
        bolum_basligi_bekle = mb.group(2) is None
    elif bolum_basligi_bekle:
        bolum_baslik, bolum_basligi_bekle = s, False
    elif (m := re_madde.match(s)):
        if mevcut:
            maddeler.append(mevcut)
        mevcut = {"madde_no": int(m.group(1)), "baslik": baslik,
                  "bolum": bolum, "bolum_baslik": bolum_baslik, "satirlar": [s]}
        baslik = None
    elif (re_madde.match(sonraki) or re_bolum.match(sonraki)) and len(s) <= 80 and not re_alt.match(s):
        # madde başlığı (madde satırından veya bölüm satırından hemen önce gelebilir)
        if mevcut:
            maddeler.append(mevcut)
            mevcut = None
        baslik = s
    elif mevcut:
        mevcut["satirlar"].append(s)
if mevcut:
    maddeler.append(mevcut)

bolucu = RecursiveCharacterTextSplitter(
    chunk_size=800, chunk_overlap=100, separators=["\n", ". ", " "]
)

parcalar = []
for md in maddeler:
    govde = "\n".join(md["satirlar"])
    baslik_satiri = f"{md['bolum']} ({md['bolum_baslik']}) | Madde {md['madde_no']}"
    if md["baslik"]:
        baslik_satiri += f" - {md['baslik']}"
    kisimlar = [govde] if len(govde) <= 1000 else bolucu.split_text(govde)
    for k, kisim in enumerate(kisimlar, start=1):
        parcalar.append({
            "icerik": f"{baslik_satiri}\n{kisim}",
            "madde_no": md["madde_no"],
            "baslik": md["baslik"],
            "bolum": md["bolum"],
            "parca_no": k,
            "kaynak": kaynak_url,
        })

Path("data/parcalar.json").write_text(
    json.dumps(parcalar, ensure_ascii=False, indent=2), encoding="utf-8"
)

uzunluklar = [len(p["icerik"]) for p in parcalar]
bolunen = sorted({p["madde_no"] for p in parcalar if p["parca_no"] > 1})
print("Madde sayisi:", len(maddeler))
print("Parca sayisi:", len(parcalar))
print("Parca uzunlugu (min / ort / maks):",
      min(uzunluklar), round(sum(uzunluklar) / len(uzunluklar)), max(uzunluklar))
print("Birden fazla parcaya bolunen maddeler:", bolunen)

print("--- Bolum dagilimi ---")
dagilim = defaultdict(list)
for md in maddeler:
    dagilim[f"{md['bolum']} ({md['bolum_baslik']})"].append(md["madde_no"])
for b, nolar in dagilim.items():
    print(f"{b}: Madde {nolar[0]}-{nolar[-1]}")

print("--- Kontrol edilen maddeler ---")
for md in maddeler:
    if md["madde_no"] in (5, 6, 20, 21):
        govde = " ".join(md["satirlar"])
        print(f"Madde {md['madde_no']} | baslik: {md['baslik']} | gövde sonu: ...{govde[-60:]}")