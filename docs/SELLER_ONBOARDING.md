# AzCloth — Kurasiya Olunmuş Satıcı Qəbulu və Aktivasiya SOP (`INVITED -> ACTIVE`)

> **Hazırlayan:** Agent 5 — Business & Marketplace Growth Strategist (`business-marketing`)  
> **Faza:** Faza 1 (Əməliyyat Sənədləşməsi — Founder təsdiqi olmadan xarici mesaj göndərilmir)  
> **Komanda Modeli:** 2 nəfərlik komanda (**Founder** + **Finance**). Xüsusi satış meneceri yoxdur.  
> **Biznes Sərhədi:** Yalnız kurasiya olunmuş **`INVITED -> ACTIVE`** dəvət modeli. Özünəxidmət (self-service) mağaza qeydiyyatı yoxdur.
>
> **Qeyd (2026-12-04, [DEC-P01](DECISION_LOG.md)):** Dəvət linki ilə mağaza yaratma gələcək fazada dayandırılacaq. Yeni axın hələ təsdiqlənməyib, ona görə bu SOP **hazırda dəyişmədən qüvvədədir**. Mağaza yaradılması və aktivləşdirilməsi admin nəzarətində qalır. Təsir xəritəsi: [product/INVITATION_ONBOARDING_RETIREMENT.md](product/INVITATION_ONBOARDING_RETIREMENT.md).

---

## 1. İxtisaslaşdırma Kriteriyaları (Qualification Scorecard)

AzCloth kurasiyalı vitrin imicini qorumaq üçün hər dəvət ediləcək mağaza ən azı aşağıdakı **5 tələbə** cavab verməlidir (`SellerTerms.tsx` qaydalarına uyğun):

| № | Kriteriya | Yoxlama Qaydası (Təsdiqlənmiş Tələb) | Rədd Səbəbi |
| :--- | :--- | :--- | :--- |
| 1 | **Aktiv Geyim/Aksessuar Kataloqu** | Ən azı **10–15 müxtəlif geyim/ayaqqabı/aksessuar məhsulu** mövcuddur | İkinci əl fərdi satışlar, qeyri-geyim məhsullar |
| 2 | **Orijinallıq və Şəffaflıq** | Saxta/replik məhsulları "orijinal brend" kimi satmır (`SellerTerms.tsx` maddə 2) | Açıq replik/fırıldaq şübhəsi |
| 3 | **Foto Keyfiyyəti** | Məhsulların təmiz, oxunaqlı real və ya brend şəkilləri var | Bulanlıq, su nişanlı və ya başqa mağazalardan oğurlanmış şəkillər |
| 4 | **Aktiv WhatsApp Cavabdehliyi** | Müştərilər üçün işlək WhatsApp nömrəsi (`+994...`) var və gün ərzində cavab verir | Cavabsız nömrə, yalnız şəxsi profil |
| 5 | **Şəffaf AZN Qiymət** | Satıcı məhsul qiymətlərini açıq `₼` ilə göstərməyə razıdır | "Qiymət yalnız DM-də" yanaşmasında israr |

---

## 2. İki Nəfərlik Outreach və Kurasiya İş Axını (2-Person Workflow)

Həftəlik realist tutum: **10–15 seçilmiş mağaza tədqiqi → 5–8 ilkin əlaqə → 3–5 dəvət (`INVITED`) → 2–4 tam aktivasiya (`ACTIVE`)**.

