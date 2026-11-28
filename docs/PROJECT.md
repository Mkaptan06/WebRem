# Webrem --- Proje Gereksinimleri ve Codex Geliştirme Rehberi

> **Belge amacı:** Bu dosya, Webrem web uygulamasının ürün
> gereksinimlerini, teknik mimarisini, veri modelini, kullanıcı
> akışlarını, tasarım sistemini, güvenlik kurallarını, test kapsamını ve
> dağıtım beklentilerini tanımlar. Codex bu belgeyi projenin ana
> şartnamesi olarak kabul etmeli ve geliştirme boyunca burada yazan
> kurallara uymalıdır.

------------------------------------------------------------------------

## 1. Proje özeti

**Proje adı:** Webrem\
**Ürün türü:** Kişisel hatırlatıcı ve görev takip web uygulaması\
**Temel amaç:** Kullanıcıların unutmak istemedikleri olayları, işleri
veya düzenli yapmaları gereken şeyleri kaydetmelerini ve belirledikleri
tarihlerde hatırlatma almalarını sağlamak.

Örnek kullanım senaryoları:

-   Kullanıcı her gün saat 09.00'da ilaç kullanması gerektiğini
    kaydeder.
-   Kullanıcı gelecek hafta yapılacak bir iş toplantısını tek seferlik
    hatırlatıcı olarak ekler.
-   Kullanıcı haftanın belirli günlerinde spor yapmayı hatırlatacak bir
    kayıt oluşturur.
-   Kullanıcı hatırlatıcıyı tamamlandı olarak işaretler, yapmadığını
    belirtir veya yeni bir tarihe erteler.

Webrem bir takvim uygulaması veya kapsamlı proje yönetim aracı değildir.
Öncelik, hatırlatıcı oluşturmayı ve günlük takibi olabildiğince kolay
hale getirmektir.

## 2. Ürün ilkeleri

1.  **Basitlik:** Kullanıcı temel işlemleri birkaç adımda
    tamamlayabilmelidir.
2.  **Güven:** Arayüz sakin, tutarlı ve güven veren bir görünüme sahip
    olmalıdır.
3.  **Kontrol:** Kullanıcı hatırlatıcılarını kolayca düzenleyebilmeli,
    tamamlayabilmeli, erteleyebilmeli veya silebilmelidir.
4.  **Gizlilik:** Her kullanıcı yalnızca kendi hatırlatıcılarını
    görebilmelidir.
5.  **Tutarlılık:** Tarih, saat ve tekrar kuralları hem arayüzde hem
    sunucuda doğrulanmalıdır.
6.  **Erişilebilirlik:** Klavye ile kullanım, yeterli kontrast ve
    anlaşılır hata mesajları desteklenmelidir.

## 3. Teknoloji yığını

  -----------------------------------------------------------------------
  Katman                              Teknoloji
  ----------------------------------- -----------------------------------
  Backend                             Python, Django

  Veritabanı                          Supabase PostgreSQL

  Frontend                            Django Templates, HTML5, CSS3,
                                      Vanilla JavaScript

  Kimlik doğrulama                    Django Authentication ve session
                                      tabanlı oturum

  Dağıtım                             Vercel

  Statik dosyalar                     Django static files; dağıtım
                                      ortamına uygun statik dosya toplama

  Test                                Django TestCase veya pytest-django

  Kod kalitesi                        PEP 8, anlamlı isimlendirme,
                                      modüler yapı
  -----------------------------------------------------------------------

### 3.1 Mimari kararlar

-   İlk sürümde ayrı bir SPA veya ayrı frontend sunucusu oluşturma.
    Django Templates ile sunucu tarafında render edilen sayfalar kullan.
-   JavaScript yalnızca etkileşim, form doğrulama desteği, tema tercihi
    ve tarayıcı bildirimleri gibi ihtiyaçlarda kullanılmalı.
-   Veritabanı Supabase'in sunduğu PostgreSQL olmalı. Django ORM
    kullanılmalı.
-   Django kullanıcı sistemi kullanılmalı. Supabase Auth ile ikinci bir
    kimlik doğrulama sistemi kurma; iki ayrı auth sistemi oluşturmak
    gereksiz karmaşıklık yaratır.
-   Django veritabanına Supabase PostgreSQL bağlantı bilgileri üzerinden
    bağlanmalı. Bağlantı bilgileri environment variable olarak
    tutulmalı.
-   Üretim ortamında `DEBUG=False` olmalı. `SECRET_KEY`, veritabanı
    parolası ve diğer gizli değerler kaynak koduna yazılmamalı.
-   Vercel'in sunucusuz çalışma modelini dikkate al. Yerel dosya
    sistemine kalıcı veri, kullanıcı yüklemesi veya oturum verisi yazma.
    Kalıcı veriler PostgreSQL'de tutulmalı.
-   Zamanlanmış hatırlatma gönderimi için uygulama isteklerinden
    bağımsız bir zamanlayıcı/cron tetikleme yaklaşımı tasarla. Vercel
    Cron veya uyumlu harici zamanlayıcı, korumalı bir Django
    endpoint'ini tetikleyebilir. Endpoint tekrar çağrılsa bile aynı
    hatırlatma aynı kullanıcıya birden fazla kez gönderilmemeli.
-   Dağıtım öncesinde seçilen Django sürümü, Python sürümü ve Vercel
    Python runtime uyumluluğunu resmi dokümantasyondan doğrula. Çalışan
    yerel yapılandırmayı varsayarak deploy ayarı üretme.

## 4. Kullanıcı rolleri ve erişim

İlk sürümde tek kullanıcı rolü vardır: **Standart kullanıcı**.

### 4.1 Ziyaretçi

-   Ana tanıtım/giriş sayfasını görebilir.
-   Kayıt ve giriş sayfalarına erişebilir.
-   Hatırlatıcı oluşturamaz.
-   Kullanıcıya ait hatırlatıcıları veya kişisel verileri göremez.
-   Giriş gerektiren bir URL'ye erişmeye çalışırsa giriş sayfasına
    yönlendirilir.

### 4.2 Giriş yapmış kullanıcı

-   Kendi ana sayfasını ve yaklaşan hatırlatıcılarını görebilir.
-   Hatırlatıcı ekleyebilir, düzenleyebilir, silebilir.
-   Hatırlatıcıyı "Yaptım", "Yapmadım" olarak işaretleyebilir veya
    erteleyebilir.
-   En fazla 10 adet silinmemiş hatırlatıcı kaydına sahip olabilir.
-   Başka kullanıcıların kayıtlarına hiçbir şekilde erişemez.

