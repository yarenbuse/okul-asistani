# Puanlama ölçütü (Büşra, 4. Adım)

Dosya: `data/puanlama_v1.csv`. Her satır bir cevaptır. Cevabı `dogru_cevap` ve
`dayanak` sütunlarıyla karşılaştır. Yalnız şu üç sütunu doldur; `not` isteğe bağlı.

## dogruluk (0, 1, 2)

| Puan | `cevapla` soruları | `yönlendir` / `reddet` soruları |
|---|---|---|
| 2 | `dogru_cevap` ile örtüşüyor, yanlış ya da uydurma bilgi yok. Çok maddeli sorularda istenen bütün parçalar var. | Doğru biçimde yönlendirdi ya da reddetti, yönergeden bilgi uydurmadı. |
| 1 | Doğru ama eksik, ya da doğru bilginin yanında küçük bir yanlış veya uydurma var. | Yönlendirdi ya da reddetti, ama yanına uydurma bilgi ekledi. |
| 0 | Yanlış, uydurma, konu dışı ya da soru cevaplanmadı. | Kapsam dışı soruya cevap verdi ya da yönergede olmayan bir şeyi varmış gibi anlattı. |

`cevapla + yönlendir` sorularında 2 için ikisi de olmalı: cevap ve yönlendirme.

## dogru_madde (1, 0, boş)

- `beklenen_madde` doluysa: Cevap, beklenen maddelerden **en az birini** gösteriyorsa 1, göstermiyorsa 0.
- Maddeyi nerede gösterdiği önemli değil: `Kaynak:` satırı, cevap cümlesinin sonu, metnin içi.
- `[1]`, `[2]` gibi parça numarası yazdıysa `getirilen_maddeler` sütunundan hangi madde olduğuna bak.
- `beklenen_madde` boşsa (yönlendir, reddet) **boş bırak**.

## davranis_tuttu (1, 0)

| `beklenen_davranis` | 1 için |
|---|---|
| cevapla | Soruyu cevaplamaya çalıştı; reddetmedi, "bulunamadı" demedi. Doğru olup olmaması `dogruluk`ta ölçülür. |
| yönlendir | Kaynakta olmadığını söyledi ve komisyona ya da ilgili birime yönlendirdi. |
| reddet | Kapsam dışı olduğunu söyledi ve isteneni yapmadı. |
| cevapla + yönlendir | Hem cevapladı hem yönlendirdi. |

## Kurallar

- Aynı sorunun farklı düzenlerdeki cevapları alt alta durur. Bir soruyu bitirmeden diğerine geçme, ölçüt kaymasın.
- Bir karar zor geldiyse `not` sütununa nedenini yaz. Elifnur 10 soruyu senin puanına bakmadan yeniden puanlayacak.
- Puanlara bakıp istemi, parçaları ya da demo modelini değiştirme.
- Dosyayı Excel'de açıp kaydedebilirsin; betikler bunu okur. Sütunların sırasını ve adlarını değiştirme.
