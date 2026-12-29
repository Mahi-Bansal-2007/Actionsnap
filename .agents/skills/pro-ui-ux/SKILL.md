---
name: pro-ui-ux
description: >-
  Designs, generates, refactors, and audits production-grade, professional web
  application UI and UX (Linear, Stripe, and Vercel quality). Use this skill
  whenever the user asks to create, generate, style, polish, or review web UI,
  frontend pages, dashboards, data tables, forms, modals, or user workflows so
  the output includes out-of-the-box professional UX components (skeleton
  loaders, optimistic UI, keyboard navigation, command palettes, sticky data
  grids, dirty-form guards, undo toasts, error boundaries, and empty states).
---

# Professional Web App UI/UX Skill (`pro-ui-ux`)

Never generate bare-bones "happy-path only" CRUD interfaces. Whenever building or refactoring a web UI, apply the patterns in this skill so the application feels **complete, responsive, resilient, and production-ready** out of the box.

---

## Core Execution Workflow

Follow these 4 steps whenever generating or updating frontend UI/UX:

### Step 1: Classify the Target View & Interaction Model
Before writing code, identify which archetypes the request involves:
1. **Data-Dense View (Tables, Lists, Feeds):** Requires pagination/virtualization, sticky headers with scroll shadows, `tabular-nums`, bulk selection dock, and column controls.
2. **Form / Mutation Workflow:** Requires on-blur inline validation, anti-double-submit loading buttons, dirty-state unsaved change guards, and auto-save or clear toast feedback.
3. **Application Shell / Navigation:** Requires a `Cmd + K` / `Ctrl + K` command palette, single-key shortcuts, collapsible responsive sidebar, breadcrumbs, and URL-synced state.
4. **Dashboard / Async View:** Requires geometry-matched skeleton loaders, top-of-page progress indicator, component-level error boundaries with retry, and 4-tier empty states.

---

### Step 2: Enforce Non-Negotiable Out-of-the-Box UX Rules

Every UI component or page you generate **must** implement these baseline behaviors automatically (even if the user did not explicitly ask for them):

#### 1. Asynchronous & Loading States (Zero Layout Shift)
* **No Blank Flashes or Blocking Spinners:** Never render an empty `div` or a centered text `"Loading..."`. Always render a **geometry-matched Skeleton Loader** that mirrors the exact row height, avatar size, and card dimensions of the loaded view.
* **Determinate & ETA Progress:** For uploads, exports, or multi-step batch tasks, render a progress bar showing percentage, step count (`Step 2 of 4`), and estimated time remaining (ETA).
* **Optimistic UI Mutations:** For quick toggles (starring, status changes, archiving, reordering), update local UI state on frame 1 before the network request resolves, and roll back with an error toast only if the request fails.

#### 2. Dense Data Grids & Tables
* **Typography & Alignment:** Apply `font-variant-numeric: tabular-nums` (`tabular-nums` in Tailwind) to all numeric columns, prices, dates, IDs, and metrics. Right-align numeric columns; left-align text; center status badges.
* **Sticky Context:** Keep table headers (`<thead>`) sticky during vertical scroll and keep primary identifier/action columns sticky during horizontal scroll with subtle scroll shadows.
* **Pagination & Counts:** Include page-size selectors (`10 / 25 / 50 / 100`), exact item range (`Showing 1–25 of 1,420`), and previous/next controls with boundary disable states.
* **Bulk Selection Dock:** When rows have checkboxes, render a floating bottom action bar (`"3 selected • [Export] [Archive] [Delete] [Clear]"`) when 1+ items are selected.

#### 3. Keyboard Ergonomics & Power Controls
* **Global Command Palette (`Cmd + K` / `Ctrl + K`):** Provide quick keyboard access to navigation, search, and primary actions.
* **Single-Key & List Navigation:** Support `/` to focus search, `C` or `N` for primary creation, `J`/`K` or `↑`/`↓` to traverse list items, and `Esc` to close overlays.
* **Visible Shortcut Hints:** Render `<kbd>` shortcut badges inside buttons, menu items, and tooltips (e.g., `Save ⌘S`).
* **Focus Management:** Trap keyboard `Tab` focus inside open modals/drawers and restore focus to the trigger button when closed.

#### 4. Form Integrity & Defensive UX
* **On-Blur Validation:** Validate fields `onBlur` or after the first submit attempt—never show red error text on the first keystroke while the user is still typing.
* **Anti-Double-Submit:** Disable the submit button immediately upon click and swap the label/icon for an inline spinner (`"Saving..."`).
* **Dirty State Guard:** Track `isDirty` on forms; warn the user before closing a dirty modal or navigating away with unsaved changes.

#### 5. Reversible Actions & Notification Polish
* **Undo Toast Queue:** Prefer optimistic soft-deletes with an actionable toast (`"Project archived • [Undo]"`) over disruptive native `window.confirm()` dialogs.
* **High-Stakes Destructive Guard:** For irreversible deletions (e.g., deleting a workspace), require a confirmation modal with a red destructive button and typed resource-name verification.
* **Micro-Interactions:** Include copy-to-clipboard checkmark feedback (`"Copied!"` for 1.5s), text truncation (`truncate`) with hover tooltips, and `ease-out` transitions (`150ms–200ms`).

#### 6. Complete Edge States (The 4-State Taxonomy)
Every data-driven component must explicitly handle all 4 non-happy states:
1. **First-Run Empty State:** Illustration/icon + encouraging explanation + primary CTA button (`"Create your first..."`).
2. **Zero-Results Filter/Search State:** Shows the active query/filter that matched nothing + a `"Clear all filters"` escape button.
3. **Component-Level Error Boundary:** Inline error card with error summary + a `"Retry"` button (never crash the whole page).
4. **Offline / Stale Sync Indicator:** Subtle badge when network connection drops or background revalidation is running.

---

### Step 3: Consult Detailed Patterns & Code Recipes

When implementing specific complex components, read the reference files in this skill:

* **Architectural & Component Specifications:** Read [component-patterns.md](./references/component-patterns.md) for deep design tokens, spatial layout rules, URL state synchronization, and overlay collision behavior.
* **Ready-to-Use Code Recipes:** Read [code-recipes.md](./references/code-recipes.md) for drop-in patterns (Skeleton Loaders, Optimistic Mutation + Undo Toast, Command Palette, Sticky Data Table with Bulk Dock, Dirty Form Guard, and Copy Button).

---

### Step 4: Verify Against the Production UI Audit Checklist

Before finishing your response or presenting generated UI code to the user, verify your implementation against [ui-audit-checklist.md](./references/ui-audit-checklist.md). Ensure zero raw `alert()`/`confirm()` calls, zero unstyled loading texts, and complete keyboard/focus support.