| Mərhələ | Məsul Şəxs | Əməliyyat Addımı | Alət / Sistem |
| :--- | :--- | :--- | :--- |
| **1. Kəşf və Siyahılama** | Finance (həftədə 2 saat) | Bakıda Instagram/TikTok üzərindən 10–15 potensial butik tapır, yuxarıdakı 5 kriteriya üzrə yoxlayır və Lead Cədvəlinə yazır | Lead Cədvəli (Google Sheets / Excel) |
| **2. Təsdiq və Dəvət Tokeni** | Founder (həftədə 1 saat) | Siyahıdakı uyğun mağazaları təsdiqləyir və `/admin/invites` (`admin/Invites.tsx` / `admin/Dashboard.tsx`) səhifəsində mağaza adı ilə dəvət yaradır → `Store.STATUS_INVITED` + unikal token | `api/admin_views.py` (`StoreInvitationView`) |
| **3. İlkin Təmas (Outreach)** | Founder (həftədə 2 saat) | *(Yalnız Founder təsdiqlədikdən sonra)* Şəxsi Instagram DM və ya WhatsApp ilə ilk təmas mesajını göndərir; maraqlanan mağazaya qeydiyyat linkini (`https://www.azcloth.store/store-register?token=...`) ötürür | Instagram DM / WhatsApp |
| **4. Qeydiyyat və OTP Təsdiqi** | Satıcı (Founder dəstəyi ilə) | Satıcı linkə daxil olur (`StoreRegister.tsx`), istifadəçi adı, şifrə, e-poçt, şablon (`modern`/`minimal`/`boutique`/`classic`), WhatsApp və Instagram daxil edir → Resend üzərindən 6 rəqəmli e-poçt OTP kodunu təsdiqləyir (`VerifyEmailView`). Mağaza `STATUS_ACTIVE` olur | `StoreRegister.tsx`, `api/auth_views.py` |
| **5. Vitrin və Kataloq Aktivasiyası** | Satıcı + Finance (dəstək) | Satıcı `seller/Settings.tsx`-də loqo, qapaq şəkli, təsvir yükləyir; `NewProduct.tsx` və ya Excel `bulk_import` ilə məhsulları əlavə edir və **şəkil + `PUBLISHED` statusu** əlavə edir | `seller/Dashboard.tsx`, `EditProduct.tsx`, `Settings.tsx` |
| **6. Keyfiyyət Yoxlaması (QA)** | Finance / Founder | `/store/<slug>` vitrini açıb yoxlayır: loqo/cover düzgün görünürmü, WhatsApp linki açılırmı, ən azı **10 `PUBLISHED` məhsul** şəkli ilə görünürdürmü | Canlı vitrin (`/store/<slug>`) |

---

## 3. Ucdan-Uca Texniki Axın və Xüsusi Diqqət Nöqtələri (`INVITED -> ACTIVE`)

Kod bazasından (`api/auth_views.py`, `StoreRegister.tsx`, `seller/Settings.tsx`, `api/seller_views.py`) təsdiqlənmiş faktiki sistem davranışı:

1. **Token Yoxlaması:** `/store-register?token=<token>` səhifəsi açıldıqda frontend `GET /api/auth/store-token-verify/?token=...` çağırır. Token `is_revoked=False` və `store.status == 'INVITED'` olduqda forma açılır.
2. **E-poçt OTP Riski (Vacib):** `StoreRegisterView` (`api/auth_views.py` sətr 466–486) qeydiyyat forması göndərildikdə 6 rəqəmli OTP kodunu **e-poçta** (Resend) göndərir. Satıcıya **işlək və çıxışı olan e-poçt** daxil etməyi və **Spam/Promotions** qovluğunu da yoxlamağı öncədən xəbərdar edin. (Kod 10 dəqiqə etibarlıdır; 60 saniyə yenidən göndərmə limiti var).
3. **Avtomatik Aktiv Status vs. Boş Vitrin Riski:** OTP təsdiqləndiyi anda mağaza texniki olaraq `ACTIVE` olur (`Stores.tsx`-də görünür), hətta hələ **0 məhsulu və loqosu olmasa belə**.  
   - *Əməliyyat qaydası:* Satıcı qeydiyyatı bitirdiyi gün ən azı **loqo + qapaq şəkli + ilk 5–10 məhsul** yüklənməlidir ki, alıcılar `Stores.tsx`-də boş mağaza görməsin.
