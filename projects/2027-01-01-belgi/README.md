# Belgi · O‘zbekcha NER muharriri

O‘zbekcha matndan shaxs, joy, tashkilot va sanalarni ajratadigan model uchun o‘quv misollarini tayyorlang. **Belgi** orqali nomlarni qo‘lda belgilaysiz, har bir gapni tekshirasiz va tasdiqlangan gaplarni modelga mos jadvalga chiqarasiz. Lotin va kirill yozuvida ishlaydi.

*An offline Uzbek named-entity annotation editor. Save a resumable JSONL project or export reviewed sentences as IOB2-tagged TSV.*

## O‘rnatish va ishga tushirish

GitHub’da **Code → Download ZIP** ni tanlang va arxivni oching. `projects/2027-01-01-belgi/index.html` faylini zamonaviy brauzerda oching. Ilovaga internet, server, tashqi kutubxona yoki hisob kerak emas.

Mahalliy serverda ishlatish uchun repozitoriy ildizidan quyidagi buyruqlarni bajaring. Buning uchun Python 3 kerak.

```sh
cd projects/2027-01-01-belgi
python3 -m http.server 8000 --bind 127.0.0.1
```

Brauzerda [muharrirni oching](http://127.0.0.1:8000/). Serverni to‘xtatish uchun terminalda `Ctrl+C` ni bosing.

## Birinchi mashq

Oltita sun’iy misoldan birinchisi tasdiqlangan. Muharrir ikkinchi gapni ochadi.

1. Ikkinchi gapdagi **15-may**, **Samarqand** va **Ziyo Lab** belgilarini ko‘ring. **Tasdiqlash va o‘tish** tugmasini bosing.
2. Uchinchi gapda **Dilnoza** ni, so‘ng **Shaxs** ni bosing. **Akmal** uchun ham shu amalni bajaring va gapni tasdiqlang.
3. To‘rtinchi gapda avval **Orzu**, keyin **Tech** ni bosing va **Tashkilot** ni tanlang. Birikma bitta belgi sifatida ro‘yxatga qo‘shiladi.
4. **Eksport** oynasida JSONL uchun 6 ta, BIO uchun 3 ta gap chiqadi. To‘rtinchi gap hali qoralama. Uni keyin davom ettirish uchun JSONL nusxasini saqlang.

## O‘z matningiz bilan ishlash

**Matn kiritish** oynasiga har bir gapni alohida satrda yozing yoki UTF-8 formatidagi `.txt` faylni oching. Oldingi ishni davom ettirish uchun `belgi.jsonl` faylini tanlang. JSONL matnini qo‘lda joylasangiz, ro‘yxatdan ham JSONL formatini tanlang. **Yuklash** joriy to‘plamni almashtiradi.

- Belgini o‘zgartirish uchun uning ustiga bosing va yangi tur tanlang. O‘chirish uchun ro‘yxatdagi × tugmasini bosing.
- Belgilangan gapni tahrirlash uning tasdig‘ini bekor qiladi. Nomi yo‘q gapni ham tekshirib, tasdiqlash mumkin. Bunday gap modelga salbiy misol bo‘ladi.
- Tashkilot yoki joy nomi bir necha so‘zdan iborat bo‘lsa, birinchi va oxirgi so‘zni bosing. Kesishuvchi yoki ichma-ich belgilar qabul qilinmaydi.

| Tugma | Amal |
| --- | --- |
| Tab, ↑ va ↓ | Gaplar ro‘yxatiga o‘tish va unda yurish |
| ← va → | Gapdagi so‘zlar bo‘ylab yurish |
| Enter yoki bo‘sh joy | So‘zni tanlash, tanlovning ikkinchi chetini belgilash |
| Shift + ← yoki → | Tanlovni kengaytirish yoki qisqartirish |
| 1, 2, 3, 4 | Shaxs (PER), joy (LOC), tashkilot (ORG), sana (DATE) |
| Esc yoki Delete | Tanlovni bekor qilish yoki tanlangan belgini o‘chirish |
| Ctrl + Z | Oxirgi amalni qaytarish, 100 qadamgacha |
| Ctrl + Enter | Gapni tasdiqlash va navbatdagi qoralamaga o‘tish |

## Natijani modelga tayyorlash

**JSONL** har bir satrda bitta obyekt saqlaydi. `start` noldan boshlanadi, `end` oraliqqa kirmaydi. Indekslar Unicode kod nuqtalarida hisoblanadi. Masalan, quyidagi gapda emoji bitta o‘rinni egallaydi.

```json
{"text":"🌿 Ziyo Lab Farg‘ona shahrida.","entities":[{"start":2,"end":10,"label":"ORG"},{"start":11,"end":19,"label":"LOC"}],"reviewed":true}
```

Python 3 da `text[2:10]` natijasi `Ziyo Lab`. JavaScript’da shu oraliq uchun `[...text].slice(2, 10).join("")` ishlating. Bo‘sh joylar saqlanadi. Indekslar mos qolishi uchun matnni belgilashdan keyin almashtirmang.

**BIO** eksporti `belgi.tsv` fayliga faqat `reviewed: true` bo‘lgan gaplarni yozadi. Token va yorliq tabulyatsiya bilan, gaplar bo‘sh satr bilan ajratiladi. Yuqoridagi misolning natijasi quyidagicha.

```text
🌿	O
Ziyo	B-ORG
Lab	I-ORG
Farg‘ona	B-LOC
shahrida	O
.	O
```

`B-` yangi nomni boshlaydi, `I-` shu nomni davom ettiradi. `O` nomga kirmagan tokenni bildiradi. Transformer bilan ishlaganda tokenlarni modelning kichik bo‘laklariga moslashtiring. TSV faylini oddiy matn sifatida o‘qing.

## Yondashuv va cheklovlar

- `core.js` matnni tokenlarga ajratadi, oraliqlarni tekshiradi va eksport qiladi. `app.js` tanlov, tasdiq, fayllar va amal tarixini boshqaradi. Matn sahifaga oddiy matn sifatida chiqariladi.
- `Farg‘ona`, `maʼno`, `tog‘` va `15-may` bitta token bo‘lib qoladi. Qoida asosidagi ajratgich qo‘shimchalarni tahlil qilmaydi. Masalan, `Toshkentda` ichidan faqat `Toshkent` qismini ajratib bo‘lmaydi. Murakkab emoji bir necha tokenga bo‘linishi mumkin.
- Belgilarni inson qo‘yadi. Ilova taxmin qilmaydi va model o‘qitmaydi. To‘rt tur mavjud. JSONL da faqat yuqoridagi maydonlar saqlanadi.
- Ko‘pi bilan 500 ta bo‘sh bo‘lmagan satr, har satrda 500 ta Unicode kod nuqtasi, fayl hajmi 16 MiB gacha. Noto‘g‘ri satr topilsa, joriy ish saqlanib qoladi.
- Matn tarmoqqa jo‘natilmaydi va brauzerda avtomatik saqlanmaydi. Sahifani yopishdan oldin **JSONL** faylini yuklab oling. Shaxsiy ma’lumotni ommaviy repozitoriyga qo‘shmang.

## Avtomatik sinovlar

Loyiha papkasida Node.js 20 yoki yangirog‘i bilan bajaring. Paket o‘rnatish shart emas.

```sh
node --test core.test.js
```

13 ta test Unicode indekslari, lotin va kirill yozuvi, noto‘g‘ri oraliqlar, qayta import va BIO eksportini tekshiradi. Ulardan birida 250 ta aralash misol qayta yaratiladi.

Yuqoridagi Python serverini ishga tushirib, [brauzer sinovlarini oching](http://127.0.0.1:8000/ui.test.html). Sahifa 19 ta tekshiruvni avtomatik bajaradi. Bunda klaviatura, tahrir tarixi, xatoli import, tasdiq va 320–1366 px oralig‘idagi besh ekran kengligi tekshiriladi. Sinov sahifasiga muharrir oynasini o‘qish uchun mahalliy HTTP server kerak.
