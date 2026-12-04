# AzCloth Social Media & Fashion Content Strategy (`SMM_STRATEGY.md`)

> **Warning (2026-12-04, B7):** the WhatsApp number previously in these templates belonged to a stranger and has been removed. Do not publish any template containing [AzCloth WhatsApp nömrəsi - hələ təyin edilməyib] until the Founder supplies a verified AzCloth number; use info@azcloth.store meanwhile.


**Owner:** Agent 6 — SMM & Fashion Content Strategist (`smm-content`)  
**Phase:** Phase 1 — Brand Audit & Strategy (Read-Only; No Publishing or External Outreach)  
**Platform Focus:** Instagram (Primary), TikTok / Reels cross-post (Secondary), WhatsApp Business Bridge  
**Team Constraint:** 2-person team (**Founder** + **Finance**; vacant outreach/SMM role)  
**Business Model Guardrails:** Discovery + Direct WhatsApp Marketplace (No internal checkout, payments, or delivery); Curated Seller Onboarding (`INVITED -> ACTIVE` only).

---

## 1. Brand & Instagram Audit (Confirmed Facts vs. Assumptions)

### 1.1 Confirmed Repository Facts (Brand Identity, Visuals & Copy)
| Audit Area | Verified Finding (Codebase Evidence) | Impact on Social Media & Trust |
| :--- | :--- | :--- |
| **Brand Name & Domain** | `AzCloth` / `https://www.azcloth.store` (`frontend/src/config/site.ts:2,4`) | Clear brand name and `.store` domain suitable for fashion retail discovery. |
| **Social Handles in Code** | `siteConfig.links.instagram`, `facebook`, `whatsapp` are all empty strings `""` with comment `// Needs to be provided by user` (`frontend/src/config/site.ts:6-10`). `index.html:33` JSON-LD `sameAs` is `[]`. | **Critical Gap:** No social proof or cross-linking between website and Instagram; search engines cannot verify official social profiles. |
| **Official Contact Channels** | Email: `info@azcloth.store` (`site.ts:12`); Official WhatsApp: [AzCloth WhatsApp nömrəsi - hələ təyin edilməyib] (`site.ts:16-17`); `contact.phone` is `""` (`site.ts:13`). Working hours listed on `Contact.tsx:52` as `Bazar ertəsi - Cümə, 10:00 - 18:00`. | Official WhatsApp is NOT configured: the old number was not AzCloth's and was removed (B7). Use email until the Founder provides a verified number; contact hours should be reflected in Instagram bio/auto-reply expectations. |
| **Logo & Favicon Assets** | `frontend/public/` contains only `logo.svg`, `favicon.svg`, `icons.svg`, `robots.txt`. `logo.svg` is a horizontal `azcloth` wordmark (`az` in `#1A1D26`, `cloth` in `#F0712C`). `favicon.svg` uses white `a` + `#F0712C` `c` on transparent background. | **Asset Gap:** No square Instagram avatar PNG, no `1200x630` OG image (`site.ts:5` `ogImage: ""`), and no Story highlight covers exist in repo. White `a` in `favicon.svg` risks disappearing on light backgrounds if reused on social. |
| **Color & Typography System** | `frontend/src/index.css:3-9`: `--color-az-bg: #fcfbf8` (warm ivory), `--color-az-primary: #f97316` (`orange-500`), `--color-az-dark: #1a202c`; fonts `Playfair Display` (serif) + `Inter` (sans). `Home.tsx:76` adds `from-orange-500 to-rose-500` gradient. | Strong editorial-boutique palette, though `logo.svg` uses `#F0712C` / `#1A1D26` while CSS uses `#f97316` / `#1a202c` (minor hex drift). |
| **Storefront Themes** | Stores can pick 4 visual themes (`modern`, `minimal`, `boutique`, `classic`) in `StoreRegister.tsx:365-370` & `StoreFront.tsx:103-287`, and display their own `instagram_url` + `whatsapp_number`. | Great visual hook for seller-acquisition content ("Öz brend üslubuna uyğun mağaza vitrini"). |
| **Seller Analytics Signals** | `seller/Statistics.tsx:86-124` shows stores: `active_products / total_products`, `total_views`, `total_whatsapp_clicks`, `avg_rating / total_reviews`. `Cart.tsx:167` fires `track_whatsapp` on checkout button click. | SMM KPIs can tie directly to `total_views` and `total_whatsapp_clicks` that sellers already see. |

### 1.2 Brand Messaging Inconsistencies Found in Repo
1. **Value Proposition Drift (`Footer.tsx` vs `Home.tsx`):**
   - `Home.tsx:74-81` & `site.ts:3`: *"Yeni tərzini kəşf et. Yerli butiklər, eksklüziv kolleksiyalar və hər zövqə uyğun geyimlər bir arada."* (curated/editorial tone).
   - `Footer.tsx:13`: *"Azərbaycanın ən sərfəli onlayn geyim mağazaları şəbəkəsi."* ("most affordable" / discount framing — clashes with "exclusive local boutiques" and can deter mid/premium boutiques).
2. **Scale Overstatement (`About.tsx:19`):**
   - States *"yüzlərlə mağazanın məhsullarını"* ("products from hundreds of stores"). If active store count at launch is under 100, social traffic clicking to `/stores` will notice the discrepancy immediately, hurting trust.
3. **Unintended Public Seller Link (`Footer.tsx:37` vs `StoreRegister.tsx:250-268`):**
   - `Footer.tsx:37` shows `"Mağaza Yarat"` linking to `/store-register`, which immediately renders `"Etibarsız Link"` without a valid `?token=` invite. If social media sends prospective sellers to the site and they click `"Mağaza Yarat"` in the footer, they hit a dead end.
4. **Inaccurate Product Fallback Copy (`ProductDetail.tsx:332`):**
   - Default fallback description claims *"Yerli dizaynerlərimiz tərəfindən xüsusi olaraq sizin üçün hazırlanıb"* even for multi-brand or imported boutique items.
5. **Unpolished Legal & Footer Details:**
   - `Footer.tsx:45` uses broken English (`"Design with ♥ for Local Boutiques"` instead of Azerbaijani or `"Designed with..."`).
   - `Terms.tsx`, `Privacy.tsx`, and `SellerTerms.tsx` contain raw template placeholders (`[Effective Date]`, `[Şirkətin hüquqi adı]`, `[Əlaqə emaili]`, `[Privacy contact]`).
   - `seller/Statistics.tsx:50` renders text `azcloth` instead of `/logo.svg`.

### 1.3 Public Instagram & Web Presence Audit (`search_web`)
- **Official `azcloth.store` Instagram Status:** **Unverified / Not Found in Public Index.** `search_web` queries (`"azcloth" OR "azcloth.store" instagram`, `site:instagram.com azcloth`, `"azcloth.store" instagram OR facebook OR tiktok`) returned **zero** verified Instagram, Facebook, or TikTok pages belonging to `azcloth.store`. Combined with `siteConfig.links.instagram: ""`, we treat the official Instagram presence as **unconfirmed / not yet linked** pending Founder input.
- **Brand Collision Risk Identified:** Public search prominently surfaces **AZCloth Factory** (`@azclothfactory`, `azcloth.com` / `azerwear.shop`), a Baku-based B2B textile and bulk apparel manufacturing mill, as well as an unrelated `azclothing.store`.
  - **SMM Implication:** If `@azcloth` is taken or creates confusion with `@azclothfactory`, AzCloth should secure a distinct, unmistakable handle (e.g., `@azcloth.store` matching the domain) and state *"Azərbaycanın yerli geyim mağazaları platforması"* clearly in the bio.

