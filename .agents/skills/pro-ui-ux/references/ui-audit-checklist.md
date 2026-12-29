# Reference: Production UI/UX Verification & Audit Checklist

Run through this checklist before concluding any task that generates, updates, or refactors frontend UI/UX. Every applicable item must pass.

---

## 1. Loading & Asynchronous Feedback
- [ ] **No raw loading strings:** Replaced any `"Loading..."` text or full-screen blocking spinners with geometry-matched **Skeleton Loaders** (`animate-pulse`).
- [ ] **Cumulative Layout Shift (CLS) prevention:** Skeleton rows, cards, and avatars match the exact dimensions of the loaded UI.
- [ ] **Long-running job visibility:** Any upload, export, or batch operation includes a determinate progress bar with percentage, item counter (`X of Y`), and **ETA estimate**.
- [ ] **Optimistic UI:** Low-risk quick actions (star, pin, status toggle, archive) update state immediately without waiting for server round-trip.

## 2. Data Grids, Tables & Lists
- [ ] **Tabular numerals:** Applied `tabular-nums` (`font-variant-numeric: tabular-nums`) to all numbers, currencies, percentages, dates, and counters.
- [ ] **Proper column alignment:** Text columns are left-aligned; numeric/amount columns are right-aligned; status badges/icons are center-aligned.
- [ ] **Sticky context:** Table headers (`<thead>`) are sticky on vertical scroll (`sticky top-0 z-10`).
- [ ] **Complete pagination:** Includes total item count (`Showing X to Y of Z`), rows-per-page selector (`10 / 25 / 50 / 100`), and properly disabled `Previous`/`Next` buttons at boundaries.
- [ ] **Bulk operations:** Multi-select checkboxes trigger a floating bottom bulk action dock (`N selected • [Export] [Delete] [Clear]`).

## 3. Keyboard Navigation & Power Ergonomics
- [ ] **Command Palette (`Cmd + K` / `Ctrl + K`):** App shells and dashboards include a keyboard-accessible command menu or search shortcut.
- [ ] **List traversal:** Users can navigate items using `J`/`K` or `↑`/`↓`, select with `Enter`, and dismiss with `Esc`.
- [ ] **Shortcut badges:** Buttons and menu items display subtle `<kbd>` hints (`⌘K`, `⌘S`, `/`, `Esc`).
- [ ] **Visible focus rings:** Interactive elements use high-contrast `focus-visible:ring-2` styles (never bare `outline: none`).
- [ ] **Modal focus trapping:** Modals and drawers trap `Tab` focus inside and restore focus to the trigger element when closed.

## 4. Forms & Data Integrity
- [ ] **On-blur validation:** Validation errors appear `onBlur` or on submit—not on the very first keystroke while the user is typing.
- [ ] **Anti-double-submission:** Submit buttons disable immediately during async submission and show an inline spinner (`"Saving..."`).
- [ ] **Dirty state guard:** Unsaved changes in forms/modals warn the user before accidental dismissal or navigation.

## 5. Notifications, Undo & Edge Cases
- [ ] **Zero native browser popups:** No `window.alert()`, `window.confirm()`, or `window.prompt()` calls anywhere in the UI.
- [ ] **Reversible actions:** Standard deletions/archives use non-blocking toasts with an `[Undo]` button or a custom confirmation modal for high-stakes actions.
- [ ] **Distinct Empty States:**
  - First-time empty state has an icon/illustration + explanation + primary creation CTA.
  - Filtered/search zero-results state shows the active filter query + a `"Reset / Clear Filters"` button.
- [ ] **Component-level error resilience:** API error states render an inline card with a `"Retry"` button instead of blanking out the whole page.
- [ ] **Overflow protection:** Long user strings (emails, titles, IDs) use `truncate` (`text-overflow: ellipsis`) so layouts never break horizontally.
