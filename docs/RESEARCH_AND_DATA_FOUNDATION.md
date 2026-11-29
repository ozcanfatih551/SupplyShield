# SupplyShield — Araştırma ve Veri Temeli

**Durum:** İlk gün çıktısı / çalışma notu  
**Tarih:** 20 Kasım 2026  
**Kapsam:** Kamuya açık şirket bağlamı, sentetik demo veri sözlüğü ve 7 günlük ilk sprint

## Proje sınırı

SupplyShield, TAB Gıda için geliştirilmiş veya şirketçe onaylanmış bir ürün değildir. TAB Gıda'nın iç tedarik, satın alma veya tedarikçi verilerine erişim yoktur. Bu projedeki tedarikçi, ürün, konum, pay, kapasite, teslim süresi ve skor kayıtları yalnızca sentetik gösterim verisidir.

Bu belgede dört bilgi sınıfı ayrı tutulur:

| Sınıf | Anlamı | Örnek |
|---|---|---|
| Kamuya açık olgu | Kaynağı ve dönem bilgisi bulunan, şirket veya düzenleyici tarafından yayımlanmış bilgi | KAP faaliyet raporunda bildirilen restoran sayısı |
| Araştırma hipotezi | Kullanıcı görüşmesi veya başka kanıtla doğrulanması gereken ürün/problem varsayımı | İklim maruziyetiyle tedarikçi bağımlılığını birlikte görmenin karar incelemesine yardımcı olabileceği |
| Proje varsayımı | Prototip davranışını tanımlamak için seçilmiş, TAB Gıda'ya atfedilmeyen yöntem veya eşik | Başlangıç risk ağırlıkları ve risk seviyesi eşikleri |
| Sentetik gösterim verisi | Gerçek şirket ya da tedarikçi kaydı olmayan, demo amacıyla oluşturulmuş değer | CSV'deki SYN-001 ve benzeri satırlar |

## Kamuya açık TAB Gıda bağlamı

