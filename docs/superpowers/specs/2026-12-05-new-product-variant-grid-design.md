# New product: add all sizes, colours and stock at once

Status: proposed 2026-12-05. Founder chose approach B.

## Why
- The Founder tested on a phone. On "Yeni Məhsul" a shop owner can enter only one size, colour and stock.
- Every other combination has to be added afterwards through "Düzəliş et". On a phone that is slow and not user-friendly.
- Shop owners use the site mainly on phone browsers.

## Goals
- On "Yeni Məhsul" the shop owner:
  1. taps the sizes and the colours the product comes in;
  2. enters one price for all of them;
  3. types a stock number for each size × colour combination in a grid.
- The product and all its variants are created in one request, so either everything is saved or nothing is.
- It works on a 375px phone without sideways page scrolling.

## Non-goals
- No change to "Düzəliş et". Per-variant prices stay editable there.
- No database migration. No change to how variants are stored (ProductVariant: size, color, price, stock).
- No checkout or payments (AGENTS.md §1).

## Anti-goals
- A half-created product: product saved but variants missing.
- Silently creating variants the owner did not fill in.
- Breaking the current single-variant create request. The old frontend bundle may still be cached in browsers until the promote.

## Approaches
- **A. Rows like the edit page:** one row per combination, each with size, colour, price and stock. It is consistent with the edit page, but 4 sizes × 3 colours means 12 rows typed by hand on a phone.
- **B. Pick sizes and colours, set one shared price, fill a stock grid. Chosen by the Founder.** This needs the fewest taps. Per-variant price changes go through the edit page.
- **Frontend-only variant** (create the product, then PATCH the variants): not chosen. It is two requests, so a failure between them leaves a half-created product.

## Design

### Frontend: `frontend/src/pages/seller/NewProduct.tsx`
- **Remove** the single "Qiymət", "Stok", "İlkin Ölçü" and "İlkin Rəng" fields.
- **"Ölçülər" chips**
  - Built from the same presets as the edit page: XXS, XS, S, M, L, XL, XXL, 3XL, 36–46 and One Size.
  - Multi-select.
  - A "+ yeni" chip lets the owner type a custom size of up to 50 characters.
- **"Rənglər" chips**
  - Built from the edit-page colour presets: Qara, Ağ, Qırmızı, Göy, Yaşıl, Sarı, Boz, Qəhvəyi, Çəhrayı, Bənövşəyi, Narıncı, Bej and Çoxrəngli.
  - Multi-select, with "+ yeni" for a custom colour.
  - Move the size and colour preset lists into one shared module, so the edit and new pages use the same lists.
- **"Qiymət (hamısı üçün)":** one price field. It must be > 0, using the existing validation messages.
- **Stock grid "Stok"**
  - Rows are the chosen sizes and columns the chosen colours. Each cell is a numeric input.
  - With no sizes chosen there is one row with no size label. With no colours chosen there is one column. With neither, a single stock input.
  - On phones the grid scrolls horizontally inside its own box when there are many colours. The page itself never scrolls sideways.
  - Inputs are at least 40px tall and use `inputMode="numeric"`.
- **Which variants are created:** only cells with stock ≥ 1. Blank or 0 cells are skipped.
  - Show "N variant yaradılacaq" under the grid so the owner sees what will be created.
  - Submit is blocked with a clear Azerbaijani message when N is 0.
- **Request:** send `variants` as a JSON list of `{size, color, price, stock}`, together with the existing fields (name, description, category, status, images).

### Backend: `api/serializers.py` (`SellerProductCreateSerializer`)
- Accept an optional `variants` field: a JSON string in multipart, or a list.
- Validation reuses `validate_variant_price` and `validate_variant_stock`, and the existing size/colour trimming and 50-character limit.
  - Each item must be an object.
  - At most 100 variants per request.
  - Duplicate size+colour pairs are rejected (case-insensitive after trimming).
  - At least one item.
- **When `variants` is present:**
  - The single `price`/`stock`/`size`/`color` fields are not required and are ignored.
  - All variants are created inside the existing `transaction.atomic()` in `perform_create`.
  - SKU follows today's pattern: `SKU-{product.id}` for the first, then `-2`, `-3` and so on.
- **When `variants` is absent:** behaviour is exactly as today, so older clients keep working.
- **Publishing rules are unchanged.** A PUBLISHED product needs a main image and at least one variant priced > 0, which every validated variant is.
- Errors come back as Azerbaijani messages in the existing format.

### Tests
- Django tests, on local SQLite only:
  - multi-variant create;
  - duplicate pair rejected;
  - more than 100 rejected;
  - bad JSON or a non-list rejected;
  - a bad price in one item rejects the whole request, with no product left behind;
  - the old single-variant request still works;
  - the store-status gate still applies.
- Frontend: a pure helper that turns the chosen sizes, colours, price and grid into the variants list, tested with `node --test`. Covers: skip blank and 0, no sizes, no colours, neither.
- A manual check at 375px against the local backend.

## Release
- Branch `feat/new-product-variant-grid` from main 5bace9a.
- **Backend first:** a Render deploy, with no migration, and the change is backward compatible. **Then** promote the Vercel build.
- Push, PR, merge, Render deploy and Vercel promote each need Founder approval.
- **Rollback:** both sides can go back independently, because the old frontend keeps using the single-variant fields.

## Left to the builder
- Exact chip and grid styling, matching the site's orange/gray look.
- Wording of helper text, in Azerbaijani.
