# Task 11 report

## Changes
- SellerTerms.tsx: section 1 now describes the application form; new section 2 "Muraciətin Baxılması və Təsdiqi" (email confirmation, admin review "Yoxlamada", not public until approved, owners cannot self-activate, rejection with mandatory reason, resubmission, history kept, no approval guarantee). Sections renumbered 3-6. No fees/obligations added.
- Contact.tsx: seller-intent banner now links to /store-register (react-router Link, import added), mentions admin review, keeps "ödənişsizdir"; default seller message and WhatsApp message no longer ask for an invite link (lines 9, 57, 60-63, 80 all updated).
- AGENTS.md §1: bullet replaced with Open Store Applications model; CLAIMED prohibition kept; nothing else changed.
- docs/PROJECT_STATUS.md: new section 1b, status REVIEW_REQUIRED, branch, not deployed, backup + Founder approval for stores/0005-0007, backend+frontend ship together. (Note: older section 3 line 65 still describes legacy INVITED->ACTIVE OTP flow as history; left untouched.)
- CRLF preserved in all four files (verified CR count == line count).

## grep -rniE "dəvət|invit" frontend/src AGENTS.md
- frontend/src/pages/admin/Dashboard.tsx:216 `store.status === 'INVITED'` - legacy INVITED status guard for existing data.
- frontend/src/pages/admin/Dashboard.tsx:218 "Dəvət edilib" - badge label for legacy INVITED stores.
- AGENTS.md:6 `INVITED` - mentioned as a legacy status remaining for existing data.

## Commands
- npm run typecheck: exit 0, no errors
- npm run build: exit 0

## Fix round 1
- docs/PROJECT_STATUS.md: annotated §3 "OTP-Gated Store Activation" (line 73) as superseded by §1b (OTP now PENDING_EMAIL -> PENDING; ACTIVE needs admin approval) and the `?intent=seller` Contact.tsx mention (line 76) as superseded by open applications. History kept; CRLF preserved (86/86).
- Intentional grep survivor, explicitly: frontend/src/pages/admin/Dashboard.tsx:218 "Dəvət edilib" is the label for the legacy INVITED status (guard at line 216).
- grep -nE "INVITED|intent=seller" docs/PROJECT_STATUS.md: lines 73 and 76, both now carrying the superseded annotations.
