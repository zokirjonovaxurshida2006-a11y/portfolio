# Yo‘naltir · Talaba murojaatlarini saralash

Universitet operatoriga kelgan xabarni qaysi bo‘lim ko‘rishi kerak? **Yo‘naltir** lotin va kirill yozuvidagi o‘zbekcha xabarlar uchun bo‘lim tavsiya qiladi. Moslik past yoki ikki bo‘limning ballari yaqin bo‘lsa, murojaatni operator tekshiruviga qoldiradi. Bitta savol bilan ham, CSV navbati bilan ham ishlaydi.

*Offline Uzbek help desk classifier for Latin and Cyrillic messages. It ranks departments using character TF-IDF and weighted nearest neighbours, flags uncertain cases for human review and exports decisions without copying message text.*

## O‘rnatish va namuna

Python 3.10 yoki yangiroq versiyasi kerak. Standart kutubxona yetarli. GitHub’da **Code → Download ZIP** orqali arxivni olib oching yoki mavjud nusxangizdan foydalaning. Repozitoriy ildizidan bajaring.

```sh
cd projects/2026-12-24-yonaltir
python3 -m yonaltir demo
python3 -m yonaltir bitta "Стипендиям тушмади"
```

Windows’da `python3` o‘rniga `py -3` ishlatishingiz mumkin. Dastur har safar [80 ta sun’iy misol](data/train.csv) asosida modelni xotirada tayyorlaydi. Internet va API kaliti talab qilinmaydi.

`demo` [8 ta murojaatdan](data/inbox.csv) 5 tasiga bo‘lim tavsiya qiladi, 3 tasini tekshiruvga qoldiradi. Ikkinchi buyruqning natijasi quyidagicha.

```text
Qaror    moliya (tavsiya)
1. moliya             0.6557
2. turar_joy          0.0686
```

| Bo‘lim kodi | Mavzu |
| --- | --- |
| `moliya` | Stipendiya, kontrakt, to‘lov |
| `texnik` | HEMIS, parol, internet |
| `kutubxona` | Kitob, katalog, o‘quv zali |
| `turar_joy` | Yotoqxona, TTJga joylashish |
| `oquv` | Dars, imtihon, baho |

## Navbatni fayldan saralash

```sh
python3 -m yonaltir navbat data/inbox.csv -o natija.csv
```

O‘z faylingizni quyidagi kabi UTF-8 kodlashida, vergul bilan ajratib tayyorlang. Vergulli matnni qo‘shtirnoqqa oling.

```csv
id,matn
A01,"Salom, dars jadvali qachon chiqadi?"
A02,Паролимни унутдим
A03,Parol va stipendiya
```

- Har bir ID noyob, 1–64 belgili bo‘lsin. Lotin harfi yoki raqam bilan boshlansin. Keyingi belgilar orasida `_` va `-` ham bo‘lishi mumkin. Matn chegarasi 2000 belgi.
- Natijada kirish tartibi, ID, qaror, sabab va eng yaqin ikki bo‘limning ballari bor. Xabar matni natijaga ko‘chirilmaydi. Ma’lumotni ID orqali asl navbatga bog‘lang. Dastur murojaatlarni hech kimga yubormaydi.
- `bolim` ustunidagi `tekshiruv` satrlarini avval ko‘rib chiqing. Birinchi nomzod bu satrlarda faqat taxmin. Ball 0–1 oralig‘idagi o‘xshashlikni ko‘rsatadi. Uni to‘g‘ri javob ehtimoli deb talqin qilmang.
- Mavjud natija fayli almashtirilmaydi. Qayta ishlatishda `-o` uchun yangi nom bering. Noto‘g‘ri CSV yoki takroriy ID aniqlansa, dastur yozishni boshlamaydi.

| Sabab | Talqini |
| --- | --- |
| `tavsiya` | Bitta bo‘lim yetarlicha ustun |
| `matn_yetarli_emas` | Bo‘sh xabar yoki faqat salomlashuv kabi mazmunsiz kirish |
| `moslik_past` | Hech bir bo‘limning balli 0.25 ga yetmadi |
| `ballar_yaqin` | Birinchi va ikkinchi nomzod orasidagi farq yetarli emas |
| `aralash` | Xabarning bir qismi boshqa bo‘limga mos keldi |

## Model qanday ishlaydi?