4. **Dəstək E-poçtu/WhatsApp:** `StoreRegister.tsx` (sətr 263) link işləmədikdə [AzCloth WhatsApp nömrəsi - hələ təyin edilməyib] (`siteConfig.whatsapp.number`) üzərindən WhatsApp-a yönləndirir.

---

## 4. Azərbaycanca Outreach Şablonları (Founder Təsdiqi Üçün Hazır Mətnlər)

> **Qayda:** Şablonlarda heç bir uydurma istifadəçi sayı, saxta tərəfdaş adı və ya şişirdilmiş satış vədi **yoxdur**. Bütün mesajlar Founder təsdiqindən sonra göndərilməlidir.

### Şablon 1: İlk Təmas — Instagram DM (Qısa, Dəyər Fokuslu)
> Salam, [Mağaza Adı] komandası! 👋  
> Sizin səhifənizdəki [konkret kolleksiya / geyim növü — məs. "qış paltoları və günlük kombinlər"] diqqətimizi çəkdi.  
>  
> Biz Bakıda və Azərbaycanda yerli geyim butiklərini bir araya gətirən **AzCloth** (`azcloth.store`) kataloq platformasını inkişaf etdiririk. Modelimiz çox sadədir:  
> - Satışdan **heç bir komissiya və ya faiz götürmürük**  
> - Alıcılar məhsullarınızı ölçü və qiymətə görə rahat tapıb **birbaşa sizin WhatsApp nömrənizə** yazır  
> - Mağazanız üçün hazır dizaynlı xüsusi vitrin səhifəsi (`azcloth.store/store/...`) yaradılır  
>  
> Hazırda seçilmiş yerli butikləri **dəvət əsasında və ödənişsiz** olaraq platformaya əlavə edirik. Maraqlı olarsa, 2 dəqiqəlik qısa nümunə linki və şəxsi dəvətinizi WhatsApp-dan göndərə bilərəm. Uyğundurmu?

### Şablon 2: İlk Təmas — WhatsApp Mesajı (Birbaşa Biznes Nömrəsinə)
> Salam! Mən AzCloth (`azcloth.store`) platformasından [Ad — məs. Founder adı].  
>  
> [Mağaza Adı]-nın geyim kolleksiyasını Instagram-da izlədik və mağazanızı AzCloth-dakı seçilmiş yerli butiklər siyahısına dəvət etmək istərdik.  
>  
> **AzCloth nə edir?**  
> • Mağazanız üçün ayrıca onlayn kataloq səhifəsi (4 fərqli dizayn şablonu ilə)  
> • Bütün müştəri sorğuları vasitəçisiz, birbaşa sizin WhatsApp-ınıza gəlir  
> • Satış komissiyası yoxdur (0%), ödəniş və çatdırılma tam sizin nəzarətinizdə qalır  
>  
> Pilot mərhələdə qoşulma ödənişsizdir və ilk məhsulların Excel ilə yüklənməsində sizə kömək edirik. Razısınızsa, sizə özəl qeydiyyat linki hazırlayım?

### Şablon 3: Dəvət Linkinin Göndərilməsi (Dəvət Yaradıldıqdan Sonra)
> Əla, **[Mağaza Adı]** üçün şəxsi dəvət linkiniz hazırdır:  
> 🔗 [Dəvət Linki: `https://www.azcloth.store/store-register?token=...`]  
>  
> **Qeydiyyat 3 addımda tamamlanır (~3 dəqiqə):**  
> 1. Linkə daxil olub istifadəçi adı, şifrə, işlək e-poçt ünvanı, WhatsApp nömrənizi və mağaza dizaynını seçin.  
> 2. E-poçtunuza gələn 6 rəqəmli təsdiq kodunu (OTP) daxil edin *(bəzən Spam qovluğuna düşə bilər)*.  
> 3. Açılan Satıcı Panelində **Tənzimləmələr** bölməsinə keçib mağaza loqosunu, qapaq şəklini və qısa açıqlamanı əlavə edin.  
>  
> İlk məhsulları tək-tək və ya Excel faylı ilə yükləməkdə çətinlik olarsa, elə buradan yazın — dərhal kömək edək.