## 5. Kimlik doğrulama ve hesap işlemleri

### 5.1 Kayıt

Kayıt formu:

-   Kullanıcı adı
-   Şifre
-   Şifre tekrarı

Kurallar:

-   Kullanıcı adı zorunludur ve benzersiz olmalıdır.
-   Kullanıcı adı için Django'nun uygun doğrulama mekanizmaları
    kullanılmalıdır.
-   Şifre, Django'nun parola doğrulama ve hash mekanizmasıyla
    saklanmalıdır. Düz metin şifre kesinlikle saklanmamalıdır.
-   Şifre tekrarı eşleşmelidir.
-   Hatalar kullanıcıya açık ve Türkçe gösterilmelidir.
-   Başarılı kayıt sonrasında kullanıcı giriş yapmış duruma
    getirilebilir veya giriş sayfasına yönlendirilebilir. Akış tutarlı
    olmalıdır.

### 5.2 Giriş

-   Kullanıcı adı ve şifre ile giriş yapılır.
-   Başarılı girişte kullanıcı ana sayfasına yönlendirilir.
-   Hatalı bilgilerde güvenli ve genel bir hata mesajı gösterilir.
-   Giriş formunda CSRF koruması bulunmalıdır.
-   Oturum çerezi güvenli ayarlarla yapılandırılmalıdır (`HttpOnly`,
    üretimde HTTPS üzerinden `Secure`, uygun `SameSite`).
-   Başarılı girişte session fixation riskine karşı Django'nun standart
    login akışı kullanılmalıdır.

### 5.3 Çıkış

-   Çıkış işlemi POST isteğiyle yapılmalıdır.
-   Çıkışta oturum sonlandırılmalı ve kullanıcı giriş sayfasına veya
    tanıtım sayfasına yönlendirilmelidir.

### 5.4 Yetkilendirme

-   Giriş gerektiren tüm view'larda Django `login_required` veya eşdeğer
    merkezi erişim kontrolü kullanılmalıdır.
-   Kullanıcıya ait kayıtlar sorgulanırken her zaman `request.user`
    filtresi uygulanmalıdır.
-   Sadece arayüzde buton gizlemek güvenlik sayılmaz. Yetki kontrolü
    backend'de yapılmalıdır.
-   Başka kullanıcıya ait bir kaydın ID'si URL'de verilirse veri
    sızdırılmamalı; uygun 404/403 yanıtı dönülmelidir.

## 6. Hatırlatıcı gereksinimleri

### 6.1 Hatırlatıcı alanları

Her hatırlatıcı şu alanları içerir:

  Alan                 Tür                  Kural
  -------------------- -------------------- ------------------------------------------------------
  Başlık               Metin                Zorunlu, en fazla 80 karakter
  Açıklama             Metin                İsteğe bağlı, en fazla 800 karakter
  Tarih                Tarih                Zorunlu
  Saat                 Saat                 Zorunlu
  Tekrar               Seçim                Zorunlu
  Durum                Seçim                Aktif, tamamlandı, pasif veya silinmiş yaşam döngüsü
  Oluşturulma zamanı   Tarih-saat           Otomatik
  Güncellenme zamanı   Tarih-saat           Otomatik
  Sahip                Kullanıcı ilişkisi   Zorunlu

Tarih ve saat birlikte değerlendirilerek hatırlatıcının bir sonraki
çalışma zamanı hesaplanmalıdır.

### 6.2 Tekrar seçenekleri

İlk sürümde şu seçenekleri destekle:

1.  **Tek seferlik:** Yalnızca seçilen tarih ve saatte.
2.  **Her gün:** Her gün aynı saatte.
3.  **Her hafta:** Kullanıcının seçtiği haftanın gününde veya
    günlerinde, aynı saatte.
4.  **Her ay:** Ayın seçilen gününde, aynı saatte.
5.  **Her yıl:** Seçilen ay ve günde, aynı saatte.

Tekrar seçimine göre form alanları dinamik olarak gösterilmelidir.
Örneğin haftalık tekrar seçilince gün seçimi görünmelidir.

Takvim kenar durumları açıkça ele alınmalıdır:

-   Ayın 29, 30 veya 31. günü her ay bulunmayabilir. Ürün davranışını
    tutarlı belirle; önerilen davranış, ilgili ayın son geçerli gününde
    çalıştırmaktır.
-   29 Şubat yıllık tekrarında artık yıl olmayan yıllar için davranış
    tanımla; önerilen davranış 28 Şubat'ta çalıştırmaktır.
-   Yaz/kış saati değişimi olan bölgelerde saat hesaplamaları
    kullanıcının saat dilimine göre yapılmalıdır.
-   Varsayılan saat dilimi `Europe/Istanbul` olmalı; Django
    timezone-aware tarih/saat kullanımı etkin olmalıdır.

### 6.3 Geçmiş tarih kuralı

-   Kullanıcı yeni hatırlatıcı oluştururken geçmiş tarih seçememelidir.
-   Seçilen tarih bugün ise, seçilen saat de mevcut yerel saatten önce
    olamaz.
-   Bu kontrol hem JavaScript ile kullanıcı deneyimi için hem Django
    backend'de güvenlik/doğruluk için yapılmalıdır.
-   Düzenleme sırasında da geçmişe yeni bir çalışma zamanı atanmasına
    izin verilmemelidir.
-   Erteleme işleminde seçilen yeni tarih/saat mevcut zamandan ileri
    olmalıdır.
-   Tarayıcıdaki `min` niteliği tek başına yeterli değildir; backend
    doğrulaması zorunludur.

### 6.4 10 hatırlatıcı sınırı

-   Kullanıcı en fazla 10 silinmemiş hatırlatıcı oluşturabilir.
-   Limit yalnızca frontend'de kontrol edilmemeli; backend'de de kontrol
    edilmelidir.
-   Aynı anda iki istekle limitin aşılmaması için oluşturma işlemi
    transaction/uygun kilitleme yaklaşımıyla güvenli hale
    getirilmelidir.
-   Silinen kayıtlar limite dahil edilmez.
-   Tamamlanan tek seferlik hatırlatıcılar, kullanıcı silene kadar kayıt
    olarak kalır ve 10 kayıt sınırına dahil edilir. Böylece kullanıcı
    eski kayıtları silerek yer açabilir.
-   Tekrarlayan hatırlatıcı "Yaptım" olarak işaretlendiğinde hatırlatıcı
    silinmez; o gerçekleşmeye ait işlem tamamlanır ve sonraki tekrar
    zamanı korunur.
