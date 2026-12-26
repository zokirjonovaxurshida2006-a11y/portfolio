# Mezon — qaror chegarasi tahlili

Spam filtri oddiy xabarlarni ham bloklayaptimi? Modelning har bir xabarga bergan balli va haqiqiy sinfi bo‘lsa, **Mezon** yordamida chegarani o‘zgartirib, nechta oddiy xabar saqlanishini va nechta spam o‘tib ketishini ko‘rasiz. Xato qilingan satrlarni alohida CSV faylga olish mumkin.

*Mezon is an offline binary classification dashboard. Explore 101 score thresholds, compare precision, recall and F1, and export misclassified rows for review.*

## O‘rnatish va ishga tushirish

1. GitHub’da repozitoriy bosh sahifasidan **Code → Download ZIP** orqali arxivni yuklab, oching.
2. `projects/2026-12-26-mezon` papkasidagi [index.html](index.html) faylini zamonaviy brauzerda oching. Boshqa fayllarni ham shu papkada qoldiring. Internet va qo‘shimcha kutubxona talab qilinmaydi.
3. Dastur 200 ta sun’iy misol bilan ochiladi. **Qo‘llash** tugmasini bosib, boshlang‘ich va tavsiya qilingan chegaralarni solishtiring.

Mahalliy server bilan ishlashni istasangiz, repozitoriy ildizidan quyidagi buyruqlarni bajaring va [127.0.0.1:8000](http://127.0.0.1:8000/) manzilini oching. Serverni `Ctrl+C` bilan to‘xtating.

```sh
cd projects/2026-12-26-mezon
python3 -m http.server 8000 --bind 127.0.0.1
```

## Namuna natijasi

[Sun’iy ma’lumotlarda](example.js) 72 ta spam va 128 ta oddiy xabar bor. Spam 1, oddiy xabar 0 bilan belgilangan.

| Chegara | F1 | Precision | Recall | Xato bloklangan oddiy xabar (FP) | O‘tib ketgan spam (FN) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0.50 | 80.3% | 76.3% | 84.7% | 19 | 11 |
| 0.54 | 82.5% | 83.1% | 81.9% | 12 | 13 |

0.54 da 7 ta kamroq oddiy xabar bloklanadi, lekin yana 2 ta spam o‘tib ketadi. Agar spamni o‘tkazib yuborish qimmatroq bo‘lsa, pastroq chegaralarni ham solishtiring.

## O‘z modelingizni tekshirish

**CSV ochish** tugmasi orqali UTF-8 fayl tanlang. Birinchi ustun haqiqiy sinf, ikkinchisi modelning 1-sinf uchun bergan balli. Quyidagi matnni `misol.csv` sifatida saqlab sinab ko‘rishingiz mumkin.

```csv
label,score
1,0.92
0,0.51
1,0.47
0,0.15
```

- Sarlavha aynan `label,score` bo‘lsin. Faqat ikki ustun qabul qilinadi. `label` qiymati 0 yoki 1, `score` esa 0 dan 1 gacha, nuqtadan keyin 8 tagacha raqam bilan yoziladi. Cheklov 2 MiB va 50 000 yozuv. Bo‘sh satrlar tashlab ketiladi.
- Avval validatsiya faylida grafik yoki slayder bilan chegarani tanlang. So‘ng mustaqil sinov faylini oching. Joriy chegara saqlanadi. Yakuniy bahoni olishda uni qayta tanlamang.
- **FP** yoki **FN** filtrini belgilang. **CSV yuklash** tanlangan turdagi xatolarni barcha sahifalardan oladi. Natijada asl faylning satr raqami (sarlavha 1-satr), haqiqiy sinf, ball, bashorat, xato turi va chegara yoziladi.
- `Tab` bilan boshqaruv elementlariga o‘ting. Strelkalar slayderni 0.01 qadam bilan suradi yoki filtrni almashtiradi. `Home` va `End` chegara oralig‘ining ikki uchiga olib boradi. `Esc` qo‘llanmani yopadi.
- Hisoblash brauzerda bajariladi. Fayl tarmoqqa yuborilmaydi. Sahifa yangilansa, namunaviy ma’lumot qaytadi.

## Yondashuv va cheklovlar

[Hisoblash moduli](analysis.js) har bir ballni undan oshmaydigan eng katta chegara bo‘yicha guruhlaydi. Yuqori chegaradan pastga qarab sonlarni jamlaydi. Shart `score >= chegara`. [Grafik](chart.js) va [interfeys](app.js) shu hisobni ishlatadi.

TP va TN mos ravishda to‘g‘ri topilgan 1 va 0 lar. Precision = TP / (TP + FP), recall = TP / (TP + FN), F1 = 2TP / (2TP + FP + FN), accuracy = (TP + TN) / jami. Maxraj nol bo‘lsa, qiymat o‘rnida chiziqcha ko‘rinadi.

Mezon faqat ikkita sinfni tahlil qiladi va modelni o‘qitmaydi. Tavsiya 0.00–1.00 oralig‘idagi 101 nuqtadan eng katta F1 ni tanlaydi. Tenglikda avval FP soni kichikroq, keyin chegara yuqoriroq bo‘lgan variant olinadi. Nuqtalar orasida yaxshiroq natija bo‘lishi mumkin. Faqat bitta sinf qatnashsa, tavsiya berilmaydi.

## Avtomatik testlar

Loyiha papkasida Node.js 22 yoki 24 bilan bajaring. Paket o‘rnatish shart emas.

```sh
node --test analysis.test.js
```

[Testlar](analysis.test.js) namuna, aniq chegaradagi ballar, buzilgan CSV, hajm chegaralari, bitta sinf, teng F1, filtr va eksportni tekshiradi. 300 ta takrorlanuvchi sinov to‘plamida har bir chegaradagi hisob satrlarni bevosita sanash usuli bilan solishtiriladi.