### Şablon 4: 48 Saatlıq Aktivasiya Xatırlatması (Qeydiyyatdan Keçib, lakin `0` Dərc Edilmiş Məhsul Varsa)
> Salam, [Mağaza Adı]! Qeydiyyatınız uğurla tamamlanıb, təşəkkür edirik.  
>  
> Hazırda vitrininizdə alıcıların görəcəyi **dərc olunmuş (`Dərc edilib`)** məhsul yoxdur. Unutmayın ki, Excel və ya yeni məhsul əlavə edərkən məhsullar ilkin olaraq **"Qaralama" (Draft)** kimi saxlanılır — alıcıların görməsi üçün şəkil əlavə edib statusu **"Dərc edilib"** etmək lazımdır.  
>  
> İstəsəniz, bizə 10 məhsulun adını, qiymətini, ölçülərini və şəkillərini göndərin — Excel şablonunu hazırlayaq və ilk aktivasiyanı birlikdə tamamlayaq.

### Şablon 5: 14-Günlük Saxlama və Trafik Yoxlaması (Aktiv Mağazalar Üçün)
> Salam, [Mağaza Adı]! Mağazanız 2 həftədir AzCloth-da aktivdir.  
>  
> Satıcı Panelindəki **Statistika** bölməsindən məhsullarınızın ümumi baxış sayını və WhatsApp kliklərini izləyə bilərsiniz. Daha çox alıcı cəlb etmək üçün kiçik tövsiyə:  
> 1. Mağaza linkinizi (`azcloth.store/store/[slug]`) Instagram bio-nuza və ya "Kataloq" Story Highlight-a əlavə edin (Satıcı Panelində **"Paylaş"** düyməsi ilə linki dərhal kopyalaya bilərsiniz).  
> 2. Yeni gələn 5–10 məhsulu əlavə edəndə hər məhsulda ən azı 2–3 aydın şəkil və mövcud ölçüləri qeyd edin.  
>  
> Paneldə çətinlik və ya təklifiniz varsa, məmnuniyyətlə dinləyərik!

---

## 5. Toplu Excel Yükləmə (`bulk_import`) və Kataloq Aktivasiya Yoxlama Siyahısı

Bu bölmə birbaşa `api/seller_views.py` (sətr 121–205), `seller/Dashboard.tsx` (sətr 182–260) və `seller/EditProduct.tsx` kodunun real məhdudiyyətlərinə əsaslanır. **Səhv yükləmənin qarşısını almaq üçün satıcılara bu qaydalar əvvəlcədən verilməlidir.**

### 5.1. Excel (`.xlsx`) Fayl Qaydaları (Təsdiqlənmiş Texniki Tələblər)
- **Fayl formatı:** Yalnız `.xlsx` (`.csv` və ya `.xls` qəbul edilmir).
- **Məcburi sütun başlıqları (İngiliscə, böyük-kiçik hərfə həssas):**
  1. `Name` — Məhsulun adı. *(Vacib: Eyni adda fərqli sətirlər avtomatik olaraq **bir məhsulun fərqli ölçü/rəng variantları** kimi qruplaşdırılır).*
  2. `Category` — Kateqoriya adı (məs. sistemdəki mövcud kateqoriyalar; uyğun gəlməzsə `digər` kateqoriyasına düşür).
  3. `Size` — Ölçü. **KRİTİK MƏHDUDİYYƏT (`api/seller_views.py` sətr 159–162):** Ölçü sütununda **yalnız rəqəm ola bilməz** (məsələn `38`, `40`, `42` yazılarsa sistem 400 xətası verir!). Rəqəmli ölçülər üçün hərf əlavə edilməlidir: məsələn **`EU 38`**, **`EU 42`**, **`38 ölçüsü`** və ya **`S`**, **`M`**, **`L`**, **`XL`**, **`Standart`**.
  4. `Stock` — Anbar sayı (tam rəqəm, məs. `5`).
  5. `Price` — Qiymət AZN ilə (rəqəm/ondalıq, məs. `49.90`).