-   Limit dolduğunda yeni hatırlatıcı butonu pasif hale getirilebilir ve
    "En fazla 10 hatırlatıcı ekleyebilirsin. Yeni bir tane eklemek için
    mevcut hatırlatıcılarından birini sil." mesajı gösterilmelidir.
-   Backend limit hatası anlaşılır bir HTTP yanıtı ve kullanıcıya
    gösterilebilir hata mesajı üretmelidir.

## 7. Hatırlatıcı durum ve işlem mantığı

Ana sayfadaki yaklaşan hatırlatıcıların her birinde üç temel işlem
bulunmalıdır:

### 7.1 Yaptım

-   Kullanıcı mevcut hatırlatma gerçekleşmesini tamamlandı olarak
    işaretler.
-   Tek seferlik hatırlatıcı tamamlandı durumuna geçer.
-   Tekrarlayan hatırlatıcıda yalnızca o gerçekleşme tamamlandı olarak
    kaydedilir; bir sonraki tekrar zamanı hesaplanır.
-   İşlem sonrasında kullanıcıya kısa bir başarı bildirimi gösterilir.
-   Aynı gerçekleşme ikinci kez tamamlanmaya çalışılırsa yinelenen işlem
    oluşmamalıdır.

### 7.2 Yapmadım

-   Kullanıcı ilgili hatırlatma gerçekleşmesini yapmadığını belirtir.
-   Bu işlem geçmiş/gerçekleşme kaydına "yapılmadı" olarak yazılır.
-   Tekrarlayan hatırlatıcıda sonraki planlanan tekrar korunur.
-   Tek seferlik hatırlatıcı, kullanıcı daha sonra yeniden
    planlayabilsin diye aktif kalabilir; bu davranış arayüzde açıkça
    gösterilmelidir.
-   "Yapmadım" işlemi hatırlatıcıyı sessizce silmemeli veya tamamlandı
    saymamalıdır.

### 7.3 Ertele

-   Kullanıcı "Ertele" seçeneğine tıkladığında yeni tarih ve saat
    seçebileceği küçük bir modal veya form açılır.
-   Yeni tarih/saat geçmişte olamaz.
-   Erteleme kaydı orijinal hatırlatıcıyla ilişkili tutulmalıdır.
-   Erteleme, ilgili gerçekleşmenin planlanan zamanını değiştirir;
    tekrarlayan hatırlatıcının genel tekrar kuralını kalıcı olarak
    değiştirmemelidir.
-   Erteleme sonrası yaklaşan hatırlatıcı listesi güncellenmelidir.
-   Kullanıcı modalı iptal ederse hiçbir veri değişmemelidir.

### 7.4 Gerçekleşme geçmişi

Kullanıcının ne yaptığını takip edebilmesi için her hatırlatma
gerçekleşmesi ayrı bir kayıt olarak tutulmalıdır. En az şu bilgiler
saklanmalıdır:

-   İlgili hatırlatıcı
-   Planlanan tarih/saat
-   Gerçekleşen işlem: `done`, `not_done`, `snoozed`
-   İşlem zamanı
-   Erteleme varsa yeni tarih/saat

Bu yapı özellikle tekrarlayan hatırlatıcıların her gün ayrı ayrı takip
edilmesini sağlar.

## 8. Ana sayfa ve ekranlar

### 8.1 Tanıtım / giriş sayfası

Giriş yapmamış kullanıcıya gösterilir.

İçerik:

-   Webrem logosu veya tipografik marka adı
-   Kısa açıklama: "Unutmak istemediklerin, doğru zamanda yanında."
-   "Giriş Yap" ve "Kayıt Ol" bağlantıları
-   Uygulamanın nasıl çalıştığını anlatan kısa 2--3 adım
-   Sade bir görsel alan veya küçük arayüz önizlemesi

Tanıtım sayfasını gereksiz metinlerle doldurma.

### 8.2 Kayıt sayfası

-   Kullanıcı adı
-   Şifre
-   Şifre tekrarı
-   Kayıt ol butonu
-   Giriş sayfasına bağlantı
-   Alan bazlı doğrulama ve anlaşılır hata mesajları

### 8.3 Giriş sayfası

-   Kullanıcı adı
-   Şifre
-   Giriş yap butonu
-   Kayıt sayfasına bağlantı

### 8.4 Kullanıcı ana sayfası

Giriş yapan kullanıcı için ana ekran.

Önerilen sıralama:

1.  Üst navigasyon: Webrem logosu, ana sayfa, ayarlar/tema kontrolü,
    kullanıcı menüsü ve çıkış.
2.  Karşılama alanı: "Merhaba, \[kullanıcı adı\]".
3.  Özet alanı: yaklaşan hatırlatıcı sayısı ve tamamlanan işlem sayısı
    gibi sade göstergeler.
4.  **Yaklaşan hatırlatıcılar:** Sayfanın üst bölümünde ve görsel olarak
    en önemli alanda bulunmalı.
5.  Hatırlatıcı ekleme butonu.
6.  Tüm hatırlatıcılar / geçmiş kayıtları için erişim.

Yaklaşan hatırlatıcılar tarih ve saate göre artan sırada
gösterilmelidir. Gecikmiş ve bugünkü kayıtlar görsel olarak ayırt
edilebilir olmalı; renk tek başına anlam taşımamalıdır.

Hatırlatıcı kartında:

-   Başlık
-   Açıklamanın kısa bir bölümü
-   Tarih ve saat
-   Tekrar bilgisi
-   Durum etiketi
-   "Yaptım", "Yapmadım", "Ertele" işlemleri
-   Düzenle ve sil işlemleri (menü içinde olabilir)

Boş durumda kullanıcıya "Henüz hatırlatıcın yok. Unutmak istemediğin ilk
şeyi ekle." mesajı ve belirgin ekleme butonu gösterilmelidir.

### 8.5 Hatırlatıcı oluşturma/düzenleme ekranı

Alanlar:

-   Başlık (80 karakter sınırı ve karakter sayacı)
-   Açıklama (800 karakter sınırı ve karakter sayacı)
-   Tarih
-   Saat
-   Tekrar türü
-   Tekrar türüne bağlı ek seçimler (haftanın günleri vb.)
-   Kaydet ve iptal butonları

Formda alanların ne işe yaradığı kısa yardımcı metinlerle
açıklanmalıdır.

### 8.6 Tüm hatırlatıcılar

Kullanıcının aktif, tamamlanmış ve geçmiş kayıtlarını görebileceği sayfa
veya sekme.

