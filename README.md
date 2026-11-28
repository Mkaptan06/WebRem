# Webrem

Kişisel hatırlatıcı ve görev takip uygulaması. İlk sürüm Django Templates,
Django Authentication ve Supabase PostgreSQL kullanır.

## Gereksinimler

- Python 3.14
- Supabase PostgreSQL projesi ve veritabanı bağlantı adresi

Vercel'in Python runtime'ı şu anda Python 3.12–3.14 sürümlerini destekliyor.
Bu nedenle proje Python 3.14'e sabitlenmiştir. [Django 6.1.3 Python 3.14 ve
3.15'i destekler](https://docs.djangoproject.com/en/6.1/releases/6.1/).

## Yerel kurulum

1. Sanal ortam oluşturup etkinleştirin:

   ```powershell
   py -3.14 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Bağımlılıkları yükleyin:

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. `.env.example` dosyasını `.env` olarak kopyalayın ve `SECRET_KEY` ile
   `DATABASE_URL` değerlerini yerel ortamınıza girin. Supabase bağlantı
   bilgisini paneldeki **Connect** bölümünden alın. Vercel gibi sunucusuz
   çalışma ortamlarında Supabase transaction pooler bağlantısı kullanılması
   önerilir. Gerçek sırları repoya eklemeyin.

4. Veritabanı migration'larını uygulayın ve geliştirme sunucusunu başlatın:

   ```powershell
   python manage.py migrate
   python manage.py runserver
   ```

Uygulama `http://127.0.0.1:8000/` adresinde açılır.

## Uygulama akışları

- `/accounts/register/` ve `/accounts/login/`: kullanıcı hesabı işlemleri
- `/dashboard/`: giriş yapan kullanıcının yaklaşan hatırlatıcıları
- `/reminders/`: kullanıcının kendi hatırlatıcılarını listeleme ve filtreleme
- `/reminders/new/`: yeni hatırlatıcı oluşturma
- `/settings/`: tarayıcı bildirim izni ve test bildirimi

Hatırlatıcı kayıtları kullanıcıya özeldir. Uygulama başlık ve açıklama sınırlarını,
geçmiş tarih/saat kontrolünü ve kullanıcı başına 10 kayıt sınırını sunucuda uygular.

## Web Push bildirimleri

VAPID anahtarları, cron secret'ı, Supabase Cron kurulumu ve test adımları için
[bildirim kurulum kılavuzuna](docs/NOTIFICATIONS.md) bakın. Kullanıcıdan push
izni yalnızca bildirim ayarlarında açıkça istediğinde alınır. Cihaz ve işletim
sistemi teslimatı etkileyebilir; uygulama içi hatırlatıcılar izin durumundan
bağımsızdır.

## Testler

Testler Supabase'e bağlanmadan geçici SQLite veritabanında çalışır. PowerShell'de:

```powershell
$env:DJANGO_SETTINGS_MODULE = "config.settings.test"
python manage.py test
Remove-Item Env:DJANGO_SETTINGS_MODULE
```

## Ortam ayarları

`DJANGO_SETTINGS_MODULE` yerel geliştirmede `config.settings.development`,
üretimde `config.settings.production` olmalıdır. Üretim için `DEBUG=False`,
HTTPS ve ortam değişkenleri zorunludur. `.env.example` gerekli değişken adlarını
listeler; gizli değer içermez.

## Vercel ve Supabase'e dağıtım

1. Supabase projesini Frankfurt bölgesinde oluşturun ve **Connect → ORMs / Django**
   bölümünden PostgreSQL bağlantı adresini alın. Sunucusuz kullanım için transaction
   pooler URL'sini kullanın.
2. GitHub deposunu Vercel'e bağlayın. Framework olarak Django algılanmalı ve Python
   sürümü `.python-version` dosyasından 3.14 seçilmelidir.
3. Vercel **Settings → Environment Variables** altında en az şu değerleri
   **Production** için tanımlayın: `DJANGO_SETTINGS_MODULE=config.settings.production`,
   güçlü bir `SECRET_KEY`, Supabase `DATABASE_URL`, `ALLOWED_HOSTS` ve
   `CSRF_TRUSTED_ORIGINS`. Host listelerine şema eklemeyin; origin listelerinde
   `https://` kullanın. Örnek: `ALLOWED_HOSTS=web-rem.vercel.app` ve
   `CSRF_TRUSTED_ORIGINS=https://web-rem.vercel.app`.
4. Vercel her deployment için `VERCEL_URL`, branch için `VERCEL_BRANCH_URL` ve
   production adresi için `VERCEL_PROJECT_PRODUCTION_URL` sistem değişkenlerini
   sağlar. Django bunları host/origin izinlerine otomatik ekler; geçici deployment
   adreslerini elle yazmayın.
5. İlk deploy öncesi veya yeni migration yayımlandığında, güvenilir bir yerel
   ortamda production `DATABASE_URL` ile `python manage.py migrate` çalıştırın.
   Migration'lar Vercel function başlangıcında otomatik çalıştırılmaz.
6. Deploy **Ready** olduktan sonra ana sayfayı, kayıt/giriş sayfalarını ve Vercel
   runtime loglarını kontrol edin. `python manage.py check --deploy
   --settings=config.settings.production` production ayarlarını inceler.

Supabase ve Vercel projeleri ücretsiz planlarda tutulmalıdır. Ücretli plan,
eklentiler veya kaynaklar etkinleştirilmemelidir.

Web Push için gereken `VAPID_*` ve `CRON_SECRET` ayarları ile dakikalık Supabase
Cron kurulumu [bildirim kılavuzunda](docs/NOTIFICATIONS.md) anlatılmıştır.
Push ayarları tamamlanana kadar uygulama içi hatırlatıcılar kullanılabilir;
tarayıcı bildirimi gönderimi yapılandırılmış sayılmaz.
