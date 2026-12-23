# Reverse Proxy Project

## 1. معرفی پروژه

این پروژه شامل پیاده‌سازی یک Reverse Proxy با زبان Python و استفاده از Docker است. پراکسی معکوس بین کلاینت‌ها و سرورهای مقصد قرار می‌گیرد؛ درخواست‌های دریافتی را بررسی می‌کند، مقصد مناسب را بر اساس دامنه و مسیر انتخاب می‌کند و پس از دریافت پاسخ سرور، آن را به کلاینت برمی‌گرداند.

علاوه بر مسیریابی درخواست‌های HTTP، این پروژه از انتقال ارتباط‌های SSH نیز پشتیبانی می‌کند. قابلیت‌های اصلی پیاده‌سازی‌شده عبارت‌اند از:

- مسیریابی درخواست‌ها بر اساس دامنه و مسیر (Domain-based و Path-based Routing)
- خواندن تنظیمات از فایل `config.json`
- توزیع بار بین سرورها با الگوریتم Round Robin
- محدود کردن تعداد درخواست‌ها با الگوریتم Fixed Window
- حذف هدرهای اضافی و وابسته به اتصال بر اساس RFC 9110
- انتقال دوطرفه داده‌های SSH
- ثبت رویدادهای مهم درخواست‌ها

## 2. معماری و اجزای پروژه

توپولوژی پروژه از هفت کانتینر اصلی تشکیل شده است:

| سرویس | وظیفه |
|---|---|
| proxy | دریافت درخواست‌ها، مسیریابی و انتقال داده‌ها |
| client1 | ارسال درخواست‌های HTTP و SSH |
| client2 | ارسال درخواست‌های HTTP و آزمایش هم‌زمانی |
| frontend1 | ارائه سرویس وب اول |
| frontend2 | ارائه سرویس وب دوم |
| backend | پردازش درخواست‌های دریافتی از فرانت‌اندها |
| ssh-server | فراهم کردن سرویس SSH |

دو فرانت‌اند از یک بک‌اند مشترک استفاده می‌کنند. پراکسی نیز از طریق شبکه داخلی Docker به سرویس‌ها متصل می‌شود.

### قوانین مسیریابی

قواعد اصلی مسیریابی به شکل زیر تعریف شده‌اند:

| دامنه | مسیر | مقصد |
|---|---|---|
| myapp.ir | /domain-test | frontend1 |
| meow.ir | /domain-test | frontend2 |
| myapp.ir | /meow | frontend2 |
| myapp.ir | /website | frontend_pool |

مسیر `/website` از الگوریتم Round Robin استفاده می‌کند و درخواست‌ها را به‌صورت نوبتی به دو فرانت‌اند می‌فرستد.

### پورت‌های مورد استفاده

| سرویس | پورت |
|---|---:|
| HTTP Proxy | 8080 |
| SSH Proxy | 2222 |
| Frontend 1 | 3000 |
| Frontend 2 | 3000 |
| Backend | 8081 |
| SSH Server | 22 |

## 3. پیش‌نیازها

- Docker Desktop
- Docker Engine فعال
- Docker Compose

نسخه ابزارهای مورد استفاده قابل مشاهده است:

```powershell
docker --version
docker compose version
```

## 4. ساخت و اجرای پروژه

فایل `docker-compose.yml` در پوشه اصلی پروژه قرار دارد. برای ساخت Imageها و اجرای تمام سرویس‌ها، دستور زیر اجرا می‌شود:

```powershell
docker compose up --build -d
```

این دستور Imageهای موردنیاز را می‌سازد و کانتینرهای پروژه را در پس‌زمینه اجرا می‌کند.

وضعیت سرویس‌ها:

```powershell
docker compose ps
```

مشاهده لاگ‌های پراکسی:

```powershell
docker compose logs proxy
```

مشاهده زنده لاگ‌ها:

```powershell
docker compose logs -f proxy
```

توقف سرویس‌ها:

```powershell
docker compose down
```

در تست‌های HTTP از داخل کانتینرهای کلاینت، آدرس پراکسی `http://proxy:8080` و از سیستم میزبان ویندوز، آدرس `http://localhost:8080` استفاده می‌شود.

