# Hatırlatıcı görünürlüğü

Webrem hatırlatıcıları yalnızca kullanıcı oturum açıp uygulamaya girdiğinde
ana sayfada ve hatırlatıcılar listesinde gösterir. Tarayıcı/masaüstü bildirimi,
Web Push aboneliği veya tarayıcı izin isteği kullanılmaz. Push sağlayıcısı
güvenlik amacıyla kapalıdır; eski dispatch endpoint'i `410 Gone` döndürür.

Önceden Supabase Cron üzerinden `webrem-dispatch-reminders` işi kurulduysa
SQL Editor'da durdurun:

```sql
select cron.unschedule(jobid)
from cron.job
where jobname = 'webrem-dispatch-reminders';
```

Servis worker'ın eski sürümünü kullanan tarayıcılar, Webrem'i bir sonraki
ziyaretlerinde abonelikten çıkarılır ve worker kaydı kaldırılır. Push
bildirimleri yeni sürümde gönderilmez.
