# New Product Variant Grid Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Shop owners create a product with every size × colour × stock combination in one step on "Yeni Məhsul".

**Architecture:**
- The backend create serializer gains an optional `variants` list, created atomically. The old single-variant fields keep working.
- A pure frontend helper turns the chosen sizes, colours, the shared price and the stock grid into that list.
- `NewProduct.tsx` swaps its four single fields for size and colour chips plus a stock grid.

**Tech Stack:** Django 5.2 / DRF, React 19, TypeScript, Tailwind 4, `node:test`.

**Spec:** `docs/superpowers/specs/2026-12-05-new-product-variant-grid-design.md`

## Global Constraints

**Environment and scope**
- Run Django checks and tests with a local SQLite `DATABASE_URL`, never the live database:
  `DATABASE_URL=sqlite:///<scratch>/test.sqlite3 C:/Users/Shocker/Projects/AzCloth_2/venv/Scripts/python.exe manage.py test api.tests.<module>`
- No database migration and no new dependencies.
- Never read `.env*` files.
- Do not change "Düzəliş et" (`EditProduct.tsx`), except to import the preset lists from the new shared module.

**Behaviour**
- Old clients must keep working: a create request without `variants` behaves exactly as today.
- Limits:
  - at most 100 variants per request;
  - size and colour are each at most 50 characters after trimming;
  - duplicate size+colour pairs are not allowed (compared case-insensitively after trimming).
- Only grid cells with stock ≥ 1 become variants.

**Exact Azerbaijani copy**

| Purpose | Text |
|---|---|
| Sizes section label | "Ölçülər" |
| Colours section label | "Rənglər" |
| Add-custom chip | "+ yeni" |
| Shared price label | "Qiymət (hamısı üçün)" |
| Grid label | "Stok" |
| Count line | "{N} variant yaradılacaq" |
| No-variants error | "Ən azı bir ölçü/rəng üçün stok daxil edin." |
| Variants not a list | "Variant məlumatları siyahı formatında olmalıdır." |
| Variants bad JSON | "Variant məlumatları düzgün JSON formatında deyil." |
| Item not an object | "Hər bir variant obyekt formatında olmalıdır." |
| Too many variants | "Ən çox 100 variant əlavə edilə bilər." |
| Duplicate pair | "Eyni ölçü və rəng birdən çox dəfə əlavə edilib." |
| Empty list | "Ən azı bir variant əlavə edin." |
| Size too long | "Ölçü maksimum 50 simvol ola bilər." |
| Colour too long | "Rəng maksimum 50 simvol ola bilər." |

**Phone layout**
- The page never scrolls horizontally at 375px. The grid scrolls inside its own `overflow-x-auto` box.
- Inputs and chips are at least 40px tall. Stock inputs use `inputMode="numeric"`.

## Review Focus

1. **One bad item among many.** A request where one item has price 0 must create nothing: no product, no variants. Test: `test_bad_item_rolls_back_everything`.
2. **Duplicates that differ only in case or spaces.** Size `" m "` and size `"M"` with the same colour count as one pair, and the request is rejected. Test: `test_duplicate_pair_case_insensitive`.
3. **Custom sizes or colours with spaces.** They are trimmed, and empty or duplicate custom chips are not added. Covered by the helper test `buildVariants trims and dedupes`.
4. **A product with no sizes and no colours.** The single stock box produces one variant with empty size and colour. Helper test: `buildVariants with neither`. Backend test: `test_variant_with_blank_size_and_color`.
5. **A PUBLISHED product sent with `variants` but no main image.** The existing image rule still rejects it. Test: `test_published_with_variants_still_needs_image`.

---

### Task 1: Backend — create a product with a list of variants

**Files:**
- Modify: `api/serializers.py`: `SellerProductCreateSerializer`, about lines 229–280.
- Create: `api/tests/test_product_create_variants.py`

**Interfaces — Produces:** `POST /api/seller/products/` (multipart or JSON) accepts an optional field `variants`.
- `variants` is a JSON string or a list of `{size, color, price, stock}`.
- When `variants` is present, `price`, `stock`, `size` and `color` are optional and ignored.
- SKUs: the first variant is `SKU-{id}`, then `SKU-{id}-2`, `SKU-{id}-3` and so on.

