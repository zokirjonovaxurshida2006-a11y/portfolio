# Tavsiya · Keyingi darsni tanlash

Talaba o‘zbekcha matnni tokenlash va vektorlashni tugatdi. Kurs katalogidagi 13 ta darsdan qaysi birini unga avval ko‘rsatish kerak? **Tavsiya** boshqa talabalar qaysi darslarni birga tugatganini hisoblaydi, o‘tilgan darslarni chiqarib tashlaydi va qolganlarini tanlov sababi bilan ko‘rsatadi.

*An offline item-based recommender for learning platforms. It explains each suggestion and evaluates it against a popularity baseline using a chronological split.*

## O‘rnatish va birinchi natija

Python 3.10 yoki yangirog‘i kerak. Faqat standart kutubxona ishlatiladi. Repozitoriyni yuklab olib, ildiz papkasida bajaring.

```sh
cd projects/2027-01-02-tavsiya
python3 --version
python3 -m tavsiya
```

Ilova [namunadagi](example/) T01 talabasining tarixini o‘qiydi. Dastlabki natija quyidagicha.

```text
Tugatilgan darslar · N01, N02

1. N03 · Matn tasnifi
   «O‘zbekcha matnni tokenlash» bilan birga 5 talaba tugatgan.
   Jami o‘xshashlik balli 1.2074
```

Ball ikkala tugatilgan darsning hissasini jamlaydi. Izohda eng katta hissa qo‘shgan dars ko‘rsatiladi. **Ball ehtimollik emas** va 1 dan oshishi mumkin.

## Ishlatish

Loyiha papkasida quyidagi buyruqlarni sinang.

| Buyruq | Natija |
| --- | --- |
| `python3 -m tavsiya --user T01 -k 1` | Bitta tavsiya va sababi |
| `python3 -m tavsiya --seen V01 V02` | Kiritilgan darslarga ko‘ra birinchi o‘rinda V03, «Obyektlarni aniqlash» |
| `python3 -m tavsiya --seen` | Yangi talaba uchun ommabop darslar |
| `python3 -m tavsiya --user T01 --json` | Boshqa dastur o‘qishi uchun JSON |
| `python3 -m tavsiya --help` | Barcha parametrlar |

`--user` tarixdagi kodni izlaydi. `--seen` vaqtinchalik profil yaratadi va CSV fayllariga yozmaydi. `-k` natijalar sonining yuqori chegarasi, standart qiymati 3. Tavsiya qilishga dars qolmasa, JSON ro‘yxati bo‘sh bo‘ladi. Xato ma’lumot berilsa, dastur 2 kodi bilan to‘xtaydi.

### O‘z ma’lumotlaringiz

Loyiha ichida `local/` papkasini oching. U Git kuzatuvidan chiqarilgan. Quyidagi nom va sarlavhalar bilan ikkita UTF-8 CSV fayl yarating. Shaxsiy ma’lumot o‘rniga sun’iy kodlar ishlating.

**local/lessons.csv**

```csv
lesson,title
A,Python asoslari
B,"Jadvallar, satrlar va ustunlar"
C,Diagrammalar
```

**local/events.csv**

```csv
user,lesson,date
U1,A,2026-11-01
U2,A,2026-11-02
U2,B,2026-11-04
U3,A,2026-11-02
U3,B,2026-11-05
U3,C,2026-11-06
```

```sh
python3 -m tavsiya --data local --user U1 -k 1
```

B darsi tavsiya qilinadi. U2 va U3 ham A, ham B ni tugatgan. Faqat `--data local` berilsa, dastur yangi talaba uchun ommabop darslarni chiqaradi.

Har qator bitta dars tugatilgan kunni bildiradi. Kodlar 1–64 ta lotin harfi yoki raqamdan tuziladi, birinchi belgidan keyin `_` va `-` ham mumkin. Katta va kichik harf farqlanadi. Katalogdagi kod yagona bo‘lishi kerak. Tarixdagi takroriy talaba–dars jufti uchun eng erta sana olinadi. Satrlarni oldindan saralash shart emas.

## Yondashuv

1. Har bir dars uchun uni tugatgan talabalar to‘plami tuziladi. Har bir talaba bir dars uchun bir marta hisoblanadi.
2. Tugatilgan va nomzod darsni mos ravishda **a** va **b** talaba, ikkalasini esa **n** talaba tugatgan bo‘lsin. Agar **n** kamida 2 bo‘lsa, juftlik hissasi `n / sqrt(a × b) × n / (n + 2)` ga teng. Birinchi ko‘paytuvchi kosinus o‘xshashligi, ikkinchisi kam kuzatilgan juftliklar ta’sirini pasaytiradi. Qolgan juftlik hissasi nol.
3. Har bir nomzod uchun hissalar yig‘iladi. Ball teng bo‘lsa, ko‘proq talaba tugatgan dars, so‘ng alifbo bo‘yicha oldingi kod tanlanadi. Shu qoida tarixsiz talaba va nol balli nomzodlar uchun ham ishlaydi.

## Tavsiya sifatini o‘lchash

```sh
python3 -m tavsiya --evaluate 2026-12-01 -k 3
```

Dastur 1-dekabrdan **oldingi** 82 ta juftlikdan o‘rganadi. Shu kun va undan keyingi 16 ta yangi juftlikni sinov uchun ajratadi. Ikkala usul ham bir xil vaqtda, bir xil talabalar va darslar ustida baholanadi. Ommaboplik usuli faqat avvalgi talabalar soniga qaraydi.

| Usul | Recall@3 | MRR@3 |
| --- | ---: | ---: |
| Shaxsiy tavsiya | 92.31% | 0.9231 |
| Ommaboplik | 34.62% | 0.2564 |

- **Recall@3** har bir talaba keyinchalik tugatgan yangi darslarning qanchasi uchta tavsiyaga kirganini o‘lchaydi. Ikki darsdan bittasi topilsa, natija 50%.
- **MRR@3** birinchi mos darsning o‘rniga qaraydi. Ikkinchi o‘rin 1/2, moslik bo‘lmasa 0 ball beradi.

Ikkala ko‘rsatkich ham sinovda yangi dars tugatgan 13 talaba bo‘yicha o‘rtacha olingan. Bir talaba yangi, bitta dars esa o‘rganish davrida uchramagan. Bunday dars tavsiya qilinmaydi, lekin baholashda hisobga olinadi. **Namuna sun’iy** va mavzular ataylab guruhlangan. Bu raqamlar real platformadagi sifatni kafolatlamaydi.

## Cheklovlar

Dastur darsning murakkabligi, majburiy ketma-ketligi yoki talabaning bahosini bilmaydi. Birga tugatish tartibni anglatmaydi. Oddiy tavsiya rejimi barcha berilgan sanalarni ishlatadi. Tarixiy tajriba uchun `--evaluate` dan foydalaning. Kichik va o‘rta tajribalar uchun mo‘ljallangan, tarix xotirada saqlanadi va har so‘rovda nomzod darslar qayta solishtiriladi.

## Testlar

```sh
python3 -m unittest discover -s tests -v
```

Sinovlar CSV xatolari, kabisa sanasi, takroriy qatorlar, yangi talabalar, teng ballar, kelajak ma’lumotlarini ajratish, qo‘lda hisoblangan metrikalar va JSON natijasini tekshiradi. 250 ta qayta yaratiladigan tasodifiy tarixda natijalar to‘g‘ridan-to‘g‘ri sanash bilan solishtiriladi.