- **İstəyə bağlı sütunlar:**
  - `Color` — Rəng (məs. `Qara`, `Bej`).
  - `Description` — Məhsul açıqlaması.
- **Şəkil Xəbərdarlığı (`ImageURL` yoxdur):** Kodda `bulk_import` Excel-dən şəkil URL-i yükləmir! Bütün toplu yüklənmiş məhsullar şəkilsiz yaranır.
- **Status Xəbərdarlığı (`DRAFT`):** Həm tək məhsul (`NewProduct.tsx`), həm də Excel `bulk_import` ilə yaradılan məhsullar **`DRAFT` (Qaralama)** statusunda yaranır və alıcılara **görünmür**.

### 5.2. Satıcı Aktivasiya Yoxlama Siyahısı ("Aha Moment" — İlk Dəyər Nöqtəsi)
Onboarding prinsiplərinə əsasən, satıcının real dəyər ("Aha Moment") görməsi üçün minimum aktivasiya yolu (**MPTV — Minimum Path to Value**) aşağıdakı 5 addımdır:

- [ ] **1. Mağaza Profili Tamamlanıb (`seller/Settings.tsx`):** Loqo, qapaq şəkli, 2–3 cümləlik mağaza təsviri, aktiv WhatsApp nömrəsi (`+994...`), Instagram linki və mağaza şablonu seçilib.
- [ ] **2. İlk 10+ Məhsul Yaradılıb:** Tək-tək (`NewProduct.tsx`) və ya Excel (`bulk_import`) ilə yüklənib.
- [ ] **3. Şəkillər Əlavə Edilib (`EditProduct.tsx`):** Hər məhsulda əsas şəkil (5MB-dan kiçik; sistem avtomatik olaraq `.jpg` formatına və max `1200px` enə optimallaşdırır) + mümkün olduqda 1–3 əlavə şəkil yüklənib.
- [ ] **4. Məhsullar Dərc Edilib (`PUBLISHED`):** `EditProduct.tsx`-də status **`Qaralama` (`DRAFT`)**-dan **`Dərc edilib` (`PUBLISHED`)**-ə keçirilib.
- [ ] **5. Canlı Vitrin Yoxlanılıb (`Müştəri gözündən gör`):** Satıcı `Dashboard.tsx`-də **"Müştəri gözündən gör"** düyməsini basaraq mağazasının görünüşünü yoxlayıb və **"Paylaş"** düyməsi ilə linki Instagram bio-suna yerləşdirib.

---

## 6. Satıcı Saxlama (Retention) Playbook-u

İki-tərəfli marketplace-də satıcı yalnız 2 səbəbə görə qalır: **1) real WhatsApp sorğuları görür, 2) kataloqu yeniləmək asandır.**

### 6.1. İlk 30 Günlük Saxlama Ritmi
- **Gün 1 (Qeydiyyat Günü):** WhatsApp-dan qısa təbrik + 5 addımlıq aktivasiya siyahısı. Boş mağaza halında (`0` məhsul) 48 saat ərzində dəstək mesajı (Şablon 4).
- **Gün 7 (İlk Həftə Yoxlaması):** Finance/Founder mağazanı `/stores` siyahısında yoxlayır. Əgər ≥10 məhsul dərc olunubsa, Instagram bio/Story paylaşımı üçün xatırlatma göndərilir.
- **Gün 14 (İlk Statistika Hesabatı):** Şablon 5 ilə `SellerStatisticsView` (`total_views`, `total_whatsapp_clicks`) baxışını satıcıya xatırlatmaq.
- **Gün 30 (Aylıq Dəyər İcmalı):** Mağazanın aylıq performansı üzrə qısa WhatsApp mesajı: neçə məhsul aktivdir, ümumi baxış sayı və WhatsApp klikləri; yeni mövsüm məhsullarını əlavə etmək üçün dəvət.