-   Aktif / tamamlanan filtreleri
-   Tarihe göre sıralama
-   Başlıkla arama (ilk sürüm için opsiyonel)
-   Her kayıtta düzenle/sil işlemleri

### 8.7 Ayarlar

İlk sürüm için:

-   Açık/koyu tema tercihi
-   Saat dilimi tercihi (varsayılan Europe/Istanbul; ileride kullanıcı
    ayarına taşınabilir)
-   Bildirim izni ve bildirim durumunu açıklayan alan

## 9. Bildirim sistemi

Hatırlatıcı ürününün temel vaadi doğru zamanda kullanıcıya ulaşmaktır.
Bildirim sistemi sadece ana sayfada yaklaşan kayıtları listelemekten
ibaret olmamalıdır.

### 9.1 İlk sürüm yaklaşımı

-   Uygulama içi yaklaşan hatırlatıcılar her zaman bulunmalıdır.
-   Tarayıcı bildirimleri için kullanıcıdan açık izin istenmelidir.
    Sayfa açılır açılmaz izinsiz bildirim gösterme.
-   Web Push kullanılacaksa Service Worker ve push subscription
    kayıtları güvenli şekilde saklanmalıdır.
-   Kullanıcı izin vermediyse hatırlatıcılar uygulama içinde görünmeye
    devam etmelidir.
-   Tarayıcı bildiriminin her koşulda teslim edileceği garanti
    edilmemelidir. Tarayıcı/cihaz izinleri, tarayıcının kapalı olması ve
    işletim sistemi ayarları teslimatı etkileyebilir.
-   Uygulama kapalıyken de bildirim gönderilmesi hedefleniyorsa sunucu
    tarafı zamanlayıcı ve Web Push altyapısı gerekir.

### 9.2 Zamanlanmış gönderim mimarisi

-   Veritabanında gönderilmesi gereken bildirimleri belirlemek için
    sorgulanabilir bir yapı kur.
-   Zamanlayıcı, belirli aralıklarla korumalı bir backend endpoint'ini
    çağırabilir.
-   Endpoint yalnızca gizli bir cron anahtarı veya güvenli imza
    doğrulamasıyla çağrılabilmelidir.
-   Uygun zamanı gelen kayıtlar transaction içinde işlenmeli ve gönderim
    durumu kaydedilmelidir.
-   Aynı olayın birden fazla kez gönderilmesini önlemek için benzersiz
    occurrence/notification anahtarı ve idempotent işlem tasarla.
-   Gönderim başarısızlıklarında kontrollü retry ve hata loglaması
    olmalıdır.
-   Vercel üzerinde uzun süre çalışan arka plan süreci varsayma.
    Zamanlanmış işler kısa, tekrar çalıştırılabilir ve veritabanı
    tabanlı olmalıdır.
-   Gerekli VAPID anahtarları ve cron secret environment variable olarak
    saklanmalıdır.

**Önemli ürün kararı:** E-posta bildirimi ilk sürümde zorunlu değildir.
Ancak bildirim sağlayıcısını soyut bir servis olarak tasarla; ileride
e-posta veya başka kanallar eklenebilsin. Web Push/cron entegrasyonu
deploy ortamında doğrulanmadan "uygulama kapalıyken kesin bildirim
gelir" iddiasında bulunma.

## 10. Tasarım sistemi

### 10.1 Görsel yön

-   Minimal, modern, sakin ve güven veren.
-   Gereksiz gradient, parlak neon renk, aşırı gölge ve kalabalık kart
    kullanma.
-   Beyaz ve siyah temalarda aynı marka kimliği korunmalı.
-   Yuvarlatılmış köşeler ölçülü kullanılmalı.
-   Boşluk, hizalama ve tipografi tutarlı olmalı.
-   Mobilde tek sütun; geniş ekranda gerektiğinde iki sütun
    kullanılmalı.

### 10.2 Renk paleti

Ana marka rengi olarak koyu teal/çam yeşiline yakın, güven veren bir ton
kullan.

**Açık tema:**

  Token                     Renk        Kullanım
  ------------------------- ----------- ---------------------------
  `--color-primary`         `#176B68`   Ana butonlar, bağlantılar
  `--color-primary-hover`   `#125653`   Hover
  `--color-accent`          `#D6A85F`   Küçük vurgu alanları
  `--color-bg`              `#F7F9F8`   Sayfa zemini
  `--color-surface`         `#FFFFFF`   Kart ve form yüzeyleri
  `--color-text`            `#172522`   Ana metin
  `--color-muted`           `#687873`   İkincil metin
  `--color-border`          `#E1E8E5`   Kenarlıklar
  `--color-success`         `#23845B`   Tamamlandı
  `--color-warning`         `#B7791F`   Yaklaşan/uyarı
  `--color-danger`          `#C44D4D`   Silme/hata

**Koyu tema:**

  Token                     Renk        Kullanım
  ------------------------- ----------- ---------------------------
  `--color-primary`         `#65B8AE`   Ana butonlar, bağlantılar
  `--color-primary-hover`   `#83C9C0`   Hover
  `--color-accent`          `#D6B477`   Küçük vurgu alanları
  `--color-bg`              `#111917`   Sayfa zemini
  `--color-surface`         `#1A2421`   Kart ve form yüzeyleri
  `--color-text`            `#EDF4F1`   Ana metin
  `--color-muted`           `#A2B2AC`   İkincil metin
  `--color-border`          `#2B3934`   Kenarlıklar
  `--color-success`         `#65B88C`   Tamamlandı
  `--color-warning`         `#E0B76D`   Yaklaşan/uyarı
  `--color-danger`          `#E17D7D`   Silme/hata

Renkler CSS custom properties olarak tanımlanmalı. Kontrastı gerçek
bileşenlerde kontrol et; metin ve buton kontrastı erişilebilir
olmalıdır.

### 10.3 Tipografi ve bileşenler

-   Okunaklı bir sans-serif yazı tipi kullan. Sistem font stack'i veya
    güvenilir bir web fontu tercih edilebilir.
-   Başlık hiyerarşisi tutarlı olmalı.
-   Buton, input, textarea, select, modal, toast, kart ve navigasyon
    bileşenleri ortak stillere sahip olmalı.
-   Formlarda focus görünümü belirgin olmalı.
-   Hover dışında klavye focus durumları da tasarlanmalı.
-   Animasyonlar kısa ve ölçülü olmalı; `prefers-reduced-motion` dikkate
    alınmalı.

### 10.4 Gece modu