---

# 5. سناریوهای تست

در این بخش، دستورات اجرایی و نتایج مورد انتظار برای ۹ سناریوی تست پروژه ارائه شده‌اند.

## سناریو ۱: راه‌اندازی و خواندن تنظیمات از فایل Config

هدف این تست بررسی خواندن تنظیمات هنگام راه‌اندازی و امکان تغییر پورت Listener بدون تغییر کد یا ساخت مجدد Image است.

### مرحله اول: بررسی عملکرد اولیه

مقدار Listener مربوط به HTTP در فایل `config/config.json` برابر 8080 است.

درخواست اولیه از سیستم میزبان:

```powershell
curl.exe --noproxy "*" -i -H "Host: myapp.ir" http://localhost:8080/domain-test
```

**نتیجه مورد انتظار:** دریافت پاسخ موفق از FRONTEND 1.

### مرحله دوم: تغییر پورت

پورت Listener مربوط به HTTP در فایل `config/config.json` از 8080 به 8081 تغییر داده می‌شود.

سپس کانتینر پراکسی بدون ساخت مجدد Image راه‌اندازی مجدد می‌شود:

```powershell
docker compose up -d --no-deps --force-recreate proxy
```

برای مشاهده پورت Listener:

```powershell
docker compose logs proxy
```

**نتیجه مورد انتظار:** پیام شروع HTTP Listener روی پورت 8081.

### مرحله سوم: ارسال درخواست به پورت جدید

از داخل Client 1:

```powershell
docker exec -it client1 sh
```

سپس:

```bash
curl -i -H "Host: myapp.ir" http://proxy:8081/domain-test
```

**نتیجه مورد انتظار:** دریافت پاسخ موفق از FRONTEND 1 روی پورت جدید 8081.

### مرحله چهارم: بازگرداندن پورت اولیه

پورت HTTP در فایل Config دوباره به 8080 تغییر داده می‌شود و پراکسی مجدداً راه‌اندازی می‌شود:

```powershell
docker compose up -d --no-deps --force-recreate proxy
```

---

## سناریو ۲: مسیریابی بر اساس دامنه و مسیر

هدف این تست بررسی انتخاب سرور مقصد بر اساس دامنه و مسیر درخواست است.

### تست اول: مسیریابی بر اساس دامنه

درخواست به دامنه `myapp.ir`:

```powershell
curl.exe --noproxy "*" -i -H "Host: myapp.ir" http://localhost:8080/domain-test
```

**نتیجه مورد انتظار:** پاسخ از FRONTEND 1.

درخواست به همان مسیر با دامنه `meow.ir`:

```powershell
curl.exe --noproxy "*" -i -H "Host: meow.ir" http://localhost:8080/domain-test
```

**نتیجه مورد انتظار:** پاسخ از FRONTEND 2.

### تست دوم: مسیریابی بر اساس مسیر

درخواست به مسیر `/domain-test`:

```powershell
curl.exe --noproxy "*" -i -H "Host: myapp.ir" http://localhost:8080/domain-test
```

**نتیجه مورد انتظار:** پاسخ از FRONTEND 1.

درخواست به مسیر `/meow`:

```powershell
curl.exe --noproxy "*" -i -H "Host: myapp.ir" http://localhost:8080/meow
```

**نتیجه مورد انتظار:** پاسخ از FRONTEND 2.

---

## سناریو ۳: انتقال درخواست POST و بدنه پیام

هدف این تست بررسی انتقال صحیح درخواست HTTP، هدرها و بدنه درخواست از کلاینت به سرور مقصد است.

دستور زیر از PowerShell اجرا می‌شود:

```powershell
curl.exe --noproxy "*" -i -X POST `
  -H "Host: myapp.ir" `
  -H "Content-Type: text/plain" `
  -d "Hello from POST request!" `
  http://localhost:8080/domain-test
```

**نتیجه مورد انتظار:**

- دریافت پاسخ موفق HTTP
- دریافت درخواست با متد POST در سمت سرور
- انتقال کامل بدنه درخواست
- نمایش محتوای بدنه در پاسخ:

