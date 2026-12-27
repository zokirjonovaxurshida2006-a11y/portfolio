# Navbat — bitta GPU uchun tajribalar jadvali

Laboratoriyada yettita tajriba bir xil GPU uchun vaqt so‘radi. Ustuvorligi eng yuqori tajribani birinchi tanlasangiz, ikkita qisqaroq va jami foydasi ko‘proq ishga joy qolmasligi mumkin. **Navbat** vaqtlarni o‘zgartirmasdan, tanaffusga rioya qilib, jami ustuvorlik ballini eng katta qiladigan jadvalni topadi.

*An offline Python scheduler for one shared GPU. It selects non-overlapping reservations, supports a cleanup gap and shows the opportunity cost of requiring each job.*

## O‘rnatish va ishga tushirish

Python 3.10 yoki yangiroq versiyasi yetarli. Tashqi paket yoki GPU talab qilinmaydi. Repozitoriy bosh sahifasidan **Code → Download ZIP** orqali arxivni yuklab oching. Repozitoriy ildizidan bajaring.

```sh
cd projects/2026-12-27-navbat
python3 -m navbat
```

Windows’da `python3` o‘rniga `py -3` ishlatish mumkin. Fayl ko‘rsatilmasa, dastur [misol.csv](misol.csv) ichidagi yettita sun’iy so‘rovdan foydalanadi. Standart tanaffus 10 daqiqa.

## Natijani tushunish

Namunada B (6 ball) va C (7 ball) birgalikda A (10 ball) bilan bir vaqtga da’vogarlik qiladi. A ni majburiy qilsak, quyidagi farqni ko‘ramiz.

| Shart | Vaqt tartibidagi tajribalar | Jami ball | Yo‘qotish |
| --- | --- | ---: | ---: |
| Erkin tanlov | B, C, E, G | 26 | 0 |
| A majburiy | A, E, G | 23 | 3 |
| D majburiy | B, C, D, F, G | 25 | 1 |

Quyidagi buyruqlar oddiy va majburiy rejalarni ikkita yangi JSON faylga yozadi.

```sh
python3 -m navbat misol.csv --tanaffus 10 -o reja.json
python3 -m navbat misol.csv --majburiy A -o reja-a.json
```

`schedule` tanlangan vaqtlarni, `scheduled_points` ularning jami ballini ko‘rsatadi. `unconstrained_points` majburiy so‘rovsiz eng yaxshi natija. `loss_if_required_alone` har bir ID **yakka o‘zi majburiy bo‘lganda** shu natijadan qancha ball yo‘qotilishini bildiradi. Masalan, A majburiy rejasida ham D uchun hisob A va D ni birga talab qilmaydi. Nol qiymat shu so‘rov bilan ham eng katta ballga erishish mumkinligini bildiradi.

## O‘z jadvalingiz

UTF-8 kodlashidagi CSV faylni quyidagicha tuzing.

```csv
id,start,end,points
train_1,2027-01-05 23:00,2027-01-06 01:00,8
eval_2,2027-01-06 01:10,2027-01-06 02:00,4
```

- `id` noyob va 1–32 belgili bo‘lsin. Birinchi belgisi lotin harfi yoki raqam. Keyingi o‘rinlarda `_` va `-` ham mumkin. Katta-kichik harflar farqlanadi.
- `start` va `end` bir xil mahalliy vaqt mintaqasida, `YYYY-MM-DD HH:MM` shaklida yoziladi. Tugash boshlanishdan keyin bo‘lishi kerak.
- `points` tajriba uchun 1 dan 1 000 000 gacha butun ball. Ballarni foydalanuvchi belgilaydi.
- `--tanaffus` 0–1440 daqiqa. Yuqoridagi ikki ish 10 daqiqalik tanaffusda birga sig‘adi. 11 daqiqada faqat birini olish mumkin.
- `-o` berilmasa, natija terminalda chiqadi. Mavjud fayl ustiga yozilmaydi. Xato ma’lumot aniqlansa, dastur 2 kodi bilan tugaydi.

## Algoritm

[Hisoblash moduli](navbat/planner.py) so‘rovlarni tugash vaqti bo‘yicha saralaydi. Har bir ish uchun undan oldin tanaffus bilan tugashga ulguradigan oxirgi ishni ikkilik qidiruv orqali topadi. Dinamik dasturlash ikki variantni solishtiradi — joriy ishni tashlab ketish yoki unga mos oldingi rejaga qo‘shish. Ball teng bo‘lsa, ko‘proq ish bajariladigan reja tanlanadi. Ikkalasi ham teng bo‘lsa, saralash tartibidagi avvalgi reja saqlanadi.

Vaqt o‘qini teskariga aylantirib, shu algoritm bilan har bir ishdan keyingi eng yaxshi rejalar ham hisoblanadi. Majburiy ishning ikki tomonidagi vaqtlar mustaqil. Shuning uchun chap reja, tanlangan ish va o‘ng reja ballari yig‘indisi majburiy rejaning eng yaxshi natijasini beradi. Har bir ID uchun jadvalni boshidan hisoblash shart emas. Jami vaqt murakkabligi **O(n log n)**, xotira **O(n)**.

## Cheklovlar

Faqat bitta GPU va boshlanish hamda tugash vaqti qat’iy belgilangan ishlar qo‘llanadi. Ishlar bo‘linmaydi, surilmaydi va bir vaqtda bajarilmaydi. Bitta so‘rovni majburiy qilish mumkin. Dastur GPU holatini kuzatmaydi va tajribalarni ishga tushirmaydi. [CSV va JSON fayllari](navbat/files.py) mahalliy qayta ishlanadi.

## Sinov

Loyiha papkasida bajaring.

```sh
python3 -m unittest discover -s tests -v
```

[Avtomatik testlar](tests/test_navbat.py) kechadan keyingi kunga o‘tish, teng ball, tanaffus chegarasi, takroriy ID, buzilgan fayl, eksport va 10 000 ta ketma-ket ishni tekshiradi. Bundan tashqari, 300 ta kichik jadval uchun barcha qism to‘plamlari sanaladi. Erkin tanlov va har bir majburiy ID bo‘yicha ball, ishlar soni va yo‘qotishlar mustaqil hisob bilan solishtiriladi.
