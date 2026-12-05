# Product Grid + Quick-Add Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Show two product cards per row on phones, with an always-visible bag button. The button opens a bottom sheet for choosing size and colour before adding to the cart.

**Architecture:**
- Pure variant-selection helpers in `src/utils/variantSelection.ts`, unit-tested with Node's built-in test runner (Node 24 strips TS types natively; no new dependency).
- A `QuickAddSheet` component uses those helpers.
- `ProductCard` swaps its hover overlay for the bag button.
- The page grids change their base column count.

**Tech Stack:** React 19, TypeScript, Tailwind 4, lucide-react, `node:test`.

**Spec:** `docs/superpowers/specs/2026-12-05-product-grid-quick-add-design.md`

## Global Constraints
- Frontend only. No backend, API or dependency changes.
- All UI text is Azerbaijani. Exact copy:
  - Size label: "Ölçü"
  - Colour label: "Rəng"
  - Add button: "Səbətə at"
  - Added feedback: "Səbətə atıldı"
  - Sold-out label: "Tükənib"
  - Stock text: "Anbarda {n} ədəd qalıb"
  - Close button aria-label: "Bağla"
  - Bag button aria-label: "Səbətə at: {product.name}"
- Quantity added is always 1.
- Cart remains buyer-only. The bag button is hidden when a logged-in user's role is not `BUYER`.
- Tap targets are at least 40px. The page never scrolls horizontally at 375px.
- `sm` and wider keep today's grid column counts and gaps.

## Review Focus
1. **Variants whose `color` is `null`, `''` or the string `'null'`** must show no colour chips, and a size-only choice must still add. Test: `colorsForSize ignores empty colours`.
2. **A product whose `variants` is missing or empty:** no crash, and the bag tap navigates to the product page. Test: `quickAddMode returns 'none' for no variants`.
3. **A size whose every colour is out of stock:** the size chip is disabled and is not preselected. Test: `firstInStock skips sold-out size`.
4. **Variant prices differ from `base_price`:** the sheet shows the selected variant's `price`. Checked in the manual browser step of Task 3.
5. **Opening a sheet while the page is scrolled:** body scroll is locked and restored on close, and Escape closes. Checked in the manual browser step of Task 3.

---

### Task 1: Variant-selection helpers

**Files:**
- Create: `frontend/src/utils/variantSelection.ts`
- Create: `frontend/tests/variantSelection.test.ts`
- Modify: `frontend/package.json` (add script `"test": "node --test tests/"`)

**Interfaces — Produces:**
- `type Variant = { id: number; size: string | null; color: string | null; price: string | number; stock: number }`
- `hasColor(v: Variant): boolean`: false for `null`, `''` and `'null'`.
- `sizesOf(variants: Variant[]): string[]`: unique sizes in first-seen order.
- `colorsForSize(variants: Variant[], size: string): string[]`: unique colours for that size, empty colours excluded.
- `isSizeAvailable(variants, size): boolean`: some variant of that size has stock > 0.
- `findVariant(variants, size, color: string | null): Variant | undefined`: when `color` is null, the first variant of that size.
- `firstInStock(variants): Variant | undefined`
- `quickAddMode(variants: Variant[] | undefined): 'none' | 'direct' | 'sheet'`
  - `'none'`: no variants, or none in stock.
  - `'direct'`: exactly one variant, and it is in stock.
  - `'sheet'`: otherwise.

- [ ] **Step 1: Write the failing tests** in `tests/variantSelection.test.ts`. Import from `'../src/utils/variantSelection.ts'` and use `node:test` and `node:assert/strict`. Fixture `V`:
  - `{id:1,size:'S',color:'Qara',stock:0}`
  - `{id:2,size:'S',color:'Ağ',stock:2}`
  - `{id:3,size:'M',color:'Qara',stock:0}`
  - `{id:4,size:'L',color:null,stock:5}`
  - `{id:5,size:'L',color:'null',stock:1}`

  Each has `price: '20.00'`. The tests:
  - `sizesOf` on V → `['S','M','L']`
  - `colorsForSize ignores empty colours`: `colorsForSize(V,'L')` → `[]`; `colorsForSize(V,'S')` → `['Qara','Ağ']`
  - `isSizeAvailable`: `(V,'M')` → false; `(V,'S')` → true
  - `firstInStock skips sold-out size`: `firstInStock(V)?.id` → 2
  - `findVariant`: `(V,'S','Ağ')?.id` → 2; `(V,'L',null)?.id` → 4
  - `quickAddMode returns 'none' for no variants`: `undefined` → `'none'`; `[]` → `'none'`; `[{...V[0]}]` (sold out) → `'none'`
  - `quickAddMode`: `[V[1]]` → `'direct'`; `V` → `'sheet'`
- [ ] **Step 2:** Run `npm test` in `frontend/`. Expected: FAIL (module not found).
- [ ] **Step 3:** Implement the helpers listed under Interfaces.
- [ ] **Step 4:** Run `npm test`. Expected: all pass. Also run `npm run typecheck`. Expected: no errors.
- [ ] **Step 5:** Commit: `feat(frontend): variant selection helpers for quick-add`.

