import re
from pathlib import Path
from pypdf import PdfReader

for pdf in sorted(Path("data").glob("*.pdf")):
    r = PdfReader(pdf)
    print("=" * 60)
    print("Dosya:", pdf.name, "| sayfa:", len(r.pages))
    toplam = 0
    for i, sayfa in enumerate(r.pages, start=1):
        metin = sayfa.extract_text() or ""
        toplam += len(metin)
        print(f"  Sayfa {i}: {len(metin)} karakter")
    print("Toplam karakter:", toplam)

    tum = "\n".join((s.extract_text() or "") for s in r.pages)
    satirlar = [s.strip() for s in tum.splitlines() if s.strip()]
    madde = [s[:60] for s in satirlar if re.match(r"madde\s+\d+", s, re.IGNORECASE)]
    numarali = [s[:60] for s in satirlar if re.match(r"\d+[\.\)]\s", s)]
    print("'Madde N' ile baslayan satir:", len(madde), madde[:5])
    print("'1.' veya '1)' ile baslayan satir:", len(numarali), numarali[:5])
    print("--- ilk 800 karakter ---")
    print(tum[:800])