- [ ] **Step 1: Write the failing tests** in the new file.
  - Reuse the seller and active-store setup pattern from `api/tests/test_security_and_api.py`'s `BaseAzClothMixin`.
  - Post multipart with `variants=json.dumps([...])` unless a test says JSON.

  | Test | Assertion |
  |---|---|
  | `test_creates_all_variants` | 3 items (S/Qara/30/5, S/Ağ/30/2, M/Qara/30/4) → 201. The product has exactly those 3 variants with those values. SKUs are `SKU-{id}`, `SKU-{id}-2` and `SKU-{id}-3`. |
  | `test_variant_with_blank_size_and_color` | Item `{size:'', color:'', price:'15', stock:3}` → 201, with one variant whose size and colour are `''`. |
  | `test_duplicate_pair_case_insensitive` | Sizes `' m '` and `'M'`, both colour `'Qara'` → 400 containing "Eyni ölçü və rəng birdən çox dəfə əlavə edilib.". `Product.objects.count()` is unchanged. |
  | `test_too_many_variants` | 101 distinct items → 400 containing "Ən çox 100 variant əlavə edilə bilər." |
  | `test_empty_list` | `[]` → 400 containing "Ən azı bir variant əlavə edin." |
  | `test_bad_json` | `'not json'` → 400 containing "Variant məlumatları düzgün JSON formatında deyil." |
  | `test_not_a_list` | `'{"a":1}'` → 400 containing "Variant məlumatları siyahı formatında olmalıdır." |
  | `test_item_not_object` | `'[1]'` → 400 containing "Hər bir variant obyekt formatında olmalıdır." |
  | `test_bad_item_rolls_back_everything` | Second item has price `'0'` → 400. Product and variant counts are unchanged. |
  | `test_size_too_long` | A 51-character size → 400 containing "Ölçü maksimum 50 simvol ola bilər." |
  | `test_single_variant_request_still_works` | The legacy fields `price=20`, `stock=2`, `size=L`, `color=Ağ` with no `variants` → 201, with one variant L/Ağ/20/2. |
  | `test_published_with_variants_still_needs_image` | `status=PUBLISHED`, valid `variants`, no image → 400 with the existing `main_image` error. |
  | `test_pending_store_cannot_create` | Store status PENDING with valid `variants` → 403. |

- [ ] **Step 2: Run the tests and confirm they fail.**
  - Run `manage.py test api.tests.test_product_create_variants` with a SQLite `DATABASE_URL`.
  - Expected: FAIL. The new-format requests return 400 for the missing `price`/`stock`, or create only one variant.
- [ ] **Step 3: Implement.**
  - Add `variants = serializers.JSONField(required=False, write_only=True)`.
    - Multipart sends a string: parse it with `json.loads` in `validate_variants`, which raises the bad-JSON message.
    - Make `price` and `stock` `required=False`.
  - In `validate()`, when `variants` is present, check each item in order:
    1. it is an object;
    2. its price passes `validate_variant_price(item.get('price'), label='Variant qiyməti')`;
    3. its stock passes `validate_variant_stock(item.get('stock'), label='Variant stoku')`;
    4. size and colour, after trimming, are at most 50 characters each;
    5. its pair key `(size.lower(), color.lower())` has not appeared earlier in the list.
  - Also check the count is between 1 and 100. Store the cleaned list.
  - When `variants` is absent, require `price` and `stock` exactly as today, with the same messages.
  - `create()` creates every cleaned variant. `perform_create` already wraps the save in `transaction.atomic()`.
  - Error shape: raise `serializers.ValidationError({'variants': [msg]})`, so the message appears in the 400 body.
- [ ] **Step 4: Run the tests and confirm they pass.**
  - Run the new module, then the full `manage.py test api.tests` on SQLite.
  - Expected: everything passes, with no new warnings.
- [ ] **Step 5: Commit** with the message `feat(api): create a product with all its variants in one request`.

### Task 2: Frontend — shared presets and the variant-building helper

**Files:**
- Create: `frontend/src/config/productOptions.ts`
- Create: `frontend/src/utils/variantGrid.ts`
- Create: `frontend/tests/variantGrid.test.ts`
- Modify: `frontend/src/pages/seller/EditProduct.tsx:24-25`. Delete the two local constants and import them instead; change nothing else.

**Interfaces — Produces:**
- `PREDEFINED_SIZES: string[]` and `PREDEFINED_COLORS: string[]`, with the same values as the current EditProduct lines 24–25.
- `type NewVariant = { size: string; color: string; price: string; stock: number }`
- `cellKey(size: string, color: string): string`
- `buildVariants(sizes: string[], colors: string[], price: string, stock: Record<string, string>): NewVariant[]`
  - The grid is the chosen sizes (or `['']` when none) × the chosen colours (or `['']` when none).
  - It looks up `stock[cellKey(size, color)]` and keeps only cells whose `parseInt` is ≥ 1.
  - It trims size and colour, and outputs rows in size order, then colour order.
- `addOption(list: string[], value: string): string[]`
  - Trims the value.
  - Ignores an empty value, and a value already in the list case-insensitively.

