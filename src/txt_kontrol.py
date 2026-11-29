import re
from pathlib import Path

for yol in sorted(Path("data").glob("*.txt")):
    metin = yol.read_text(encoding="utf-8")
    satirlar = [s.strip() for s in metin.splitlines() if s.strip()]

    madde_no = [int(m.group(1)) for s in satirlar
                if (m := re.match(r"MADDE\s+(\d+)", s, re.IGNORECASE))]
    ek_gecici = [s[:40] for s in satirlar
                 if re.match(r"(GEÇİCİ|EK)\s+MADDE", s, re.IGNORECASE)]
    bolum = [s[:50] for s in satirlar if re.match(r"^[A-ZÇĞİÖŞÜ]+ BÖLÜM\b", s)]

    print("=" * 60)
    print("Dosya:", yol.name)
    print("Karakter:", len(metin), "| Bos olmayan satir:", len(satirlar))
    print("Bolum sayisi:", len(bolum), bolum)
    print("Madde sayisi:", len(madde_no), "| ilk / son:", madde_no[:1], madde_no[-1:])
    if madde_no:
        eksik = sorted(set(range(1, max(madde_no) + 1)) - set(madde_no))
        print("Eksik madde numaralari:", eksik)
    print("Gecici / ek madde satirlari:", ek_gecici)
    print("--- ilk 300 karakter ---")
    print(metin[:300])