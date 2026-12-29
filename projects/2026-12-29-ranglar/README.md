# Ranglar — rasmdan rang palitrasi

Saytingizdagi tugma yoki fon uchun suratga mos rang izlayapsizmi? **Ranglar** rasmni o‘xshash ranglarga ajratadi. Har guruh uchun HEX kodi va rasmdagi taxminiy ulushni ko‘rsatadi. Palitrani CSS o‘zgaruvchilari sifatida saqlash mumkin.

*An offline palette extractor that uses weighted K-means to group image colors, estimate their shares and export reusable CSS custom properties.*

## O‘rnatish va ishga tushirish

GitHub’da **Code → Download ZIP** orqali arxivni yuklab oching. `projects/2026-12-29-ranglar` papkasidagi [index.html](index.html) faylini zamonaviy brauzerda oching. Papkadagi fayllarni birga saqlang. Paket o‘rnatish yoki hisob ochish talab qilinmaydi.

Mahalliy server kerak bo‘lsa, repozitoriy ildizidan quyidagi buyruqlarni bajaring. So‘ng [127.0.0.1:8000](http://127.0.0.1:8000/) manzilini oching. Serverni `Ctrl+C` bilan to‘xtating.

```sh
cd projects/2026-12-29-ranglar
python3 -m http.server 8000 --bind 127.0.0.1
```

## Birinchi palitra

1. Ilova [Canvas orqali chizilgan tog‘ ko‘li](sample.js) va olti rang bilan ochiladi. Rangli tasma har guruhning ulushini ko‘rsatadi.
2. **Rasm ochish** orqali JPG, PNG yoki WebP tanlang yoki faylni manzara ustiga tashlang. Rasm brauzerda qayta ishlanadi va serverga yuborilmaydi.
3. **Ranglar soni** orqali 3 dan 8 gacha qiymat tanlang. Masalan, 6 dan 5 ga o‘tganda namunadagi ikki to‘q yashil rang bitta guruhga birlashadi.
4. Rangni bosib HEX kodini nusxalang. Brauzer bunga ruxsat bermasa, kodni ajratilgan maydondan qo‘lda nusxalash mumkin.
5. **CSS faylini yuklash** orqali `ranglar.css` faylini oling. **Namunaga qaytish** boshlang‘ich rasmni va olti rangli sozlamani tiklaydi.

Klaviaturada `Tab` va `Shift+Tab` bilan elementlar orasida yuring. Ranglar sonini strelkalar bilan o‘zgartiring. Tugmalarni `Enter` yoki bo‘sh joy bilan bosing.

## Saytda ishlatish

Yuklangan faylni HTML sahifangiz yoniga qo‘ying. `--rang-1` eng katta ulushga ega guruhni bildiradi. Quyidagi misol ranglardan bezak sifatida foydalanadi.

```html
<link rel="stylesheet" href="ranglar.css">
<style>
  .tasma {
    height: 12px;
    background: linear-gradient(90deg, var(--rang-1), var(--rang-2, #fff));
  }
</style>
<div class="tasma"></div>
```

## Yondashuv va cheklovlar

[Interfeys](app.js) tahlil uchun rasmning uzun tomonini ko‘pi bilan 180 pikselga keltiradi. [Hisoblash moduli](palette.js) to‘liq shaffof piksellarni tashlab ketadi, qisman shaffof ranglarni oq fon bilan aralashtiradi. Bir xil RGB ranglar bir marta saqlanadi va piksel soni ularning vazni bo‘ladi.

K-means avval eng ko‘p uchraydigan rangni tanlaydi. Keyingi markazlar mavjud markazlardan uzoqlik va uchrash soniga qarab belgilanadi. Har bir rang eng yaqin markazga biriktiriladi. Markazlar guruhdagi vaznli o‘rtacha rangga ko‘chadi. Markazlar o‘zgarmasa yoki 24 bosqich tugasa, hisob to‘xtaydi. Foizlar o‘ndan birgacha yaxlitlanadi va jami 100% bo‘ladi.

- Fayl hajmi ko‘pi bilan 12 MiB, rasm o‘lchami 32 megapikselgacha. Butunlay shaffof rasmda palitra tuzilmaydi. Rang kam bo‘lsa, natija tanlangan sondan qisqaroq bo‘lishi mumkin.
- Kichraytirish mayda detallarni yo‘qotishi mumkin. RGB masofasi inson ranglarni qanday farqlashini to‘liq aks ettirmaydi. Natija brauzerga qarab biroz o‘zgarishi mumkin.
- Asl fayl o‘zgarmaydi. Sahifa yangilanganda namuna qaytadi.

## Avtomatik testlar

Loyiha papkasida Node.js 22 yoki 24 bilan bajaring.

```sh
node --test palette.test.js
```

[Testlar](palette.test.js) bitta rang, shaffoflik, vaznli o‘rtacha, foizlarni yaxlitlash, yaroqsiz ma’lumot va CSS eksportini tekshiradi. Yana 300 ta sun’iy tasvirda piksellar tartibini teskarisiga o‘zgartirganda palitra saqlanishi, ko‘rinadigan piksellar soni va jami foiz tekshiriladi.
