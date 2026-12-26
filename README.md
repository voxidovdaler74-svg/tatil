# Ta’til testlari V3.0

Flask, SQLite, HTML/CSS va Vanilla JavaScript asosidagi 5- va 9-sinf test platformasi. Matematik formulalar brauzerning MathML mexanizmi, chizmalar SVG bilan ishlaydi. Tashqi JavaScript kutubxonasi kerak emas. Qishki fon — Ryan Pohanicning CC0 fotosurati (Wikimedia Commons), lokal nusxa ixtiyoriy. Telegram funksiyasi olib tashlangan.

## Windows / VS Code: V2 dan yangilash

1. Eski serverda Ctrl+C bosing. Eski loyiha papkasining **to‘liq zaxirasini** oling. V3 ZIP faylni yangi alohida papkaga oching va VS Code'da shu papkani tanlang. Eski papkani o‘chirmang.
2. Eski `.env` faylini va `instance/` papkasini yangi loyiha papkasiga nusxalang. Agar `DATABASE_PATH` mutlaq manzil bo‘lsa, yangi papkadagi nusxaga moslang. `.env` dagi `ADMIN_LOGIN=admin` qatorini qo‘shing (agar yo‘q bo‘lsa). Eski `ADMIN_PASSWORD` saqlanadi; avval skrinshotda ko‘ringan `SECRET_KEY` ni yangilang. Eski Telegram sozlamasi ishlatilmaydi, uni o‘chirish mumkin. Baza birinchi ishga tushishda avtomatik yangilanadi; eski parolsiz o‘quvchilarni admin parol belgilash orqali faollashtiradi. Ism-familiya to‘qnashsa, admin noyob login belgilaydi. Eski hisobni yangi ro‘yxatdan o‘tish orqali egallab olishga ruxsat yo‘q.
3. PowerShell terminalida:

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe app.py
```

4. http://127.0.0.1:5000/ oching. Ham admin, ham o‘quvchi shu sahifadan kiradi. Birinchi admin logini `.env` dagi `ADMIN_LOGIN`, paroli `ADMIN_PASSWORD`. Admin login/paroli keyin bazada saqlanadi; `.env` dagi o‘zgarish mavjud adminni avtomatik qayta yozmaydi. `/admin` faqat admin seansi bilan ochiladi.
5. Brauzerda Ctrl+F5. Admin paneldagi **Testlarni boshqarish** va **O‘quvchilar va natijalar** bo‘limlarini tekshiring. O‘quvchining bosh sahifasida ikki asosiy tugma: Test ishlash, Natijalarni ko‘rish.

### Yangidan o‘rnatish

`Copy-Item .env.example .env` orqali sozlamani yarating, kuchli admin paroli va `SECRET_KEY` (64 tasodifiy hex belgi) kiriting. `py -3.13 -c "import secrets; print(secrets.token_hex(32))"` kalit yaratadi. `HOLIDAY_START` ixtiyoriy, umumiy reyting boshlanish sanasi. Keyin yuqoridagi buyruqlarni bajaring. `.env` va SQLite faylini GitHub'ga yuklamang.

### Qishki fotosurat

Sayt fotosuratni Wikimedia'dan oladi, internet bo‘lmasa gradient va qor animatsiyasi saqlanadi. Fotosuratni lokal fayl qilish uchun loyiha terminalida `powershell -ExecutionPolicy Bypass -File .\download-photo.ps1` buyrug‘ini ishlating yoki o‘zingizga tegishli JPEG fotosuratni `static/winter.jpg` nomida joylashtiring. Sahifani yangilang. Rasm arxivga kiritilmagan: ushbu muhitda tashqi rasmni yuklab olish amalga oshmadi. Manba: Ryan Pohanic, 2015, CC0, https://commons.wikimedia.org/wiki/File:Snow_covered_tree_landscape_(Unsplash).jpg .

## Testlarni tayyorlash

Testlar JSON formatida. `samples/5-sinf-V2.json`, `samples/9-sinf-V2.json` va `samples/9-sinf-grafikli.json` to‘liq namunalar. Notepad, VS Code yoki Python bilan tahrirlang. Admin sahifasida 30 ta namuna savol yaratish, JSON fayldan yuklash, matnni tahrirlash, tekshirish va oldindan ko‘rish mumkin. `demo.py` Python namuna generatori. Savollar 30 ta, 5-sinf: matematika; 9-sinf: 20 algebra, 10 geometriya. Har bir savolda 4 xil javob va bitta to‘g‘ri variant bo‘lishi shart.

```json
[
  {
    "type": "algebra",
    "text": "$\\frac{x^2-25}{x-5}$ ni x ≠ 5 shartida soddalashtiring.",
    "options": ["x-5", "x+5", "x^2-5", "5"],
    "answer": "B",
    "explanation": "Ayirmalar kvadrati formulasi: (x−5)(x+5)."
  },
  {
    "type": "geometriya",
    "text": "Uchburchakning gipotenuzasini toping.",
    "options": ["10 sm", "12 sm", "13 sm", "17 sm"],
    "answer": "C",
    "explanation": "$\\sqrt{5^2+12^2}=13$",
    "diagram": {"type":"right_triangle","labels":{"base":"12 sm","height":"5 sm","hypotenuse":"?"}}
  }
]
```
Bu ikki savol faqat format namunasi, saqlash uchun 30 ta kerak. MathML qo‘llab-quvvatlaydigan LaTeX buyruqlari: `\frac`, `\sqrt`, `\sqrt[3]`, `^`, `_`, `\sin`, `\cos`, `\pi`, `\alpha` va boshqalar. To‘liq LaTeX yoki KaTeX emas; noma’lum formulalar matn bo‘lib chiqadi. Oddiy kasr va ildizlar ham avtomatik formatlanadi. SVG diagram turlari: `triangle`, `right_triangle`, `rectangle`, `square`, `circle`, `trapezoid`, `graph`. Grafik `curves` orqali y=ax²+bx+c, `points` orqali nuqtalar, `segments` orqali kesmalarni chizadi. Misollarni samples ichidan ko‘ring. PNG, JPEG, WebP rasmni admin panelida savol raqami orqali biriktirish mumkin (250 KB gacha); u JSONga data URL sifatida yoziladi. Rasmda javobni ko‘rsatmaslik o‘qituvchining mas’uliyati. Matematik savollarni nashrdan oldin o‘qituvchi tekshirsin.

## Testni almashtirish va reyting

Testni tahrirlash/o‘chirish mumkin, hatto ishlangan bo‘lsa ham. Ishlangan test almashtirilsa, uning eski savollari va barcha urinishlari arxiv jadvallariga ko‘chadi, faol reytingdan chiqariladi. O‘quvchi yangisini rasmiy urinish sifatida ishlaydi. Boshqa sana/sinf natijalari o‘zgarmaydi. CSV arxiv eksporti va SQLite zaxirasi mavjud. O‘quvchi odatda bir kunda bir marta reyting uchun ishlaydi, keyingi urinishlar mashq rejimida. Ochiq sinf reytingida familiyaning bosh harfi ko‘rsatiladi. Ro‘yxatdan o‘tish maktab a'zoligini o‘z-o‘zidan tasdiqlamaydi; admin hisoblarni nazorat qilishi kerak.

## GitHub + Render

ZIP tarkibini (ZIPning o‘zini emas) GitHub private repository'ga yuklang, `.env`, `.venv`, `instance` va bazani yubormang. Render Blueprint orqali `render.yaml` ni tanlang. `ADMIN_PASSWORD` ni maxfiy sozlang, `SECRET_KEY` avtomatik hosil qilinadi. Free tarif faqat namoyish uchun: SQLite fayli restart/redeploy paytida yo‘qolishi mumkin. Haqiqiy o‘quvchi hisoblari va natijalarini doimiy saqlash uchun `render.persistent.example.yaml` asosidagi pullik persistent disk konfiguratsiyasidan foydalaning va zaxira nusxalar oling. Mahalliy baza Render'ga o‘z-o‘zidan ko‘chmaydi. Maxfiy ma’lumotlarni ommaga chiqarmang.

## Sinovlar

`python -m unittest discover -s tests -v` HTTP va mantiqiy sinovlarni bajaradi. `node tests/test_visuals.js` matematik renderer sinovi. Ixtiyoriy `python tests/browser_visual_smoke.py` Playwright + Chromium o‘rnatilgan muhitda 390 px vizual sinovini bajaradi. Bu ishlab chiqish muhitida Flask o‘rnatilmagan, 4 ta HTTP sinov o‘tkazilmadi; mahalliy kompyuterda albatta tekshiring. Natijalar `test-results.txt` da.