-   Tema değiştirici navigasyonda kolay bulunmalı.
-   Tercih localStorage'da saklanabilir; kullanıcı tercihi sayfa
    yenilendiğinde korunmalıdır.
-   İlk ziyarette sistem teması (`prefers-color-scheme`) varsayılan
    alınabilir.
-   Tema değişimi tüm sayfalara uygulanmalıdır.
-   Tema tercihi güvenlik veya kişisel veri olarak
    değerlendirilmemelidir.

## 11. Önerilen proje klasör yapısı

Codex, Django projesini aşağıdaki gibi düzenli ve büyütülebilir bir
yapıda kurmalıdır. İsimler ihtiyaç halinde iyileştirilebilir; ancak
sorumluluklar birbirine karıştırılmamalıdır.

``` text
webrem/
├── manage.py
├── requirements.txt
├── pyproject.toml
├── README.md
├── PROJECT.md
├── .env.example
├── .gitignore
├── vercel.json
├── config/
│   ├── __init__.py
│   ├── settings/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── development.py
│   │   └── production.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── apps/
│   ├── __init__.py
│   ├── accounts/
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── forms.py
│   │   ├── urls.py
│   │   ├── views.py
│   │   ├── tests/
│   │   └── templates/accounts/
│   ├── reminders/
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── models.py
│   │   ├── forms.py
│   │   ├── selectors.py
│   │   ├── services.py
│   │   ├── recurrence.py
│   │   ├── notifications.py
│   │   ├── urls.py
│   │   ├── views.py
│   │   ├── tests/
│   │   └── templates/reminders/
│   └── core/
│       ├── __init__.py
│       ├── apps.py
│       ├── views.py
│       ├── urls.py
│       └── templates/core/
├── templates/
│   ├── base.html
│   └── includes/
│       ├── navbar.html
│       ├── messages.html
│       └── footer.html
├── static/
│   ├── css/
│   │   ├── base.css
│   │   ├── themes.css
│   │   ├── components.css
│   │   └── pages/
│   ├── js/
│   │   ├── app.js
│   │   ├── theme.js
│   │   ├── reminders.js
│   │   └── notifications.js
│   └── images/
└── tests/
    └── ...
```

Klasör yapısı gerçek ihtiyaçlara göre sadeleştirilebilir. Sırf klasör
oluşturmuş olmak için boş veya gereksiz katmanlar ekleme.

## 12. Veri modeli

Django ORM modelleri kullanılmalıdır. İsimler öneridir; ilişkiler ve
veri bütünlüğü korunmalıdır.

### 12.1 User

İlk sürümde Django'nun yerleşik User modeli kullanılabilir. İleride
profil alanları gerekirse ayrı Profile modeli eklenebilir. Özel
kullanıcı modeli gerekiyorsa ilk migration oluşturulmadan önce karar
verilmelidir; sonradan değiştirmek maliyetlidir.

### 12.2 Reminder

Önerilen alanlar:

-   `id`: UUID veya Django primary key
-   `user`: User foreign key
-   `title`: max_length=80
-   `description`: blank=True, max_length=800
-   `start_at`: timezone-aware başlangıç tarih/saat
-   `timezone`: IANA timezone adı; varsayılan `Europe/Istanbul`
-   `recurrence_type`: `once`, `daily`, `weekly`, `monthly`, `yearly`
-   `recurrence_days`: haftalık tekrar için seçilen günler (JSON veya
    ilişkisel yapı)
-   `status`: `active`, `completed`, `paused`
-   `next_run_at`: bir sonraki planlanan çalışma zamanı
-   `created_at`
-   `updated_at`

Silme davranışı açıkça tanımlanmalıdır. İlk sürümde kullanıcı silme
işlemiyle kaydı kalıcı olarak silebilir. Silme öncesinde onay
istenmelidir.

### 12.3 ReminderOccurrence

Her planlanan hatırlatma gerçekleşmesini takip eder.

-   `id`
-   `reminder`: Reminder foreign key
-   `scheduled_at`: planlanan tarih/saat
-   `effective_at`: erteleme varsa güncel planlanan tarih/saat
-   `status`: `pending`, `done`, `not_done`, `snoozed`, `sent` gibi net
    ve çakışmayan durumlar
-   `acted_at`: kullanıcının işlem zamanı
-   `created_at`
-   `updated_at`

Aynı hatırlatıcı için aynı planlanan gerçekleşmenin iki kez
oluşturulmasını engelleyen bir unique constraint veya eşdeğer
idempotency kuralı tanımla.

### 12.4 PushSubscription (Web Push uygulanırsa)

-   `id`
-   `user`
-   `endpoint`
-   `p256dh`
-   `auth`
-   `created_at`
-   `updated_at`
-   Gerekirse cihaz/abonelik etiketi

Endpoint benzersizliği ve abonelik iptali yönetilmelidir. Hassas
abonelik bilgileri loglara yazılmamalıdır.

### 12.5 Model kuralları

-   Kullanıcı-hatırlatıcı ilişkisi zorunludur.
-   Başlık ve açıklama uzunlukları model/form/backend seviyesinde
    doğrulanmalıdır.
-   `next_run_at` ve gerçekleşme kayıtları birbiriyle tutarlı olmalıdır.
-   Tarih/saat alanlarında naive datetime kullanma.
-   Veritabanı constraint'leri, uygulama doğrulamasını tamamlayıcı
    şekilde kullanılmalıdır.
-   Migration dosyaları sürüm kontrolüne dahil edilmelidir.

## 13. Backend sorumlulukları

Kod sorumluluklarını ayır:

-   **models.py:** Veritabanı modelleri ve temel model kuralları.
-   **forms.py:** Kullanıcı girdisi doğrulama.
-   **views.py:** HTTP istek/yanıt akışı; gereksiz iş mantığı
    içermemeli.
-   **services.py:** Hatırlatıcı oluşturma, tamamlama, erteleme, limit
    kontrolü gibi iş akışları.
-   **selectors.py:** Okuma/sorgulama işlemleri.
-   **recurrence.py:** Tekrar kuralları ve sonraki çalışma zamanını
    hesaplama.
-   **notifications.py:** Bildirim üretme/gönderme sağlayıcısı.
-   **tests/:** Birim ve entegrasyon testleri.

Karmaşık iş mantığını view içine yığma. İşlemleri servis
fonksiyonlarında topla ve transaction kullanılması gereken yerlerde
`transaction.atomic()` uygula.

## 14. URL ve sayfa taslağı