### 6.2. Sönməkdə Olan / Passiv Mağazalarla İş (Stalled Seller Recovery)
Bir mağaza aşağıdakı hallarda **"Riskli / Passiv"** sayılır:
- Qeydiyyatdan 7 gün sonra `< 5` `PUBLISHED` məhsulu var.
- 30 gün ərzində heç bir yeni məhsul əlavə etməyib və `total_views` aşağıdır.
- Satıcı təsadüfən `Settings.tsx`-də mağazanı `INACTIVE` edib.

**Bərpa Addımları:**
1. WhatsApp-da qısa diaqnoz sualı: *"Kataloqu yeniləməkdə texniki çətinlik varmı (məs. Excel ölçüləri və ya şəkillər)?"*
2. Mağaza `0` WhatsApp kliki alıbsa, **problemi dərhal yoxlayın**:
   - Məhsulların statusu `DRAFT`-da qalmayıbmı?
   - WhatsApp nömrəsi düzgün formatdadır (`994...`)?
   - Qiymət və ölçü məlumatları aydındırmı?
3. Kross-təşviqat: Aktiv və keyfiyyətli kataloqu olan mağazaları AzCloth-un Instagram Reels/Stories kontentinə (Agent 6 ilə sinxron) daxil edərək onlara ilk görünürlüyü vermək.

---

## 7. Məhsul / Onboarding Sürtünməsini Azaltmaq Üçün Faza 2 Təklifləri (`@coordinator` Üçün)

Bu təkliflər kodu dəyişmədən, yalnız strateji tövsiyə kimi Chief Orchestrator və Product Architect-ə təqdim olunur:
1. **`NewProduct.tsx` / `bulk_import` üzrə Status Seçimi:** Şəkillə birlikdə yaradılan tək məhsulların birbaşa `PUBLISHED` kimi yaradılmasını (və ya `NewProduct`-da "Dərhal dərc et" seçimini) aktivləşdirmək; `bulk_import` sonrası satıcını "Şəkil əlavə et və Dərc et" filtri olan siyahıya yönləndirmək.
2. **`bulk_import`-da Rəqəm Ölçüləri (36–46) Dəstəyi:** Ayaqqabı və şalvar satıcıları üçün `Size` sütununda rəqəmlərin bloklanmasını (`api/seller_views.py` sətr 159) aradan qaldırmaq.
3. **Satıcı Panelində İlk-Giriş Aktivasiya Checklist-i (`seller/Dashboard.tsx`):** 0–4 məhsulu olan yeni satıcıya panelin yuxarısında 4 addımlıq irəliləyiş çubuğu (Loqo/WhatsApp -> İlk Məhsul -> Dərc et -> Paylaş) göstərmək.
4. **Dəvətsiz `/store-register` Səhifəsi (`StoreRegister.tsx`):** Token olmadıqda sadəcə "Etibarsız Link" göstərmək əvəzinə, kurasiyalı qəbul izahı + "AzCloth-da Mağaza Açmaq Üçün WhatsApp-la Müraciət Et" CTA-sı göstərmək.
5. **Qonaq Alıcılar Üçün Birbaşa WhatsApp Düyməsi (`ProductDetail.tsx`):** Giriş tələb etmədən məhsul səhifəsində birbaşa `WhatsApp ilə Sifariş Et` (və `track_whatsapp` sayğacı) əlavə etmək — satıcılara gələn WhatsApp kliklərini kəskin artıracaq əsas amildir.


---

