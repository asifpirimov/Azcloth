# AzCloth — Biznes və Marketinq Strategiyası (Marketing & Growth Strategy)

> **Hazırlayan:** Agent 5 — Business & Marketplace Growth Strategist (`business-marketing`)  
> **Faza:** Faza 1 (Tədqiqat və Strategiya — Kod dəyişikliyi və xarici kampaniya olmadan)  
> **Komanda Tutumu:** 2 nəfər — **Founder** (məhsul, arxitektura, inkişaf koordinasiyası, idarəetmə) və **Finance** (maliyyə uçotu və əməliyyatlar). Xüsusi satış/outreach nümayəndəsi yoxdur.  
> **Sübut Standartı:** Bu sənəddə **Təsdiqlənmiş Faktlar** (kod bazası və istinad edilən ictimai mənbələr) **Fərziyyələrdən** (Founder təsdiqi və ya bazar testi tələb edən proqnozlardan) açıq şəkildə ayrılmışdır.

---

## 1. İcraçı Xülasə və Məhsulun Mövcud Vəziyyəti (Təsdiqlənmiş Faktlar)

**AzCloth** (`azcloth.store`, API: `api.azcloth.store`) — Azərbaycanın yerli geyim mağazalarını və butiklərini alıcılarla **kəşf (discovery) və birbaşa WhatsApp əlaqəsi** üzərindən birləşdirən iki-tərəfli fashion marketplace platformasıdır.

### Kod Bazasından Təsdiqlənmiş Biznes Sərhədləri və İmkanlar
1. **Komissiyasız Kəşf Modeli (`About.tsx`, `Cart.tsx`, `SellerTerms.tsx`):**
   - Platforma daxili ödəniş, onlayn kassa (checkout), çatdırılma və ya sifariş idarəetməsi aparmır; satışdan faiz/komissiya götürmür.
   - Alıcılar məhsulları seçir və `wa.me/<nömrə>` keçidi ilə birbaşa satıcının WhatsApp-ına yönləndirilir (`Cart.tsx` sətr 83–99, 161–174; `StoreFront.tsx` sətr 126–130).
2. **Kurasiya Olunmuş Satıcı Qəbulu (`INVITED -> ACTIVE`) (`api/admin_views.py`, `api/auth_views.py`, `StoreRegister.tsx`):**
   - Özünəxidmət (self-service) mağaza qeydiyyatı yoxdur. Admin (`admin/Invites.tsx` və `admin/Dashboard.tsx`) mağaza adı ilə dəvət yaradır (`Store.STATUS_INVITED`), unikal tokenlə link generasiya edir (`/store-register?token=...`).
   - Satıcı qeydiyyatdan keçdikdə (`StoreRegisterView`) mağaza birbaşa `Store.STATUS_ACTIVE` statusuna keçir və e-poçt OTP təsdiqi (Resend üzərindən) tələb olunur. *(Qeyd: `apps/stores/models.py` sətr 8-də və `admin/Dashboard.tsx` sətr 185-də köhnə `CLAIMED` statusu hələ də qalıb, lakin aktiv axın `INVITED -> ACTIVE`-dir).*
3. **Mağaza Vitrini və Fərdiləşdirmə (`StoreFront.tsx`, `seller/Settings.tsx`):**
   - 4 hazır mağaza şablonu mövcuddur: `modern`, `minimal`, `boutique`, `classic`.
   - Satıcı loqo, qapaq şəkli, təsvir, WhatsApp nömrəsi, Instagram linki əlavə edə bilir; mağazanı `ACTIVE`/`INACTIVE` edə bilir.
4. **Məhsul İdarəetməsi və Toplu Yükləmə (`seller/Dashboard.tsx`, `NewProduct.tsx`, `EditProduct.tsx`, `api/seller_views.py`):**
   - Tək-tək məhsul yaratma (`NewProduct.tsx`) və `.xlsx` faylı ilə toplu məhsul/variant yükləmə (`bulk_import`, `api/seller_views.py` sətr 121–205) mövcuddur.
   - Ölçü, rəng, qiymət və stok variantları dəstəklənir (`ProductVariant`).
5. **Mövcud Analitika və Güvən Mexanizmləri (`seller/Statistics.tsx`, `api/views.py`, `ProductDetail.tsx`):**
   - Məhsul baxışları (`track_view`) və səbətdən WhatsApp klikləri (`track_whatsapp`) sayılır; satıcı panelində `active_products / total_products`, `total_views`, `total_whatsapp_clicks`, `avg_rating` və `total_reviews` göstərilir.
   - Alıcılar şəkil əlavəli məhsul rəyləri yaza bilər (`ProductDetail.tsx`) və saxta/fırıldaq mağaza və ya məhsulları şikayət edə bilər (`StoreReport`, `ProductReport`, `admin/Reports.tsx`).

---

## 2. Dəyər Təklifi (Value Proposition)

### 2.1. Alıcılar üçün (B2C — Azərbaycan Geyim Alıcıları)
> **Əsas Vəd:** *"Instagram səhifələri arasında itmədən, Trendyol-da həftələrlə gözləmədən və ikinci əl elanlar arasında axtarmadan — Bakı və Azərbaycanın etibarlı yerli butiklərini tək yerdə kəşf et, ölçünü/qiyməti gör və birbaşa mağazanın WhatsApp-ına yaz."*