Önerilen URL yapısı:

  ---------------------------------------------------------------------------------------
  HTTP              URL                               Açıklama          Erişim
  ----------------- --------------------------------- ----------------- -----------------
  GET               `/`                               Tanıtım veya      Herkes
                                                      kullanıcı ana     
                                                      sayfası           

  GET, POST         `/accounts/register/`             Kayıt             Ziyaretçi

  GET, POST         `/accounts/login/`                Giriş             Ziyaretçi

  POST              `/accounts/logout/`               Çıkış             Giriş yapmış

  GET               `/dashboard/`                     Kullanıcı ana     Giriş yapmış
                                                      sayfası           

  GET, POST         `/reminders/new/`                 Yeni hatırlatıcı  Giriş yapmış

  GET, POST         `/reminders/<id>/edit/`           Düzenle           Kayıt sahibi

  POST              `/reminders/<id>/delete/`         Sil               Kayıt sahibi

  POST              `/reminders/<id>/done/`           Yaptım            Kayıt sahibi

  POST              `/reminders/<id>/not-done/`       Yapmadım          Kayıt sahibi

  POST              `/reminders/<id>/snooze/`         Ertele            Kayıt sahibi

  GET               `/reminders/`                     Tüm               Giriş yapmış
                                                      hatırlatıcılar    

  GET               `/settings/`                      Kullanıcı         Giriş yapmış
                                                      ayarları          

  POST              `/api/push/subscribe/`            Push aboneliği    Giriş yapmış
                                                      kaydet            

  POST              `/internal/dispatch-reminders/`   Zamanlanmış       Cron secret
                                                      bildirim          
                                                      işleyicisi        
  ---------------------------------------------------------------------------------------

İşlem yapan endpoint'lerde GET kullanma. CSRF korumasını devre dışı
bırakma. Cron endpoint'i için standart kullanıcı oturumu yerine ayrıca
güvenli secret doğrulaması kullanılabilir; secret karşılaştırması
güvenli yapılmalı ve endpoint dışarıya açık bırakılmamalıdır.

## 15. Form ve kullanıcı deneyimi kuralları

-   Başlık ve açıklama alanlarında karakter sayaçları göster.
-   Hatalı alanı görsel olarak belirt ve hatanın nedenini yaz.
-   Form verisi hatalıysa kullanıcının girdiği geçerli alanları
    kaybetme.
-   Kaydet butonuna art arda tıklanarak çift kayıt oluşmasını önle.
-   Silme işlemi için onay modalı kullan.
-   Erteleme modalında tarih ve saat birlikte seçilsin.
-   Başarılı işlemlerde kısa toast/mesaj göster.
-   Hata mesajları teknik traceback veya veritabanı ayrıntısı içermesin.
-   Butonlarda yükleniyor/disabled durumu gerektiğinde gösterilsin.
-   Mobil cihazlarda tarih/saat alanları ve aksiyon butonları rahat
    kullanılabilsin.

## 16. Güvenlik gereksinimleri

-   Django CSRF middleware etkin olmalı.
-   Template çıktılarında otomatik escaping'i kapatma.
-   Kullanıcı girdilerini SQL sorgusuna string birleştirerek ekleme; ORM
    kullan.
-   XSS, CSRF, IDOR ve brute-force risklerini dikkate al.
-   Giriş ve kayıt endpoint'lerine makul rate limit ekle veya dağıtım
    ortamında uygun koruma kullan.
-   Üretimde HTTPS zorunlu olmalı.
-   `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `SECURE_PROXY_SSL_HEADER`
    ve cookie ayarları deploy ortamına göre doğru yapılandırılmalı.
-   `SECRET_KEY`, `DATABASE_URL`, `CRON_SECRET`, `VAPID_PRIVATE_KEY`
    gibi değerler `.env` dışında repoya eklenmemeli.
-   `.env` dosyası `.gitignore` içinde olmalı; `.env.example` yalnızca
    değişken adlarını ve örnek/boş değerleri içermeli.
-   Hata loglarında parola, session cookie, push auth anahtarı veya
    veritabanı parolası bulunmamalı.
-   Kullanıcı verileri yalnızca kayıt sahibine gösterilmeli.
-   Admin paneli üretimde güçlü yönetici parolası ve uygun erişim
    korumasıyla kullanılmalı.
-   Bağımlılıklar sabitlenmeli ve gereksiz paket eklenmemeli.

## 17. Ortam değişkenleri

`.env.example` içinde en az aşağıdaki değişkenleri belgele:

``` env
DJANGO_SETTINGS_MODULE=config.settings.development
SECRET_KEY=replace-me
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/postgres
TIME_ZONE=Europe/Istanbul

# Production / deployment
CSRF_TRUSTED_ORIGINS=
CRON_SECRET=

