# Savat — xarid narxlarini solishtirish

Bir do‘konda guruch arzon, boshqasida sut. Ikkalasidan buyurtma bersangiz, yetkazish haqini ikki marta to‘laysiz. **Savat** siz kiritgan narxlar asosida butun ro‘yxatni eng kam xarajat bilan qayerdan olishni hisoblaydi. Tayyor rejani do‘konlar bo‘yicha ajratilgan TXT fayl sifatida yuklab olasiz.

*Savat is an offline shopping planner. It finds the cheapest way to split a grocery list across stores, including fixed delivery fees, and exports a plain-text checklist.*

## O‘rnatish va ishga tushirish

Zamonaviy brauzer yetarli. Tashqi kutubxona, hisob yoki API kaliti kerak emas.

1. GitHub’da repozitoriy bosh sahifasidan **Code → Download ZIP** orqali arxivni yuklab, oching.
2. `projects/2026-12-23-savat` ichidagi [index.html](index.html) faylini brauzerda oching. Ilk ochilganda uchta do‘kon va beshta mahsulotdan iborat namuna chiqadi.

Faylni to‘g‘ridan to‘g‘ri ochganda ayrim brauzerlar xotirani cheklaydi. Python 3 o‘rnatilgan bo‘lsa, repozitoriy ildizidan mahalliy serverni ham ishga tushirishingiz mumkin.

```sh
cd projects/2026-12-23-savat
python3 -m http.server 8000 --bind 127.0.0.1
```

Brauzerda [127.0.0.1:8000](http://127.0.0.1:8000/) manzilini oching. Serverni `Ctrl+C` bilan to‘xtating.

## Namunani tekshirib ko‘ring

Do‘kon nomlari va narxlar shartli. **Yetkazish** rejimida Sahrodan guruch, kungaboqar yog‘i va olma, Yaproqdan esa sut va tuxum olish eng arzon.

| Variant | Mahsulotlar | Yetkazish | Jami |
| --- | ---: | ---: | ---: |
| Hammasi Sahrodan | 160 900 | 8 000 | 168 900 so‘m |
| Sahro va Yaproqdan | 144 900 | 14 000 | **158 900 so‘m** |
| Olib ketish, uchala do‘kondan | 143 500 | 0 | 143 500 so‘m |

Yetkazish bilan **10 000 so‘m** tejaladi. Marjonda bir litr yog‘ 700 so‘mga arzonroq. Ikki litrda 1 400 so‘m tejalardi, lekin uchinchi yetkazish 12 000 so‘m turadi. **Olib ketish**ni tanlasangiz, yog‘ uchun Marjon tanlanadi.

## O‘z ro‘yxatingiz bilan ishlash

1. **Do‘konlar** bo‘limida do‘konlar va har birining yetkazish haqini kiriting. Do‘konni o‘chirsangiz, unga tegishli narxlar ham o‘chadi.
2. **Ro‘yxatni tozalash** mahsulotlarni o‘chiradi va do‘konlarni saqlaydi. **Mahsulot qo‘shish** orqali nom, miqdor, birlik va har bir do‘kondagi bir birlik narxini yozing. Bir xil hajmdagi qadoqlarni solishtiring.
3. Bo‘sh katak mahsulot sotilmasligini, `0` esa bepul ekanini bildiradi. Hech qayerda narxi yo‘q mahsulot bo‘lsa, dastur uning nomini ko‘rsatadi va to‘liq hisobni kutadi.
4. Narx yoki nom ustiga bosib tahrirlang. Miqdorni **−** va **+** bilan o‘zgartiring. Belgilangan kataklar tanlangan do‘konlarni ko‘rsatadi.
5. **Ro‘yxatni yuklash · TXT** tugmasi orqali `savat.txt` faylini oling. **Namunani tiklash** tasdiqlangach, hozirgi ro‘yxat va do‘konlar namuna bilan almashtiriladi.

Klaviaturada `Tab` va `Shift+Tab` bilan yuring, xarid usulini strelkalar bilan o‘zgartiring. `Enter` tugmani faollashtiradi, `Esc` tahrir oynasini saqlamasdan yopadi.

## Hisoblash usuli

[planner.js](planner.js) har bir bo‘sh bo‘lmagan do‘konlar to‘plamini tekshiradi. Har bir mahsulot uchun shu to‘plamdagi eng arzon mavjud narxni miqdorga ko‘paytiradi. Faqat xarid qilinadigan do‘konlar uchun bir martadan yetkazish haqi qo‘shadi. Jami teng bo‘lsa, kamroq do‘kon qatnashgan reja tanlanadi.

Bu qidiruv aniq natija beradi. Eng yaxshi rejada ishlatilgan do‘konlar to‘plami ham albatta tekshiriladi. Shu to‘plam ichida eng arzon narxlarni tanlash mahsulotlar summasini oshirmaydi. Biror do‘konga ehtiyoj qolmasa, uning yetkazish haqi ham tushib qoladi. `S` ta do‘kon va `N` ta mahsulot uchun vaqt murakkabligi `O(2^S × S × N)`. Oltita do‘konda ko‘pi bilan 63 ta to‘plam tekshiriladi.

Tejam butun ro‘yxatni ta’minlay oladigan eng arzon bitta do‘kon bilan solishtiriladi. Bunday do‘kon bo‘lmasa, reja ko‘rsatiladi, tejam hisoblanmaydi.

## Cheklovlar va ma’lumotlar

- 1–6 ta do‘kon, 40 tagacha mahsulot. Har bir mahsulotdan 1–99 butun birlik olinadi. Narx va yetkazish haqi 0 dan 999 999 999 so‘mgacha butun son bo‘lishi kerak.
- Mahsulotning barcha birliklari bitta do‘kondan olinadi. Qoldiq miqdori, minimal buyurtma, chegirma va yo‘l xarajati hisobga olinmaydi.
- Narxlar qo‘lda kiritiladi. Ilova buyurtma bermaydi va ma’lumotlarni tarmoqqa yubormaydi. [app.js](app.js) oxirgi ro‘yxatni brauzer ruxsat bersa, shu manzil uchun `localStorage` xotirasida saqlaydi. Brauzer ma’lumotlari tozalansa, ro‘yxat yo‘qoladi.

## Avtomatik testlar

Node.js 22 yoki 24 bilan loyiha papkasida bajaring. Paket o‘rnatish shart emas.

```sh
node --test planner.test.js
```

[Testlar](planner.test.js) namunaviy hisob, teng summalar, yaroqsiz qiymatlar, bo‘sh savat, bepul va mavjud bo‘lmagan mahsulotlar, eng katta savat va TXT natijasini tekshiradi. Yana 500 ta kichik savatda mustaqil usul har bir mahsulotni do‘konlarga taqsimlashning barcha mumkin bo‘lgan variantlarini sinaydi. Rejaning mavjudligi, jami xarajat va do‘konlar soni ikkala usulda mos kelishi kerak.
