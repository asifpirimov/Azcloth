# Product grid: 2 per row on phones + quick-add bottom sheet

Status: proposed 2026-12-05. Frontend only.

## Why
- On phones a product card takes the whole screen width (screenshot from the Founder).
  Shoppers see about one product per screen.
- The existing "Səbətə at" button only appears on mouse hover, so phone users never see it.
- On desktop it silently adds the first in-stock variant, which can be the wrong size.
- Goal: more products visible per screen, and add-to-cart from any card with an easy size and colour choice.

## Goals
- Two cards per row on phones on Home, Category and StoreFront grids. Wider screens keep their current columns.
- Every card has an always-visible bag button.
- Bag button behaviour:
  - Product with exactly one in-stock variant: add it directly and show feedback.
  - Product with more than one variant: open a bottom sheet to choose size, then colour.
  - Everything out of stock: no add, and the card shows "Tükənib".

## Non-goals
- No backend or API change. `/api/products/` already returns `variants` with `id`, `size`, `color`, `price` and `stock`.
- No quantity picker in the sheet. Quantity is 1; shoppers change it in the cart.
- No change to the cart page, the WhatsApp flow or ProductDetail.
- No checkout or payments (AGENTS.md §1).

## Anti-goals
- Adding a variant the shopper did not choose.
- Text or buttons too small to tap on a 375px screen.
- Any horizontal scrolling of the page.

## Approaches
1. **Bottom sheet (chosen by Founder).** Tap bag, then a sheet slides up with full-width size and colour buttons. Easy to tap, the card stays clean, and it handles any number of sizes.
2. Size and colour chips on the card itself. One less tap, but cramped at roughly 165px card width, and many sizes overflow.
3. Send every tap to the product page. No new UI, but it is not "add from the card".

## Design
- **Grids:**
  - Base `grid-cols-2` with tighter phone gaps: `gap-x-3 gap-y-6`.
  - From `sm` up, keep today's spacing and column counts.
  - Applies to Home.tsx, CategoryPage.tsx and the StoreFront.tsx grids.
- **ProductCard:**
  - Remove the hover overlay.
  - Add a round bag button, at least 40px, at the bottom-right of the image. It is always visible and has an aria-label.
  - On phones the text is smaller, and the price sits under the name instead of beside it.
  - Long names truncate, and the store badge stays small.
  - The button is hidden for logged-in sellers and admins, same as today (cart is buyer-only).
- **New `components/QuickAddSheet.tsx`:**
  - Phone layout: a dialog anchored to the bottom with a dimmed backdrop. On `md` and wider it becomes a centred modal.
  - Contents: thumbnail, name and price, then "Ölçü" chips, then "Rəng" chips for the chosen size (only when colours exist), then stock text and the "Səbətə at" button.
  - Selection rules mirror ProductDetail: no colour chips for an empty or `'null'` colour, and out-of-stock combinations are disabled.
  - The first in-stock size and colour are preselected.
  - The price shown is the selected variant's price.
  - Closes on backdrop tap, ✕ or Escape.
  - Page scroll is locked while open. It uses `role="dialog"` and `aria-modal`, and focus moves into the sheet.
  - On add it calls `addToCart(product, variant, 1)`, closes, and the card shows "Səbətə atıldı" briefly.
- Azerbaijani UI text throughout.

## Testing
- Build and lint pass.
- Local check at 375px and at desktop width against the local backend, with products having:
  - one variant;
  - several sizes and colours;
  - sizes without colour;
  - all variants out of stock.
- Confirm the cart then holds the exact variant chosen.

## Release
- Branch `feat/mobile-grid-quick-add` from main 5dedc3f.
- Push, PR, merge and Vercel promote each need Founder approval. No Render deploy is needed.
