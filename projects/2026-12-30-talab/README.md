# Talab — keyingi yetti kunlik sotuv prognozi

Nonvoyxona shanba kuni qancha non sotilishini taxmin qilmoqchi. O‘tgan shanbadagi miqdorni olish kerakmi yoki bir necha haftaning o‘rtachasinimi? **Talab** uchta usulni oldingi kunlarda sinab ko‘radi, tanlangan usulni alohida haftada tekshiradi va bir mahsulot uchun kelgusi yetti kunlik sotuvni hisoblaydi.

*Offline seven-day sales forecasting for a single product. Compares three baselines using rolling validation, measures error on a separate week and exports a JSON report.*

## O‘rnatish va ishga tushirish

Python 3.10 yoki yangiroq versiyasi yetarli. Qo‘shimcha paket yoki internet kerak emas. GitHub’da **Code → Download ZIP** orqali arxivni olib oching. Repozitoriy ildizidan bajaring.

```sh
cd projects/2026-12-30-talab
python3 -m talab
```

Windows’da `python3` o‘rniga `py -3` ishlatish mumkin. Fayl ko‘rsatilmasa, [71 kunlik sun’iy savdo tarixi](misol.csv) ochiladi.

## Namuna natijasi

| Usul | Tanlash davrida kunlik o‘rtacha mutlaq xato |
| --- | ---: |
| O‘tgan haftani takrorlash | 6,14 dona |
| Oxirgi yetti kun o‘rtachasi | 16,14 dona |
| Hafta kuni bo‘yicha to‘rt haftalik o‘rtacha | **5,54 dona** |

Tanlangan usul 23–29-dekabrdagi alohida sinov haftasida kuniga o‘rtacha **4,57 dona** xato qildi. Mutlaq xatolar jami 32 dona, haqiqiy sotuv jami 688 dona, WAPE esa 4,65% bo‘ldi.

| 30-dek | 31-dek | 1-yan | 2-yan | 3-yan | 4-yan | 5-yan | Jami |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 92 | 85 | 102 | 131 | 116 | 76 | 82 | **684** |

Bu 2026-yil 30-dekabrdan 2027-yil 5-yanvargacha bo‘lgan **sun’iy misol**. Yangi yil bayramining savdoga ta’siri hisobga olinmagan.

## O‘z ma’lumotlaringiz bilan ishlash

UTF-8 CSV faylida bitta mahsulot uchun kamida 63 kunlik uzluksiz tarix bo‘lishi kerak. Quyida dastlabki uchta satr ko‘rsatilgan.

```csv
date,units
2026-10-01,93
2026-10-02,107
2026-10-03,125
```

- `date` sanasi `YYYY-MM-DD` shaklida, `units` esa 0 dan 1 000 000 000 gacha butun son bo‘lsin.
- Satrlar vaqt bo‘yicha saralanadi. Bir kunda bir necha savdo bo‘lsa, avval ularning yig‘indisini oling.
- Haqiqatan savdo bo‘lmagan kun uchun 0 kiriting. Ma’lumot yo‘qolgan bo‘lsa, avval tekshiring. Dastur takroriy sanani yoki birinchi yetishmagan kunni ko‘rsatadi.
- Prognoz fayldagi oxirgi sanadan keyin boshlanadi. Eng so‘nggi to‘liq yakunlangan kungacha ma’lumot kiriting.

Quyidagi buyruqda `misol.csv` o‘rniga faylingiz yo‘lini yozing.

```sh
python3 -m talab misol.csv -o reja.json
```

[JSON hisobotida](talab/files.py) `validation` usullar kesimidagi xatolarni, `holdout.days` sinov haftasidagi prognoz va haqiqiy qiymatlarni, `forecast` kelgusi yetti kunni, `total` esa hafta yig‘indisini beradi. WAPE faylda ulush sifatida yoziladi. Mavjud fayl ustiga yozilmaydi.

## Hisoblash usuli

[Prognoz moduli](talab/forecast.py) oxirgi 7 kunni sinov uchun ajratadi. Undan oldingi 28 kun to‘rtta ketma-ket haftaga bo‘linadi. Har hafta uchun faqat o‘sha haftadan oldin mavjud bo‘lgan kuzatuvlar ishlatiladi.

1. `last_week` har kun uchun yetti kun oldingi sotuvni takrorlaydi.
2. `daily_mean` oldingi yetti kunning o‘rtachasini barcha yetti kunga qo‘llaydi.
3. `weekday_mean` har bir hafta kuni uchun avvalgi to‘rtta mos kunni oladi. Masalan, shanba uchun oxirgi to‘rt shanbaning o‘rtachasi hisoblanadi.

Prognozlar butun donaga yaxlitlanadi, yarim dona yuqoriga olinadi. 28 kun bo‘yicha kunlik mutlaq xatolar o‘rtachasi (MAE) eng kichik usul tanlanadi. Tenglikda yuqoridagi tartib saqlanadi. Tanlovdan keyin ajratilgan sinov haftasi baholanadi. WAPE mutlaq xatolar yig‘indisini haqiqiy sotuv yig‘indisiga bo‘lish orqali olinadi. Sotuv nol bo‘lsa WAPE aniqlanmaydi. Yakunda tanlangan usul eng yangi ma’lumotlar bilan kelgusi haftani hisoblaydi.

## Cheklovlar va testlar

Dastur sotilgan miqdorni prognoz qiladi. Mahsulot erta tugagan bo‘lsa, qondirilmagan talab yozuvlarda aks etmaydi. Aksiya, ob-havo, narx va bayramlar alohida hisoblanmaydi. Sinov haftasidagi xato kelajakdagi aniqlikni kafolatlamaydi.

Loyiha papkasida [avtomatik testlarni](tests/test_talab.py) bajaring.

```sh
python3 -m unittest discover -s tests -v
```

Testlar 300 ta sun’iy savdo tarixida uchala usulni sanalar bo‘yicha mustaqil hisob bilan solishtiradi. Shuningdek sinov haftasining tanlovdan ajratilishi, nol savdo, kabisa kuni, yil almashinuvi, CSV xatolari va JSON eksporti tekshiriladi.