### 1.4 Assumptions Requiring Founder Verification
1. Does an Instagram (or TikTok/Facebook) account already exist for `azcloth.store`, and what is the exact handle?
2. How many `ACTIVE` stores and published products are currently live on `azcloth.store` (to ensure social copy never exaggerates catalog size)?
3. What primary brand positioning does the Founder want to emphasize on social: **curated local boutiques & style discovery** (`Home.tsx` tone) or **affordable everyday shopping** (`Footer.tsx` tone)? *(Strategy below aligns with `Home.tsx` / `site.ts` — modern, curated discovery across diverse budgets — unless Founder overrides.)*
4. Are partner stores comfortable being featured/tagged in AzCloth Reels, Carousels, and Stories using their catalog photos?
5. Will Founder or Finance own the ~3–4 hours/week SMM workflow, and can a designer/Canva template set be approved for `logo.svg` square avatar & `1200x630` OG image?

---

## 2. Social Identity & Brand Voice Guidelines

### 2.1 Visual Identity on Social Media
- **Profile Picture (Avatar):** Square crop on `#FCFBF8` (warm ivory) or `#1A1D26` (dark charcoal) background featuring a clean high-contrast `ac` monogram or stacked `azcloth` mark (`#F0712C` / `#F97316` orange accent). Do **not** use white-on-transparent `favicon.svg` directly.
- **Color Palette:**
  - Primary Canvas: Warm Ivory `#FCFBF8` / Pure White `#FFFFFF` (editorial, clean look matching the site).
  - Brand Accent: AzCloth Orange `#F0712C` / `#F97316` (used sparingly for CTAs, badges, highlights).
  - Primary Text / Dark Surface: Charcoal `#1A202C` / `#1A1D26`.
  - WhatsApp Trust Accent: `#25D366` (only when visually referencing "WhatsApp ilə əlaqə").
- **Typography (Canva / CapCut Templates):**
  - Headlines: **Playfair Display** (matches `font-serif` in `Home.tsx` & `index.css`).
  - Body, price tags, captions: **Inter** (matches `font-sans`, full Azerbaijani character support: `ə, ö, ü, ğ, ş, ç, ı`).
- **Bio Structure (Recommended Template for `@azcloth.store`):**
  > **AzCloth | Yerli Geyim Mağazaları**  
  > 🛍️ Yerli butiklər və brendlər bir platformada  
  > 💬 Bəyəndiyin geyimi birbaşa WhatsApp ilə sifariş et  
  > 📩 Mağazanı qoşmaq üçün DM və ya WhatsApp yaz  
  > 🔗 azcloth.store
- **Story Highlights (5 Evergreen Covers on `#FCFBF8` with `#F0712C` minimalist icons):**
  1. **Necə işləyir?** (How AzCloth works for shoppers — browse -> cart/product -> direct WhatsApp)
  2. **Mağazalar** (Directory of featured active boutiques)
  3. **Yeni Gələnlər** (Weekly fresh drops from stores)
  4. **Stil İdeyaları** (Curated outfit pairings from listed items)
  5. **Satıcılar Üçün** (How stores join via invite + 4 storefront themes + zero commission clarity)

### 2.2 Brand Voice & Copywriting Rules (Natural Azerbaijani)
- **Tone:** Modern, warm, practical, and trustworthy — like a stylish, well-informed friend in Baku who knows which local boutiques carry great pieces.
- **Language Standards:**
  - Use clean, natural Azerbaijani (*"sənin/sizin"* — use **siz** for B2B seller communication and **sən/siz** consistently for shoppers; recommended: warm **sən** in shopper Reels/Stories matching `"Yeni tərzini kəşf et"`, polite **siz** in seller-focused posts and DMs).
  - Avoid stiff translationese (*"kəşf etmək üçün klikləyin"*, *"inqilabi platforma"*, *"unikal imkan"*). Write how real Azerbaijani shoppers and boutique owners speak (*"Qarderobunu yeniləmək istəyirsən?"*, *"Məhsul bəyənildi? Bir kliklə satıcının WhatsApp-ına keç"*).
  - **Strict Honesty:** Never claim "komissiyasız" unless confirmed as permanent pricing policy by Founder (note: `About.tsx:26` currently states *"Biz satışdan heç bir faiz və ya komissiya götürmürük"* — keep copy consistent with `About.tsx` and Founder pricing decisions). Never invent store counts, order counts, or fake discounts.
  - **Zero AI Clichés:** No *"Sadəcə platforma deyil, bir həyat tərzidir"*, no excessive emoji bullet walls (`🚀✅💡`), no fabricated urgency.

---

## 3. Content Pillars (Balanced for Discovery & Seller Growth)

Because AzCloth is a two-sided marketplace (shoppers + curated stores), content is split across **6 pillars** with clear weekly weights:

| # | Content Pillar | Target Audience | Share | Core Purpose & Examples |
| :--- | :--- | :--- | :--- | :--- |
| 1 | **Yeni Gələnlər & Məhsul Kəşfi** (New Arrivals & Discovery) | Shoppers | 25% | Showcase real active products from AzCloth stores by category, season, or budget (e.g., *"Həftəsonu üçün 4 sadə kombin"*, *"Payız/Qış üst geyimləri"*). Always link/mention store name + `azcloth.store`. |
| 2 | **Mağaza Vitrini / Spotlight** (Store Spotlights) | Shoppers + Prospective Sellers | 20% | Highlight one real active store: its style, story, storefront theme on AzCloth, and 3–4 signature pieces. Gives existing sellers free exposure and shows prospects what they get. |
| 3 | **Stil & Kombin İlhamı** (Fashion Inspiration & Styling) | Shoppers | 20% | High-save carousels & short Reels: *"Bir pencəklə 3 fərqli görünüş"*, *"Ofisdən axşam yeməyinə keçid"*, color pairing guides using items listed on AzCloth. |
| 4 | **Platforma Etibarı & İstifadə Bələdçisi** (Platform Trust & How-To) | Shoppers | 15% | Explain why AzCloth is safer/easier than scrolling dozens of scattered IG pages: search by category/size, compare prices in AZN, read reviews, and message the store directly on WhatsApp without middlemen. |
| 5 | **Satıcı Uğuru & Maarifləndirmə** (Seller Education & Onboarding) | Boutique Owners | 15% | Explain how curated `INVITED -> ACTIVE` stores benefit: dedicated storefront theme (`Modern`, `Minimal`, `Boutique`, `Classic`), Excel bulk upload, WhatsApp click & view analytics (`Statistics`), no payment middleman. |
| 6 | **İcma & Pərdəarxası** (Community & Behind-the-Scenes) | Both | 5% | Polls in Stories (*"Bu həftə hansı kateqoriyanı göstərək?"*), real product-building updates from the 2-person team, honest Q&A. |