## 8. Əməliyyat Hazırlıq Dəsti (Operational Readiness Kit)

### 8.1. Butik Lead İzləmə Cədvəli Şablonu (Boutique Lead Tracker Template)
Google Sheets və ya Excel-də tək vərəq (`AzCloth_Seller_Pipeline`) kimi saxlanılır. Məsul şəxslər: **Finance** (siyahılama və status yeniləmə) və **Founder** (dəvət təsdiqi və ilk əlaqə).

| Lead ID | Mağaza Adı | Instagram URL | WhatsApp Nömrəsi | Kateqoriya / Seqment | Bakı Ünvanı (Varsa) | Kriteriya Balı (0–5) | Məsul | Pipeline Statusu | Dəvət Token Tarixi | Dərc Edilmiş Məhsul (`PUBLISHED`) | Son Əlaqə Tarixi | Növbəti Addım / Qeyd |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `L-001` | `[Nümunə Butik]` | `https://instagram.com/...` | `+99450...` | `Qadın geyim` | `Nizami r.` | `5/5` | `Founder` | `Lead / Contacted / INVITED / ACTIVE / Activated / Stalled` | `YYYY-MM-DD` | `0` | `YYYY-MM-DD` | `10 məhsulluq Excel gözlənilir` |

**Status Tərifləri (Yalnız Dəqiq Mərhələlər):**
- `Lead`: 5 kriteriya üzrə yoxlanılıb, hələ yazılmayıb.
- `Contacted`: İlkin DM/WhatsApp göndərilib, cavab gözlənilir.
- `INVITED`: `admin/Invites.tsx`-də dəvət linki yaradılıb və satıcıya göndərilib (`Store.STATUS_INVITED`).
- `ACTIVE (Boş)`: Satıcı OTP təsdiqləyib (`Store.STATUS_ACTIVE`), amma `<10` `PUBLISHED` məhsul var.
- `Activated`: Loqo + WhatsApp + `>=10` şəkilli `PUBLISHED` məhsul + canlı vitrin QA keçib.
- `Stalled`: Qeydiyyatdan 48+ saat keçib və `0` məhsul var, və ya 30 gün yenilənmə yoxdur.

---

### 8.2. İki Nəfərlik Həftəlik Əməliyyat Yoxlama Siyahısı (2-Person Weekly Operating Checklist)
*Bazar ertəsi – Cümə günləri üçün cəmi ~13–17 saatlıq komanda ritmi (həftədə 5–8 yeni outreach, 2–4 aktivasiya).*

#### Bazar ertəsi — Pipeline & Dəvət Hazırlığı (~2.5 saat)
- [ ] **Finance (1.5 saat):** Instagram/TikTok üzərindən 10–15 yeni Bakı geyim butikini 5 kriteriya ilə yoxla və `Lead` cədvəlinə əlavə et.
- [ ] **Founder (1 saat):** Yeni lead-ləri təsdiqlə; uyğun olan 3–5 mağaza üçün `/admin/invites` (`admin/Invites.tsx`) səhifəsində dəvət yarat və Founder təsdiqli DM/WhatsApp mesajlarını göndər.

#### Çərşənbə — Aktivasiya & Kataloq Dəstəyi (~3 saat)
- [ ] **Founder (1.5 saat):** Cavab verən mağazalara `/store-register?token=...` linkini və qısa qeydiyyat təlimatını göndər; 48 saatdır `0` məhsulu olan `ACTIVE` mağazalara Şablon 4 xatırlatmasını yaz.
- [ ] **Finance (1.5 saat):** Excel göndərən mağazaların `.xlsx` fayllarını texniki qaydalara (`Name, Category, Size, Stock, Price`, formula yoxlanışı) görə yoxla və `EditProduct.tsx`-də şəkil + `PUBLISHED` addımında dəstək ol.