- [ ] **Step 1: Write the failing tests** in `frontend/tests/variantGrid.test.ts`, importing `'../src/utils/variantGrid.ts'`.

  | Test | Assertion |
  |---|---|
  | `buildVariants skips blank and 0` | Sizes `['S','M']`, colours `['Qara','Ağ']`, price `'30'`, stock `{S·Qara:'5', S·Ağ:'', M·Qara:'0', M·Ağ:'2'}` (keys built with `cellKey`) → `[{S,Qara,'30',5},{M,Ağ,'30',2}]` |
  | `buildVariants with no colours` | Sizes `['S']`, colours `[]`, stock `{cellKey('S',''):'3'}` → `[{size:'S',color:'',price:'30',stock:3}]` |
  | `buildVariants with no sizes` | Sizes `[]`, colours `['Qara']` → the size is `''` |
  | `buildVariants with neither` | Both `[]`, stock `{cellKey('',''):'4'}` → `[{size:'',color:'',price:'30',stock:4}]` |
  | `buildVariants trims and dedupes` | `addOption(['M'], ' m ')` → `['M']`; `addOption(['M'], '  ')` → `['M']`; `addOption(['M'], ' XL ')` → `['M','XL']` |

- [ ] **Step 2: Run the tests and confirm they fail.**
  - Run `npm test` in `frontend/`.
  - Expected: FAIL, module not found.
- [ ] **Step 3: Implement** the interfaces above, using erasable TS only: `import type`, no enums.
- [ ] **Step 4: Run the checks and confirm they pass.**
  - Run `npm test`, `npm run typecheck`, `npm run lint`.
  - Expected: all pass.
- [ ] **Step 5: Commit** with the message `feat(frontend): shared size/colour presets and variant grid helper`.

### Task 3: Frontend — "Yeni Məhsul" with chips and a stock grid

**Files:**
- Modify: `frontend/src/pages/seller/NewProduct.tsx`
  - Form state is around lines 18–26.
  - The payload is built around lines 96–110.
  - The single fields are rendered around lines 200–260.

**Interfaces — Consumes:** `PREDEFINED_SIZES`, `PREDEFINED_COLORS`, `buildVariants`, `cellKey`, `addOption` (Task 2), and the API's `variants` field (Task 1).

- [ ] **Step 1: Replace the single fields.**
  - Remove the "Qiymət (AZN)", "Stok (Ədəd)", "İlkin Ölçü" and "İlkin Rəng" inputs and their state.
  - Add the size chips:
    - Label "Ölçülər".
    - Show the preset sizes plus any custom sizes the owner adds.
    - Tapping a chip toggles it, and selected chips are orange.
    - A "+ yeni" chip opens a small text input with an "Əlavə et" button, using `addOption`; a custom size is selected when it is added.
    - `aria-pressed` is set on each chip.
  - Add the colour chips: label "Rənglər", working the same way as the size chips.
  - Add one price input: label "Qiymət (hamısı üçün)", `inputMode="decimal"`.
- [ ] **Step 2: Add the stock grid.**
  - Label "Stok".
  - The first column is the size names and the header row is the colour names. With no sizes chosen, show one unlabeled row; with no colours, one unlabeled column; with neither, a single input.
  - Each cell is a `type="number" min=0 inputMode="numeric"` input keyed by `cellKey`. Each input has an aria-label like "Stok: M / Qara".
  - Wrap the grid in `overflow-x-auto`, and give the first column `sticky left-0 bg-white`.
  - Under the grid, show "{N} variant yaradılacaq", where N = `buildVariants(...).length`.
- [ ] **Step 3: Submit.**
  - If N is 0, show the error "Ən azı bir ölçü/rəng üçün stok daxil edin." and do not send the request.
  - Otherwise append `variants` as `JSON.stringify(buildVariants(...))`, and stop appending `price`, `stock`, `size` and `color`.
  - Keep name, description, category, status and images unchanged.
  - Show backend 400 messages with the page's existing error display. Check that it reads `variants` errors; if it doesn't, add that.
- [ ] **Step 4: Run the checks.**
  - Run `npm run typecheck && npm run lint && npm run build && npm test`.
  - Expected: all pass.
- [ ] **Step 5: Commit** with the message `feat(frontend): pick sizes and colours and fill a stock grid on new product`.
- [ ] **Step 6: Manual check (the controller does this).**
  - Run the local backend on SQLite, log in as the seller of an ACTIVE store, and test at 375px:
    - choose 3 sizes, 2 colours and a custom colour;
    - fill some cells and submit;
    - open "Düzəliş et" and confirm exactly the filled cells became variants with the shared price;
    - repeat with no sizes and no colours;
    - confirm submitting with an empty grid shows the error;
    - confirm the page never scrolls horizontally.
