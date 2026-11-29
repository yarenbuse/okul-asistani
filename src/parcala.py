import json
import re
from collections import Counter
from pathlib import Path
from langchain_text_splitters import RecursiveCharacterTextSplitter

# (dosya, belge_kodu, belge_adi, bolum_kapsami)
BELGELER = [
    ("data/staj_yonergesi.txt", "staj_yonergesi", "Staj Yönergesi", "Tüm bölümler"),
    ("data/ime_yonergesi.txt", "ime_yonergesi", "İME Yönergesi", "Tüm bölümler"),
    ("data/bm_staj_kurallari.txt", "bm_staj_kurallari",
     "Bilgisayar Mühendisliği Staj Kuralları", "Bilgisayar Mühendisliği"),
]

re_bolum = re.compile(r"^([A-ZÇĞİÖŞÜ]+) BÖLÜM(?: (.+))?$")
re_madde = re.compile(r"^MADDE\s+(\d+)\s*[-–(]", re.IGNORECASE)
re_alt = re.compile(r"^(\(\d+\)|[a-zçğıöşü]\)|•)")
re_tarih = re.compile(r"ALINMA\s+TAR[İIıi]H[İIıi]\s*:?\s*(\d{1,2}\.\d{1,2}\.\d{4})")
re_fikra = re.compile(r"(?mi)^(?:MADDE\s+\d+\s*[-–]?\s*)?\((\d+)\)")

bolucu = RecursiveCharacterTextSplitter(
    chunk_size=800, chunk_overlap=100, separators=["\n", ". ", " "]
)


def oku(yol):
    ham = Path(yol).read_text(encoding="utf-8")
    satirlar = [re.sub(r"[ \t\u00a0]+", " ", s).strip() for s in ham.splitlines() if s.strip()]
    kaynak = satirlar[0].replace("KAYNAK:", "").strip()
    m = re_tarih.search("\n".join(satirlar[:3]))
    return satirlar, kaynak, (m.group(1) if m else None)


def maddeleri_cikar(satirlar):
    basla = next(i for i, s in enumerate(satirlar) if re_bolum.match(s) or re_madde.match(s))
    maddeler, mevcut = [], None
    bolum = bolum_baslik = baslik = None
    bolum_basligi_bekle = False
    for i in range(basla, len(satirlar)):
        s = satirlar[i]
        sonraki = satirlar[i + 1] if i + 1 < len(satirlar) else ""
        mb = re_bolum.match(s)
        baslik_adayi = (bool(re_madde.match(sonraki) or re_bolum.match(sonraki))
                        and len(s) <= 120 and not re_alt.match(s)
                        and not s.endswith((".", ";", ",")))
        if mb:
            if mevcut:
                maddeler.append(mevcut)
                mevcut = None
            bolum, bolum_baslik = f"{mb.group(1)} BÖLÜM", mb.group(2)
            bolum_basligi_bekle = mb.group(2) is None
        elif bolum_basligi_bekle:
            bolum_baslik, bolum_basligi_bekle = s, False
        elif (m := re_madde.match(s)):
            if mevcut:
                maddeler.append(mevcut)
            mevcut = {"madde_no": int(m.group(1)), "baslik": baslik, "bolum": bolum,
                      "bolum_baslik": bolum_baslik, "satirlar": [s]}
            baslik = None
        elif baslik_adayi:
            if mevcut:
                maddeler.append(mevcut)
                mevcut = None
            if bolum is None:      # bölümsüz belge: başlık sonraki maddeler için de geçerli
                bolum_baslik = s.rstrip(":")
            else:
                baslik = s
        elif mevcut:
            mevcut["satirlar"].append(s)
    if mevcut:
        maddeler.append(mevcut)
    return maddeler


def bloklara_bol(govde):
    """Uzun maddeyi, madde işaretli listelerin başlıklarından böler; kalanı karakter sayısına göre."""
    if len(govde) <= 1000:
        return [govde]
    satirlar = govde.split("\n")
    bloklar, blok = [], []
    for i, s in enumerate(satirlar):
        sonraki = satirlar[i + 1] if i + 1 < len(satirlar) else ""
        if s.endswith(":") and sonraki.startswith("•") and blok:
            bloklar.append("\n".join(blok))
            blok = []
        blok.append(s)
    bloklar.append("\n".join(blok))
    sonuc = []
    for b in bloklar:
        sonuc.extend([b] if len(b) <= 1000 else bolucu.split_text(b))
    return sonuc


parcalar = []
ozet = []
for yol, kod, ad, kapsam in BELGELER:
    satirlar, kaynak, tarih = oku(yol)
    maddeler = maddeleri_cikar(satirlar)
    nolar = [m["madde_no"] for m in maddeler]
    eksik = sorted(set(range(1, max(nolar) + 1)) - set(nolar))
    n0 = len(parcalar)
    for md in maddeler:
        ust = [ad]
        if md["bolum"]:
            ust.append(f"{md['bolum']} ({md['bolum_baslik']})" if md["bolum_baslik"] else md["bolum"])
        elif md["bolum_baslik"]:
            ust.append(md["bolum_baslik"])
        ust.append(f"Madde {md['madde_no']}" + (f" - {md['baslik']}" if md["baslik"] else ""))
        baslik_satiri = " | ".join(ust)
        for k, kisim in enumerate(bloklara_bol("\n".join(md["satirlar"])), start=1):
            fno = [int(x) for x in re_fikra.findall(kisim)]
            fikra = None
            if fno:
                fikra = str(fno[0]) if len(fno) == 1 else f"{fno[0]}-{fno[-1]}"
            ust_satir = baslik_satiri + (f" | fıkra {fikra}" if fikra else "")
            parcalar.append({
                "icerik": f"{ust_satir}\n{kisim}",
                "belge": kod, "belge_adi": ad, "bolum_kapsami": kapsam,
                "madde_no": md["madde_no"], "baslik": md["baslik"],
                "bolum": md["bolum"], "bolum_baslik": md["bolum_baslik"],
                "parca_no": k, "fikra": fikra,
                "kaynak": kaynak, "erisim_tarihi": tarih,
            })
    ozet.append((ad, len(maddeler), len(parcalar) - n0, eksik, tarih))

Path("data/parcalar.json").write_text(
    json.dumps(parcalar, ensure_ascii=False, indent=2), encoding="utf-8"
)

print("=== Ozet ===")
for ad, nm, np_, eksik, tarih in ozet:
    uyari = "" if tarih else "   <-- ERISIM TARIHI YOK"
    print(f"{ad}: {nm} madde, {np_} parca, eksik madde: {eksik}, erisim: {tarih}{uyari}")
uz = [len(p["icerik"]) for p in parcalar]
print("Toplam parca:", len(parcalar), "| uzunluk min/ort/maks:", min(uz), round(sum(uz) / len(uz)), max(uz))
print("Belgeye gore:", dict(Counter(p["belge"] for p in parcalar)))

print("\n=== Basligi bos olan maddeler ===")
for p in parcalar:
    if not p["baslik"] and p["parca_no"] == 1:
        print(f"{p['belge']} | Madde {p['madde_no']} | {p['bolum']}")

print("\n=== Iki parca ornegi (fikra kontrolu) ===")
for p in parcalar:
    if p["belge"] == "ime_yonergesi" and p["madde_no"] == 5 and p["parca_no"] in (1, 2, 16):
        print(p["icerik"].splitlines()[0])