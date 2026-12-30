# راهنمای EEG Integrity Checker v0.2

این یک ابزار پژوهشی مستقل است؛ نه ابزار تشخیص بالینی و نه محصول هوش مصنوعی.
برای بررسی اعتبار متادیتای EEG طراحی شده است.

**چیزی که اجرا شد:** دو فایل واقعی یک شرکت‌کننده (S001) با چشم باز و چشم بسته،
هرکدام ۶۱ ثانیه و ۶۴ کانال. در هر دو، طیف سیگنال از ۶۰ هرتز پشتیبانی کرد.
این اختلاف را در مستندات MNE-BIDS با ۵۰ هرتز و دو دقیقه دیدیم.
این یک مطالعه تک‌فردی برای آزمایش ابزار است؛ نتیجه درباره همه افراد یا
اعتبار تشخیصی نیست.

### اجرای پروژه روی ویندوز

فایل ZIP را استخراج و PowerShell را در پوشه پروژه باز کن:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe examples/fetch_example.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m eeg_integrity examples/data/S001R02.edf --sidecar examples/tutorial-claims.json --reference examples/data/openneuro-run2.json --events examples/data/openneuro-run2-events.tsv --json-out examples/audit-report.json
```

- فایل README توضیح فنی و منابع را دارد.
- examples/audit-report.json نتیجه قابل بررسی را نشان می‌دهد.
- examples/audit-run1.json کنترل چشم باز با متادیتای مستقل است.
- examples/line-frequency-evidence.png نمودار طیف واقعی دو ثبت است.
- eeg_integrity/spectral.py الگوریتم تشخیص و audit.py بررسی متادیتا را دارد.

داده‌های اصلی در ZIP قرار ندارند؛ اسکریپت دانلود فایل‌های عمومی را با
شناسه SHA-256 کنترل می‌کند. نسخه نخست فقط EDF را پشتیبانی می‌کند.

ایده را بعد از بررسی ابزارهای موجود و اعتبارسنجی علمی توسعه می‌دهیم.
فعلاً هیچ PR یا مخزن عمومی ایجاد نشده است.


### مرحلهٔ دوم: تطبیق هویت ثبت و رویدادها

```powershell
.\.venv\Scripts\python.exe examples/fetch_validation.py
.\.venv\Scripts\python.exe examples/validate_pairing.py
.\.venv\Scripts\python.exe -m eeg_integrity examples/data/S001R02.edf --reference examples/data/S001R02-reference.json --events examples/data/S001R02-events.tsv --manifest examples/validation-manifest.json --record-id S001R02
```

در فایل validation-results.json، ۸ ثبت از ۵ شرکت‌کننده در دو مطالعه،
در ۴۰ حالت کنترل‌شده بررسی شده‌اند. هر ۴۰ نتیجه مطابق انتظار بود:
۸ حالت درست، ۱۶ جابه‌جایی فایل و ۱۶ حالت فاقد شواهد کافی.
این آزمون، تطبیق هش فایل با فهرست مرجع را نشان می‌دهد؛ نه صحت علمی
برچسب اولیه یا میزان خطای واقعی در پژوهش‌ها. تطبیق زمان رویداد به تنهایی
۷ مورد از ۸ جابه‌جایی برچسب را مشکوک اعلام نکرد. راهنمای انگلیسی
docs/VALIDATION.md روش، منابع، محدودیت و معیار توقف را توضیح می‌دهد.