- **Nəyi həll edir?** Instagram-da qiymət yazılmayan postlar ("Qiymət DM"), axtarış və kateqoriya filtrinin olmaması, fərqli mağazaların kataloqlarını müqayisə etməyin çətinliyi.
- **Fərqləndirici cəhət:** Hər məhsulda açıq `AZN (₼)` qiymət, mövcud ölçü/rəng variantları, mağaza vitrini, alıcı rəyləri və vasitəçisiz WhatsApp əlaqəsi.

### 2.2. Satıcılar / Butiklər üçün (B2B — Geyim Mağazaları və Yerli Brendlər)
> **Əsas Vəd:** *"Satışdan 13–17% komissiya ödəmədən, hazır veb-sayt dizaynı ilə məhsullarınızı kataloqlaşdırın və alış-verişə hazır müştəriləri birbaşa öz WhatsApp nömrənizə yönləndirin."*

- **Nəyi həll edir?** Öz e-ticarət saytını qurmaq və saxlamaq xərci (proqramçı/domen/hosting), sosial mediada tez itən postlar, rəqib marketplace-lərdə yüksək komissiya və ödəniş/logistika asılılığı.
- **Fərqləndirici cəhət:** Kurasiyalı mühit (saxta hesab və ikinci əl qarışığı yoxdur), 4 mağaza şablonu (`Modern`, `Minimal`, `Boutique`, `Classic`), Instagram bio-su üçün paylaşılabilən xüsusi vitrin linki (`azcloth.store/store/<slug>`), pulsuz baxış və WhatsApp klik statistikası, Excel ilə toplu kataloq yükləmə imkanı.

---

## 3. İki-Tərəfli Auditoriya Təhlili (Two-Sided Audience Analysis)