| Kamuya açık olgu | Kaynak / dönem | Bu proje açısından anlamı |
|---|---|---|
| 31 Aralık 2025 itibarıyla 2.030 restoran bildiriliyor; 1.137'si şirket, 893'ü franchise tarafından işletiliyor. | [KAP 2025 Faaliyet Raporu](https://www.kap.org.tr/tr/api/file/download/4028328c9c81f416019c9fe09dd8136f), 2025 dönem sonu | Şirketin operasyon ölçeğine dair bağlamdır. Bu sayı, tedarikçi veya tedarik bölgesi verisi sağlamaz. |
| 2025 sürdürülebilirlik açıklamaları TSRS uyumlu raporlama kapsamında yayımlanmış; KAP özetinde su stresi, tedarik zinciri risk yönetimi ve iklim risklerinin önemlilik analizine ilişkin bölümlere atıf bulunuyor. | [KAP sürdürülebilirlik açıklamaları](https://kap.org.tr/tr/sustainability/4065-tab-gida-sanayi-ve-ticaret-a-s), 2025 raporlama dönemi | İklim ve tedarik zinciri şirketin kamuya açık sürdürülebilirlik raporlamasında ele alınan konulardır. Bu, SupplyShield ihtiyacını veya belirli bir operasyonel açığı kanıtlamaz. |
| KAP özetinde şirketin Kapsam 3 raporlamasında muafiyetten yararlandığı belirtiliyor. | Aynı KAP sürdürülebilirlik açıklaması, 2025 | Bu prototip tedarik zinciri emisyonu, iklim etkisi veya tedarik kaynakları hakkında şirket verisi varmış gibi çıkarım yapmamalıdır. |

Kaynaklar 20 Kasım 2026 tarihinde kontrol edildi. Şirket raporlarındaki açıklamalar, şirketin bildirdiği bilgileri doğrular; model girdileri veya ürün gereksinimleri olarak yorumlanmamalıdır.

## Araştırma hipotezleri

1. Bir tedarik bölgesinin tarihsel iklim maruziyet göstergeleri, sentetik tedarik bağımlılığıyla aynı görünümde incelendiğinde kullanıcıların hangi kombinasyonları önce değerlendireceklerini seçmesine yardımcı olabilir.
2. Alternatif kaynakların kapasite ve ikame zorluğu varsayımlarıyla kurulan senaryolar, modeldeki risk puanının nasıl değiştiğini göstermeye yardımcı olabilir.
3. Bu görünümün gerçek bir satın alma veya süreklilik kararına katkısı, prototip kullanıcılarından alınacak geri bildirimle ayrıca doğrulanmalıdır.

Bu hipotezler TAB Gıda'ya ait doğrulanmış ihtiyaçlar değildir. Demo çıktıları şirket performansı, ürün verimi, tedarikçi başarımı, kayıp veya tasarruf tahmini olarak sunulmayacaktır.

## Sentetik veri sözlüğü ve ilk inceleme

Kaynak dosya: `supplyshield/data/suppliers_synthetic.csv`. Dosyadaki her satır sentetik olarak etiketlidir.

| Alan | Mevcut yorum / birim | İlk inceleme notu |
|---|---|---|
| `supplier_id` | Sentetik kayıt kimliği | `SYN-` öneki var; gerçek tedarikçi kimliği değildir. |
| `supplier_name` | Sentetik ad | Demo amaçlı harfli adlar; şirket ilişkisi ima edilmemelidir. |
| `commodity` | Demo ürün kategorisi | Potato, Lettuce ve Flour yalnızca örnek kategorilerdir. |
| `region`, `latitude`, `longitude` | Demo bölge adı ve koordinat | Koordinatlar gerçek coğrafi koordinat biçiminde görünür, fakat tedarikçi kaynağını temsil etmez; UI ve dışa aktarımlarda sentetik uyarısı korunmalıdır. |
| `procurement_share_pct` | Yüzde olduğu belirtilen tedarik payı; miktar/harcama temeli doğrulanmamıştır | Her demo ürün için kayıtlı toplam %55'tir. Kaynaklarda paydanın ne olduğu ve kalan %45'in kapsamı açıklanmadığından miktar payı, tam portföy coverage'ı veya modellenmemiş tedarikçi payı olarak yorumlanamaz. |
| `lead_time_days` | Gün olarak teslim süresi | Gün birimi var; mevcut risk motoru bu ham alanı kullanmıyor. `lead_time_score` ile dönüşüm kuralı belgelenmemiş. |
| `capacity_index` | İsmi kapasite indeksi olan değer | Birim, aralık ve hesaplama anlamı tanımlı değil. Kapasite yeterliliği hesabında kullanılmadan önce veri sözlüğü netleştirilmeli. |
| `substitutability_score` | İkame edilebilirlik puanı gibi görünen alan | Ölçeği ve yönü belgelenmemiş. Risk motorundaki `substitution_difficulty_score` alanıyla aynı şey olduğu varsayılamaz. |
| `climate_score`, `concentration_score`, `lead_time_score`, `substitution_difficulty_score` | 0–100 risk bileşen skorları | Motor bu değerleri ağırlıklı ortalamaya alıyor; mevcut CSV'de bunların türetim yöntemi belgelenmiyor. Yüksek değer daha yüksek risk demek olmalı. |
| `data_status` | Veri niteliği etiketi | Mevcut tüm satırlarda `SYNTHETIC`; uygulama ve dışa aktarımlarda bu işaret korunmalı. |

Mevcut veri 6 satır ve 3 ürün kategorisi içeriyor. Ürün başına iki tedarikçi görünmesi ve payların %100'e tamamlanmaması, tek başına gerçekçi bir yoğunlaşma veya ikame kapasitesi ölçümü için yeterli değil. Bu başlangıç verisi prototip akışını göstermek içindir.

## Gün 2 — Veri bütünlüğü ve skor girdisi kuralları

Bu kurallar veri setini değiştirmez; mevcut örnek kayıtların hangi analizlerde kullanılabileceğini belirler.

### Tedarik payları

- `procurement_share_pct` alanının miktar, harcama veya başka bir payda üzerinden üretildiği kaynaklardan doğrulanamadı. Veri modeli bu temeli varsaymamalı; paylaşım temeli `unknown` olarak kalmalıdır.
- Her satırdaki yüzde 0–100 aralığında olmalıdır. Emtia bazında kayıtlı toplamı hesaplanır, ancak toplam %100'ün altındaysa fark `unallocated_share_pct` olarak adlandırılmaz; payda/kapsam doğrulanana kadar `coverage_share_pct` ve `unallocated_share_pct` bilinmeyen kalır.
- Konsantrasyon analizi yapılacak ürün için paylar, kapsamı açıkça belirtilmiş tüm kaynakları içermeli ve toplamı %100 olmalıdır (hesaplama toleransı en çok 0,01 yüzde puanı).
- Paylar eksikse otomatik olarak 100'e ölçeklenmez ve eksik kısım mevcut tedarikçilere dağıtılmaz. Konsantrasyon metriği o ürün için `unavailable`/hesaplanamaz olarak işaretlenir.
- Alternatif olarak kapsam gerçekten kısmi ise kapsam yüzdesi ve dışarıda kalan pay ayrı bir alanla açıkça kaydedilmelidir. Dışarıda kalan kısmın tedarikçi dağılımı bilinmiyorsa tam portföy konsantrasyonu yine hesaplanamaz.
- Mevcut CSV'deki her ürün toplamı %55 olduğundan kayıtlı paylar tam portföy konsantrasyonunu veya HHI'yi hesaplamak için kullanılmaz. Satırlardaki `concentration_score` değerleri mevcut uygulamada sağlanan sentetik puan girdileridir; CSV'den hesaplanan ya da doğrulanmış konsantrasyon metriği değildir.

### Procurement share veri modeli — Phase 1

`summarize_procurement_shares` her emtia için kayıtlı pay toplamını hesaplar; pay temeli belirtilmedikçe `coverage_share_pct` ve `unallocated_share_pct` alanlarını boş bırakır. Özet ayrıca `share_basis`, `coverage_status` ve `concentration_eligible` alanlarını taşır. `share_basis` değerleri `quantity`, `spend`, `other` veya `unknown` olabilir; `other` kullanıldığında ölçüm açıklaması kaynak notunda ayrıca verilmelidir. Kapsam ve temel doğrulanmadıkça tam portföy HHI uygun değildir.

Veri kalite kontrolü eksik/boş kimlikleri, emtia içi yinelenen tedarikçi kimliğini, sayısal olmayan/sonlu olmayan ya da 0–100 dışı payı ve tolerans üstünde %100'ü aşan emtia toplamını reddeder. %100'ün altındaki toplam hata olarak düzeltilmez; açıklanamayan kapsam uyarısı olarak raporlanır. Bu kontroller sentetik CSV değerlerini değiştirmez.

### Ham alanlar ve bileşen skorları

- Ağırlıklı risk hesabı yalnızca dört kanonik bileşen skorunu kullanır: `climate_score`, `concentration_score`, `lead_time_score`, `substitution_difficulty_score`.
- Her bileşen sayısal, sonlu ve 0–100 aralığında olmalıdır; daha yüksek değer daha yüksek risk anlamına gelir. `NaN`, sonsuz değer veya eksik bileşen varsa toplam skor üretilmez.
- `lead_time_days`, `capacity_index` ve `substitutability_score` ham/açıklayıcı alanlardır; açık dönüşüm kuralı ve parametreleri belirlenmeden bileşen skorlarına dönüştürülmüş gibi davranılmaz.
- `substitutability_score` ile `substitution_difficulty_score` zıt kavramlar olabilir. İlk alanın ölçeği/yönü kesinleştirilip belgelenmeden `100 - score` dönüşümü dahil hiçbir dönüşüm varsayılmaz.
- Mevcut risk motoru bileşen skorlarını toplar; ham alanlardan skor türetmez. UI'da bileşenler “sentetik demo girdisi” olarak tanımlanmalı ve puanın bileşen katkıları açıklanmalıdır.

### Ağırlık doğrulaması ve izlenebilirlik

- Ağırlık anahtarları dört kanonik bileşenle birebir eşleşmeli; negatif, boş veya tanınmayan bileşen kabul edilmemelidir.
- Ağırlıkların her biri sonlu ve sıfırdan büyük/eşit olmalı, toplamları 1,0 olmalıdır (sayısal tolerans `1e-9`).
- Skor çıktısında kullanılan ağırlıklar ve bileşen puanları izlenebilir olmalıdır. Ağırlıklı toplam tek başına karar gerekçesi olarak sunulmamalıdır.
- Eksik/uygunsuz satırı sessizce atlamak veya varsayılan puanla doldurmak yasaktır; kullanıcıya satırın neden skorlanamadığı açıkça gösterilmelidir.

Bu kararlar prototipin veri kalitesi politikasıdır; gerçek tedarik verisinin nasıl tutulduğunu veya TAB Gıda'nın yöntemini tarif etmez. Uygulama ve testlere aktarım henüz yapılmamıştır.

## Gün 3 — İklim göstergesi ve kaynak metadatası

### API incelemesi

İlk entegrasyon için kaynak olarak [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) kullanılabilir. Bu servis istasyon gözlemi değil, farklı gözlem kaynaklarını modelleme ile birleştiren tarihsel yeniden analiz verisi sunar. Open-Meteo; ERA5'i yaklaşık 0,25° (~25 km), ERA5-Land'i 0,1° (~11 km) ve ECMWF IFS'yi 2017 sonrası yaklaşık 9 km çözünürlükte listeliyor. Uzun dönem karşılaştırmalarında veri seti/model sürümünü sabitlemek gerekir.

Mevcut `supplyshield/data_sources/open_meteo.py` isteğinde dokümantasyona göre düzeltilmesi gereken iki parametre var:

| Mevcut istek | Sorun | Gün 3 önerisi |
|---|---|---|
| Günlük `temperature_2m_mean` | Önceki API incelemesinde sayfa listesi ile parametre tanımı uyuşmadığı için kapsam dışı bırakılmıştı. Güncel resmî Historical Weather OpenAPI şeması günlük `temperature_2m_mean` alanını içeriyor. | Günlük ortalama ayrı değişken olarak isteniyor; maksimum ve minimumun ortalamasıyla türetilmiyor. |
| Günlük `soil_moisture_0_to_100cm_mean` | Saatlik API değişkenleri katmanlıdır; güncel Historical Weather OpenAPI şeması günlük ortalama 0–100 cm toprak nemini de listeliyor. | Günlük 0–100 cm değişkeni doğrudan isteniyor ve m³/m³ biriminde raporlanıyor. |

Kodda istenen `precipitation_sum` ve `et0_fao_evapotranspiration` günlük parametreleri API dokümanında mevcut. ET₀, suyu sınırsız varsayılan iyi sulanan çim referans yüzeyi için hesaplanan referans evapotranspirasyonudur; belirli bir ürünün su ihtiyacı ya da verim ölçümü değildir. Model seçenekleri değişken desteğini etkileyebileceği için istek yapılan model/veri seti belirlenip cevapta saklanmalıdır. Günlük değişken talep edildiğinde API `timezone` parametresini gerekli kılar; mevcut `timezone="auto"` bu gereksinimi karşılar.

### MVP iklim göstergesi seçimi

İlk sürüm için haritalanabilir, açıklanabilir göstergeler olarak günlük maksimum sıcaklık, günlük toplam yağış ve günlük ET₀ seçilebilir. Bunlar tek başlarına “kuraklık”, “ürün kaybı” veya tedarik kesintisi ölçüsü değildir. Sıcaklık/yağış uç değerleri ya da ET₀ normalleri daha sonra tanımlanırsa, referans dönemi, mevsimsellik, eşik kaynağı ve toplulaştırma yöntemi ayrıca belgelenmelidir. İlk entegrasyon göstergeleri bileşen risk puanına otomatik dönüştürmemelidir.

`suppliers_synthetic.csv` koordinatları sentetik gösterim değerleridir. Bu noktalarda alınacak hava verisi de yalnızca demo amaçlı sentetik konumlara bağlı çevresel bağlamdır; gerçek tedarikçi kaynağı veya TAB Gıda lokasyonu değildir.

### Her veri alımıyla saklanacak metadata

| Metadata | Neden gerekli |
|---|---|
| Kaynak adı ve endpoint URL | Veri kaynağının izlenebilirliği |
| İstek koordinatları ve API'nin döndürdüğü grid koordinatları | Talep noktasıyla yaklaşık grid hücresini ayırt etmek; API gerçek grid merkezini farklı koordinatla döndürebilir |
| İstenen ve dönen değişken adları | Eksik/uyumsuz parametreleri ve yanıtı yeniden üretmek |
| Değişken birimleri (`daily_units` / `hourly_units`) | Görüntüleme ve karşılaştırma hatalarını önlemek |
| Başlangıç/bitiş tarihi, timezone ve UTC offset | Zaman aralığı ile gün sınırlarını anlamak |
| Seçilen model/veri seti ve varsa model sürümü | Uzun dönem tutarlılığı ve yeniden üretilebilirlik |
| Alım zamanı (UTC), yanıt durumu ve hata/eksiklik bilgisi | Veri tazeliği ve hata izleme |
| Dönen elevation ve API `generationtime_ms` | Aşağı ölçekleme/konum bağlamını ve yanıt metadatasını korumak |
| Veri statüsü (`PUBLIC_REANALYSIS_PROXY`) ve sentetik konum uyarısı | Açık veri ile demo tedarik kayıtlarını karıştırmamak |

Kaynak metadata'sı her seriyle birlikte tutulmalı ve kullanıcı görünümünde en az kaynak, veri seti/model, tarih aralığı, birim ve proxy uyarısı gösterilmelidir. API dokümanı dönen grid koordinatını, birim nesnelerini ve saat dilimi alanlarını yanıt şemasında tanımlıyor; günlük ve saatlik değişken adları/birimleri de ayrı listeleniyor.

### Entegrasyon uygulama durumu

`open_meteo.py`, günlük ortalama/maksimum/minimum sıcaklık, yağış toplamı, ET₀ ve günlük ortalama 0–100 cm toprak nemini kullanır. API'nin varsayılan model seçimi korunur ve metadata'da bu seçim açıkça belirtilir; yanıt şeması model kimliği sağlamadığından bunun daha özel bir model adı olduğu iddia edilmez. Çıktı uzun biçimli DataFrame'dir (tarih, değişken, değer, birim ve kaynak metadata'sı). Eksik/geçersiz gözlem satırları silinmez; `quality_status` ile işaretlenir. Koordinat, tarih, ağ/HTTP, JSON ve yanıt şeması hataları açık hatayla sonuçlanır.

Testler gerçek servise bağlanmadan mock yanıtla çalışır. İklim verisi yeniden analiz tabanlı maruziyet göstergesi olarak kalır; tarımsal verim, tedarikçi başarımı veya finansal kayıp değildir.

## İlk risk yaklaşımı — proje varsayımı

Başlangıç modeli aşağıdaki bileşenleri 0–100 aralığında bekliyor:

`Risk = 0.35 × iklim + 0.25 × yoğunlaşma + 0.20 × teslim süresi + 0.20 × ikame zorluğu`

Risk seviyeleri: 0–29 Düşük, 30–49 Orta, 50–74 Yüksek, 75–100 Kritik. Ağırlıklar ve seviyeler yalnızca gösterim için seçilmiş proje varsayımlarıdır; TAB Gıda'nın yaklaşımı değildir.

İklim verisi maruziyet göstergesidir. Open-Meteo tarihsel hava servisi yeniden analiz verisi sunar; göstergeler ürün verimi, tedarikçi performansı, finansal kayıp veya gerçekleşmiş operasyonel kesinti ölçümü olarak etiketlenmemelidir. Kaynak: [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api).

## 20–26 Kasım: 7 günlük ilk sprint planı

Bu takvim, charter'daki dört haftalık MVP yol haritasının ilk haftasını somutlaştırır; dört haftalık toplam kapsamın yerine geçmez.

| Gün | Tarih | İş odağı | Gün sonu çıktısı |
|---|---|---|---|
| 1 | 20 Kasım | Kamuya açık bağlam, hipotezler, sentetik veri sınırları | Bu araştırma ve veri temeli notu; kaynak listesi ve veri sözlüğü başlangıcı |
| 2 | 21 Kasım | Veri sözlüğündeki açıkları karara bağlama; sentetik örneklerin bütünlük kuralları | Bu belgedeki veri bütünlüğü ve skor girdisi kuralları; mevcut CSV'nin kapsam sınırlamalarının kaydı |
| 3 | 22 Kasım | İklim göstergesi ve kaynak metadatası tasarımı | Bu bölümdeki değişken seçimi, mevcut istek uyumsuzlukları ve kaynak metadata şeması |
| 4 | 23 Kasım | Risk bileşenlerinin normalizasyon ve eşik kuralları | Açıklanabilir skor metodolojisi ve sınır durumları |
| 5 | 24 Kasım | Deterministik risk ve veri doğrulama kapsamı | Skor, aralık, ağırlık, eksik veri ve eşik davranışları için test taslağı |
| 6 | 25 Kasım | İklim ve tedarikçi sayfalarının ilk çalışan akışı | Kaynak/metodoloji notu içeren demo görünümü |
| 7 | 26 Kasım | İlk sprint gözden geçirmesi | Çalışan demo kontrol listesi, bilinen sınırlamalar ve sonraki sprint işleri |

Gün 2–7 satırları planlanan iştir; tamamlanmış çıktı olarak değerlendirilmemelidir.

## Öncelik sırası ve karar kapıları

1. Sentetik veri sözlüğü ve ürün bazındaki tedarik paylarının kapsamı netleşmeden konsantrasyon puanını yorumlamayın.
2. Ham alanlardan bileşen puanlarına dönüşüm kuralı belirlenmeden bileşen skorlarını veri ölçümü gibi göstermeyin.
3. İklim göstergesi kullanıldığında kaynak, veri seti, birim, koordinat ve tarih aralığını birlikte gösterin.
4. Senaryo karşılaştırmasını yalnızca sentetik kapasite ve ikame varsayımlarıyla çalıştırın; sonucu model içi değişim olarak adlandırın.
5. Ağırlık ve eşik değişikliklerini dokümantasyon, duyarlılık analizi ve test kapsamıyla birlikte ele alın.

## Faz 2 — Tedarikçi yoğunlaşma göstergeleri

Bu bölümdeki model, mevcut risk motorundan ayrı analitik iş mantığıdır. HHI, CR1 ve CR3 hesapları mevcut risk ağırlıklarını veya risk formülünü değiştirmez; mevcut `concentration_score` girdisinin yerine otomatik olarak geçmez.

### Formüller ve ölçek

Her emtia için tedarikçi payı `s_i`, `procurement_share_pct` alanındaki **yüzde puanı** olarak alınır:

- **HHI** = Σ(`s_i × s_i`). Yüzde puanları kullanıldığında ölçek 0–10.000'dir; örneğin %60 ve %40 için 60² + 40² = 5.200. Ondalık pay kullanılan 0–1 ölçeği bu uygulamada kullanılmaz.
- **CR1** = en büyük kayıtlı tedarikçi payı; yüzde puanıyla 0–100.
- **CR3** = en büyük en fazla üç kayıtlı tedarikçinin payları toplamı; yüzde puanıyla 0–100. Üçten az tedarikçi varsa yalnızca bulunan tedarikçiler toplanır ve sayı/uyarı raporlanır; eksik tedarikçi oluşturulmaz.

### Kapsam ve güvenilirlik

`calculate_observed_supplier_concentration`, kayıtlı payları 100'e normalize etmeden gözlenen tedarikçiler için HHI, CR1 ve CR3 verir. Bu sonuçlar **Observed Supplier Concentration** olarak adlandırılır; kayıtlı olmayan payların dağılımını ölçmez ve tam portföy HHI değildir.

`calculate_full_portfolio_hhi`, mevcut `summarize_procurement_shares` denetimini kullanır. Tam portföy HHI ancak emtia payları tolerans dahilinde %100 ise ve pay temeli (quantity, spend veya açıklanmış other) doğrulanmışsa üretilir. Temel `unknown` ise veya toplam %100'ün altındaysa HHI kullanılamaz durumu ve açıklayıcı uyarıyla boş kalır. Bu durumlarda `coverage_share_pct` ve `unallocated_share_pct` de doğrulanmamış tahsis varsayımıyla doldurulmaz. Negatif, eksik, yinelenen, sayısal olmayan ve sonlu olmayan paylar; ayrıca tolerans üstü %100'ü aşan toplam reddedilir. Sıfır pay geçerlidir.

Mevcut sentetik CSV'de her emtia için iki tedarikçi ve toplam %55 kayıtlı pay bulunur. Dolayısıyla %45'lik fark dağıtılmaz; pay temeli bilinmediğinden coverage veya unallocated olarak da yorumlanmaz. Mevcut veri için tam portföy HHI hesaplanamaz. Gözlenen göstergeler yalnızca kayıtlı iki tedarikçi arasındaki yoğunlaşmayı özetler.

### İş yorumu ve sınırlar

Yüksek HHI, kayıtlı payların daha az sayıda/büyük tedarikçide toplandığını gösterir; yüksek CR1 tek bir büyük tedarikçiye, CR3 ise ilk üç tedarikçide bağımlılığa görünürlük sağlar. Bunlar tedarik kaynak dağılımını betimler; tek başlarına risk seviyesi, kesinti olasılığı veya satın alma kararı üretmez.

Göstergeler tedarikçi kapasitesi, ikame edilebilirlik, ortak alt tedarikçiler, coğrafi/iklimsel korelasyon, kalite, teslimat performansı, fiyat, sözleşme koşulları ya da gelecekteki kesinti olasılığını ölçmez. Payda ve dönem de doğrulanmadan paylar ekonomik veya fiziksel hacim olarak yorumlanamaz. Sonuçlar karar desteği girdisi olarak insan incelemesi gerektirir.

Bu göstergeler TAB Gıda'nın gerçek verileri veya şirketin kullandığı model değildir. Projede mevcut bütün tedarikçi ve pay verileri sentetiktir; proje bağımsız bir portföy prototipidir.

## Faz 3 — İklim zekâsı ve maruziyet modeli

### Kaynak, seri ve birimler

İklim serileri, [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) arşiv endpoint'inden seçilen koordinat ve tarih aralığı için alınır. Parametre adları API'nin [resmî Historical Weather OpenAPI şemasına](https://github.com/open-meteo/open-meteo/blob/main/openapi/historical-weather.yml) göre doğrulanmıştır. Mevcut entegrasyonun günlük değişkenleri şunlardır:

| Değişken | Anlam | Birim |
|---|---|---|
| `temperature_2m_mean` | Günlük ortalama 2 m hava sıcaklığı | °C |
| `temperature_2m_max` | Günlük maksimum 2 m hava sıcaklığı | °C |
| `temperature_2m_min` | Günlük minimum 2 m hava sıcaklığı | °C |
| `precipitation_sum` | Günlük toplam yağış | mm |
| `et0_fao_evapotranspiration` | Referans yüzey için günlük ET₀ | mm |
| `soil_moisture_0_to_100cm_mean` | 0–100 cm katmanı için ortalama hacimsel toprak nemi | m³/m³ |

Günlük ortalama sıcaklık ayrı API değişkeni olarak istenir; maksimum ve minimum değerlerin ortalamasından türetilmez. Toprak nemi günlük ortalama 0–100 cm değişkeni olarak istenir. Open-Meteo farklı değişkenlerin seçilen model/veri kümesine göre kullanılabilirliğinin değişebileceğini belirtiyor; istenen seri eksikse alım kalite/hata durumu görünür tutulur, yerine türetilmiş değer konmaz. Arayüzde toprak nemi derinliği ve birimi gösterilir.

Her veri alımında kaynak ve veri kümesi açıklaması, istenen değişken listesi, istenen/dönen grid koordinatları, istek tarih aralığı, saat dilimi, birim, UTC alım zamanı, elevation, API üretim süresi, veri statüsü (`PUBLIC_REANALYSIS_PROXY`) ve gözlem kalite durumu korunur. Kullanılan model API'nin varsayılan Best Match seçimidir; dönen yanıt belirli model kimliği vermediğinden sonuçlar ERA5/ERA5-Land gibi sabit bir model adıyla etiketlenmez. Open-Meteo uzun dönem iklim analizinde ERA5 veya ERA5-Land ile tek veri kümesinin sabitlenmesini önerir. Kaynakta eksik gözlem `NaN` ve `missing`, sayısal olarak geçersiz ya da gösterge aralığı dışındaki gözlem `NaN` ve `invalid` olarak kalır; sıfırla doldurulmaz. HTTP, timeout, JSON ve şema hataları veri alım hatası olarak raporlanır. UI sorguları koordinat ve tarih aralığına göre altı saat önbelleğe alır; ilk sayfa açılışında API çağrısı yapılmaz, kullanıcı formu gönderdiğinde altı sentetik demo koordinatı için çağrı yapılır.

### Özet, tamlık ve dönem karşılaştırması

Analitikler tedarikçi kimliğini API isteğindeki sentetik enlem/boylamla eşleştirir; koordinat uyuşmazlığı hesaplamayı durdurur. Her tedarikçi/gösterge için beklenen günlük kayıt sayısı seçilen aralıktaki takvim günü sayısıdır. Geçerli, benzersiz gün sayısı bu paydada en az %80 olmadığında özet ortalama/minimum/maksimum/toplamı göstermeyip `insufficient_data` işaretler. Geçerli gözlem sayısı ve tamlık yüzdesi ayrıca gösterilir. Mevsimsel özetler meteorolojik DJF/MAM/JJA/SON dönemlerini tarih aralığı içinde kalan günlerle sınırlar ve aynı tamlık kuralını uygular. Bu %80, veri sunumu için seçilmiş yapılandırılabilir proje eşiğidir; bilimsel standart iddiası değildir.

Seçilen dönem, arayüzdeki başlangıç ve bitiş günleriyle tanımlanır. Referans dönem, aynı sayıda takvim günü içeren hemen önceki dönemdir; dönem ortalamaları yalnızca her iki aralıkta da tamlık eşiği karşılanırsa karşılaştırılır. Tarihsel trend, seçili dönemde en az 30 geçerli gözlem ve %80 tamlık varsa günlük değerler üzerinde doğrusal en küçük kareler eğimi olarak hesaplanır ve gösterge birimi/yıl cinsinden raporlanır. Trend yalnızca seçilen tarih aralığının betimleyici özetidir; gelecek iklim tahmini değildir.

Bu sürümde klimatolojik anomali veya uzun dönem yüzdelik normali üretilmez. UI serbest tarih aralığına ve API'nin sabitlenmemiş Best Match veri seçimine izin verdiğinden dönemler arasında model tutarlılığı garanti edilmez; güvenilir klimatolojik normal için sabit ERA5/ERA5-Land veri kümesi, dönem ve mevsimsellik politikası ayrıca belirlenmelidir. Arayüz varsayılan olarak son yaklaşık bir yıllık dönemi ve onun öncesindeki eşit uzunluklu karşılaştırma dönemini kullanır.

### İklim maruziyet skoru — proje varsayımı

Skor genel tedarikçi risk skorundan ayrıdır ve mevcut risk motorunun ağırlıklarına/formülüne bağlanmaz. İlk gösterim için iki açıklanabilir bileşen eşit ağırlıkla birleştirilir:

1. **Sıcak gün oranı:** günlük maksimum sıcaklığı yapılandırılabilir 35 °C eşiğine eşit veya yüksek günlerin geçerli sıcaklık gözlemlerine oranı. Oran, varsayılan olarak %20'de 100'e ulaşacak biçimde doğrusal normalize edilir ve 100'de sınırlandırılır.
2. **Düşük yağışlı gün oranı:** günlük yağışı yapılandırılabilir 1 mm eşiğine eşit veya düşük günlerin geçerli yağış gözlemlerine oranı. Oran, varsayılan olarak %50'de 100'e ulaşacak biçimde doğrusal normalize edilir ve 100'de sınırlandırılır.

`climate_exposure_score`, iki normalize bileşenin ağırlıklı toplamıdır. Varsayılan heat/dryness ağırlıkları 0,5/0,5'tir ve `ClimateScoreWeights` ile değiştirilebilir; ağırlıklar sonlu, negatif olmayan ve toplamı 1 olmalıdır. Eşit ağırlık seçimi yalnızca gösterim varsayımıdır; sıcaklık/yağış ilişkisi ve ET₀/toprak nemiyle korelasyon ayrıca sınanmadığından birleşik skor **provisional** olarak işaretlenir. Her iki seri de en az %80 kapsama sağlamazsa skor üretilmez; `insufficient_data` ve `unavailable` raporlanır. Varsayılan düşük/orta/yükseltilmiş gösterim sınırları yapılandırılabilir 33 ve 67 puandır. Sıcaklık/yağış eşikleri, normalizasyon oranları ve durum sınırları analitik modüldeki `ClimateThresholds` nesnesinden değiştirilebilir. Bunlar araştırma kaynağına dayalı ürün/mahsul zarar limitleri değil, görünür proje varsayımlarıdır. ET₀ ve toprak nemi özet, dönem karşılaştırması, mevsimsellik ve eğilimlerde yer alır; bileşik skora çift sayım/korelasyon riski ve türe özgü eşiklerin yokluğu nedeniyle dahil edilmez.

Skor yalnızca ilgili sentetik koordinat için seçilen tarih aralığındaki sıcaklık ve yağış sıklıklarını özetler. Ürün türüne özgü sıcaklık/yağış etkisi, mahsul fenolojisi, sulama, toprak/çeşit, tedarikçi operasyonu, alternatif kaynak kapasitesi veya iklim uyumunu içermez. Dolayısıyla ürün kaybı, tedarikçi başarısızlık olasılığı, finansal zarar, nedensellik veya gerçek operasyonel kesinti olarak yorumlanamaz.

### Bilgi türleri ve veri sınırı

- **Kamuya açık iklim verisi:** API'den alınan tarihsel yeniden analiz serileri; istasyon ölçümü veya gerçek tedarikçi sahası gözlemi olarak varsayılmaz.
- **Sentetik tedarikçi bilgisi:** CSV kimlikleri, şirket benzeri adlar, emtialar, bölgeler ve koordinatlar yalnızca prototip için üretilmiştir.
- **Proje varsayımları:** %80 tamlık eşiği, eşik değerleri, doğrusal normalizasyon ve 0,5/0,5 geçici skor ağırlıkları.
- **Analitik çıktılar:** Dönem ortalamaları, tarihsel eğimler ve maruziyet skorları bu girdilerden hesaplanan açıklayıcı prototip çıktılarıdır.

Harita yalnızca sentetik CSV'deki koordinatları kullanır ve gösterge durumunu bu prototip skorundan renklendirir. Harita gerçek TAB Gıda tedarik noktalarını göstermez. Bu iklim zekâsı modülü TAB Gıda'nın gerçek verilerini veya şirketin kullandığı modeli içermez; proje bağımsız bir araştırma prototipidir.

## Faz 4 — Senaryo Simülatörü

Senaryo simülatörü, sentetik tedarikçi kayıtlarının kopyaları üzerinde çalışan, mevcut ağırlıklı tedarikçi risk formülünü, risk ağırlıklarını, iklim maruziyet skorunu veya kaynak CSV'yi değiştirmeyen deterministik bir “ne olurdu?” analizidir.

### Senaryo hesapları ve varsayımlar

Seçilen emtia için `D` sentetik birim talepte, tedarikçi `i` için modellenen temel tahsis `D × procurement_share_pct_i / 100` şeklindedir. Mevcut sentetik CSV her emtia için yalnızca %55 kaydeder; kalan %45 **modellenmeyen talep** olarak tutulur. Bu pay dağıtılmaz, %100'e normalize edilmez veya doğrulanmış kapsam sayılmaz. Teslim edilen miktar `min(modellenen tahsis, kullanılabilir kapasite)`; karşılanmayan talep ise senaryo talebi eksi teslimattır. Modellenen tahsisteki karşılanmayan miktar, modellenmeyen talepten ayrıca raporlanır.

Kaynak veride `capacity_index` için belgelenmiş bir operasyonel birim yoktur. Bu prototipte senaryo katmanı, bu alanı seçilen sentetik talebin yüzdesi olarak yorumlar: `kapasite birimi = D × capacity_index / 100`. Varsayım arayüzde ve sonuçlarda açıklanır; ölçülmüş tedarikçi kapasitesi değildir.

- **Kapasite kaybı:** Seçilen tedarikçinin varsayılan kapasitesi, seçilen kayıp oranında azaltılır. Alternatif seçilirse etkilenen tedarikçinin kapasitesini aşan modellenmiş tahsis, alternatifin kalan varsayılan kapasitesini geçmemek üzere aktarılabilir.
- **Tedarikçinin kullanılamaması:** Seçilen tedarikçinin varsayılan kapasitesi sıfırlanır. İsteğe bağlı aktarımlar aynı kalan kapasite sınırına tabidir.
- **Tedarikçi değiştirme:** Etkilenen tedarikçinin modellenmiş tahsisi, aynı emtiayı sağlayan kayıtlı bir alternatife taşınır. Teslimat alternatifin varsayılan kapasitesini aşamaz. İstenen ve kapasite sınırları içinde gerçekleşebilen aktarım ayrı gösterilir.

Ağırlıklı ortalama teslim süresi `Σ(teslim_edilen_birim_i × tedarik_süresi_gün_i) / Σ(teslim_edilen_birim_i)` formülüyle hesaplanır. Hiç teslimat yoksa kullanılamaz gösterilir. Senaryo miktarları sentetik birimlerdir; gerçek talep veya finansal etki değildir.

### Senaryolardaki yoğunlaşma çıktıları

**HHI**, tedarikçi payları yüzde puanlarıyla kullanıldığında `Σ(s_i²)` formülüdür ve tam portföy için 0–10.000 ölçeğindedir. **CR1** en büyük tedarikçinin payı; **CR3** en büyük üç tedarikçinin payları toplamıdır (üçten az tedarikçi varsa mevcut olanların tamamı toplanır). CR1/CR3 yüzde puanlarıyla raporlanır.

Simülatör **Observed Supplier Concentration (Gözlenen Tedarikçi Yoğunlaşması)** değerlerini, temsil edilen tedarikçilerin teslim edilen sentetik miktarlarının senaryo talebine oranından hesaplar. Dolayısıyla HHI, CR1 ve CR3 yalnızca temsil edilen teslimatları açıklar ve %100'e normalize edilmez. Satın alma paylarının temeli bilinmediği ve mevcut kayıtlı paylar yalnızca %55 olduğu için tam portföy HHI kullanılamaz. Simülatör tedarikçi uydurmaz veya kayıtsız %45'i atamaz.

### İş yorumu ve sınırlamalar

Temel durum ve senaryo sonuçlarını karşılaştırmak; varsayılan kapasite kaybı, tedarikçinin kullanılamaması veya kaynak değişiminin modellenen teslimata, karşılanmayan talebe, teslim süresine ve gözlenen yoğunlaşmaya etkisini gösterir. Bunlar satın alma varsayımlarını değerlendirmeye yardımcı açıklayıcı duyarlılık göstergeleridir; kesinti olasılığını tahmin etmez, sipariş önermez, tasarruf hesaplamaz veya gerçek kayıpları tahmin etmez.

Model gerçek tedarikçi kapasitesini, stok tamponlarını, talep değişkenliğini, alternatif kaynağın yeterliliğini, sözleşme kısıtlarını, kaliteyi, fiyatı, taşıma rotalarını, alt kademe bağımlılıklarını, korelasyonlu kesintileri, toparlanma süresini veya finansal sonuçları ölçmez. Aktarım kuralı, aynı emtia için kaydedilmiş tedarikçilerin uyumlu olduğunu varsayar. Kapasite ölçeği, operasyonel kullanımdan önce doğrulanması gereken açık bir prototip varsayımıdır.

Bu çıktılar TAB Gıda'nın gerçek verileri veya şirketin kullandığı model değildir. Projedeki tüm tedarikçi ve satın alma kayıtları sentetiktir; simülatör bağımsız bir araştırma prototipidir.
