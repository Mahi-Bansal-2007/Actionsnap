# Reference: Professional Web App Component Patterns & Design Tokens

Use this reference when designing or generating complex web application views to ensure every interaction matches enterprise SaaS standards (Linear, Stripe Dashboard, Vercel, Raycast).

---

## 1. Visual Hierarchy & Design Tokens (Low Noise, High Density)

Custom-coded apps often suffer from muddied hierarchy—overusing heavy drop shadows, saturated borders, and inconsistent spacing. Apply these token rules:

* **Borders Over Heavy Shadows:** Use crisp `1px` subtle borders (`border-zinc-200/80 dark:border-zinc-800/80`) to separate panels, cards, and table rows. Reserve elevation shadows (`shadow-lg`, `shadow-xl`) strictly for floating overlays (modals, command palettes, popovers, and sticky bulk bars).
* **Surface Layering (3-Tier Background System):**
  * **App Canvas / Shell Background:** Slightly muted (`bg-zinc-50 dark:bg-zinc-950`).
  * **Primary Content Surface / Cards / Tables:** Crisp contrast (`bg-white dark:bg-zinc-900`).
  * **Elevated / Interactive Hover Surface:** Subtle highlight (`hover:bg-zinc-100/70 dark:hover:bg-zinc-800/60`).
* **Typography & Numeric Precision:**
  * Primary headings: Tight tracking (`tracking-tight`), semibold weight (`font-semibold`).
  * Metadata & Secondary labels: Muted foreground (`text-zinc-500 dark:text-zinc-400`), smaller scale (`text-xs` or `text-sm`).
  * Numbers, Currency, Timestamps, Latencies: Always apply `tabular-nums` (`font-variant-numeric: tabular-nums`) or monospace (`font-mono`) so vertical columns align down to the pixel.
* **Motion & Physics:**
  * Use `ease-out` curves (`cubic-bezier(0.16, 1, 0.3, 1)`) for entrance animations so movement starts on frame 1.
  * Keep micro-interaction durations between `120ms` and `200ms`. Never use sluggish `500ms+` transitions on daily workflow controls.
  * Scale popovers and menus from their trigger origin (`origin-top-right`, `origin-bottom-left`) rather than fading from the center.

---

## 2. The 8 Component Pillars in Detail

### Pillar 1: State Feedback & Asynchronous Lifecycle
* **Skeleton Loaders:** Match exact layout heights (`h-4`, `h-9`, `w-32`) with a subtle pulse (`animate-pulse bg-zinc-200/70 dark:bg-zinc-800/70 rounded`). Never replace a multi-column table with a single centered spinner.
* **Top Route Progress Bar:** Render a slim `2px` bar pinned to `top-0 left-0 right-0 z-50` during route transitions or background filter fetches.
* **ETA & Multi-Step Progress Loaders:** Whenever an operation takes >2 seconds (file upload, CSV import, report generation), display:
  1. Current phase label (`"Validating 1,420 rows..."`)
  2. Percentage (`68%`) and item counter (`965 / 1,420`)
  3. Estimated Time Remaining (`~12s remaining`)
  4. Cancel / Run-in-Background action button.

### Pillar 2: Enterprise Data Grids & Tables
* **Header Capabilities:** Sort indicators (neutral, ascending `↑`, descending `↓`), column visibility toggles (`Show/Hide Columns`), and density switcher (`Compact / Standard / Comfortable`).
* **Sticky Positioning:**
  * Vertical scroll: `thead` uses `sticky top-0 z-10 bg-zinc-50/95 dark:bg-zinc-900/95 backdrop-blur`.
  * Horizontal scroll: First column (checkbox + primary name) and last column (row actions `...`) stay pinned (`sticky left-0` / `sticky right-0`) with a subtle border/shadow separator.
* **Row Ergonomics:**
  * Whole-row hover highlight (`group hover:bg-zinc-50 dark:hover:bg-zinc-800/50`).
  * Quick actions appear on row hover (`opacity-0 group-hover:opacity-100 focus-within:opacity-100 transition-opacity`) to keep visual noise low while resting.
  * Selected row state (`bg-indigo-50/50 dark:bg-indigo-950/30`).
* **Pagination Controls:**
  * Left side: `"Showing 1 to 25 of 1,420 results"` + Rows per page select (`10`, `25`, `50`, `100`).
  * Right side: `First`, `Previous`, page number pills (with ellipsis for large ranges), `Next`, `Last`.

