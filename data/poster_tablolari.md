### Model tablosu (aynı 3 parça, aynı istem)

| Düzen | Soru sayısı | Doğruluk ort. (0–2) | Doğru madde oranı | Beklenen davranış oranı | Ort. saniye |
|---|---|---|---|---|---|
| Gemma 3 4B (demo) | 40 | 1,07 | %94 (32/34) | %82 | — |
| gpt-oss 20B | 20 | 1,50 | %100 (17/17) | %85 | 17,4 |
| Qwen3 4B | 20 | 1,40 | %94 (16/17) | %85 | 32,5 |
| Gemma 4 E4B | 20 | 1,75 | %100 (17/17) | %90 | 7,9 |

Gemma 3 4B satırında soru sayısı 40, diğer satırlarda 20'dir (aynı 20 soru). Gemma 3 4B'nin aynı 20 sorudaki doğruluk ortalaması: 1,15. Gemma 3 4B metni data/cevaplar_v1.csv dosyasındaki laptop cevaplarıdır. Süreler laboratuvarda aynı 20 sorunun ortalamasıdır; Gemma 3 4B laboratuvarda bulunmadığı için süresi yoktur (—). Doğru madde oranı yalnız beklenen maddesi olan sorularda hesaplandı (beklenen maddelerden en az biri gösterildiyse doğru). Rehberdeki büyük Gemma 3 laboratuvarda bulunmadığı için büyük model olarak gpt-oss 20B kullanıldı. gpt-oss 20B, Qwen3 4B sunucuda düşünme modu açık çalıştı; sürelerine düşünme dahildir. Demo modeli Gemma 3 4B'dir.

### Belge tablosu (gpt-oss 20B, aynı 20 soru)

| Düzen | Soru sayısı | Doğruluk ort. (0–2) | Doğru madde oranı | Beklenen davranış oranı | Ort. saniye |
|---|---|---|---|---|---|
| İlk 3 parça | 20 | 1,50 | %100 (17/17) | %85 | 17,4 |
| Üç belge bağlamda | 20 | 1,10 | %82 (14/17) | %80 | 58,4 |

İki satırda da soru sayısı 20, model gpt-oss 20B. Doğru madde oranı yalnız beklenen maddesi olan sorularda hesaplandı. Üç belge düzeninde bağlam 64 bin token'dır. S35 sorusunda model süre sınırında cevap üretemedi ve 0 puan aldı.