```text
Hello from POST request!
```

---

## سناریو ۴: حذف هدرهای Hop-by-Hop

هدف این تست بررسی عملکرد Encoder و حذف هدرهایی است که نباید از یک اتصال به اتصال دیگر منتقل شوند.حتما یادتان باشد کد مربوط به این بخش رو uncomment کنید که در ویدیو هم تاکید بسیار کردم.

### تست اول: حذف هدرها در درخواست

هدرهای `X-Test` و `Connection: X-Test` به پراکسی ارسال می‌شوند:

```powershell
curl.exe --noproxy "*" -i `
  -H "Host: myapp.ir" `
  -H "Connection: X-Test" `
  -H "X-Test: secret-value" `
  http://localhost:8080/domain-test
```

در خروجی HTML فرانت‌اند، قسمت Received Headers بررسی می‌شود.

**نتیجه مورد انتظار:** هدر `X-Test` و مقدار آن در هدرهای دریافتی فرانت‌اند وجود نداشته باشند.

### تست دوم: حذف هدرها در پاسخ

فرانت‌اند در پاسخ خود هدرهای زیر را ارسال می‌کند:

```text
X-Test: frontend-secret
Connection: close, X-Test
```

**نتیجه مورد انتظار:** پراکسی این هدرها را از پاسخ حذف کند و هدر `Connection` را مطابق تنظیمات خود بازنویسی کند. در نتیجه هدر `X-Test` نباید به کلاینت برسد.

---

## سناریو ۵: توزیع بار با الگوریتم Round Robin

هدف این تست بررسی توزیع نوبتی درخواست‌ها بین دو فرانت‌اند است.

مسیر `/website` به سرویس `frontend_pool` متصل است که شامل دو فرانت‌اند است.

درخواست زیر چند بار ارسال می‌شود:

```powershell
curl.exe --noproxy "*" -i -H "Host: myapp.ir" http://localhost:8080/website
```

**ترتیب مورد انتظار پاسخ‌ها:**

```text
FRONTEND 1
FRONTEND 2
FRONTEND 1
FRONTEND 2
```

برای جلوگیری از تداخل با Rate Limiter، بین درخواست‌ها کمی فاصله زمانی قرار داده می‌شود.

---

## سناریو ۶: محدودیت تعداد درخواست‌ها با Rate Limiter

هدف این تست بررسی الگوریتم Fixed Window و مستقل بودن محدودیت درخواست‌ها برای هر IP است.

تنظیمات پروژه به‌گونه‌ای است که هر کلاینت در هر پنجره ۶۰ ثانیه‌ای حداکثر ۳ درخواست مجاز دارد.

### مرحله اول: آزمایش Client 1

ورود به کانتینر Client 1:

```powershell
docker exec -it client1 sh
```

ارسال چهار درخواست متوالی:

```bash
curl -i -H "Host: myapp.ir" http://proxy:8080/domain-test
curl -i -H "Host: myapp.ir" http://proxy:8080/domain-test
curl -i -H "Host: myapp.ir" http://proxy:8080/domain-test
curl -i -H "Host: myapp.ir" http://proxy:8080/domain-test
```

**نتیجه مورد انتظار:**

- سه درخواست اول: پاسخ موفق
- درخواست چهارم: پاسخ `429 Too Many Requests`

### مرحله دوم: آزمایش Client 2

در یک پنجره PowerShell جداگانه:

```powershell
docker exec -it client2 sh
```

ارسال درخواست:

```bash
curl -i -H "Host: myapp.ir" http://proxy:8080/domain-test
```

درخواست‌های بعدی نیز به همین ترتیب ارسال می‌شوند.

**نتیجه مورد انتظار:** با وجود محدود شدن Client 1، درخواست‌های Client 2 همچنان مجاز باشند. پس از سه درخواست موفق از Client 2، درخواست چهارم آن نیز باید پاسخ 429 دریافت کند.

### مرحله سوم: بررسی پایان پنجره زمانی

پس از پایان پنجره ۶۰ ثانیه‌ای، درخواست جدیدی از Client 1 ارسال می‌شود:

```bash
curl -i -H "Host: myapp.ir" http://proxy:8080/domain-test
```

**نتیجه مورد انتظار:** درخواست مجدداً پذیرفته شود.

---

## سناریو ۷: انتقال ارتباط SSH و هم‌زمانی با HTTP

هدف این تست بررسی انتقال دوطرفه داده‌های SSH و توانایی پراکسی در مدیریت هم‌زمان ارتباط SSH و درخواست‌های HTTP است.

### مرحله اول: اتصال SSH از Client 1

```powershell
docker exec -it client1 sh
```

داخل کانتینر:

```bash
ssh -p 2222 testuser@proxy
```

اطلاعات ورود:

```text
Username: testuser
Password: testpass
```

پس از برقراری اتصال، نشست SSH باز نگه داشته می‌شود.

### مرحله دوم: ارسال درخواست HTTP از Client 2

در یک پنجره PowerShell جداگانه:

```powershell
docker exec -it client2 sh
```

داخل کانتینر:

```bash
curl -i -H "Host: myapp.ir" http://proxy:8080/domain-test
```

**نتیجه مورد انتظار:**

- دریافت پاسخ موفق HTTP از FRONTEND 1
- برقرار ماندن نشست SSH مربوط به Client 1
- عدم قطع شدن ارتباط SSH در زمان پردازش درخواست HTTP

---

## سناریو ۸: مدیریت خطای سرور مقصد و پاسخ 502

هدف این تست بررسی رفتار پراکسی در زمان از دسترس خارج شدن یکی از سرورهای مقصد است.

### مرحله اول: توقف FRONTEND 1

```powershell
docker compose stop frontend1
```

### مرحله دوم: ارسال درخواست به FRONTEND 1

```powershell
curl.exe --noproxy "*" -i -H "Host: myapp.ir" http://localhost:8080/domain-test
```

**نتیجه مورد انتظار:**

```text
HTTP/1.1 502 Bad Gateway
```

### مرحله سوم: بررسی عملکرد FRONTEND 2

```powershell
curl.exe --noproxy "*" -i -H "Host: myapp.ir" http://localhost:8080/meow
```

**نتیجه مورد انتظار:** دریافت پاسخ موفق از FRONTEND 2، با وجود توقف FRONTEND 1.

### مرحله چهارم: راه‌اندازی مجدد FRONTEND 1

```powershell
docker compose start frontend1
```

بررسی وضعیت سرویس‌ها:

```powershell
docker compose ps
```

---

## سناریو ۹: ثبت و ذخیره لاگ‌ها

هدف این تست بررسی ثبت رویدادهای مربوط به درخواست‌ها و انتقال آن‌ها به سرور مقصد است.

لاگ‌های پراکسی از طریق دستورات زیر قابل مشاهده هستند:

```powershell
docker compose logs proxy
```

مشاهده زنده لاگ‌ها:

```powershell
docker compose logs -f proxy
```

اطلاعات ثبت‌شده در لاگ‌ها شامل مواردی مانند زیر است:

- شناسه یکتای درخواست (Request ID)
- IP کلاینت
- متد HTTP
- دامنه و مسیر درخواست
- سرور مقصد انتخاب‌شده
- رویداد ارسال درخواست
- پایان پردازش درخواست

نمونه رکورد مربوط به یک درخواست موفق:

```text
2026-12-19 13:17:09,925 INFO request_id=5b17c759-b6a0-47b3-a2e2-437cd1acd254 client=172.18.0.1 method=GET host=myapp.ir path=/domain-test upstream=frontend1:3000 event=forward
```

طبق نیازمندی پروژه، لاگ‌ها علاوه بر خروجی کانتینر در فایل نیز ذخیره می‌شوند. مسیر فایل لاگ پروژه:

```text
logs/proxy.log
```

محتوای فایل از مسیر پوشه `logs` در سیستم میزبان قابل مشاهده است.

---

## 6. توقف سرویس‌ها

برای توقف و حذف کانتینرهای پروژه:

```powershell
docker compose down
```

برای مشاهده وضعیت کانتینرها:

```powershell
docker compose ps -a
```