### Pillar 3: Keyboard Navigation & Command Ergonomics
* **Global Command Palette (`Cmd + K` / `Ctrl + K`):**
  * Instant fuzzy filter across **Navigation** (`Go to Billing`), **Actions** (`Create New API Key`, `Toggle Dark Mode`), and **Entities** (`Jump to Project Alpha`).
  * Full arrow-key navigation (`↑`/`↓` wraps around), `Enter` to execute, `Esc` to close, grouped headers, and right-aligned `<kbd>` shortcut indicators.
* **List & Table Keyboard Roaming:**
  * Track `focusedRowIndex`. Allow `ArrowDown`/`j` and `ArrowUp`/`k` to move a subtle focus indicator down/up the table rows, `Space` or `x` to toggle row selection, and `Enter` to open the detail drawer/page.
* **Shortcut Cheat Sheet (`?`):** Pressing `?` (when not focused inside an `<input>` or `<textarea>`) opens a clean modal listing available global and contextual keyboard shortcuts.

### Pillar 4: Form Resilience & Input Polish
* **Validation Timing (The "Reward Early, Punish Late" Rule):**
  * Do **not** show validation errors while a user is typing into a fresh field.
  * Validate on `blur` (when leaving the field).
  * Once a field is marked invalid, re-validate on `change` (every keystroke) so the error disappears **immediately** as soon as the user fixes it.
* **Auto-Save vs. Explicit Save Bar:**
  * For document/settings editors: Auto-save with a top status pill (`Saving...` → `Saved just now`).
  * For transactional forms: Show an explicit Sticky Unsaved Changes Bar or disable-on-submit button with `beforeunload` browser guard when `isDirty === true`.
* **Smart Input Affordances:**
  * Password inputs: Show/hide toggle button + strength meter with clear checklist requirements.
  * Search inputs: Leading magnifying glass icon + trailing `⌘K` badge (when blurred) + trailing `×` clear button (when non-empty).

### Pillar 5: Reversible Actions & Toast System
* **Stacked Toasts:** Position in `bottom-right` (desktop) or `top-center` (mobile). Include status icon (Check, Warning, Error, Spinner), title, optional description, and optional action button (`Undo`, `View`).
* **Pause on Hover:** Hovering over a toast pauses its auto-dismiss countdown timer.
* **Destructive Action Hierarchy:**
  * *Low/Medium Risk (Archive item, remove tag, delete draft):* Immediate optimistic execution + Toast with `[Undo]` button.
  * *High Risk (Delete production project, revoke active API key):* Modal dialog explaining exact consequences + requiring user to type the resource name to enable the red `Delete` button.

### Pillar 6: Contextual Overlays & Micro-Interactions
* **Collision-Aware Positioning:** Dropdowns and tooltips must never clip outside the viewport. Use Floating UI / Radix primitives or dynamic boundary calculation.
* **Warm Tooltips:** Delay the first tooltip by `300ms`; if the user moves immediately to a sibling button within `400ms`, open subsequent tooltips with `0ms` delay.
* **Copy-to-Clipboard Button:** Every displayed ID, API key, webhook URL, or code snippet should have an adjacent copy button that transitions from a `Copy` icon to a green `Check` icon for `1500ms`.

### Pillar 7: URL-as-State Synchronization
* Mirror transient view state in URL query parameters:
  * `?q=payment&status=failed&sort=amount&dir=desc&page=2&pageSize=25&tab=logs`
  * Opening a detail drawer can sync `?inspect=inv_9823` so refreshing the browser keeps the exact drawer open.

### Pillar 8: Fault Tolerance & Empty State Taxonomy
* Never render `null` or a raw error stack trace when data is missing or fails.
* Always distinguish between:
  1. **No Data Created Yet (Onboarding Empty State):** Explain value proposition + Primary `"Create First [Item]"` button + secondary `"Import CSV / Read Docs"` link.
  2. **No Matches for Active Filter (Search Empty State):** `"No items match filter 'status: archived' and search 'stripe'"` + `"Reset Filters"` button.
  3. **Partial Failure (Widget Error Boundary):** Card stays in grid layout, displays subtle warning icon, human-readable message, and `"Try Again"` button that re-triggers only that query.

---

## 3. Recommended Modern Ecosystem Stack (When Building in React/Next.js)

When the user's project allows choosing or adding libraries, prefer these industry-standard building blocks:
* **UI Primitives & Styling:** `shadcn/ui` + `@radix-ui/*` + `tailwindcss` + `lucide-react`
* **Data Tables:** `@tanstack/react-table` + `@tanstack/react-virtual`
* **Async State & Optimistic Updates:** `@tanstack/react-query`
* **Command Menu:** `cmdk`
* **Toast Notifications:** `sonner`
* **Forms & Validation:** `react-hook-form` + `zod`
* **URL State Sync:** `nuqs` (or custom URLSearchParams hook)