### Task 2: QuickAddSheet component

**Files:**
- Create: `frontend/src/components/QuickAddSheet.tsx`

**Interfaces:**
- Consumes: the Task 1 helpers.
- Produces: `QuickAddSheet({ product, onClose, onAdded }: { product: any; onClose: () => void; onAdded: () => void })`
  - It calls `addToCart(product, variant, 1)` from `useCart()`, then `onAdded()`, then `onClose()`.

- [ ] **Step 1: Build the sheet as the spec's Design section describes.** Rendering:
  - Rendered through `createPortal(..., document.body)`.
  - Backdrop: `fixed inset-0 bg-black/40 z-50`.
  - Panel on phones: `fixed inset-x-0 bottom-0 rounded-t-2xl bg-white p-5 max-h-[85vh] overflow-y-auto`, with bottom safe-area padding.
  - Panel from `md` up: a centred `max-w-md rounded-2xl` modal.

  Content:
  - Header: thumbnail (`getImageUrl(product.main_image)`), name, the selected variant's price + " ₼", and a ✕ button (aria-label "Bağla").
  - "Ölçü" chips from `sizesOf`. A chip is disabled when `!isSizeAvailable`.
  - "Rəng" chips from `colorsForSize`, rendered only when the list is non-empty. A colour chip is disabled when its variant's stock is 0.
  - Stock line, then a full-width orange "Səbətə at" button. The button is disabled, with the label "Tükənib", when the selected variant has no stock.

  State:
  - Initial size and colour come from `firstInStock`.
  - Changing the size picks the first in-stock colour for that size.

  Behaviour:
  - Escape or a backdrop click calls `onClose`.
  - On mount, set `document.body.style.overflow = 'hidden'`, and restore the previous value on unmount.
  - Focus the ✕ button on mount.
  - `role="dialog"`, `aria-modal="true"`, and `aria-label` set to the product name.
- [ ] **Step 2:** Run `npm run typecheck && npm run lint`. Expected: no errors.
- [ ] **Step 3:** Commit: `feat(frontend): quick-add bottom sheet`.

### Task 3: ProductCard bag button and 2-column grids

**Files:**
- Modify: `frontend/src/components/ProductCard.tsx`
- Modify: `frontend/src/pages/Home.tsx:175`
- Modify: `frontend/src/pages/CategoryPage.tsx:140`
- Modify: `frontend/src/pages/StoreFront.tsx:260,338,416,498`

**Interfaces — Consumes:** `QuickAddSheet` and `quickAddMode`.

- [ ] **Step 1: ProductCard.**
  - Delete the hover overlay.
  - When `canUseCart` is true, add a round button at `absolute bottom-3 right-3`: 40px (`h-10 w-10`), white, with a shadow and the `ShoppingBag` icon.
    - aria-label: "Səbətə at: {name}".
    - It calls `preventDefault` and `stopPropagation`.
  - What the tap does depends on `quickAddMode(product.variants)`:
    - `'direct'`: `addToCart(product, variants[0], 1)` plus the "added" feedback.
    - `'sheet'`: open `QuickAddSheet`.
    - `'none'`: `navigate(`/product/${slug}`)`.
  - "Added" feedback: for 1800ms the icon becomes a green `Check`, and a small "Səbətə atıldı" pill appears above the button.
  - Mobile text:
    - Title: `text-sm sm:text-lg`.
    - Category: `text-xs sm:text-sm`.
    - Layout: `flex-col sm:flex-row` so the price sits under the name on phones.
    - Image margin: `mb-2 sm:mb-4`.
  - Store badge on phones: `top-2 left-2 text-[11px] px-2 py-1`, with `max-w-[80%] truncate`.
  - When every variant is sold out (`quickAddMode === 'none'` and variants are present), show a "Tükənib" tag at top-right.
- [ ] **Step 2: Grids.** In each listed grid, replace `grid-cols-1` with `grid-cols-2`. Phone gaps become `gap-x-3 gap-y-6`. Prefix the existing gap values with `sm:`, e.g. `gap-x-8 gap-y-12` → `gap-x-3 gap-y-6 sm:gap-x-8 sm:gap-y-12`, and `gap-8` → `gap-x-3 gap-y-6 sm:gap-8`.
- [ ] **Step 3:** Run `npm run typecheck && npm run lint && npm run build && npm test`. Expected: everything passes.
- [ ] **Step 4: Manual check.** Use local Vite at localhost:5173 against the local backend with local SQLite.
  - Seed products:
    - one variant;
    - several sizes and colours with differing prices;
    - sizes without colour;
    - everything sold out.
  - At 375px:
    - two columns and no horizontal scroll;
    - the sheet opens, preselects, disables sold-out chips and shows the variant price;
    - Escape and the backdrop close it;
    - the page scroll is locked while it's open;
    - the cart holds the exact variant chosen.
  - Desktop: 3–4 columns as before, and the sheet shows as a centred modal.
- [ ] **Step 5:** Commit: `feat(frontend): two products per row on phones with quick-add button`.