#### Cümə — QA, Statistika & Həftəlik İcmal (~2 saat)
- [ ] **Finance (1 saat):** `AdminDashboardView` rəqəmlərini Lead Tracker ilə üzləşdir; faktiki marketinq/infra xərclərini aylıq maliyyə cədvəlinə qeyd et.
- [ ] **Founder + Finance (30–45 dəq):** Cümə sinxronizasiyası — aktivləşən mağazaların `/store/<slug>` vitrinlərini yoxla, Gün 14/30 statistikası (`SellerStatisticsView`) göndəriləcək mağazaları seç, növbəti həftənin hədəfini təyin et.

---

### 8.3. Faza 2 Sonrası Mağaza QA Yoxlama Siyahısı (Post-Phase-2 Store QA Checklist)
*Bu siyahı Faza 2 mühəndislik düzəlişləri (Batch 1 + Batch 2) tamamlanıb `qa-security` tərəfindən təsdiqləndikdən **sonra** hər yeni mağaza canlıya çıxmazdan əvvəl Finance/Founder tərəfindən yoxlanılır:*

1. **Vitrin və Profil Tamlığı (`StoreFront.tsx`, `Stores.tsx`):**
   - [ ] `/stores` siyahısında mağaza kartı görünür, loqo və qapaq şəkli düzgün yüklənir (qırıq/404 şəkil yoxdur, Cloudinary/media linki açılır).
   - [ ] `/store/<slug>` açıldıqda **yalnız həmin mağazanın** məhsulları göstərilir (`?store=<slug>` filtri ilə kross-mağaza qarışığı yoxdur).
   - [ ] Mağaza açıqlaması, WhatsApp nömrəsi, Instagram linki *(və Faza 2-də əlavə olunarsa fiziki ünvan/telefon/TikTok)* düzgün göstərilir; Instagram linki `https://` formatındadır.
   - [ ] Seçilmiş şablon (`modern`, `minimal`, `boutique`, `classic`) mobil və masaüstü ekranda səliqəli görünür.

2. **Kataloq və Variant Keyfiyyəti (`ProductDetail.tsx`, `ProductCard.tsx`):**
   - [ ] Ən azı **10 `PUBLISHED` məhsul** mövcuddur (`DRAFT` qalıb gizli qalan məhsul yoxdur).
   - [ ] Hər məhsulun əsas şəkli, `AZN` qiyməti (`> 0`), ölçüləri (hərf və ya `36–48` rəqəm ölçüləri) və stoku (`>= 0`) düzgündür.
   - [ ] Müqayisə/paylaşım üçün məhsul URL-i (`/product/<slug>` və ya Faza 2 kanonik yolu) 200 OK açılır və düzgün məhsulu göstərir.

3. **Alıcı WhatsApp Konversiya Testi (Əsas Sınaq):**
   - [ ] **Giriş etməmiş (qonaq) brauzer pəncərəsində** bir məhsulu açıb birbaşa WhatsApp əlaqə düyməsini *(Faza 2-də əlavə olunacaq)* və `StoreFront` WhatsApp düyməsini kliklə: düzgün `https://wa.me/994...` çat pəncərəsi açılırmı?
   - [ ] Səbətdən (`Cart.tsx`) WhatsApp sifariş mesajı məhsul adını, ölçünü, rəngi və məbləği düzgün ötürürmü?
   - [ ] Test klikindən sonra satıcının `Statistika` səhifəsində (`SellerStatisticsView`) `total_views` və `total_whatsapp_clicks` sayğacları artır (və səhifə yenilənmədən təmiz işləyir).

4. **Satıcı Paylaşım və Etibar Yoxlaması:**
   - [ ] Satıcı `Dashboard.tsx`-də **"Paylaş"** düyməsi ilə vitrin linkini alıb Instagram bio/Story-yə yerləşdirib.
   - [ ] Mağazada saxta/replik məhsul, placeholder mətn və ya qadağan olunmuş məzmun yoxdur (`SellerTerms.tsx` uyğunluğu).
