# Qiyos — o‘zbekcha nutqni tanish natijalarini solishtirish

Bir xil audioyozuvlarni ikki model matnga aylantirdi. Qaysi biri kamroq so‘z xatosi qildi? **Qiyos** har ikkala matnni etalon bilan solishtiradi. Terminalda umumiy natijani, JSON hisobotda esa xato so‘zlar va ularning o‘rnini ko‘rsatadi.

*Offline Python tool for comparing two speech recognition systems on the same Uzbek transcripts. It computes corpus word error rate (WER) and exports per-utterance edits with word positions.*

## O‘rnatish va ishga tushirish

Python 3.10 yoki yangiroq versiyasi kerak. Tashqi paket, GPU va internet talab qilinmaydi. GitHub’da **Code → Download ZIP** orqali arxivni yuklab oching. Repozitoriy ildizidan bajaring.

```sh
cd projects/2026-12-28-qiyos
python3 -m qiyos
```

Windows’da `python3` o‘rniga `py -3` ishlatish mumkin. Fayl ko‘rsatilmasa, [misol.csv](misol.csv) ichidagi beshta sun’iy yozuv ishlatiladi.

## Namuna natijasi

| Model | Almashgan (S) | Tushib qolgan (D) | Ortiqcha (I) | Jami xato | WER |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 1 | 1 | 2 | 4 | 26,67% |
| B | 1 | 0 | 0 | 1 | 6,67% |

Etalonda jami 15 ta so‘z bor. U01 da A modeli “Bugun havo juda iliq” gapidan **juda** so‘zini tushirib qoldirgan. U02 da B modeli **bor** o‘rniga **yo‘q** deb yozgan. Shu bitta almashuv gap ma’nosini o‘zgartiradi. Shuning uchun WER past bo‘lsa ham muhim xatolarni alohida ko‘rib chiqing. Bu raqamlar faqat namunaga tegishli.

## O‘z faylingiz bilan ishlash

Har bir audio bo‘lagi uchun bitta satr kiriting. UTF-8 CSV faylining ustunlari quyidagi tartibda bo‘lsin.

```csv
id,reference,model_a,model_b
S01,O‘quv zali ochiq,O'quv zali ochiq,O‘quv zali
S02,"Salom, qalaysiz?",Salom qalaysiz,Salom yaxshimisiz
S03,,salom,
```

- `id` noyob, 1–64 belgili bo‘lsin. Lotin harfi yoki raqam bilan boshlanadi. Keyingi o‘rinlarda `_` va `-` ham mumkin.
- `reference` inson tekshirgan matn. `model_a` va `model_b` aynan shu audio bo‘lagining ikki xil natijasi. Vergulli maydonni qo‘shtirnoqqa oling.
- Bo‘sh etalon sukutni anglatadi. Sukutda model yozgan so‘zlar ortiqcha hisoblanadi. Model javobi bo‘sh bo‘lsa, etalondagi barcha so‘zlar tushib qolgan deb sanaladi.

Quyidagi buyruqda `misol.csv` o‘rniga o‘z faylingiz yo‘lini qo‘ying.

```sh
python3 -m qiyos misol.csv -o hisobot.json
```

Mavjud fayl ustiga yozilmaydi. Terminal har bir modelda eng ko‘p xato chiqqan birinchi yozuvdan beshtagacha xatoni chiqaradi. JSON ichida `models` umumiy hisobni, `wins_by_errors` nechta satrda qaysi model kamroq xato qilganini, `utterances` esa har bir ID bo‘yicha barcha tahrirlarni beradi. `ref_index` va `hyp_index` tozalangan so‘zlarni 1 dan sanaydi. Mos so‘z yo‘q tomonda `null` turadi. Hisobot xato so‘zlarni saqlaydi, shu sababli shaxsiy matnlarni oldindan anonimlashtiring.

## Hisoblash usuli

[Matn moduli](qiyos/words.py) Unicode matnini NFC shakliga keltiradi, harf registri va apostrof variantlarini birxillashtiradi. Masalan, `O‘quv` bilan `o'quv` teng, ammo `ot` bilan `o‘t` farqli. Tinish belgilari so‘zlarni ajratadi. Raqamlar saqlanadi.

Har bir satrda so‘zlar Levenshteyn algoritmi orqali moslashtiriladi. Almashtirish, o‘chirish va qo‘shish bir balldan turadi. Teng xarajatda avval moslik yoki almashtirish, keyin o‘chirish, oxirida qo‘shish tanlanadi. Takroriy so‘zlarda boshqa teng kuchli moslashlar ham bo‘lishi mumkin.

[Hisobot moduli](qiyos/report.py) butun fayl uchun `WER = (S + D + I) / jami etalon so‘zlar` formulasini qo‘llaydi. JSON qiymati ulush, terminal qiymati foizda. Kamroq xato yaxshiroq. Ortiqcha so‘zlar sabab WER 100% dan oshishi mumkin. Etalonlar to‘liq bo‘sh bo‘lsa, xatolar sanaladi, WER esa `null` bo‘ladi.

## Cheklovlar va testlar

Dastur tayyor matnlar bilan ishlaydi. Audio faylni o‘zi tanimaydi. Lotin va kirill yozuvlari avtomatik o‘girilmaydi. Masalan, `сув` va `suv`, shuningdek `5` va `besh` turlicha hisoblanadi. Har bir maydon 500 tagacha so‘z qabul qiladi. Ikki matn uzunligi m va n bo‘lsa, moslashtirish vaqti va xotirasi O((m+1) × (n+1)). Hisobot xotirada yig‘iladi.

Loyiha papkasida [testlarni](tests/test_qiyos.py) ishga tushiring.

```sh
python3 -m unittest discover -s tests -v
```

Testlar 3 969 ta qisqa matn juftligida minimal xato soni va so‘z o‘rinlarini, shuningdek apostroflar, sukut, noto‘g‘ri CSV, uzunlik chegarasi, JSON eksporti va mavjud fayl himoyasini tekshiradi.