---

## 4. 30-Day Content Calendar (2-Person Sustainable Cadence)

### Realistic Workload Rule
For a **2-person team** (Founder + Finance), daily Reels or heavy studio shoots are unsustainable. The calendar uses:
- **3 Feed Posts per week** (Mon / Wed / Fri — alternating Carousels and simple Reels made from store photos/screen recordings or 15-sec clips).
- **3–4 Story days per week** (lightweight reposts, 1-tap polls, link stickers to `azcloth.store` — 10 min/day).
- **Weekly Batching:** 2.5 hours every Sunday or Monday morning to prepare the week's 3 posts + schedule drafts.

### Week 1: Brand Introduction & Trust Foundation
| Day | Format | Pillar | Audience | Topic & Creative Execution | Primary CTA |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Day 1 (Mon)** | Carousel (5 slides) | Platform Trust | Shoppers | **"AzCloth nədir və niyə yaradılıb?"** — Slide 1: Cover; Slide 2: Scattered IG search pain; Slide 3: All local boutiques in one searchable catalog; Slide 4: Direct WhatsApp contact; Slide 5: Visit `azcloth.store`. | Link in bio / `azcloth.store` |
| **Day 2 (Tue)** | Stories (3 frames) | Community | Shoppers | Poll: *"Onlayn geyim alanda ən çox nədə çətinlik çəkirsən? (Qiymət yazılmaması / Ölçü tapmaq)"* + screenshot of AzCloth search bar. | Poll engagement |
| **Day 3 (Wed)** | Reel (15–20s) | New Arrivals / Discovery | Shoppers | **Screen-recording + store photos:** *"Bakıdakı yerli butiklərdən seçilmiş 4 məhsul"* — fast 2-sec cuts with AZN prices & store names on screen. | *"Link profilin başında"* |
| **Day 5 (Fri)** | Carousel (4 slides) | Seller Education | Boutiques | **"Butikinizin öz veb vitrini olsun"** — Show the 4 real AzCloth themes (`Modern`, `Minimal`, `Boutique`, `Classic`) from `StoreFront.tsx` + direct WhatsApp button. | *"Dəvət üçün DM yazın"* |
| **Day 6 (Sat)** | Stories (2 frames) | Store Spotlight | Shoppers | Share 1 active store's profile link sticker + *"Həftəsonu kəşfi"*. | Storefront link click |

### Week 2: Store Spotlight & Styling Value (High-Save Focus)
| Day | Format | Pillar | Audience | Topic & Creative Execution | Primary CTA |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Day 8 (Mon)** | Carousel (5 slides) | Fashion Inspiration | Shoppers | **"Gündəlik minimalist stil: 5 əsas detal"** — Styling tips paired with real items from active AzCloth stores (no fake stock claims). | *"Yadda saxla (Save)"* |
| **Day 10 (Wed)** | Reel (20s) | Store Spotlight | Both | **Spotlight #1:** Feature 1 active store — logo, storefront theme, 3–4 top items, and how to message them on WhatsApp from AzCloth. | Tag store + `azcloth.store/store/<slug>` |
| **Day 11 (Thu)** | Stories (3 frames) | Platform Trust | Shoppers | **"WhatsApp səbəti necə işləyir?"** — Quick 3-step visual showing `Cart.tsx` grouping items by store and sending one clean WhatsApp message. | Link to `azcloth.store` |
| **Day 12 (Fri)** | Carousel (4 slides) | Seller Education | Boutiques | **"Instagram DM qarışıqlığını azaldın"** — How AzCloth's cart pre-fills product name, size, quantity, and link before the shopper lands on your WhatsApp. | *"DM ilə əlaqə saxlayın"* |
| **Day 14 (Sun)** | Stories (2 frames) | Community | Shoppers | Question sticker: *"Hansı kateqoriyada daha çox mağaza görmək istəyirsən?"* | Market feedback |

### Week 3: Category Deep-Dive & Seller Proof-of-Value
| Day | Format | Pillar | Audience | Topic & Creative Execution | Primary CTA |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Day 15 (Mon)** | Carousel (5 slides) | New Arrivals / Discovery | Shoppers | **Category Focus (e.g., Üst geyimləri / Gündəlik geyimlər):** 4 real products with store name, price, and available sizes. | Visit `azcloth.store` |
| **Day 17 (Wed)** | Reel (15–25s) | Platform Trust | Shoppers | **"Qiymət üçün 'DM' yazmağa son"** — Relatable hook about hidden prices on Instagram, contrasted with AzCloth showing clear AZN prices & stock counts upfront. | *"Profil linkindən bax"* |
| **Day 18 (Thu)** | Stories (3 frames) | New Arrivals | Shoppers | "Yeni əlavə olunanlar" — 3 product cards with direct link stickers to `/product/<slug>`. | Product clicks |
| **Day 19 (Fri)** | Static / 3-slide Carousel | Seller Education | Boutiques | **"Məhsullarınız hansı statistikaları qazanır?"** — Highlight real seller dashboard metrics (`Ümumi Baxışlar`, `WhatsApp Sifariş Cəhdləri`, `Reytinq`) so stores see measurable ROI. | *"Mağazanızı əlavə etmək üçün yazın"* |
| **Day 21 (Sun)** | Stories (2 frames) | Store Spotlight | Shoppers | Spotlight teaser + store Instagram tag. | Storefront visits |