### 3.1. Bazar Konteksti (Təsdiqlənmiş İctimai Məlumatlar)
DataReportal-ın *Digital 2025: Azerbaijan* və yerli rəqəmsal hesabatlarına əsasən:
- **İnternet istifadəçiləri:** 2025-ci ilin əvvəlində Azərbaycanda ~**9.23 milyon** internet istifadəçisi (**89.0%** penetrasiya) və **12.2 milyon** aktiv mobil bağlantı (onların **96.5%**-i genişzolaqlı mobil internet) qeydə alınıb ([DataReportal](https://datareportal.com/), [Crocusoft](https://www.crocusoft.com/)).
- **Sosial media və Instagram:** 2025-ci ilin əvvəlində ölkədə **6.73 milyon** sosial media profili (**64.9%** əhali) mövcud olub; Meta reklam alətlərinə görə Instagram-ın Azərbaycandakı potensial reklam auditoriyası təxminən **4.25 milyon** istifadəçiyə (18+ əhalinin 54%-dən çoxuna) çatıb ([AdZone.az](https://adzone.az/), [BakuNetwork](https://bakunetwork.org/)).
- **Sosial ticarət davranışı:** Azərbaycan bazarında Instagram və TikTok yerli geyim KOB-ları üçün əsas vitrin rolunu oynayır, sifarişlərin bağlanması isə əsasən DM və WhatsApp üzərindən aparılır.

### 3.2. Təklif Tərəfi (Supply Side — Geyim Mağazaları)
| Seqment | Xüsusiyyətlər | Ağrı Nöqtələri (Pain Points) | AzCloth Uyğunluğu |
| :--- | :--- | :--- | :--- |
| **1. Instagram-first Yerli Butiklər (Prioritet 1)** | Bakıda fiziki showroom-u və ya yalnız onlayn satışı olan, aktiv Instagram/WhatsApp idarə edən qadın/kişi/uniseks butikləri | Postlar 48 saatda lentdə itir; müştərilər eyni qiymət/ölçü suallarını DM-də təkrarlayır; Google axtarışında görünmürlər | **Ən yüksək.** Mövcud WhatsApp satış axınını pozmur, əksinə kataloq + bio link + Google/axtarış trafikini gətirir |
| **2. Yerli Dizaynerlər və Kiçik Brendlər (Prioritet 2)** | Öz kapsul kolleksiyalarını tikən lokal atelyelər və brendlər | Öz veb-saytına büdcə yoxdur; Trendyol-un qiymət rəqabətindən kənarda qalırlar | **Yüksək.** `Boutique` və `Minimal` şablonları brend hekayəsini və kolleksiyanı önə çıxarır |
| **3. Orta Ölçülü Çoxbrendli/Mövsümi Mağazalar (Prioritet 3)** | Geniş SKU sayı (50–300+ məhsul), standartlaşdırılmış siyahıları olan mağazalar | Tap.az-da elan yeniləmə/VIP xərci yüksəkdir; Umico komissiyası marjanı sıxır | **Orta-Yüksək** (Excel toplu yükləmə təkmilləşdirildikdən sonra daha effektiv olacaq) |

*Fərziyyə (Yoxlanılmalıdır):* Bakıda aktiv sosial media vitrini olan və `INVITED` kriteriyalarına cavab verən ilkin hədəf hovuzu 100–300+ yerli butikdən ibarətdir (dəqiq say ilkin sahə araşdırması ilə təsdiqlənəcək).

### 3.3. Tələb Tərəfi (Demand Side — Alıcılar)
| Seqment | Davranış və Ehtiyac | AzCloth Üstünlüyü |
| :--- | :--- | :--- |
| **1. "Bu gün/sabah lazımdır" Yerli Alıcıları (Bakı)** | Tədbir, iş, hədiyyə və ya mövsüm üçün dərhal geyim axtaranlar; xaricdən 7–14 gün gözləyə bilməyənlər | Yerli mağaza ilə eyni gündə WhatsApp-da razılaşıb kuryerlə və ya mağazada yoxlayaraq almaq |
| **2. Ölçü/Keyfiyyət Şüurlu Alıcılar** | Xaricdən sifarişdə ölçü uyğunsuzluğu və geri qaytarma çətinliyindən yorulanlar | Yerli butiklə birbaşa ünsiyyət, real rəy/reytinq sistemi |
| **3. Instagram Kəşf İstifadəçiləri** | Bir neçə butiki izləyib qiymət müqayisəsi edənlər | Tək axtarış sətrində və kateqoriya filtrlərində yüzlərlə məhsulu qiyməti ilə görmək |

---

## 4. Rəqabət Mühiti (Competitor Landscape — İstinadlı Təhlil)

Azərbaycan bazarında AzCloth-un rəqibləri 4 əsas kateqoriyaya bölünür:

| Rəqib / Alternativ | Model və Bazar Mövqeyi (Təsdiqlənmiş Faktlar) | Satıcı Xərci / Komissiya | Alıcı Təcrübəsi | AzCloth-un Mövqelənməsi |
| :--- | :--- | :--- | :--- | :--- |
| **Trendyol (PASHA Holding JV)** | 2023-cü ilin mayında Trendyol və PASHA Holding birgə müəssisə elan edib ([PR Newswire](https://www.prnewswire.com/), [Trend.az](https://www.trend.az/)). Azərbaycanda ən çox yüklənən alış-veriş tətbiqlərindən biri və transsərhəd moda e-ticarətinin lideridir ([AA.com.tr](https://www.aa.com.tr/)). | Yerli kiçik butiklər üçün əsasən rəqib kanal (Türkiyə təchizat zənciri üstünlüyü) | Aşağı qiymət, böyük çeşid, lakin transsərhəd gözləmə və yerli butikdə yerində yoxlama imkanı yoxdur | Trendyol ilə ucuz fast-fashion üzrə yarışmırıq; **yerli butiklər + sürətli yerli alış + fərdi WhatsApp konsultasiya** üzrə fərqlənirik |
| **Birmarket (keçmiş Umico Market)** | Azərbaycanın əsas lokal marketplace ekosistemidir ([AZERTAC](https://azertag.az/)). Tam ödəniş, kredit/taksit və logistika idarə edir. | "Geyim və ayaqqabı" kateqoriyasında **13%–17%** komissiya (minimum **0.12 AZN**), üstəgəl **~1.5%** ödəniş (acquiring) haqqı və çatdırılma xərci ([XDR Agency / business.umico.az](https://xdragency.az/)) | Kredit/taksit və mərkəzləşdirilmiş çatdırılma; lakin qiymətlərə komissiya yüklənə bilir | AzCloth **0% satış komissiyası** ilə butiklərin marjasını qoruyur və satıcıya müştəri ilə birbaşa münasibəti saxlamağa imkan verir |
| **Tap.az (Elanlar)** | "Geyim və ayaqqabılar" bölməsində on minlərlə fərdi və kommersiya elanı var ([Tap.az](https://tap.az/)). Geyim qiymətləri əsasən 10–300+ AZN arası dəyişir (yeni və ikinci əl qarışıq). | Biznes paketləri (məs., Gold 1000 elan; **Platinum 1800 AZN** ƏDV daxil / 2000 elan) və kateqoriyadan asılı **0.50–30+ AZN** VIP xidmətlər ([Tap.az Biznes](https://tap.az/)) | İkinci əl geyimlər, fərdi satıcılar və "qiymət öldürmə" mədəniyyəti üstünlük təşkil edir; butik estetikası yoxdur | AzCloth yalnız **kurasiya olunmuş dəvətli mağazalar** üçündür — brend imicini qoruyan təmiz vitrin təqdim edir |
| **Instagram / TikTok Butikləri (Status Quo)** | Azərbaycanda KOB geyim satıcılarının əsas kanalı (4.25M Instagram auditoriyası kontekstində). | Reklam (Meta Ads) xərci | Səhifə-səhifə axtarış, gizli qiymətlər, kateqoriya/ölçü filtrinin olmaması | AzCloth Instagram-ı əvəz etmir; Instagram-da qazandıqları auditoriyanı **axtarılabilən daimi kataloqa** çevirir |

### Brend Toqquşması Riski (Təsdiqlənmiş İctimai Tapıntı)
İctimai axtarış zamanı Azərbaycanda **AZCloth Factory LLC** adlı (2012-ci ildən Bakıda fəaliyyət göstərən B2B tekstil və geyim istehsalçısı, `azerwear.shop` ilə əlaqəli) başqa bir müəssisənin indeksləndiyi müşahidə edildi.  
**Tədbir:** Bütün marketinq kommunikasiyalarında platforma **"AzCloth — Yerli Butiklər Platforması (`azcloth.store`)"** kimi dəqiq fərqləndirilməli, SEO/SMM kanallarında istehsalat fabriki ilə qarışıqlıq yaranmasının qarşısı alınmalıdır.

---

## 5. Mövcud Məhsul / UX Boşluqları (Konversiyaya Təsir Edən Kritik Tapıntılar)

Faktiki kod yoxlaması nəticəsində GTM-dən əvvəl və ya paralel şəkildə `@coordinator` və `@product-architect` tərəfindən dəyərləndirilməli olan kritik konversiya maneələri aşkar edildi:

1. **P0 — Alıcıların WhatsApp-a Çıxışında Məcburi Qeydiyyat Divarı (`ProductDetail.tsx`, `ProductCard.tsx`, `Cart.tsx`):**
   - `ProductDetail.tsx` (sətr 101–110, 429–436, 754–777) və `ProductCard.tsx` (sətr 29–33) səhifələrində birbaşa **"WhatsApp ilə Soruş / Sifariş Et"** düyməsi yoxdur.
   - Giriş etməmiş (qonaq) alıcı "Səbətə Əlavə Et" kliklədikdə `Qeydiyyat tələb olunur` modalı ilə bloklanır (`Login`/`Register` + OTP tələb olunur) və yalnız bundan sonra `Cart.tsx` (sətr 161–174) üzərindən satıcının WhatsApp linkinə (`track_whatsapp`) çata bilir.
   - *Təsir:* Kəşf + WhatsApp platforması üçün bu, ən böyük alıcı itkisi (drop-off) nöqtəsidir.
2. **P0 — Footer-də "Mağaza Yarat" Linkinin Ölü Səhifəyə Aparması (`Footer.tsx`, `StoreRegister.tsx`):**
   - `Footer.tsx` (sətr 37) `"Mağaza Yarat"` linkini tokensiz `/store-register` ünvanına yönləndirir. Token olmadan daxil olan potensial satıcı dərhal qırmızı `"Etibarsız Link"` xətası görür (`StoreRegister.tsx` sətr 250–268).
   - *Təsir:* Maraqlanan satıcıların özünü rədd edilmiş hiss etməsi; burada dəvət sorğusu / WhatsApp müraciət izahı olmalıdır.
3. **P1 — Toplu Yükləmə və İlk Məhsul Aktivasiyası Sürtünməsi (`api/seller_views.py`, `NewProduct.tsx`):**
   - Həm tək məhsul yaratma (sətr 33), həm də Excel `bulk_import` (sətr 182) bütün yeni məhsulları `PUBLISHED` deyil, **`DRAFT` (Qaralama)** statusunda saxlayır.
   - `bulk_import` `ImageURL` sütununu avtomatik yükləmir və ölçü sütununda rəqəmləri (məs. ayaqqabı `38`, şalvar `42`) rədd edir (`api/seller_views.py` sətr 159–162). Satıcı 30 məhsulu Excel-lə yükləsə belə, hər birini `EditProduct.tsx`-də tək-tək açıb şəkil yükləməli və statusu `PUBLISHED`-ə çevirməlidir.
4. **P1 — `StoreFront.tsx` və `ProductDetail.tsx` Məlumat Çəkmə Səhvləri:**
   - `StoreFront.tsx` (sətr 33) mağaza məhsullarını `store` filtri əvəzinə `?search=${data.name}` ilə çəkir; `ProductDetail.tsx` (sətr 54–57) isə tək məhsul endpointi (`/api/products/${slug}/`) əvəzinə bütün `/api/products/` siyahısını yükləyib client-də `.find()` edir.
   - `Store` modelində `phone`, `address` (fiziki ünvan) və `tiktok_url` sahələri var (`apps/stores/models.py` sətr 39–43), amma `StoreSerializer` (sətr 17) və `StoreFront.tsx` bunları göstərmir — yerli butiklərin fiziki ünvanı alıcı güvəni üçün vacibdir.
5. **P1 — Boş Brend və Hüquqi Sahələr (`site.ts`, `SellerTerms.tsx`, `Footer.tsx`):**
   - `site.ts` (sətr 5–13): `ogImage`, `links.instagram`, `links.facebook`, `links.whatsapp`, `contact.phone` boşdur.
   - `SellerTerms.tsx` (sətr 10, 49): `[Effective Date]` və `[Əlaqə emaili]` placeholder-ləri qalıb.
   - `Footer.tsx` (sətr 13): *"ən sərfəli"* ifadəsi `Home.tsx`-dəki *"yerli butiklər, eksklüziv kolleksiyalar"* mövqelənməsi ilə ziddiyyət yaradır.
6. **P1 — Media Saxlanması Riski (`DEPLOYMENT.md`, `config/settings.py`):**
   - `DEPLOYMENT.md` Render-də lokal `media/` qovluğunun deploy zamanı silindiyini bildirir; `config/settings.py` (sətr 131–144) `CLOUDINARY_*` dəyişənləri təyin edildikdə Cloudinary-ni aktivləşdirir. Mağazalar kütləvi şəkil yükləməzdən əvvəl `@devops` istehsal mühitində Cloudinary konfiqurasiyasını təsdiqləməlidir.

*(Qeyd: Bu məhsul/UX təklifləri yalnız `@coordinator` və `@product-architect` təsdiqi ilə Faza 2-də icra olunmalıdır.)*

---

## 6. İki Nəfərlik Komanda Üçün Realist Go-To-Market (GTM) Strategiyası

2 nəfərlik komanda (Founder + Finance) üçün soyuq zəng mərkəzi və ya geniş ödənişli reklam kampaniyası real deyil. Strategiya **"Az sayda, yüksək keyfiyyətli əl ilə kurasiya + Satıcı-gətirən trafik (Merchant-powered distribution)"** prinsipinə əsaslanır.

### İş Bölgüsü (2 Nəfərlik Tutum Çərçivəsi)
- **Founder (həftədə ~8–10 saat GTM):** Hədəf butik siyahısının təsdiqi, `admin/Invites.tsx` üzərindən dəvət tokenlərinin yaradılması, ilk əlaqə/təqdimat (DM/WhatsApp), ilk 5–10 mağaza üçün şəxsi "white-glove" aktivasiya dəstəyi, məhsul/UX maneələrinin aradan qaldırılması.
- **Finance (həftədə ~5–7 saat GTM/Ops):** Potensial mağaza bazasının (Google Sheets/Excel) yenilənməsi, izləmə statuslarının (Lead -> Invited -> Registered -> Active) qeydiyyatı, mağazaların ilkin Excel kataloqunun hazırlanmasına kömək (şablon uyğunlaşdırma), xərc/büdcə uçotu və həftəlik KPI hesabatının toplanması.

### Mərhələli Rollout Planı

#### Mərhələ A: Təklif Bazası və Pilot Butiklər (Həftə 1–4)
- **Məqsəd:** "Toyuq-yumurta" problemini həll etmək — alıcı gətirməzdən əvvəl kataloqu doldurmaq.
- **Hədəf (Fərziyyə):** Bakı mərkəzli 10–15 seçilmiş qadın/kişi/uniseks butiki dəvət etmək, ən azı **8–10 aktiv mağaza** və cəmi **150–250+ dərc olunmuş (`PUBLISHED`) məhsul** əldə etmək.
- **Taktika:**
  1. Instagram-da aktiv, qiyməti şəffaf və foto keyfiyyəti yaxşı olan 30 butikdən ibarət "Pilot Siyahısı" hazırlamaq.
  2. Şəxsi dəvət (Founder tərəfindən WhatsApp/Instagram DM) + **"Təsisçi Tərəfdaş (Founding Partner)"** təklifi: ilk 3–6 ay tam pulsuz vitrin, komissiyasız WhatsApp yönləndirməsi və **ilk 15 məhsulun Excel-lə yüklənməsində komanda dəstəyi**.
  3. Satıcılara hazır vitrin linkini (`azcloth.store/store/<slug>`) Instagram bio-suna və "Kataloq / Qiymətlər" Story Highlight-ına əlavə etməyi tövsiyə etmək — bununla **satıcının öz auditoriyası** AzCloth-a ilk pulsuz alıcı trafikini gətirir.

#### Mərhələ B: Tələbin İşə Salınması və Organik Böyümə (Həftə 5–12)
- **Məqsəd:** Platforma daxili kəşf və kross-mağaza trafikini artırmaq.
- **Hədəf (Fərziyyə):** 20–30 aktiv mağaza, 500+ dərc olunmuş məhsul, ölçülə bilən həftəlik WhatsApp klikləri.
- **Taktika:**
  1. **Kurasiya Olunmuş Instagram / Reels (Agent 6 ilə sinxron):** Həftəlik "Bakıda bu həftənin seçilmiş yerli butikləri", "100 AZN-ə qədər yerli kombinlər" kimi kolleksiya videoları — hər postda alıcıları konkret `azcloth.store` filtrinə və ya mağaza səhifəsinə yönəltmək.
  2. **Texniki SEO & Kateqoriya Trafiki (Agent 7 ilə sinxron):** "Bakıda geyim mağazaları", "qadın ziyafət geyimləri Bakı" kimi yüksək niyyətli yerli axtarışlarda görünmək (SPA indekslənmə blokları aradan qaldırıldıqdan sonra).
  3. **Məhsul İçi Sürtünmənin Azaldılması (Founder qərarı ilə Faza 2):** Qonaq alıcılar üçün məhsul səhifəsində birbaşa WhatsApp düyməsi aktiv edildikdən sonra konversiyanı ölçmək və kiçik büdcəli Instagram Reels test reklamı başlatmaq (yalnız Founder təsdiqi ilə).

#### Mərhələ C: Saxlama və Monetizasiya Validasiyası (Ay 4–6)
- **Məqsəd:** Satıcılara ölçülə bilən dəyər (`total_views` + `total_whatsapp_clicks`) göstərərək ödənişli planlara hazırlıq.
- **Taktika:** Hər 2 həftədən bir aktiv mağazalara qısa WhatsApp performans hesabatı göndərmək; yalnız satıcılar müntəzəm WhatsApp sorğusu aldıqdan sonra monetizasiya sınağına keçmək.

---

## 7. Monetizasiya və Qiymətləndirmə Seçimləri (Founder Qərarı Üçün)

> **Vacib Qeyd:** `About.tsx` səhifəsində AzCloth *"Biz satışdan heç bir faiz və ya komissiya götürmürük"* prinsipini elan edir. Hazırda **aktiv ödənişli tarif yoxdur və faktiki gəlir 0 AZN kimi qəbul edilir.** Aşağıdakı seçimlər Founder qərarı üçün təqdim olunur; təsdiq olmadan heç bir qiymət dəyişikliyi və ya elanı edilməyəcək.

| Model Seçimi | Təsvir | Təklif Olunan İndikativ Aralıq *(Fərziyyə)* | Üstünlüklər | Risklər / Çətinliklər |
| :--- | :--- | :--- | :--- | :--- |
| **Seçim 1: Təsisçi Pulsuz Mərhələ + Ödənişli Önə Çıxarma (Freemium + Boost)** | Əsas mağaza vitrini və kataloq pulsuz qalır; satıcılar ana səhifədə / axtarışda "Seçilmiş Mağaza" və ya "Önə Çıxan Məhsul" yerləri üçün ödəyir | **15 – 40 AZN / həftə** və ya **30 – 80 AZN / ay** boost paketi *(Fərziyyə)* | Satıcı qəbulunda 0 maneə; Tap.az VIP modelinə bənzər tanış məntiq; komissiyasız vədə tam uyğun | Platformada kifayət qədər alıcı trafiki yaranmadan boost satmaq çətindir |
| **Seçim 2: Sabit Aylıq Vitrin Abunəliyi (SaaS Tipli)** | Pulsuz sınaq (məs. 3 ay) sonrası aylıq sabit vitrin abunəliyi (Pro/Business tier — daha çox məhsul limiti, analitika, xüsusi dəstək) | **29 – 59 AZN / ay** *(Fərziyyə — Umico-nun 13–17% komissiyasından və Tap.az Platinum-un 1800 AZN-lik paketindən qat-qat ucuz)* | Proqnozlaşdırılan təkrarlanan gəlir (MRR); Finance üçün sadə uçot | Aşağı trafikli aylarda mağazaların abunəliyi dayandırması (churn) riski |
| **Seçim 3: Qurulum və Kataloq Xidməti (Done-For-You Onboarding)** | Mağaza qeydiyyatı pulsuz, lakin Excel hazırlanması / 50+ məhsulun sistemə yüklənməsi üçün birdəfəlik xidmət haqqı | **49 – 99 AZN** birdəfəlik *(Fərziyyə)* | İlk gündən nağd pul axını yarada bilər; aktivasiyanı sürətləndirir | 2 nəfərlik komandanın vaxtını əl işinə bağlayır (miqyaslanması məhduddur) |
| **Seçim 4: Hibrid Model (Tövsiyə Olunan Yol)** | **Ay 1–3:** Təsisçi Tərəfdaşlar üçün 100% Pulsuz (trafik və WhatsApp kliklərini sübut etmək üçün). **Ay 4+:** Pulsuz əsas vitrin + Seçilmiş Mağaza/Məhsul Boostları və ya 29–49 AZN Pro Plan (Founder təsdiqi ilə) | İlk 3 ay **0 AZN**; sonrakı qiymət pilot ROI-ya görə Founder tərəfindən müəyyən edilir | Soyuq bazarda etibar və təklif (supply) yığmaq üçün ən real yanaşma; sıfır komissiya vədini pozmur | İlk 3 ayda gəlir gətirmir; infrastruktur xərcləri Founder tərəfindən qarşılanmalıdır |

---

## 8. Marketinq Büdcəsi Təklifi (Xərclər vs. Faktiki Gəlir vs. Potensial Gəlir)

> **Maliyyə Dürüstlüyü Bəyanatı:**  
> - **Faktiki Gəlir (Actual Revenue):** **0 AZN** (Təsdiqlənmiş monetizasiya yoxdur; heç bir satış və ya abunə gəliri fərz edilmir).  
> - **İnfrastruktur Xərcləri:** Vercel, Render, Supabase, Resend, domen (`azcloth.store`), potensial Cloudinary/Render disk xərclərinin hazırkı faktiki aylıq məbləği **Founder/Finance tərəfindən təsdiqlənməlidir** (repo içində ödəniş qəbzləri yoxdur).  
> - Aşağıdakı bütün marketinq xərcləri **təklif olunan sınaq büdcəsidir** və **Founder təsdiqi olmadan xərclənməyəcək**.

### 8.1. Büdcə Variantları (Aylıq Marketinq Xərci — Founder Seçimi Üçün)

#### Variant A: Sıfır Ödənişli Reklam (Bootstrap — 0–30 AZN / ay)
- **Xərclər (Expenses):**
  - Ödənişli Meta/TikTok reklamı: **0 AZN**
  - Dizayn/kreativ alətləri (Canva pulsuz plan və ya mövcud alətlər): **0 AZN**
  - Domen/alət əlavələri (əgər tələb olunarsa, məs. telefon/SIM WhatsApp Business üçün): **0 – 30 AZN / ay** *(Fərziyyə)*
- **Mexanizm:** 100% əl ilə satıcı dəvəti + satıcıların öz Instagram bio-larından gələn trafik + orqanik Reels + SEO.

#### Variant B: Yoxlama Büdcəsi (Pilot Demand Test — 120–200 AZN / ay, Faza 2 UX düzəlişlərindən SONRA)
- **Xərclər (Expenses):**
  - **Meta (Instagram) Test Reklamları (alıcı trafiki):** **100 – 150 AZN / ay** — yalnız platformada ən azı 10 aktiv mağaza və 150+ məhsul olduqdan və `ProductDetail` birbaşa WhatsApp düyməsi işlədikdən sonra.
  - **Mikro-kreator / stilist barter və ya kiçik kontent testi:** **20 – 50 AZN / ay** *(məs. yerli mikro-kreatorlara ödənişsiz vitrin tanıtımı qarşılığında kolleksiya videosu; nağd ödəniş yalnız Founder təsdiqi ilə)*.
- **Qoruyucu Qayda:** Klik başına xərc (CPC) və WhatsApp klik başına xərc ölçülmədən büdcə artırılmır.

### 8.2. Gəlir Ayrımı (90 Günlük Ssenarilər — Yalnız Fərziyyə)

| Ssenari | Marketinq Xərci (3 Ay) | Faktiki Gəlir (Hazırda) | Potensial Gəlir (Ay 4–6 Üçün İllüstrativ Model — *FƏRZİYYƏ*) | Şərt / Qeyd |
| :--- | :--- | :--- | :--- | :--- |
| **Konservativ** (Bootstrap) | 0 – 90 AZN | **0 AZN** | **0 AZN** (Ay 1–3 tam pulsuz pilot) | Məqsəd gəlir deyil, 10+ aktiv mağaza və sübut olunmuş WhatsApp klikləridir |
| **Baza** (Pilot Reklam + Hibrid Ay 4+) | 360 – 600 AZN | **0 AZN** | **150 – 300 AZN / ay** *(Fərziyyə: 25 aktiv mağazadan 5–10-nun 30 AZN-lik Boost/Pro plan alması)* | Yalnız əvvəlki 3 ayda mağazalara stabil WhatsApp sorğusu verildiyi halda mümkündür |
| **Optimist** (Yüksək Aktivasiya) | 600 – 1,000 AZN | **0 AZN** | **500 – 900 AZN / ay** *(Fərziyyə: 50 aktiv mağazadan 15–20-sinin 35–45 AZN paket istifadəsi)* | Faza 2 UX/SEO bloklarının tam həlli və güclü təkrarlanan alıcı trafiki tələb edir |

---

## 9. Ölçülə Bilən KPI-lar və Lead İzləmə Prosesi

### 9.1. Əsas Marketplace KPI-ları
Mövcud texniki imkanlar (`SellerStatisticsView`, `AdminDashboardView`, `Product.views_count`, `Product.whatsapp_clicks`) ilə ölçülə bilən və ya əlavə sadə analitika (GA4/Plausible + Google Sheets) tələb edən göstəricilər:

| Kateqoriya | KPI | Ölçmə Mənbəyi | Hədəf (İlk 90 Gün — *Fərziyyə*) |
| :--- | :--- | :--- | :--- |
| **Təklif (Supply)** | İxtisaslaşmış Satıcı Lead-ləri (Qualified Leads) | Finance Lead Cədvəli | 60–80 mağaza (həftədə ~5–7) |
| **Təklif (Supply)** | Yaradılmış Dəvətlər (`INVITED`) | `StoreInvitation` / Admin Panel | 35–50 dəvət |
| **Təklif (Supply)** | Qeydiyyatdan Keçmiş və Aktiv Mağazalar (`ACTIVE`) | `AdminDashboardView` | 15–25 aktiv mağaza (≥40% dəvət->aktivasiya) |
| **Aktivasiya** | **Aktivləşmiş Mağaza** (≥10 `PUBLISHED` şəkilli məhsul + loqo + WhatsApp) | Admin Panel + əl yoxlaması | 12–20 tam kataloqlu mağaza |
| **Kataloq** | Dərc Edilmiş Məhsul Sayı (`PUBLISHED`) | `Product.objects.filter(status='PUBLISHED')` | 250–500+ məhsul |
| **Tələb (Demand)** | Məhsul Baxışları (`views_count`) | `ProductDetail` `track_view` | Mağaza başına aylıq ≥100+ baxış |
| **Konversiya** | **WhatsApp Klikləri (`whatsapp_clicks`)** | `track_whatsapp` *(Faza 2-də `ProductDetail` və `StoreFront`-a da əlavə edilməlidir)* | Bütün aktiv mağazalarda aylıq ≥150–300 klik |
| **Tələb (Demand)** | Qayıdan Ziyarətçilər (Returning Visitors) | Veb Analitika (GA4 / Vercel Analytics — *hazırda quraşdırılması yoxlanılmalıdır*) | ≥15–20% |
| **Saxlama (Retention)** | 30-Günlük Satıcı Saxlanması (30-Day Seller Retention) | Statusu `ACTIVE` qalan və kataloqunu yeniləyən mağazalar | ≥80% |
| **Maliyyə** | Satıcı Qazanma Xərci (CAC) & Faktiki Gəlir | Finance Uçot Cədvəli | Pilot mərhələdə CAC ≤ 15 AZN; Faktiki Gəlir: 0 AZN (pilot sonrası ölçüləcək) |

### 9.2. İki Nəfərlik Lead İzləmə Prosesi (CRM olmadan Sadə Cədvəl Sistemi)
Founder və Finance üçün ağır CRM yerinə tək paylaşılan **Google Sheets / Excel Lead Tracker** istifadə olunur:
- **Sütunlar:** `Mağaza Adı` | `Instagram URL` | `WhatsApp` | `Seqment (Qadın/Kişi/Uniseks)` | `Bakı Ünvanı` | `Məsul (Founder/Finance)` | `Mərhələ` (`Lead -> Contacted -> Invited -> Registered -> Activated (10+ məhsul) -> Churned`) | `Dəvət Tarixi` | `Son Əlaqə` | `Dərc Edilmiş Məhsul Sayı` | `Qeydlər`.
- **Həftəlik Ritm (Cümə günü, 30 dəq sinxronizasiya):**
  1. Finance həftəlik lead cədvəlini və `AdminDashboardView` statistikalarını üzləşdirir.
  2. Founder 48+ saatdır qeydiyyatdan keçib `0` dərc olunmuş məhsulu olan mağazalar üçün təqib (follow-up) qərarı verir.
  3. Faktiki xərclər (varsa) və məhsul KPI-ları aylıq qeydə alınır.


---

## 10. 1-Səhifəlik Founder Qərar Xülasəsi (1-Page Founder Decision Brief)

> **Məqsəd:** Founder və Finance-in icraata başlamazdan əvvəl tək baxışda təsdiqləməli olduğu qiymətləndirmə, büdcə və maliyyə izləmə qərarları. **Heç bir ödənişli plan və ya xərc Founder təsdiqi olmadan aktivləşdirilmir.**

### 10.1. Qiymətləndirmə Seçimləri (Founder Seçimi Tələb Olunur)
| Seçim | Quruluş | Təklif Olunan Məbləğ *(Fərziyyə)* | Nə Vaxt Seçilməli? | Founder Qərarı |
| :--- | :--- | :--- | :--- | :--- |
| **A. Hibrid Pilot (Tövsiyə Edilir)** | Ay 1–3 **0 AZN** (Təsisçi Tərəfdaş); Ay 4+ pulsuz əsas vitrin + Seçilmiş/Boost və ya Pro plan | Ay 1–3: **0 AZN**; Ay 4+: **29–49 AZN/ay** və ya **15–40 AZN/həftə** boost | Təklif (supply) və WhatsApp kliklərini sübut edib sonra monetizasiyaya keçmək üçün | `[ ] Təsdiq` |
| **B. Sabit Aylıq SaaS** | 14–30 gün pulsuz sınaq, sonra sabit aylıq vitrin abunəliyi | **29–59 AZN / ay** | İlk aydan təkrarlanan gəlir (MRR) test etmək istəyirsinizsə | `[ ] Təsdiq` |
| **C. Freemium + Yalnız Boost** | Vitrin daimi pulsuz, yalnız ana səhifə / axtarış önə çıxarmaları ödənişli | **15–40 AZN / həftə** | Maksimum mağaza sayı yığıb trafiki monetizasiya etmək üçün | `[ ] Təsdiq` |
| **D. Qurulum (Onboarding) Haqqı** | Vitrin pulsuz, lakin komandanın kataloq yükləməsi ödənişli | **49–99 AZN** birdəfəlik | Yalnız 50+ SKU-lu mağazalar üçün əl əməyi haqqı lazımdırsa | `[ ] Təsdiq` |

### 10.2. Pilot Büdcə Qapıları (Budget Gates — İcazəsiz Xərc Yoxdur)
| Qapı (Gate) | Büdcə Səviyyəsi | Açılma Şərti (Exit / Entry Criteria) | Maksimum Aylıq Limit |
| :--- | :--- | :--- | :--- |
| **Gate 0 (Hazırda)** | **0 AZN** (Faza 2 düzəlişlərinə qədər) | Kod düzəlişləri (`ProductDetail` birbaşa WhatsApp, Cloudinary təsdiqi, `Footer` linki) tamamlanana qədər ödənişli reklam **dayandırılır** | **0 AZN** |
| **Gate 1 (Bootstrap)** | **0 – 30 AZN / ay** | Faza 2 QA keçib, ilk **10 aktiv mağaza** və **150+ `PUBLISHED` məhsul** yığıldıqdan sonra orqanik IG + satıcı bio trafikinin ölçülməsi | **30 AZN / ay** |
| **Gate 2 (Pilot Reklam Testi)** | **120 – 200 AZN / ay** *(Founder yazılı təsdiqi ilə)* | Gate 1 aktivdir + son 14 gündə orqanik WhatsApp klikləri işləyir; Meta Reels testi yalnız **100–150 AZN** limitlə 14 gün yoxlanılır | **200 AZN / ay** |
| **Stop-Loss Qaydası** | Avtomatik dayandırma | 14 günlük reklam testində kliklər satıcı WhatsApp sorğusuna çevrilmirsə və ya tekniki problem varsa kampaniya dərhal dayandırılır | — |

### 10.3. Xərc vs. Faktiki Gəlir vs. Potensial Gəlir İzləmə Şablonu (Finance Üçün)
*Bu cədvəl hər ayın sonunda Finance tərəfindən faktiki rəqəmlərlə doldurulur. Hazırda **Faktiki Gəlir = 0 AZN**-dir; potensial gəlir yalnız fərziyyə sütununda ayrıca izlənilir.*

| Ay | İnfrastruktur Xərci *(Faktiki — Vercel/Render/Supabase/Resend/Domen)* | Marketinq Xərci *(Faktiki — Meta Ads/Alətlər)* | Cəmi Faktiki Xərc (AZN) | **Faktiki Gəlir (Actual Revenue — AZN)** | Xalis Faktiki Nəticə (Gəlir − Xərc) | Potensial Gəlir *(Yalnız Fərziyyə — Pipeline/Aktiv Mağaza × Plan)* | Qeydlər / Founder Təsdiqi |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Ay 1 (Pilot)** | `[Finance doldurur]` | `0.00` | `[Cəm]` | **`0.00`** | `-[Xərc]` | `0.00` *(Pulsuz pilot)* | Faza 2 + İlk 10 mağaza |
| **Ay 2 (Pilot)** | `[Finance doldurur]` | `[0–200]` | `[Cəm]` | **`0.00`** | `-[Xərc]` | `0.00` *(Pulsuz pilot)* | Trafik + WhatsApp klik testi |
| **Ay 3 (Pilot)** | `[Finance doldurur]` | `[0–200]` | `[Cəm]` | **`0.00`** | `-[Xərc]` | `[İllüstrativ: 150–300]` | Monetizasiya hazırlıq sorğusu |
| **Ay 4 (Test)** | `[Finance doldurur]` | `[Təsdiqli limit]` | `[Cəm]` | `[Yalnız faktiki ödəniş]` | `[Faktiki]` | `[Fərziyyə]` | İlk ödənişli plan / boost sınağı |

### 10.4. Founder-dan Tələb Olunan 4 Təsdiq (Başlanğıc Üçün)
1. **Qiymətləndirmə modeli:** Seçim A (`Ay 1–3 0 AZN + Ay 4+ Hibrid`) təsdiqlənirmi?
2. **Büdcə qapısı:** Gate 0 (`0 AZN` Faza 2 bitənə qədər) -> Gate 1 (`0–30 AZN/ay`) -> Gate 2 (`120–200 AZN/ay` şərtli) təsdiqlənirmi?
3. **Mövcud infrastruktur xərcləri:** Finance üçün aylıq faktiki server/domen/alət xərci məbləği nə qədərdir?
4. **Brend mövqeyi və IG adı:** Kurasiyalı butik mövqeyi (və `AZCloth Factory` ilə qarışmamaq üçün rəsmi `@azcloth.store` IG hesabı) təsdiqlənirmi?
