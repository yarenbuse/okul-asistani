import re
from pathlib import Path

metin = Path("data/staj_yonergesi.txt").read_text(encoding="utf-8")
satirlar = [s for s in metin.splitlines() if s.strip()]

madde_no = [int(m.group(1)) for s in satirlar if (m := re.match(r"\s*MADDE\s+(\d+)", s))]
bolum = [s.strip() for s in satirlar if re.match(r"^[A-ZÇĞİÖŞÜ]+\s+BÖLÜM$", s.strip())]

print("Karakter:", len(metin))
print("Bos olmayan satir:", len(satirlar))
print("Bolum sayisi:", len(bolum), bolum)
print("Madde sayisi:", len(madde_no))
print("Ilk / son madde no:", madde_no[:1], madde_no[-1:])
eksik = sorted(set(range(1, max(madde_no) + 1)) - set(madde_no))
print("Eksik madde numaralari:", eksik)