<img align="left" src="mark.svg" width="48" alt="">

# Qisqa

**O‘zbekcha matnni brauzerda qisqartirish va tahlil qilish.** Matnni kiriting, xulosada nechta gap bo‘lishini tanlang va gaplar orasidagi aloqalarni o‘rganing. Internet, hisob yoki API kaliti talab qilinmaydi.

*An offline, explainable extractive summarizer for Uzbek text in Latin and Cyrillic. It uses a weighted sentence graph and a diversity-aware selection step. All processing runs locally.*

## Ishga tushirish

1. GitHub’da **Code → Download ZIP** orqali repozitoriyni yuklab oling va arxivni oching.
2. `projects/2026-12-21-qisqa/index.html` faylini brauzerda oching. Fayllarni bir papkada saqlang.
3. Namuna tanlang, matn yozing yoki UTF-8 formatidagi TXT faylni oching. 1–10 ta gapni tanlab, **Qisqartirish** tugmasini bosing. Klaviaturada Ctrl + Enter yoki ⌘ + Enter ishlaydi.

Xulosani nusxalash yoki TXT qilib saqlash mumkin. Gaplar xaritasidagi raqamlar matndagi gap tartibini bildiradi. Raqamni bosing yoki chap va o‘ng tugmalar bilan yuring. Binafsha rang xulosaga kirgan gaplarni, chiziqlar umumiy so‘zlar orqali bog‘langan gaplarni ko‘rsatadi. JSON fayli asl gaplar, ularning ballari va aloqalarini ham saqlaydi.

## Uchta namuna

Standart uch gapli xulosalarda o‘lchangan natijalar. Qisqarish so‘zlar soniga asoslanadi. U matn sifati bahosini bermaydi.

| Namuna | Asl matn | Xulosa | Tanlangan gaplar | Qisqarish |
| --- | ---: | ---: | --- | ---: |
| Shahar daraxtlari | 67 so‘z | 32 so‘z | 5, 7, 8 | 52% |
| Kosmik kuzatuv | 58 so‘z | 26 so‘z | 3, 6, 7 | 55% |
| Сув тежаш | 48 so‘z | 28 so‘z | 1, 5, 6 | 42% |

## Algoritm

1. Matn gaplarga ajratiladi. Harflar solishtirish uchun kichraytiriladi, apostroflar bir shaklga keltiriladi. Harflar, tinish belgilari yoki apostrof shakli bilan farqlanuvchi bir xil gaplarning birinchisi saqlanadi.
2. Keng tarqalgan yordamchi so‘zlar chiqariladi. Har gapdagi so‘zlar uchun TF-IDF vaznlari hisoblanadi. Bu yerda bitta gap bitta hujjat vazifasini bajaradi.
3. Vazn vektorlarining kosinus o‘xshashligi grafdagi aloqa kuchini belgilaydi. Vaznli TextRank ballari 0.85 koeffitsiyent bilan, ko‘pi bilan 80 iteratsiyada hisoblanadi.
4. Har qadamda normallashtirilgan muhimlikka 0.68 vazn beriladi va ilgari tanlangan gaplarga eng katta o‘xshashlikning 0.32 qismi ayiriladi. Tenglikda avvalgi gap tanlanadi. Yakunda asl tartib tiklanadi.

## Dasturiy interfeys

Node.js bilan papka ichida quyidagi misolni ishga tushiring.

```js
const { summarize } = require("./engine.js");
const result = summarize("Uzum. Uzum olma. Olma.", 1);
console.log(result.summary); // Uzum olma.
console.log(result.details[1].keywords); // [ 'uzum', 'olma' ]
```

## Testlar

Node.js 20 yoki undan yuqori versiya bilan loyiha papkasida quyidagi buyruqni bajaring. Tashqi paketlar kerak emas.

```sh
node --test engine.test.js
```

Testlar lotin va kirill yozuvi, apostroflar, bosh harflar, o‘nli kasrlar, takrorlar, uzilgan graf, barqaror saralash va hajm chegaralarini qamraydi.

## Cheklovlar

- Bir safarda 30 000 tagacha UTF-16 kod birligi va 180 tagacha gap. Har yangi satr gap chegarasi hisoblanadi.
- Xulosa asl gaplardan tuziladi. Sinonimlar, qo‘shimchalar va ikki yozuv orasidagi mosliklar avtomatik tenglashtirilmaydi. Mazmun uchun zarur kontekst tushib qolishi mumkin.
- Matn serverga yuborilmaydi va sahifa yangilanganda saqlanmaydi. Kerakli natijani oldindan yuklab oling.
- Takrorlanmaydigan gaplar so‘ralgan sondan kam bo‘lsa, ilova borini qaytaradi.
