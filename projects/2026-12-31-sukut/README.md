# Sukut

Nutqni tanish modeli uchun bir nechta gapni bitta WAV faylga yozib oldingizmi? **Sukut** uzun pauzalar bo‘yicha yozuvni bo‘ladi. Har bir bo‘lakning asl yozuvdagi o‘rnini jadvaldan topib, tinglash yoki matn bilan belgilash mumkin. Dastur kompyuteringizda ishlaydi va yozuvni hech qayerga yubormaydi.

*An offline Python tool that splits PCM WAV recordings at quiet gaps and exports lossless clips with a frame-indexed CSV manifest.*

## O‘rnatish va namuna

Python 3.10 yoki yangirog‘i yetadi. Barcha modullar Python tarkibida bor. Repozitoriyni yuklab, ildiz papkasidan quyidagilarni bajaring.

```sh
cd projects/2026-12-31-sukut
python3 -m sukut
```

Fayl nomi berilmasa, dastur xotirada shovqin va sukutdan iborat sun’iy namuna yaratadi. Unda inson ovozi yo‘q. Natijaning dastlabki uch satri quyidagicha chiqadi.

```text
Sun’iy namuna · 16000 Hz · 2 ta bo‘lak
0001   0.240 → 1.360 s    1.120 s
0002   2.380 → 3.200 s    0.820 s
```

Birinchi bo‘lak ichida 120 ms pauza saqlanadi. Alohida 40 ms shovqin tushib qoladi. Pauza chegarasini 100 ms ga tushirib ko‘ring. Birinchi bo‘lak ikkiga bo‘linadi va jami uchta bo‘lak chiqadi.

```sh
python3 -m sukut --pause 100 --pad 20
```

Namunani standart sozlamalarda diskka yozish uchun yangi papka nomini bering.

```sh
python3 -m sukut -o bolaklar
```

`bolaklar/` ichida `part_0001.wav`, `part_0002.wav` va `index.csv` paydo bo‘ladi. Dastur mavjud papkaga yozmaydi. Takroriy eksport uchun boshqa nom tanlang.

## O‘z yozuvingizni ajratish

Siqilmagan 16 bitli PCM WAV faylini tanlang. Mono va stereo yozuvlar, 8 000 dan 192 000 Hz gacha namuna olish chastotasi qo‘llanadi. Quyidagi buyruqlarda `yozuv.wav` o‘rniga faylingiz yo‘lini kiriting. Avval vaqtlarni ko‘ring, so‘ng saqlang.

```sh
python3 -m sukut yozuv.wav
python3 -m sukut yozuv.wav --db -36 --pause 400 --minimum 150 --pad 60 -o natija
```

| Parametr | Standart qiymat | Qachon o‘zgartirish kerak? |
| --- | --- | --- |
| `--db` | −36 dBFS | Past ovoz yo‘qolsa −42 ni, fon shovqini ham ajralsa −30 ni sinang. Oraliq −90 dan 0 gacha. |
| `--pause` | 400 ms | Gap ichidagi pauzalar bo‘linib ketsa, oshiring. Eng kichik qiymat 10 ms. |
| `--minimum` | 150 ms | Qisqa chertishlar saqlanib qolsa, oshiring. Faqat faol vaqt hisoblanadi. Eng kichik qiymat 1 ms. |
| `--pad` | 60 ms | So‘z chetlari qirqilsa, ikki tomondagi zaxirani oshiring. Qiymat 0 dan `--pause` yarmigacha bo‘lishi mumkin. |

`-o` berilmasa yoki yetarlicha faol tovush topilmasa, natija papkasi yaratilmaydi. Noto‘g‘ri parametr yoki fayl xatosida dastur 2 kodi bilan tugaydi. Yozish vaqtida disk to‘lsa, papkada chala fayllar qolishi mumkin.

### Vaqtlarni o‘qish

`index.csv` faylining birinchi ikki satri namunada shunday ko‘rinadi.

```csv
file,start_frame,end_frame,start_s,end_s,duration_s
part_0001.wav,3840,21760,0.240000,1.360000,1.120000
```

Bitta audio kadr har bir kanaldan bir vaqt nuqtasidagi bittadan qiymatni oladi. Kadrlar noldan sanaladi. `start_frame` bo‘lakka kiradi, `end_frame` esa undan keyingi birinchi kadr. Misolda 21 760 − 3 840 = 17 920 kadr, ya’ni 16 000 Hz da 1,12 soniya. Sekund ustunlari olti kasr xonasigacha yaxlitlanadi. Aniq kesish uchun kadr raqamlarini ishlating.

## Yondashuv va cheklovlar

1. `sukut/detect.py` yozuvni taxminan 10 ms lik bloklarda o‘qiydi. Har bir kanal uchun amplitudalar kvadratlari o‘rtachasidan ildiz (RMS) oladi. Kamida bitta kanal chegaraga yetsa, blok faol hisoblanadi. Qarama-qarshi fazadagi stereo kanallar bir-birini so‘ndirmaydi.
2. Chegaradan past bloklarning umumiy davomiyligi ketma-ket `--pause` ga yetsa, bo‘lak tugaydi. Qisqaroq pauzalar bo‘lak ichida qoladi. Faol vaqti yetarli bo‘laklarga yozuv chegarasidan chiqmaydigan zaxira qo‘shiladi.
3. `sukut/audio.py` asl fayldan kerakli oraliqlarni qayta o‘qib, PCM qiymatlarini o‘zgartirmasdan ko‘chiradi. Chastota va kanallar saqlanadi. Asl fayldagi qo‘shimcha metadata ko‘chirilmaydi.

Dastur tovush balandligini o‘lchaydi. U nutqni shovqindan ajratmaydi, gapiruvchini aniqlamaydi va matn yozmaydi. Uzluksiz baland fon butun yozuvni bitta bo‘lakka birlashtirishi mumkin. Aniqlash qadami taxminan 10 ms. Modelni o‘qitishdan avval bo‘laklarni tinglab tekshiring.

## Testlar

Loyiha papkasida bajaring.

```sh
python3 -m unittest discover -s tests -v
```

Testlar 500 ta takrorlanuvchi tasodifiy ketma-ketlikni kadrma-kadr hisob bilan solishtiradi. Shuningdek, sukut, qisqa oxirgi blok, buzilgan WAV, stereo kanallar, CSV vaqtlari, eksport qilingan PCM baytlari va mavjud fayllarning saqlanishini tekshiradi.
