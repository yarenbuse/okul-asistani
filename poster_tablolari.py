"""Doldurulmuş data/puanlama_v1.csv dosyasından iki poster tablosunu üretir.

Kullanım (proje kökünden):
  python src/poster_tablolari.py gpt-oss:20b qwen3:4b gemma4:e4b

  İlk model büyük modeldir (belge tablosu onunla); hepsi model tablosuna girer.

Çıktı: data/poster_tablolari.md (ekrana da basar)

Süreler laboratuvar dosyalarından gelir (laptop süresi aramayı da içerdiği için
kullanılmaz) ve her satırda aynı 20 sorunun ortalamasıdır.
"""
import csv
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
REFERANS = "gemma3:4b_rag"


def csv_oku(yol):
    try:
        with open(yol, encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f, delimiter=";"))
    except UnicodeDecodeError:  # Excel'de "CSV (noktalı virgülle ayrılmış)" olarak kaydedilmişse
        with open(yol, encoding="cp1254", newline="") as f:
            return list(csv.DictReader(f, delimiter=";"))


def kontrol(satirlar):
    hatalar = []
    for r in satirlar:
        yer = f"{r['soru_no']}/{r['duzen']}"
        if r["dogruluk"].strip() not in ("0", "1", "2"):
            hatalar.append(f"{yer} dogruluk")
        if r["davranis_tuttu"].strip() not in ("0", "1"):
            hatalar.append(f"{yer} davranis_tuttu")
        dm = r["dogru_madde"].strip()
        if r["beklenen_madde"].strip():
            if dm not in ("0", "1"):
                hatalar.append(f"{yer} dogru_madde")
        elif dm:
            hatalar.append(f"{yer} dogru_madde (beklenen madde yok, boş olmalı)")
    if hatalar:
        sys.exit(f"{len(hatalar)} eksik/hatalı puan: {', '.join(hatalar[:15])}")


def virgul(x, b):
    return f"{x:.{b}f}".replace(".", ",")


def ozet(satirlar, saniyeler):
    n = len(satirlar)
    dog = sum(int(r["dogruluk"]) for r in satirlar) / n
    madde = [int(r["dogru_madde"]) for r in satirlar if r["beklenen_madde"].strip()]
    davr = sum(int(r["davranis_tuttu"]) for r in satirlar) / n
    sn = virgul(sum(saniyeler) / len(saniyeler), 1) if saniyeler else "—"
    madde_s = f"%{100 * sum(madde) / len(madde):.0f} ({sum(madde)}/{len(madde)})" if madde else "—"
    return [str(n), virgul(dog, 2), madde_s, f"%{100 * davr:.0f}", sn]


def tablo(baslik, basliklar, satirlar, not_):
    s = [f"### {baslik}", "", "| " + " | ".join(basliklar) + " |",
         "|" + "|".join("---" for _ in basliklar) + "|"]
    s += ["| " + " | ".join(r) + " |" for r in satirlar]
    return "\n".join(s + ["", not_, ""])


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    modeller = sys.argv[1:]
    buyuk = modeller[0]  # belge tablosu bu modelle
    puan = csv_oku(DATA / "puanlama_v1.csv")
    kontrol(puan)
    alt = {r["id"] for r in csv_oku(DATA / "alt_kume_20.csv")}

    def duzen(d):
        return [r for r in puan if r["duzen"] == d]

    lab = csv_oku(DATA / "model_cevaplari_v1.csv")

    def lab_sn(model):
        return [float(r["saniye"]) for r in lab if r["model"] == model and r["soru_no"] in alt]

    tum = [r for r in csv_oku(DATA / "tum_belge_cevaplari_v1.csv") if r["soru_no"] in alt]
    tum_sn = [float(r["saniye"]) for r in tum]
    tum_bos = [r["soru_no"] for r in tum if r["cevap"].split("\n")[0].strip() == "Sayın öğrenci,"]

    ref = duzen(REFERANS)
    t = duzen("tum_belge")
    kontrol_list = [(REFERANS, ref, 40), ("tum_belge", t, 20)]
    kontrol_list += [(m, duzen(f"{m}_rag"), 20) for m in modeller]
    for ad, liste, beklenen in kontrol_list:
        if len(liste) != beklenen:
            sys.exit(f"{ad}: {beklenen} satır bekleniyordu, {len(liste)} var.")

    ADLAR = {"gpt-oss:20b": "gpt-oss 20B", "qwen3:4b": "Qwen3 4B", "gemma4:e4b": "Gemma 4 E4B",
             "qwen3.5:9b": "Qwen3.5 9B"}
    sutun = ["Düzen", "Soru sayısı", "Doğruluk ort. (0–2)", "Doğru madde oranı",
             "Beklenen davranış oranı", "Ort. saniye"]
    satirlar = [["Gemma 3 4B (demo)"] + ozet(ref, lab_sn("gemma3:4b"))]
    satirlar += [[ADLAR.get(m, m)] + ozet(duzen(f"{m}_rag"), lab_sn(m)) for m in modeller]
    dusunen = [ADLAR.get(m, m) for m in modeller if m.startswith(("qwen3", "gpt-oss"))]
    model_t = tablo(
        "Model tablosu (aynı 3 parça, aynı istem)", sutun, satirlar,
        "Gemma 3 4B satırında soru sayısı 40, diğer satırlarda 20'dir (aynı 20 soru). "
        f"Gemma 3 4B'nin aynı 20 sorudaki doğruluk ortalaması: {ozet([r for r in ref if r['soru_no'] in alt], [])[1]}. "
        "Gemma 3 4B metni data/cevaplar_v1.csv dosyasındaki laptop cevaplarıdır. "
        "Süreler laboratuvarda aynı 20 sorunun ortalamasıdır; Gemma 3 4B laboratuvarda bulunmadığı için süresi yoktur (—). "
        "Doğru madde oranı yalnız beklenen maddesi olan sorularda hesaplandı "
        "(beklenen maddelerden en az biri gösterildiyse doğru). "
        f"Rehberdeki büyük Gemma 3 laboratuvarda bulunmadığı için büyük model olarak {ADLAR.get(buyuk, buyuk)} kullanıldı. "
        + (f"{', '.join(dusunen)} sunucuda düşünme modu açık çalıştı; sürelerine düşünme dahildir. " if dusunen else "")
        + "Demo modeli Gemma 3 4B'dir.")
    b = duzen(f"{buyuk}_rag")
    belge_t = tablo(
        f"Belge tablosu ({ADLAR.get(buyuk, buyuk)}, aynı 20 soru)", sutun,
        [["İlk 3 parça"] + ozet(b, lab_sn(buyuk)),
         ["Üç belge bağlamda"] + ozet(t, tum_sn)],
        f"İki satırda da soru sayısı 20, model {ADLAR.get(buyuk, buyuk)}. "
        "Doğru madde oranı yalnız beklenen maddesi olan sorularda hesaplandı. "
        "Üç belge düzeninde bağlam 64 bin token'dır. "
        + (f"{', '.join(tum_bos)} sorusunda model süre sınırında cevap üretemedi ve 0 puan aldı."
           if tum_bos else ""))
    metin = model_t + "\n" + belge_t
    (DATA / "poster_tablolari.md").write_text(metin, encoding="utf-8")
    print(metin)


if __name__ == "__main__":
    main()