### Week 4: Dual Acquisition Push & Monthly Review
| Day | Format | Pillar | Audience | Topic & Creative Execution | Primary CTA |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Day 22 (Mon)** | Carousel (5 slides) | Fashion Inspiration | Shoppers | **"Rəng uyğunluğu bələdçisi"** — Neutral & warm tones (`#FCFBF8` / earth tones / orange accents) featuring real AzCloth store pieces. | Save & share |
| **Day 24 (Wed)** | Reel (20s) | Store Spotlight | Both | **Spotlight #2:** Feature another active store (different theme/style from Spotlight #1 to show marketplace variety). | Tag store + bio link |
| **Day 25 (Thu)** | Stories (3 frames) | Seller Education | Boutiques | Behind-the-scenes: *"AzCloth-da satıcı paneli necə görünür?"* (quick phone recording of dashboard/Excel upload workflow). | DM for invite |
| **Day 26 (Fri)** | Carousel (4 slides) | Platform Trust | Shoppers | **"Təhlükəsiz kəşf: Rəylər və Şikayət Mexanizmi"** — Explain verified buyer reviews with photos and the store/product reporting system (`ProductDetail.tsx`, `StoreFront.tsx`). | Browse with confidence |
| **Day 29 (Mon)** | Stories (3 frames) | Community | Both | Monthly recap using **only real observed data** (e.g., newly joined stores this month + poll for next month's focus) + Founder/Finance internal KPI review. | Feedback & bio link |

---

## 5. Instagram Reels & Stories Strategy + First Campaign Concepts

### 5.1 Low-Effort Reels Playbook (No Studio Required)
Every Reel can be produced in **20–30 minutes** in CapCut using phone screen recordings + high-res photos already uploaded by active stores:
- **0–3s Hook (Visual + Text Overlay):** Big Playfair/Inter text at center-top (safe zone) addressing a real friction point (*"Instagram-da saatlarla qiymət soruşmaqdan yoruldun?"* or *"Yeni mağaza tapmaq istəyirsən?"*).
- **3–15s Value:** Fast cuts (1.5–2s per clip) showing AzCloth search, store page, or 3–4 curated items with clear AZN prices.
- **15–20s CTA:** Simple end card on `#FCFBF8` background with `azcloth.store` and *"Profil linkindən bütün mağazalara bax"*.
- **Subtitles:** Always add Azerbaijani text overlays (most users watch Stories/Reels muted).

### 5.2 Daily Stories Formula (10 Minutes, 3–4x/Week)
- **Frame 1 (Hook/Poll):** Simple fashion or shopping question (triggers algorithm interaction).
- **Frame 2 (Product/Store Card):** Feature 1 real item or store with an explicit **Link Sticker** directly to `/product/<slug>` or `/store/<slug>`.
- **Frame 3 (Trust/Reminder):** Quick reminder of direct WhatsApp ordering or invite-only store quality.

### 5.3 First Two Campaign Concepts

#### Campaign A: Seller Acquisition — *"Sənin Butikin, Sənin Vitrinin"* (Your Boutique, Your Storefront)
- **Goal:** Generate qualified boutique leads for the Founder's curated `INVITED -> ACTIVE` pipeline.
- **Hook:** Local boutiques spend hours answering repetitive *"Qiyməti nə qədərdir?"* and *"Ölçüsü var?"* DMs on Instagram. AzCloth gives them a branded storefront (`Modern`, `Minimal`, `Boutique`, or `Classic` theme), clean catalog search, and pre-filled WhatsApp order messages.
- **Execution (Zero Ad Spend Phase 1):**
  1. Publish 2 seller-focused carousels + 1 dashboard walkthrough Story.
  2. Tag/feature early active boutiques genuinely so peer stores see live examples.
  3. Capture inbound seller DMs -> qualify via WhatsApp ([AzCloth WhatsApp nömrəsi - hələ təyin edilməyib]) -> issue invite token only after Founder approval.

#### Campaign B: Shopper Acquisition — *"Qiyməti Gizli Qalmayan Yerli Butiklər"* (Local Boutiques With Transparent Prices)
- **Goal:** Drive targeted Baku/Azerbaijan shoppers from Instagram to `azcloth.store` product pages and store WhatsApp clicks.
- **Hook:** Solve the #1 frustration of Azerbaijani Instagram shopping (having to comment "qiymət?" and wait hours for a DM) while preserving what shoppers already trust (talking directly to the boutique on WhatsApp).
- **Execution:**
  1. Weekly "4 Seçim" (4 Picks) Reels featuring real, in-stock items from active stores with prices visible.
  2. Direct Story Link Stickers to filtered categories or individual stores.
  3. Co-share: Ask featured stores to repost the Story/Reel to their own audience for mutual organic reach.

---

## 6. Ready-to-Review Azerbaijani Copy & Templates (Zero Fake Claims)

> [!IMPORTANT]
> All copy below is drafted for **Founder review**. Do NOT publish posts or send DMs until the Founder approves the copy and confirms the official Instagram handle and active store permissions.

### 6.1 Carousel Copy — Shopper Introduction (Day 1)
- **Slide 1:** Yerli butikləri bir ünvanda kəşf et.
- **Slide 2:** Onlarla səhifə arasında qiymət və ölçü axtarmağa vaxt itirmə.
- **Slide 3:** AzCloth-da mağazaların məhsullarına kateqoriya, ölçü və qiymət üzrə rahat bax.
- **Slide 4:** Seçdiyin məhsulları səbətə yığ və bir kliklə birbaşa mağazanın WhatsApp-ına göndər.
- **Slide 5:** Yeni tərzini kəşf etməyə hazırsan? → `azcloth.store`
- **Caption:**
  > Yerli geyim mağazalarını və fərqli kolleksiyaları bir yerdə topladıq.
  >
  > AzCloth-da məhsulları kateqoriyaya görə axtara, ölçü və qiymətlərə dərhal baxa, bəyəndiyin geyimləri isə heç bir vasitəçi olmadan birbaşa mağazanın WhatsApp nömrəsinə göndərə bilərsən.
  >
  > Mağazalarla tanış olmaq üçün profilimizdəki linkə keçid et: azcloth.store
  >
  > #AzCloth #BakıButikləri #YerliBrendlər #GeyimBakı #AzərbaycanModası

### 6.2 Carousel Copy — Seller Acquisition (Day 5)
- **Slide 1:** Geyim mağazanız üçün hazır onlayn vitrin.
- **Slide 2:** Müştərilər məhsullarınızı ölçü, rəng və qiymətə görə rahat tapsın.
- **Slide 3:** Sizin stilinizə uyğun 4 fərqli mağaza dizaynı: Modern, Minimal, Boutique, Classic.
- **Slide 4:** Sifarişlər birbaşa öz WhatsApp nömrənizə hazır məhsul linki ilə gəlsin.
- **Caption:**
  > Eyni məhsul üçün dəfələrlə qiymət və ölçü suallarına cavab verməyə vaxt sərf edirsiniz?
  >
  > AzCloth yerli butiklərə öz kataloqunu səliqəli şəkildə təqdim etmək imkanı verir. Alıcılar saytdan məhsulu seçir, ölçünü müəyyənləşdirir və birbaşa sizin WhatsApp nömrənizə hazır mesajla müraciət edir.
  >
  > Mağazanızın platformaya qoşulması barədə ətraflı məlumat üçün bizə DM və ya WhatsApp ([AzCloth WhatsApp nömrəsi - hələ təyin edilməyib]) üzərindən yazın.
  >
  > #AzCloth #ButikSahibləri #OnlaynMağaza #BakıBiznes #ModaAzərbaycan

### 6.3 Reel Script — Shopper Pain & Solution (Day 17)
- **0–3s (Text on screen):** *"Qiymət üçün DM yazın" cümləsindən yoruldun?*
- **3–10s (Screen recording of `Home.tsx` & `ProductDetail.tsx`):** *AzCloth-da yerli mağazaların geyimləri açıq qiymət və mövcud ölçülərlə qarşındadır.*
- **10–17s (Screen recording of `Cart.tsx` WhatsApp button):** *Bəyəndiyin geyimi seç, səbətə at və bir kliklə satıcının WhatsApp-ına göndər.*
- **17–20s (End frame):** *AzCloth.store — Yeni tərzini kəşf et.*

### 6.4 Comment & DM Templates (Drafts for Founder Approval)

#### A. Shopper Comment / DM Replies
1. **Asking "Qiyməti nə qədərdir?" / "Ölçüsü var?" on a featured post:**
   > Salam! Bu məhsulun aktual qiymətinə, mövcud ölçülərinə və rənglərinə `azcloth.store` saytında **[Mağaza adı]** bölməsindən baxa bilərsiniz. Sifariş və ətraflı məlumat üçün məhsul səhifəsindən birbaşa mağazanın WhatsApp-ına yazmaq mümkündür.
2. **Asking "Çatdırılma var?" / "Ödəniş necədir?":**
   > Salam! AzCloth mağazaları alıcılarla bir araya gətirən kəşf platformasıdır. Çatdırılma şərtləri və ödəniş üsulları birbaşa satıcı mağaza ilə WhatsApp üzərindən razılaşdırılır. Məhsulun səhifəsindən mağazaya birbaşa yaza bilərsiniz.
3. **Reporting an issue with a store/product:**
   > Müraciətiniz üçün təşəkkür edirik. Zəhmət olmasa detalları rəsmi WhatsApp xəttimizə ([AzCloth WhatsApp nömrəsi - hələ təyin edilməyib]) və ya `info@azcloth.store` ünvanına göndərin. Həmçinin mağaza/məhsul səhifəsindəki "Şikayət Et" bölməsindən də bizə bildirə bilərsiniz.

#### B. Inbound Seller DM Reply (Curated Onboarding Flow)
> Salam, [Ad/Mağaza adı]! AzCloth-a maraq göstərdiyiniz üçün təşəkkür edirik.
>
> Platformamıza mağazalar yoxlanılmış dəvət əsasında əlavə olunur. Mağazanız haqqında qısa məlumatı (mağaza adı, Instagram səhifəniz və əsas məhsul kateqoriyaları) buraya və ya rəsmi WhatsApp nömrəmizə ([AzCloth WhatsApp nömrəsi - hələ təyin edilməyib]) göndərsəniz, əməkdaşlıq şərtlərini sizinlə bölüşək.

#### C. Post-Feature Thank-You DM to Active Store (Encouraging Organic Reshare)
> Salam, [Mağaza adı] komandası! Bu gün AzCloth Instagram səhifəmizdə sizin mağazanızı və seçilmiş məhsullarınızı paylaşdıq. İstəsəniz Story-də paylaşaraq müştərilərinizə kataloqunuzu `azcloth.store` üzərindən də göstərə bilərsiniz. Uğurlar arzulayırıq!

---

## 7. Community Engagement SOP & Measurable SMM KPIs

### 7.1 2-Person Community Engagement SOP
**Total Weekly Time Budget:** ~3.5–4 hours/week (realistic alongside product/finance operations).
- **Monday (1.5–2 hrs — Batching):** Prepare 3 feed posts/carousels/Reels for Mon/Wed/Fri using pre-built Canva & CapCut templates; submit drafts for Founder review; schedule.
- **Mon–Fri Daily Check-in (15 min/day at 12:30 or 17:30, aligned with `Contact.tsx` 10:00–18:00 hours):**
  1. Reply to all comments and DMs using approved templates (max SLA: < 24 hours on business days).
  2. Post 1 lightweight Story sequence (3–4x/week).
  3. Engage authentically (meaningful comments, not spam) on 3–5 posts of active partner boutiques or target local boutiques.
- **Escalation Rules:**
  - Seller onboarding inquiry -> Log in shared lead tracker -> Hand off to Founder for `INVITED` review.
  - Scam/fake product complaint -> Log immediately and route to Admin Reports / Founder ([AzCloth WhatsApp nömrəsi - hələ təyin edilməyib] or `info@azcloth.store`).
  - Never promise custom discounts, shipping guarantees, or unapproved features in DMs.

### 7.2 Measurable SMM KPIs (Tied to Real AzCloth Funnel Events)
Avoid vanity metrics (raw follower count or empty likes) as primary success criteria. Track these weekly in a simple spreadsheet alongside `seller/Statistics`:

| Funnel Stage | Metric | How to Measure | Target Focus (First 30 Days) |
| :--- | :--- | :--- | :--- |
| **Discovery & Content Quality** | **Saves + Shares per Post** | Instagram Insights | High save rate on styling/discovery carousels; shares on Reels. |
| **Marketplace Traffic** | **Profile Link & Story Sticker Taps** | Instagram Insights + UTM tags (`?utm_source=instagram&utm_medium=social`) | Qualified clicks landing on `azcloth.store`, `/stores`, or `/store/<slug>`. |
| **Product Interest** | **Product Views (`total_views`)** | Backend `track_view` (`ProductDetail.tsx:78`) | Lift in product views for featured stores during spotlight weeks. |
| **High-Intent Conversion** | **WhatsApp Clicks (`total_whatsapp_clicks`)** | Backend `track_whatsapp` (`Cart.tsx:167`) + Seller feedback | Primary shopper outcome — users moving from AzCloth to boutique WhatsApp. *(Note: recommend engineering also track direct WhatsApp clicks on `StoreFront.tsx`.)* |
| **Seller Supply Pipeline** | **Qualified Store Inbound Leads (DMs/WhatsApp)** | Manual log (Founder/Finance) | Store leads turning into `INVITED` and `ACTIVE` storefronts. |

---

## 8. Cross-Team Recommendations (For `@coordinator` / Phase 2 Routing)
1. **Product/Engineering Fix (`Footer.tsx:37`):** Either update `"Mağaza Yarat"` footer link or explain the invite-only flow on `/store-register` when no token is present, instead of only showing `"Etibarsız Link"`.
2. **Copy Alignment (`Footer.tsx`, `About.tsx`, `ProductDetail.tsx`, `legal/*`):** Align tagline (`"ən sərfəli"` vs curated boutique tone), remove `"yüzlərlə mağaza"` overstatement if inaccurate, replace placeholder `[Effective Date]`/`[Şirkətin hüquqi adı]`/`[Əlaqə emaili]` on legal pages, and fix `"Design with ♥"` in `Footer.tsx:45`.
3. **Social & SEO Integration (`site.ts`, `index.html`):** Populate `siteConfig.links.instagram`, `ogImage` (`1200x630`), and `index.html` `sameAs` once Founder confirms the official handle and brand assets.
4. **Analytics Gap (`StoreFront.tsx`):** Direct store WhatsApp links on `StoreFront.tsx` do not currently fire a `track_whatsapp` event like `Cart.tsx:167` does, which undercounts social traffic converting directly from a spotlighted store page.


---

## 9. Week 1–4 Ready-to-Approve Azerbaijani Post & Reels Copy Bank

> [!NOTE]
> All drafts below are **Founder-review ready** and written for a **2-person team** (phone screen recordings + Canva/CapCut templates + real photos from `ACTIVE` partner boutiques). Bracketed fields like `[Mağaza adı]` must be filled strictly with verified live catalog data; never fabricate prices, stock, store counts, or reviews.

### 9.1 8 Concrete Reels Scripts (15–25 Seconds Each, CapCut-Ready)

#### Reel 1 (Week 1 — Shopper Discovery): "Bakıdaki yerli butiklərdən seçilmiş 4 geyim"
- **Format / Length:** 9:16 vertical, 18s (4 product cards, ~3.5s each + hook/CTA)
- **Visuals:** Phone screen recording scrolling `Home.tsx` -> 4 real product photos from active stores.
- **0–3s Hook (On-screen text):** `Yerli butiklərdən seçilmiş 4 geyim (qiymətləri ilə)`
- **3–15s Body (On-screen text per clip):**
  - Clip 1: `[Məhsul 1] — [Qiymət] ₼ | [Mağaza 1]`
  - Clip 2: `[Məhsul 2] — [Qiymət] ₼ | [Mağaza 2]`
  - Clip 3: `[Məhsul 3] — [Qiymət] ₼ | [Mağaza 3]`
  - Clip 4: `[Məhsul 4] — [Qiymət] ₼ | [Mağaza 4]`
- **15–18s CTA (End card on `#FCFBF8`):** `Hamısı bir yerdə: azcloth.store`
- **Caption:**
  > Səhifə-səhifə axtarmağa ehtiyac qalmadan yerli mağazaların seçilmiş geyimlərinə bir ünvanda bax.
  >
  > Ölçü və qiymət məhsul səhifəsində açıq göstərilir. Bəyəndiyin modeli birbaşa mağazanın WhatsApp nömrəsinə göndərə bilərsən.
  >
  > Baxmaq üçün profilimizdəki linkə keçid et: azcloth.store
  >
  > #AzCloth #BakıButikləri #YerliGeyim #StilAzərbaycan

#### Reel 2 (Week 1 — Shopper Problem/Solution): "Qiymət üçün DM yazmağa son"
- **Format / Length:** 9:16 vertical, 16s
- **Visuals:** Quick split/cut: Instagram comment `"qiymət?"` screenshot -> `ProductDetail.tsx` showing clear AZN price, sizes (`S / M / L`), and WhatsApp cart button.
- **0–3s Hook:** `"Qiymət üçün DM yazın" görməkdən yoruldun?`
- **3–12s Body:** `AzCloth-da yerli mağazaların qiyməti, ölçüsü və rəngi əvvəlcədən görünür.`
- **12–16s CTA:** `Seç, səbətə at, birbaşa mağazanın WhatsApp-ına göndər → azcloth.store`
- **Caption:**
  > Onlayn geyim seçəndə ən çox vaxt aparan şey qiymət və ölçü cavabını gözləməkdir.
  >
  > AzCloth-da hər məhsulun qiyməti və mövcud ölçüləri açıq qeyd olunur. Sualın və ya sifarişin olduqda isə bir kliklə mağaza ilə WhatsApp-da əlaqə saxlayırsan.
  >
  > #AzCloth #OnlaynAlışVeriş #BakıModa #YerliMağazalar

#### Reel 3 (Week 2 — Store Spotlight #1): "[Mağaza adı] artıq AzCloth-da"
- **Format / Length:** 9:16 vertical, 20s
- **Visuals:** Screen recording opening `/store/<slug>` on `azcloth.store` + 3–4 real product photos from that store (with store permission).
- **0–3s Hook:** `Günün mağaza kəşfi: [Mağaza adı]`
- **3–16s Body:**
  - `Kateqoriya: [Məs: Qadın üst geyimləri / Gündəlik stil]`
  - Show 3 pieces with exact prices and available sizes from catalog.
  - Show the store's AzCloth WhatsApp button.
- **16–20s CTA:** `Bütün kolleksiyaya bax: azcloth.store/store/[slug]`
- **Caption:**
  > Bu həftənin mağaza vitrini: @[mağaza_instagram]
  >
  > [Mağaza adı] kolleksiyasındakı mövcud məhsullara, ölçülərə və qiymətlərə AzCloth üzərindən rahat baxa, sifariş üçün birbaşa mağazanın WhatsApp xəttinə yaza bilərsən.
  >
  > #AzCloth #MağazaKəşfi #BakıButik

#### Reel 4 (Week 2 — Platform How-To): "30 saniyədə WhatsApp sifariş səbəti"
- **Format / Length:** 9:16 vertical, 18s
- **Visuals:** Screen recording of adding 2 items from the same store -> opening `Cart.tsx` -> tapping `"WhatsApp ilə Sifariş Et"`.
- **0–3s Hook:** `AzCloth-da sifariş necə verilir?`
- **3–14s Body:**
  - `1. Bəyəndiyin geyim və ölçünü seç`
  - `2. Səbətə əlavə et`
  - `3. Bir kliklə hazır siyahını mağazanın WhatsApp-ına göndər`
- **14–18s CTA:** `Vasitəçi yoxdur, birbaşa mağaza ilə əlaqə → azcloth.store`
- **Caption:**
  > AzCloth mağazaları alıcılarla birləşdirən kəşf platformasıdır. Səbətə yığdığın məhsullar mağaza üzrə qruplaşdırılır və adı, ölçüsü, qiyməti ilə birlikdə birbaşa satıcının WhatsApp-ına hazır mesaj kimi ötürülür.
  >
  > Ödəniş və çatdırılma şərtlərini satıcı ilə birbaşa dəqiqləşdirirsən.
  >
  > #AzCloth #WhatsAppSifariş #RahatKəşf

#### Reel 5 (Week 3 — Seller Acquisition): "Mağazanız üçün 4 hazır vitrin dizaynı"
- **Format / Length:** 9:16 vertical, 20s
- **Visuals:** Screen recording switching across the 4 real `StoreFront` themes (`Modern`, `Minimal`, `Boutique`, `Classic`) shown in `StoreRegister.tsx`.
- **0–3s Hook:** `Butikiniz üçün hazır veb vitrin axtarırsınız?`
- **3–15s Body:**
  - `Modern — canlı və dinamik`
  - `Minimal — sadə və təmiz`
  - `Boutique — zərif və klassik`
  - `Classic — güvənli və strukturlu`
- **15–20s CTA:** `Dəvət əsasında qoşulma üçün DM və ya WhatsApp yazın ([AzCloth WhatsApp nömrəsi - hələ təyin edilməyib])`
- **Caption:**
  > Öz veb-saytınızı sıfırdan qurmağa vaxt və büdcə ayırmadan brendinizə uyğun onlayn vitrinə sahib ola bilərsiniz.
  >
  > AzCloth-da 4 fərqli mağaza şablonundan birini seçin, kataloqunuzu yerləşdirin və müştərilər hazır məhsul linki ilə birbaşa sizin WhatsApp-ınıza yazsın.
  >
  > Mağaza qeydiyyatı dəvət əsasında aparılır. Müraciət üçün DM və ya WhatsApp ([AzCloth WhatsApp nömrəsi - hələ təyin edilməyib]) ilə əlaqə saxlayın.
  >
  > #AzCloth #ButikSahibləri #GeyimMağazası #BakıBiznes

#### Reel 6 (Week 3 — Styling Value): "Bir əsas parça, 3 fərqli kombin ideyası"
- **Format / Length:** 9:16 vertical, 20s
- **Visuals:** Photo collage / Canva motion slide using 1 anchor item (e.g., blazer/jacket/shirt) + 3 real complementary items from active stores.
- **0–3s Hook:** `Bir [məhsul növü] ilə 3 fərqli kombin`
- **3–16s Body:**
  - `1. Gündəlik — [item + mağaza]`
  - `2. Ofis — [item + mağaza]`
  - `3. Axşam görüşü — [item + mağaza]`
- **16–20s CTA:** `Bu geyimləri azcloth.store-da tap`
- **Caption:**
  > Qarderobda çoxlu geyim yox, bir-biri ilə rahat uyğunlaşan parçalar işə yarayır. Eyni əsas parçanı 3 fərqli üslubda necə tamamlamaq olar?
  >
  > Postda göstərilən mağazaları `azcloth.store` saytında axtararaq mövcud ölçüləri yoxlaya bilərsən.
  >
  > #AzCloth #Kombinİdeyaları #StilBələdçisi #GeyimBakı

#### Reel 7 (Week 4 — Store Spotlight #2): "Yeni üslub: [Mağaza adı]"
- **Format / Length:** 9:16 vertical, 20s
- **Visuals:** Spotlight a second active store with a contrasting theme (e.g., `Boutique` or `Minimal`) and 3 featured items.
- **0–3s Hook:** `[Stil/kateqoriya, məs: Minimalist kəsimlər] sevənlər üçün mağaza`
- **3–16s Body:** Show store logo, brief real description from `store.description`, and 3 real items with prices.
- **16–20s CTA:** `Mağazaya keçid profil linkində`
- **Caption:**
  > Yerli mağazaları yaxından tanımağa davam edirik: @[mağaza_instagram]
  >
  > Seçilmiş parçalar və birbaşa WhatsApp əlaqəsi üçün `azcloth.store` üzərindən mağaza səhifəsinə keçid edə bilərsiniz.
  >
  > #AzCloth #YerliButik #ModaBakı

#### Reel 8 (Week 4 — Platform Trust & Seller Analytics): "Məhsulunuza neçə nəfər baxdı, neçəsi WhatsApp-a keçdi?"
- **Format / Length:** 9:16 vertical, 18s
- **Visuals:** Clean mockup/screen recording of `seller/Statistics.tsx` labels (`Aktiv Məhsullar`, `Ümumi Baxışlar`, `WhatsApp Sifariş Cəhdləri`, `Ortalama Reytinq` — using blank/example UI, zero fabricated live numbers).
- **0–3s Hook:** `Butik sahibləri üçün: paylaşımın real nəticəsini görün`
- **3–14s Body:**
  - `Aktiv məhsul sayı`
  - `Məhsul baxışları`
  - `WhatsApp sifariş cəhdləri`
  - `Alıcı rəyləri və reytinq`
- **14–18s CTA:** `Mağazanızı əlavə etmək üçün bizə DM yazın`
- **Caption:**
  > Sadəcə kataloq yerləşdirmək kifayət deyil — hansı məhsulun daha çox maraq doğurduğunu görmək vacibdir.
  >
  > AzCloth satıcı panelində məhsul baxışlarını, WhatsApp sifariş kliklərini və alıcı rəylərini bir yerdə izləyə bilərsiniz.
  >
  > Dəvət almaq və əməkdaşlıq şərtlərini öyrənmək üçün bizə DM və ya WhatsApp ([AzCloth WhatsApp nömrəsi - hələ təyin edilməyib]) yazın.
  >
  > #AzCloth #SatıcıPaneli #BakıButikləri #ElektronKataloq

---

### 9.2 4 Carousel Outlines (4:5 Portrait, 1080×1350px)

#### Carousel 1 (Week 1, Day 1 — Shopper Intro): "AzCloth nədir?"
- **Slide 1 (Cover):** `Yerli butikləri bir ünvanda kəşf et` (Serif Playfair Display, cream `#FCFBF8` bg, small AzCloth wordmark).
- **Slide 2 (Problem):** `Onlarla Instagram səhifəsi arasında qiymət və ölçü axtarmaq saatlarla vaxt aparır.`
- **Slide 3 (Solution):** `AzCloth-da mağazaların məhsullarına kateqoriya, ölçü və qiymətə görə rahat bax.`
- **Slide 4 (How It Works):** `Bəyəndiyini səbətə at -> Bir kliklə satıcının WhatsApp-ına hazır sifariş mesajı göndər.`
- **Slide 5 (CTA):** `Yeni tərzini kəşf et → azcloth.store`

#### Carousel 2 (Week 1, Day 5 — Seller Acquisition): "Butikiniz üçün onlayn vitrin"
- **Slide 1 (Cover):** `Geyim mağazanız üçün hazır onlayn vitrin`
- **Slide 2 (Pain):** `"Qiyməti neçədir?", "Hansı ölçülər var?" suallarını təkrar cavablamağa vaxt itirməyin.`
- **Slide 3 (Feature — 4 Themes):** `Brendinizə uyğun 4 mağaza dizaynı: Modern, Minimal, Boutique, Classic.`
- **Slide 4 (Feature — Direct WhatsApp):** `Müştəri məhsulu və ölçünü saytda seçir, sizə hazır linklə WhatsApp-da yazır.`
- **Slide 5 (CTA):** `Yoxlanılmış dəvət əsasında qoşulun → DM və ya WhatsApp: [AzCloth WhatsApp nömrəsi - hələ təyin edilməyib]`

#### Carousel 3 (Week 2, Day 8 — Fashion Inspiration): "Gündəlik minimalist stil: 5 əsas detal"
- **Slide 1 (Cover):** `Gündəlik minimalist stil üçün 5 əsas detal` *(Save-focused editorial cover)*
- **Slide 2:** `1. Neytral rəng palitrası (krem, bej, qara, tünd göy)` + `[Mağaza/məhsul nümunəsi]`
- **Slide 3:** `2. Rahat kəsimli üst geyimi (blazer və ya trençkot)` + `[Mağaza/məhsul nümunəsi]`
- **Slide 4:** `3. Keyfiyyətli əsas köynək və ya trikotaj` + `[Mağaza/məhsul nümunəsi]`
- **Slide 5 (CTA):** `Bu parçaları yerli butiklərdə tap → azcloth.store (Postu yadda saxla)`

#### Carousel 4 (Week 4, Day 26 — Platform Trust): "AzCloth-da etibarlı kəşf"
- **Slide 1 (Cover):** `Niyə alıcılar AzCloth-dan istifadə edir?`
- **Slide 2:** `1. Yalnız dəvət və yoxlamadan keçmiş aktiv mağazalar`
- **Slide 3:** `2. Məhsul səhifələrində real alıcı rəyləri və foto-şərhlər`
- **Slide 4:** `3. Problemli hallarda birbaşa "Şikayət Et" və dəstək xətti`
- **Slide 5 (CTA):** `Mağazaları incələmək üçün → azcloth.store/stores`

---

### 9.3 Story Polls & Interactive Stickers Bank (10 Min/Day)

| Day / Type | Sticker Type | Exact Azerbaijani Story Copy | Link Sticker Target |
| :--- | :--- | :--- | :--- |
| **Shopper Pain Poll** | Poll | `Onlayn geyim alanda səni ən çox nə yorur?` <br> A: `Qiymətin yazılmaması` / B: `Ölçü tapmamaq` | — |
| **Style Preference Poll** | Poll | `Bu həftəsonu hansı stil daha yaxındır?` <br> A: `Minimal və rahat` / B: `Klassik və zərif` | `azcloth.store` |
| **Category Request** | Question Box | `AzCloth-da hansı kateqoriyada daha çox mağaza görmək istərdin?` | — |
| **New Drop Teaser** | Link Sticker | `[Mağaza adı] mağazasından seçilən yeni geyim — qiymət və ölçülər linkdə 👇` | `azcloth.store/product/<slug>` |
| **How-To Reminder** | Quiz / Link | `AzCloth-da satıcıya yazmaq üçün nə lazımdır?` <br> A: `Sadəcə 1 klik (WhatsApp)` / B: `Uzun formalar` | `azcloth.store/stores` |
| **Seller Interest Poll** | Poll | `Öz geyim mağazanız var və ya butik idarə edirsiniz?` <br> A: `Bəli, maraqlıdır` / B: `Alıcıyam` | DM / WhatsApp |

---

### 9.4 DM & Comment Macro Bank (2-Person Team Copy-Paste)

1. **Macro S1 — Shopper asks price/size in comments:**
   > Salam! Bu məhsulun qiyməti, mövcud ölçüləri və rəngləri `azcloth.store` saytında **[Mağaza adı]** səhifəsində açıq göstərilib. Sifariş üçün məhsuldan birbaşa mağazanın WhatsApp-ına yaza bilərsiniz.
2. **Macro S2 — Shopper asks about delivery/return/payment:**
   > Salam! AzCloth mağazaları kəşf etmək üçün platformadır. Ödəniş və çatdırılma şərtləri birbaşa seçdiyiniz mağaza ilə WhatsApp üzərindən razılaşdırılır.
3. **Macro S3 — Shopper asks how to find a specific item/category:**
   > Salam! `azcloth.store` ana səhifəsindəki axtarış hissəsindən istədiyiniz geyim adını və ya yuxarıdakı kateqoriya düymələrindən birini seçərək uyğun modellərə baxa bilərsiniz.
4. **Macro B1 — Boutique asks how to join AzCloth:**
   > Salam, təşəkkür edirik! AzCloth-a mağazalar yoxlanılmış dəvət əsasında əlavə olunur. Mağazanızın adını, Instagram səhifəsini və əsas kateqoriyaları bizə DM-də və ya rəsmi WhatsApp xəttimizə ([AzCloth WhatsApp nömrəsi - hələ təyin edilməyib]) göndərsəniz, ətraflı məlumat paylaşaq.
5. **Macro B2 — Boutique asks about commission/fees (until Founder finalizes pricing):**
   > Salam! Hazırda platforma üzərindən edilən satışlardan komissiya tutulmur, alıcı birbaşa sizin WhatsApp nömrənizlə əlaqə saxlayır. Qoşulma və əməkdaşlıq detalları üçün mağazanızın linkini WhatsApp xəttimizə ([AzCloth WhatsApp nömrəsi - hələ təyin edilməyib]) göndərə bilərsiniz.
6. **Macro B3 — Escalation / Complaint DM:**
   > Müraciətiniz üçün təşəkkür edirik. Zəhmət olmasa mağaza/məhsul adını və detalları rəsmi dəstək xəttimizə ([AzCloth WhatsApp nömrəsi - hələ təyin edilməyib] və ya info@azcloth.store) göndərin — komandamız yoxlayıb sizə geri dönüş edəcək.

---

## 10. Exact Visual Asset Spec Sheet (Ready for Designer / Canva)

All visual assets below fill confirmed repository gaps (`siteConfig.ogImage: ""`, empty social assets in `frontend/public/`, and `favicon.svg` contrast risk) and keep Instagram visually aligned with `frontend/src/index.css` and `frontend/public/logo.svg`.

| Asset | Dimensions & Format | Background & Color Tokens | Layout, Typography & Safe Zones | Repo / Platform Target |
| :--- | :--- | :--- | :--- | :--- |
| **1. Instagram Profile Avatar** | `1080 × 1080 px` PNG (1:1, exported crisp at 2x) | Warm Ivory `#FCFBF8` (Light option) **or** Deep Charcoal `#1A1D26` (Dark option — recommended for high feed contrast). | Centered `ac` monogram (or stacked `az` `#FFFFFF` / `cloth` `#F0712C` on dark `#1A1D26` bg). Keep artwork inside centered `680 × 680 px` safe circle so Instagram's circular crop never clips edges. **Do not** reuse white-on-transparent `favicon.svg`. | Instagram / TikTok / WhatsApp Business profile photo |
| **2. Default Open Graph (`ogImage`)** | `1200 × 630 px` JPG (`< 250 KB`, sRGB) | Background `#FCFBF8` with subtle warm border/accent bar in `#F0712C` / `#F97316`. | Left/Center-aligned `logo.svg` wordmark (`az` `#1A1D26` + `cloth` `#F0712C`). <br> Headline (`Playfair Display Bold`, `#1A202C`): **"Yeni tərzini kəşf et."** <br> Subline (`Inter Medium`, `#4A5568`): **"Yerli butiklər və geyim mağazaları bir arada • azcloth.store"** <br> Keep all text within central `1040 × 510 px` safe box so WhatsApp/Telegram link previews don't crop text. | `frontend/public/og-default.jpg` (`siteConfig.ogImage` in `site.ts:5` + `index.html`) |
| **3. Story Highlight Covers (5x)** | `1080 × 1920 px` PNG (9:16; icon centered in `600 × 600 px` middle circle) | Solid `#FCFBF8` canvas with thin `#E2E8F0` inner ring; centered minimalist 2px stroke icon in `#F0712C` (or `#1A1D26`). | 5 uniform icon covers: <br> 1. **Necə işləyir?** (MessageCircle / WhatsApp-style speech icon) <br> 2. **Mağazalar** (Storefront icon) <br> 3. **Yeni Gələnlər** (Sparkles / Tag icon) <br> 4. **Stil İdeyaları** (Hanger / Shirt icon) <br> 5. **Satıcılar Üçün** (LayoutGrid / Briefcase icon) | Instagram Story Highlights |
| **4. Feed Carousel Template** | `1080 × 1350 px` PNG/PDF (4:5 Instagram portrait) | `#FCFBF8` or `#FFFFFF` card background; `#1A202C` text; `#F0712C` pill badges & step numbers. | Top margin `90 px`, side margins `80 px`, bottom margin `110 px`. <br> Header font: `Playfair Display` (48–64 pt). <br> Body font: `Inter` (28–34 pt). <br> Subtle `azcloth.store` footer mark in bottom-left; slide indicator `1/5` in bottom-right. | Canva Master Template (Shopper & Seller Carousels) |
| **5. Reels Overlay Safe-Zone Guide** | `1080 × 1920 px` MP4 (9:16, 30fps, H.264) | Semi-transparent `#1A1D26` (`80%`) pill or clean `#FCFBF8` card with `#1A1D26` text + `#F0712C` highlight word. | Keep all hooks, subtitles, and price tags inside **Top `250 px` – Bottom `420 px`**, **Left/Right `90 px`** safe area so Instagram Reels UI buttons and caption bar never cover prices or store names. Font: `Inter Bold` / `Playfair Display`. | CapCut Master Template |
| **6. Favicon Contrast Fix (Optional Engineering Check)** | SVG (`favicon.svg`) | Rounded square `#1A1D26` background behind white `a` + `#F0712C` `c`, **or** `#1A1D26` `a` + `#F0712C` `c`. | Prevents white `a` in current `frontend/public/favicon.svg` from disappearing on light browser tabs and mobile bookmarks. | `frontend/public/favicon.svg` (flag to `@engineering`) |
