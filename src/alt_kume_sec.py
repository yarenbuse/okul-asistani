"""40 test sorusundan 20 soruluk alt kümeyi seçer (Büşra, 1. Adım, 5. madde).

Seçim cevaplara bakmadan yapılır: her soru türünden yarısı, sabit tohumla.
Dosya bir kez yazılır; varsa üzerine yazmaz, numaralar değişmez.
"""
import csv
import random
import sys
from collections import defaultdict
from pathlib import Path

TOHUM = 20261221
CIKTI = Path("data/alt_kume_20.csv")


def csv_oku(yol):
    with open(yol, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def main():
    if CIKTI.exists():
        sys.exit(f"{CIKTI} zaten var. Numaralar sabittir, yeniden seçilmez.")
    test = [r for r in csv_oku("data/test_seti_v1.csv") if r["set"] == "test"]
    if len(test) != 40:
        sys.exit(f"40 test sorusu bekleniyordu, {len(test)} bulundu.")

    turler = defaultdict(list)
    for r in test:
        turler[r["tur"]].append(r)

    rng = random.Random(TOHUM)
    secilen = []
    for tur in sorted(turler):
        grup = sorted(turler[tur], key=lambda r: r["id"])
        secilen += rng.sample(grup, len(grup) // 2)
    secilen.sort(key=lambda r: r["id"])
    if len(secilen) != 20:
        sys.exit(f"20 soru bekleniyordu, {len(secilen)} seçildi.")

    with CIKTI.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";", lineterminator="\r\n")
        w.writerow(["id", "tur", "beklenen_davranis"])
        for r in secilen:
            w.writerow([r["id"], r["tur"], r["beklenen_davranis"]])
    print(f"Yazildi: {CIKTI} ({len(secilen)} soru, tohum {TOHUM})")
    print(" ".join(r["id"] for r in secilen))


if __name__ == "__main__":
    main()