1. [Model](yonaltir/model.py) kirill matnini lotinga o‘tkazadi, apostroflarni olib tashlaydi, odatiy salomlashuv va umumiy so‘zlarni chiqaradi. TTJ qisqartmasini yotoqxona bilan bir xil ko‘radi.
2. Har so‘zning boshi va oxiri belgilanadi. Undan 3, 4 va 5 belgili bo‘laklar olinadi. Masalan, `kitob` va `kitobim` uchun `kit`, `ito`, `tob` umumiy. Takrorlangan bo‘lak bir marta hisoblanadi.
3. TF-IDF vazni `1 + ln((1 + N) / (1 + df))`. Bu yerda `N` o‘qitish misollari soni, `df` esa bo‘lak uchragan misollar soni. Notanish bo‘laklar vektor uzunligiga qo‘shiladi. Model kosinus o‘xshashligi orqali har bo‘limdagi eng yaqin uchta misolga 60%, 25%, 15% vazn beradi. Misollar kamroq bo‘lsa, mavjud vaznlar yig‘indisiga bo‘ladi.
4. Birinchi ball kamida 0.25 bo‘lishi, ikkinchisidan kamida 0.08 va birinchi ballning kamida 25 foizicha yuqori bo‘lishi kerak. Keyin model `va`, `hamda` yoki ayrim tinish belgilaridan ajralgan qismlarni ham tekshiradi. Qismdan boshqa bo‘lim chiqsa, operatorga qoldiradi.

## Testlar va baholash

```sh
python3 -m unittest discover -s tests -v
python3 -m yonaltir bahola
```

[Model testlari](tests/test_model.py) yozuvlar, teng ball, mavzudan tashqari xabarlar va aralash savollarni qamraydi. [Fayl testlari](tests/test_files.py) buyruqlar, xato satrlar, kodlash, ma’lumotlar takrori va mavjud faylni himoyalashni tekshiradi.

Python 3.12 da [alohida 36 ta sun’iy misol](data/test.csv) bilan olingan natijalar quyida. Har bo‘limdan 6 tadan savol va bo‘limlarga kirmaydigan 6 ta xabar bor.

| O‘lchov | Natija |
| --- | ---: |
| To‘g‘ri qarorlar, o‘rinli tekshiruvlar bilan | 29/36 (80.6%) |
| Bo‘lim tavsiya qilingan xabarlar | 23/36 (63.9%) |
| To‘g‘ri tavsiyalar | 23/23 |
| Operatorga qolgan xabarlar | 13/36 |

13 xabardan 6 tasi mavzudan tashqari edi. Yana 7 tasi uchun to‘g‘ri bo‘lim bor edi, ammo model tavsiya berishga yetarli dalil topmadi. Kichik sun’iy to‘plamdagi natija haqiqiy murojaatlarda bir xil sifatni kafolatlamaydi.

## O‘z misollaringiz bilan ishlash

`bolim,matn` sarlavhali alohida o‘qitish va sinov fayllarini tuzing. Kamida ikkita bo‘lim bo‘lsin. Kod kichik lotin harfidan boshlanadi, keyin kichik lotin harflari, raqam yoki `_` kelishi mumkin. Uzunligi ko‘pi bilan 40 belgi. `tekshiruv` faqat sinovdagi mavzudan tashqari misollar uchun ajratilgan. [Baholash](yonaltir/files.py) bir xil belgilar to‘plamiga aylangan takroriy matnlarni, jumladan o‘qitish va sinovda uchragan nusxalarni rad etadi.

```sh
python3 -m yonaltir --train data/train.csv bahola data/test.csv
python3 -m yonaltir --train data/train.csv navbat data/inbox.csv -o natija2.csv
```

**Cheklovlar.** Model so‘z tartibini hisobga olmaydi. Yozuvni soddalashtirish ayrim farqlarni yo‘qotadi. Masalan, `o‘t` va `ot` bir xil ko‘rinishga keladi. Qisqa xabarlar, yangi mavzular va murakkab gaplar xatoga olib kelishi mumkin. Har xabar barcha misollar bilan taqqoslanadi, shu sababli vosita kichik navbatlarga mo‘ljallangan. Haqiqiy xabarlarni oldindan shaxsiy ma’lumotlardan tozalang va mahalliy saqlang. Buyruq satri tarixi saqlanishi mumkin.