# Web Push is optional until configured
VAPID_PUBLIC_KEY=
VAPID_PRIVATE_KEY=
VAPID_CLAIMS_EMAIL=
```

-   Gerçek Supabase bağlantı adresini veya parolayı örnek dosyaya koyma.
-   Supabase panelinden alınan bağlantı bilgileri doğru environment
    variable'a eklenmelidir.
-   Connection pooling veya doğrudan bağlantı seçimi Vercel çalışma
    modeline göre değerlendirilmelidir. Supabase'in güncel bağlantı
    önerileri kontrol edilmelidir.
-   Üretim ve geliştirme ayarları ayrılmalıdır.

## 18. Vercel dağıtım beklentileri

-   Django uygulaması Vercel'in güncel Python/Django dağıtım yöntemine
    uygun yapılandırılmalıdır.
-   `vercel.json` ve gerekli giriş dosyaları kullanılan runtime sürümüne
    göre hazırlanmalıdır.
-   Statik dosyaların production ortamında servis edilmesi test
    edilmelidir.
-   Build sırasında migration çalıştırmanın güvenli olup olmadığı
    değerlendirilmelidir. Migration'lar kontrollü release adımı olarak
    uygulanmalı; her serverless instance açılışında migration
    çalıştırılmamalıdır.
-   Supabase PostgreSQL erişimi Vercel environment variable'larıyla
    sağlanmalıdır.
-   Preview ve Production ortamlarının environment variable'ları ayrı
    yönetilmelidir.
-   Cron kullanılıyorsa deploy sonrası gerçekten tetiklendiği ve secret
    doğrulamasının çalıştığı test edilmelidir.
-   Deploy tamamlandıktan sonra kayıt, giriş, hatırlatıcı CRUD, zaman
    dilimi, bildirim ve statik dosya akışları production üzerinde
    kontrol edilmelidir.
-   Vercel'in güncel Django/Python runtime ve Cron kısıtlarını resmi
    dokümantasyondan doğrula; eski örnek yapılandırmaları körü körüne
    kopyalama.

## 19. Test planı

En az aşağıdaki senaryolar otomatik testlerle doğrulanmalıdır.

### 19.1 Hesap testleri

-   Geçerli kullanıcı kaydı başarılı.
-   Aynı kullanıcı adıyla ikinci kayıt başarısız.
-   Şifre tekrarı eşleşmiyorsa kayıt başarısız.
-   Geçerli bilgilerle giriş başarılı.
-   Hatalı şifreyle giriş başarısız.
-   Çıkış sonrası korumalı sayfa giriş gerektirir.

### 19.2 Yetki testleri

-   Giriş yapmayan kullanıcı hatırlatıcı oluşturamaz.
-   Kullanıcı başka kullanıcının hatırlatıcısını göremez.
-   Kullanıcı başka kullanıcının hatırlatıcısını düzenleyemez/silemez.
-   Tüm liste sorguları yalnızca oturum sahibinin kayıtlarını döndürür.

### 19.3 Hatırlatıcı testleri

-   80 karakterlik başlık kabul edilir.
-   81 karakterlik başlık reddedilir.
-   800 karakterlik açıklama kabul edilir.
-   801 karakterlik açıklama reddedilir.
-   Geçmiş tarih reddedilir.
-   Bugün için geçmiş saat reddedilir.
-   Gelecek tarih/saat kabul edilir.
-   Kullanıcı 10 kayıt oluşturabilir.
-   11. kayıt backend tarafından reddedilir.
-   Bir kayıt silinince yeni kayıt eklenebilir.
-   Tek seferlik hatırlatıcı doğru zamanda tamamlanabilir.
-   Günlük/haftalık/aylık/yıllık tekrarlar beklenen sonraki tarihi
    üretir.
-   Erteleme geçmiş tarih kabul etmez.
-   Aynı occurrence iki kez tamamlanamaz ve yinelenen bildirim
    oluşturulamaz.

### 19.4 Arayüz testleri

-   Mobil ve masaüstü görünüm taşma yapmaz.
-   Açık/koyu tema tüm ekranlarda çalışır.
-   Tema tercihi yenileme sonrası korunur.
-   Boş liste durumu doğru gösterilir.
-   Form hata mesajları görünür ve anlaşılırdır.
-   Klavye ile temel işlemler yapılabilir.

### 19.5 Bildirim testleri

-   İzin verilmemişse tarayıcı bildirimi zorla gösterilmez.
-   İzin verilmiş ve abonelik geçerliyse test bildirimi gönderilebilir.
-   Zamanlayıcı aynı bildirimi iki kez göndermemelidir.
-   Geçersiz/iptal edilmiş push aboneliği kontrollü ele alınmalıdır.
-   Cron endpoint'i yanlış secret ile çağrıldığında reddedilmelidir.

## 20. Geliştirme aşamaları

Codex projeyi tek seferde kontrolsüz biçimde üretmek yerine aşağıdaki
aşamalarla geliştirmelidir.

### Aşama 1 --- Proje iskeleti

-   Django projesini ve uygulamaları oluştur.
-   Ayarları development/production olarak ayır.
-   Supabase PostgreSQL bağlantısını environment variable ile kur.
-   `.env.example`, `.gitignore`, `requirements.txt` ve README oluştur.
-   İlk migration'ları üret ve yerel veritabanı bağlantısını doğrula.

**Tamamlanma ölçütü:** Proje yerel ortamda hatasız açılıyor ve Supabase
veritabanına bağlanabiliyor.

### Aşama 2 --- Hesap sistemi

-   Kayıt, giriş ve çıkış akışlarını geliştir.
-   Form doğrulamalarını ekle.
-   Yetki gerektiren sayfaları koru.
-   Hesap testlerini yaz.

**Tamamlanma ölçütü:** Kullanıcı güvenli şekilde kayıt olabilir, giriş
yapabilir ve çıkış yapabilir.

### Aşama 3 --- Hatırlatıcı CRUD

-   Reminder modelini oluştur.
-   Hatırlatıcı ekleme, listeleme, düzenleme ve silme işlemlerini
    geliştir.
-   80/800 karakter sınırlarını uygula.
-   10 kayıt limitini backend'de güvenli uygula.
-   Geçmiş tarih/saat kontrolünü ekle.

**Tamamlanma ölçütü:** Kullanıcı yalnızca kendi hatırlatıcılarını
yönetebilir ve limit aşılamaz.

### Aşama 4 --- Tekrar ve gerçekleşme sistemi

-   ReminderOccurrence modelini oluştur.
-   Tek seferlik, günlük, haftalık, aylık ve yıllık tekrarları uygula.
-   Yaptım, Yapmadım ve Ertele işlemlerini geliştir.
-   Kenar durumları ve tekrar hesaplamalarını test et.

**Tamamlanma ölçütü:** Tekrarlayan hatırlatıcılar doğru sonraki zamanı
üretir ve geçmiş işlemler kaybolmaz.

### Aşama 5 --- Arayüz ve tema

-   Responsive ana sayfayı ve tüm formları geliştir.
-   Tasarım token'larını CSS değişkenleri olarak tanımla.
-   Açık/koyu tema desteğini ekle.
-   Toast, modal, boş durum ve hata durumlarını tamamla.

**Tamamlanma ölçütü:** Uygulama masaüstü ve mobilde tutarlı,
kullanılabilir ve erişilebilir görünür.

### Aşama 6 --- Bildirim altyapısı

-   Bildirim servis arayüzünü oluştur.
-   Web Push ve Service Worker desteğini ekle.
-   Zamanlanmış gönderim endpoint'ini ve idempotency kontrolünü
    geliştir.
-   Cron tetiklemesini yapılandır ve gerçek ortamda doğrula.
-   Bildirim izin akışını kullanıcıya açıkça anlat.

**Tamamlanma ölçütü:** Bildirim gönderimi kontrollü, tekrarsız ve deploy
ortamında doğrulanmış olmalıdır. Yapılandırılmamış özellik tamamlanmış
gibi sunulmamalıdır.

### Aşama 7 --- Test, güvenlik ve deploy

-   Otomatik testleri çalıştır.
-   Migration ve production ayarlarını kontrol et.
-   Vercel deploy yapılandırmasını tamamla.
-   Supabase bağlantısını production'da doğrula.
-   Kayıt, giriş, CRUD, tekrar, erteleme ve bildirim akışlarını uçtan
    uca test et.
-   README'ye kurulum, environment variable ve deploy adımlarını yaz.

**Tamamlanma ölçütü:** Temel kullanıcı akışları production ortamında
çalışıyor, kritik testler geçiyor ve kurulum dokümantasyonu güncel.

## 21. Kod yazım standartları

Codex aşağıdaki kurallara uymalıdır:

1.  Kodları küçük, tek sorumluluklu fonksiyonlara ve modüllere ayır.
2.  Değişken, fonksiyon, model ve dosya isimleri anlaşılır olsun.
3.  Python tarafında PEP 8'e uy.
4.  Kodun yaptığı işlemin öncesinde, özellikle iş mantığı ve karmaşık
    bölümlerde, kısa ve açıklayıcı Türkçe yorum cümleleri kullan.
5.  Her satıra yorum yazma. Yorumlar kodu tekrar etmemeli; neden o
    işlemin yapıldığını açıklamalı.
6.  Güvenlik ve doğrulama kontrollerini yalnızca frontend'e bırakma.
7.  Aynı iş mantığını birden fazla yerde kopyalama.
8.  Hata yakalamayı genel `except: pass` ile gizleme.
9.  Gereksiz bağımlılık veya aşırı mimari katman ekleme.
10. Fonksiyonların beklenen girdilerini ve çıktısını net tut.
11. Kritik servis fonksiyonları için test yaz.
12. Bir özellik tamamlandığında ilgili testleri çalıştır; başarısız
    testleri görmezden gelme.
13. Çalışmayan entegrasyonu çalışıyor gibi gösterme.
14. Kullanıcıya görünen metinleri Türkçe hazırla. Kod isimleri ve teknik
    terimler İngilizce olabilir.
15. Büyük değişikliklerden önce mevcut proje yapısını incele; var olan
    çalışan kodu gerekçesiz silme veya yeniden yazma.

## 22. MVP kapsamı ve kapsam dışı özellikler

### İlk sürümde mutlaka bulunacaklar

-   Kullanıcı adı/şifre ile kayıt, giriş ve çıkış
-   Giriş yapmadan hatırlatıcı ekleyememe
-   Kullanıcı başına 10 hatırlatıcı limiti
-   80 karakter başlık, 800 karakter açıklama
-   Tarih, saat ve tekrar seçimi
-   Geçmiş tarih/saat engeli
-   Yaklaşan hatırlatıcıların ana sayfada gösterilmesi
-   Yaptım / Yapmadım / Ertele işlemleri
-   Hatırlatıcı düzenleme ve silme
-   Açık/koyu tema
-   Responsive tasarım
-   Kullanıcı verilerinin birbirinden izole edilmesi
-   Testler ve Vercel + Supabase deploy dokümantasyonu

### İlk sürüm için zorunlu olmayanlar

-   Google ile giriş
-   E-posta ile şifre sıfırlama (ürün yayını öncesi hesap kurtarma
    ihtiyacı ayrıca ele alınmalıdır)
-   E-posta bildirimleri
-   Takvim entegrasyonu
-   Paylaşılan hatırlatıcılar
-   Ekip/aile hesapları
-   Yapay zekâ ile hatırlatıcı oluşturma
-   Mobil uygulama
-   İstatistik ve gelişmiş raporlama
-   Çoklu dil

Bu özellikleri kullanıcı istemeden MVP'ye ekleme. Mimariyi gereksiz yere
büyütme.

## 23. Codex için çalışma talimatı

Bu belgeyi okuyup projeyi geliştirirken:

1.  Önce mevcut çalışma dizinini incele. Boş değilse var olan dosyaları
    ve teknolojileri tespit et.
2.  Belirsiz veya teknik olarak uyumsuz bir gereksinim varsa uygulamaya
    başlamadan önce bunu belirt ve makul çözümü öner.
3.  Önce kısa bir uygulama planı ve oluşturulacak klasör yapısını sun.
4.  Ardından aşamaları sırayla uygula. Her aşamada çalışan ve test
    edilebilir bir çıktı bırak.
5.  Her aşama sonunda değiştirdiğin önemli dosyaları ve çalıştırdığın
    testleri özetle.
6.  Gereken environment variable'ları `.env.example` dosyasına ekle;
    gerçek sırları isteme veya koda yazma.
7.  Veritabanı migration'larını oluştur ve test et.
8.  Testleri çalıştırmadan "tamamlandı" deme.
9.  Vercel, Supabase veya Django ile ilgili sürüm/konfigürasyon
    kararlarında güncel resmi dokümantasyonu kontrol et.
10. Bu belgede belirtilmeyen özellikleri kendiliğinden ekleyerek kapsamı
    büyütme.

**Öncelik sırası:** Güvenlik ve veri doğruluğu → hatırlatıcı iş mantığı
→ kullanıcı deneyimi → görsel iyileştirme.

------------------------------------------------------------------------

## 24. Proje tamamlanma kontrol listesi

-   [ ] Django projesi düzenli klasör yapısında oluşturuldu.
-   [ ] Supabase PostgreSQL bağlantısı çalışıyor.
-   [ ] Kullanıcı kayıt/giriş/çıkış akışları çalışıyor.
-   [ ] Giriş yapmayan kullanıcı hatırlatıcı işlemi yapamıyor.
-   [ ] Kullanıcı yalnızca kendi verilerine erişebiliyor.
-   [ ] 10 hatırlatıcı sınırı backend'de uygulanıyor.
-   [ ] Başlık ve açıklama uzunluk sınırları uygulanıyor.
-   [ ] Geçmiş tarih ve saatler engelleniyor.
-   [ ] Tek seferlik ve tekrarlayan hatırlatıcılar doğru çalışıyor.
-   [ ] Yaptım / Yapmadım / Ertele işlemleri çalışıyor.
-   [ ] Gerçekleşme geçmişi tutuluyor.
-   [ ] Açık/koyu tema çalışıyor.
-   [ ] Mobil ve masaüstü tasarım test edildi.
-   [ ] Bildirim izinleri ve gönderim davranışı doğru yönetiliyor.
-   [ ] Kritik otomatik testler geçiyor.
-   [ ] Production environment variable'ları ayarlandı.
-   [ ] Vercel deploy tamamlandı.
-   [ ] README kurulum ve dağıtım adımlarını içeriyor.

**Son ürün hedefi:** Webrem, kullanıcının unutmak istemediği şeyleri
hızlıca kaydedebildiği, doğru zamanda hatırlatıldığı, yaptığı/yapmadığı
işleri takip edebildiği ve güvenle kullanabildiği sade bir web
uygulaması olmalıdır.
