import re
from pathlib import Path
from pypdf import PdfReader

PDF = Path("data/bm_staj_kurallari.pdf")
KAYNAK = "https://euniversite.nku.edu.tr/kullanicidosyalari/1261/files/bilgisayar_staj_kurallari.pdf"
TARIH = "29.11.2026"

sayfalar = []
for sayfa in PdfReader(PDF).pages:
    satirlar = [s.strip() for s in (sayfa.extract_text() or "").splitlines()]
    satirlar = [s for s in satirlar if s and not re.fullmatch(r"\d{1,2}", s)]  # sayfa numaralarını at
    sayfalar.append("\n".join(satirlar))

metin = "\n".join(sayfalar)
Path("data/bm_staj_kurallari.txt").write_text(
    f"KAYNAK: {KAYNAK}\n(ALINMA TARİHİ: {TARIH})\n\n{metin}\n", encoding="utf-8"
)
print("Yazildi: data/bm_staj_kurallari.txt | karakter:", len(metin))