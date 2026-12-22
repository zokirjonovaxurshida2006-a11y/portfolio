# Ajrat

**Bir manbaga tegishli namunalarni birga saqlaydigan CSV ajratgich.** Tasvirlar klassifikatorini sinayotganda bitta suratning turli nusxalari o‘qitish va test jadvallariga tushsa, model tanish suratda yuqori natija ko‘rsatishi mumkin. Ajrat belgilangan ustunlar orqali bog‘langan qatorlarni topadi va ularni bir bo‘limga joylaydi.

*Ajrat is a dependency-free Python CLI for group-aware train, validation and test splits. It joins linked records transitively, balances class counts and audits the resulting partitions for shared IDs.*

## O‘rnatish va sinov namunasi

Python 3.10 yoki yangirog‘i kerak. Qo‘shimcha paketlar o‘rnatilmaydi. Repozitoriy nusxasini olgach, loyiha papkasiga kiring.

```sh
git clone https://github.com/zokirjonovaxurshida2006-a11y/portfolio.git
cd portfolio/projects/2026-12-22-ajrat
python3 -m ajrat misol.csv --label holat --key rasm --group partiya --ratios 60 20 20 --out natija
```

Windows’da `python3` o‘rniga `py -3` ishlatish mumkin. Dastur mavjud papkaga yozmaydi. Keyingi sinovda masalan, `--out natija2` ni tanlang.

[misol.csv](misol.csv) faylida qutilar holatini tasniflash uchun 30 ta sun’iy yozuv bor. 01 va 02 bir partiyada. 02 va 03 bir xil P02 suratidan olingan. 03 va 04 boshqa bir partiyada. Shu sabab 01 va 04 bevosita bir xil ID ga ega bo‘lmasa ham, to‘rttalasi birga qoladi.

### Namunadagi natija

12 ta mustaqil guruh hosil bo‘ladi. Bir nechta bo‘limda uchragan rasm ID lari soni ham, partiya ID lari soni ham 0.

| Fayl | Vazifasi | Qator | Butun | Ezilgan | Ochiq |
| --- | --- | ---: | ---: | ---: | ---: |
| `natija/train.csv` | Modelni o‘qitish | 18 | 6 | 6 | 6 |
| `natija/valid.csv` | Sozlamalarni tanlash | 6 | 2 | 2 | 2 |
| `natija/test.csv` | Yakuniy baholash | 6 | 2 | 2 | 2 |

`natija/report.json` faylida bo‘limlar ulushi, sinflar soni, mustaqil guruhlar soni, ID kesishuvlari va ogohlantirishlar bor. CSV fayllarida asl ustunlar va har bir bo‘lim ichidagi qatorlar tartibi saqlanadi.

## O‘z jadvalingiz bilan ishlash

Birinchi satrda yagona ustun nomlari bo‘lgan, vergul bilan ajratilgan UTF-8 CSV tayyorlang. Maydon ichidagi vergul yoki yangi satrni qo‘shtirnoq bilan chegaralang. Kamida bitta manba yoki guruh ustuni kerak.

| Parametr | Ma’nosi |
| --- | --- |
| `--label holat` | Har qatorning sinfi. Majburiy. |
| `--key rasm` | Bitta manba uchun sinf o‘zgarmasligi kerak. Ziddiyat aniqlansa, dastur to‘xtaydi. |
| `--group partiya` | Bitta guruhda turli sinflar bo‘lishi mumkin. Bir nechta ustun uchun bu parametrni takrorlang. |
| `--ratios 60 20 20` | Uchta musbat butun foiz, yig‘indisi 100. Standart qiymatlar 70, 15 va 15. |
| `--seed 42` | Bir xil muhitda taqsimotni takrorlash uchun boshlang‘ich qiymat. Standart qiymat 42. |
| `--out natija` | Yangi papka yo‘li. Majburiy. |

Masalan, sinflari turlicha bo‘lgan suratlarni bitta partiya doirasida saqlash uchun faqat guruhni ko‘rsating. Bunda surat bo‘yicha ajralish tekshirilmaydi.

```sh
python3 -m ajrat misol.csv --label holat --group partiya --out partiyalar
python3 -m ajrat --help
```

## Algoritm

1. **Bog‘lanishlar.** Union-Find algoritmi biror tanlangan ustunda bir xil qiymat uchragan qatorlarni birlashtiradi. Ustunlar alohida tekshiriladi. Masalan, bir yozuvning rasm ID si boshqasining partiya ID siga tengligi bog‘lanish hosil qilmaydi.
2. **Taqsimot.** Dastur sakkiz xil tartibni sinaydi. Har birida guruhlarni bo‘limlarga joylab, keyin to‘rt martagacha yaxshiroq joylashuvni qidiradi. Avval o‘qitish bo‘limida, so‘ng jami bo‘limlarda yetishmayotgan sinflar sonini kamaytiradi. Teng natijalarda umumiy va har bir sinf bo‘yicha qatorlar sonining maqsaddan kvadratik og‘ishi kichik variant yutadi.
3. **Nazorat.** Alohida tekshiruv uchala bo‘lim to‘laligini va tanlangan har bir ustunda ID lar kesishmasligini tekshiradi. Xatoda dastur nolga teng bo‘lmagan chiqish kodi bilan tugaydi. Biror sinf yo‘q bo‘lsa yoki ulush 5 foiz punktidan ko‘p farq qilsa, natija ogohlantirish bilan saqlanadi.

## Cheklovlar

- Uchta mustaqil guruhdan kam bo‘lsa, uchta bo‘sh bo‘lmagan bo‘lim yaratib bo‘lmaydi. Guruhlar yirik yoki sinflar kamyob bo‘lsa, aniq foizlar va barcha sinflar qamrovi kafolatlanmaydi.
- Dastur faqat siz tanlagan ID larni tekshiradi. ID si boshqa bo‘lgan o‘xshash rasmlarni ko‘rmaydi. Taqqoslashda chetdagi bo‘shliqlar olinadi, harf registri va boshidagi nollar farqlanadi. Qatorlar, shu jumladan takrorlari, o‘chirilmaydi.
- Jadval xotiraga to‘liq yuklanadi. Usul bitta sinfli yozuvlar tasnifi uchun mo‘ljallangan. Vaqt bo‘yicha kelajakni bashorat qilish uchun xronologik ajratish kerak.

## Avtomatik testlar

```sh
python3 -m unittest discover -s tests -v
```

Sinovlar haqiqiy buyruq orqali CSV va JSON yaratadi, qatorlarning saqlanishi va guruhlar ajralishini mustaqil tekshiradi. Noto‘g‘ri CSV, aralash sinflar, takrorlar, guruhlarning bilvosita aloqalari, yozishdagi xatolar va 40 ta sun’iy jadval ham sinovdan o‘tadi.
