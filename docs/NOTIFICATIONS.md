# Bildirim kurulumu

Web Push, kullanıcının tarayıcı izni ve cihaz ayarlarına bağlıdır; teslimat
garanti edilmez. İzin istenmesi yalnızca **Bildirim ayarları** ekranındaki
kullanıcı tıklamasıyla başlar. Uygulama içi hatırlatıcı listesi her zaman
kullanılabilir.

## Anahtarları yapılandırma

1. Bağımlılıkları kur: python -m pip install -r requirements.txt.
2. Bir kez python manage.py generate_vapid_keys çalıştır. Komutun ürettiği
   değerleri yerel .env dosyana ve Vercel'in **Preview** ile **Production**
   environment variables alanlarına ayrı ayrı ekle:
   VAPID_PUBLIC_KEY, VAPID_PRIVATE_KEY, VAPID_CLAIMS_EMAIL.
3. CRON_SECRET için en az 32 rastgele bayt üret:
   python -c "import secrets; print(secrets.token_urlsafe(32))".
   Aynı değeri Vercel environment variable'ına ve Supabase Vault'a ekle.
4. python manage.py migrate ile bildirim tablolarını uygula.

Özel anahtarı, cron secret'ını veya gerçek abonelik verisini repoya ekleme.
VAPID anahtar çiftini değiştirmek, mevcut tarayıcı aboneliklerini yeniden
oluşturmayı gerektirebilir.

## Supabase Free üzerinde dakikalık cron

Vercel Hobby Cron, gönderim için gereken dakikalık kesinliği sağlamaz:
ücretsiz planda en fazla günde bir çalışır ve saat hassasiyetinde tetiklenir.
Bu yüzden zamanlayıcı ücretsiz Supabase Postgres Cron'dur; endpoint uygulamanın
Vercel adresinde çalışır. Supabase Dashboard → **Database → Extensions** altında
pg_cron, pg_net ve supabase_vault uzantılarını etkinleştir. Dashboard'daki
**Vault** ekranında uygulamanın tam HTTPS dispatch URL'sini webrem_dispatch_url,
Vercel'e koyduğun CRON_SECRET değerini de webrem_cron_secret adıyla kaydet.
Secret değerlerini SQL metnine yapıştırma. Ardından SQL Editor'da zamanlayıcıyı kur:

```sql
select cron.schedule(
  'webrem-dispatch-reminders',
  '* * * * *',
  $$
  select net.http_post(
    url := (
      select decrypted_secret
      from vault.decrypted_secrets
      where name = 'webrem_dispatch_url'
    ),
    headers := jsonb_build_object(
      'Content-Type', 'application/json',
      'Authorization', 'Bearer ' || (
        select decrypted_secret
        from vault.decrypted_secrets
        where name = 'webrem_cron_secret'
      )
    ),
    body := '{}'::jsonb,
    timeout_milliseconds := 8000
  ) as request_id;
  $$
);
```

Bu SQL'i yalnızca gerçek Vercel URL'si ve production environment variables
hazır olduktan sonra çalıştır. Secret'ları değiştirirken Vault ekranında
mevcut kayıtları düzenle; yinelenen secret oluşturma.

Son çalışmaları Supabase SQL Editor'da doğrula:

```sql
select jobname, schedule, active
from cron.job
where jobname = 'webrem-dispatch-reminders';

select status_code, content, timed_out, error_msg, created
from net._http_response
order by created desc
limit 10;
```

status_code = 200 endpoint'in kuyruğu işlediğini gösterir; bildirim servisinin
cihaza teslimatı ayrıca **Bildirim ayarları → Test bildirimi gönder** ile
doğrulanmalıdır. Zamanlayıcıyı durdurmak için:

```sql
select cron.unschedule(jobid)
from cron.job
where jobname = 'webrem-dispatch-reminders';
```

## Güvenilirlik davranışı

- Her occurrence ve tarayıcı aboneliği çifti için tek bir gönderim satırı
  oluşturulur. Aynı cron çağrısı tekrarlandığında gönderilmiş kayıt tekrarlanmaz.
- Başarısız gönderimler en fazla beş denemeyle artan aralıklarla tekrar kuyruğa
  girer. Geçersiz (404/410) endpoint'ler pasifleştirilir.
- Bir çağrıda en fazla iki push gönderilir; böylece Hobby function süre sınırına
  uygun, kısa işler yapılır. Gecikmiş occurrence yalnızca ilk 15 dakika içinde
  push kuyruğuna alınır.
- Push servisi kabul etmiş olsa bile tarayıcı, cihaz veya işletim sistemi
  bildirimi gizleyebilir. Uygulama kesin teslimat sözü vermez.
- pg_net isteği asenkron gönderir; Supabase belgelerine göre HTTP yanıtları
  altı saat saklanır. SQL erişimi olan veritabanı kullanıcıları bu kurulumun
  ayrıcalıklı parçasıdır ve gizli değerlere erişebilir.
