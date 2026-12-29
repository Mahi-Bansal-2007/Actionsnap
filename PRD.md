# ActionSnap — Product Requirements Document (PRD)

**Version:** 1.0 (Prototype / v1)  
**Target Platform:** Windows 10/11 (Desktop — Windows-only)  
**Tech Stack:** Python 3.12+, PySide6, Gemma 4 APIs (Google Gemini API + Optional Local Ollama)  
**Distribution:** Developer-run Python prototype (`uv` / `pip`); standalone packaging deferred to post-v1.

---

## 1. Executive Summary

**ActionSnap** is a lightweight, always-on-top Windows desktop assistant that turns confusing screens and documents into clear, plain-language, actionable guidance.

Every day, millions of people—especially non-native English speakers—encounter high-stakes, jargon-heavy text: cryptic software error dialogs, dense rental lease clauses, bank overdraft notices, prescription medicine labels, and utility shutoff bills. Rather than guessing, missing a deadline, or paying avoidable fees, users can either click ActionSnap's floating on-screen widget to capture what they are looking at or drop in a photo/PDF, pick their preferred language, and immediately receive three clear outputs:

1. **What it says** — a jargon-free summary in everyday words.
2. **What to watch out for** — highlighted fees, penalties, deadlines, and risky clauses.
3. **What to do next** — a short, interactive step-by-step checklist.

---

## 2. Problem Statement & Target Users

### 2.1 The Problem
- **Cognitive & Language Barrier:** Official notices, legal clauses, medical instructions, and technical error screens are written in dense, formal, or technical English.
- **Fragmented Workflow:** Today, users must take a screenshot, open a browser, upload it to a generic chatbot, write a good prompt, translate the response, and still parse out what actually matters.
- **High Stakes of Misunderstanding:** Ignoring a 10-day cure period in a lease, misreading a dosage warning on a medicine label, or overlooking a bank fee notice carries real financial, legal, or health consequences.
- **Privacy Concerns:** Users are understandably hesitant to send bank statements, IDs, or medical labels to cloud AI without control over sensitive fields or a local option.

### 2.2 Target Personas
1. **Non-Native English Speaker Managing Everyday Life** — Needs to understand a rental agreement clause, utility bill, or bank notice in Spanish, Hindi, Mandarin, Arabic, Tagalog, etc., without missing deadlines or hidden fees.
2. **Everyday Windows User Facing Technical Friction** — Sees a confusing Windows/app error dialog, installer prompt, or browser security warning and wants to know if it is safe and what button to click.
3. **Caregiver or Patient Reading Medical Documents** — Uploads a photo of a prescription bottle or discharge summary to verify dosage schedules and key warnings in plain language.

---

## 3. Product Goals & Non-Goals

### 3.1 Goals (v1 Prototype)
- **Zero-Friction Capture:** Go from "I'm confused by what's on my screen" to a clear 3-part answer in **2 clicks or 1 hotkey**.
- **Action-First Output:** Always structure responses into *What it says*, *What to watch out for*, and *What to do next*—never walls of text.
- **Accessible by Default:** Support any language Gemma 4 supports (with 15 pinned common languages), plain-language reading level, and optional Windows Read-Aloud (TTS).
- **Privacy-Conscious:** Offer pre-send visual redaction (blur/blackout brush), an **Incognito Snap** mode (nothing saved locally), and an optional **Local Ollama** backend for offline/private processing.
- **Fast Prototype Velocity:** Clean Python/`uv` project structure that runs reliably on Windows 10/11 without heavy cloud infrastructure.

### 3.2 Non-Goals (Out of Scope for v1)
- macOS or Linux support (ActionSnap is Windows-only permanently).
- Custom hosted backend proxy, user accounts, subscriptions, or cloud sync.
- Standalone `.exe` installer / MSIX packaging and auto-updater (deferred to post-v1).
- Full UI localization of app menus/buttons (v1 translates AI output; UI chrome remains English).
- Multi-document workspace or full open-ended chat assistant (follow-ups are capped to lightweight contextual Q&A on the active snap).

---

## 4. Core User Flows

### Flow A: Always-on-Top Screen Capture (Primary Flow)
1. User sees a confusing dialog, web page, or PDF on their Windows screen.
2. User clicks ActionSnap's **floating mini-pill** (always on top, draggable to any screen edge) or presses the global hotkey (default: `Ctrl+Shift+Space`).
3. User picks a capture mode from the quick menu (or triggers default Region Snip):
   - **Region Snip:** Dimmed overlay lets user drag a rectangle over any part of any monitor.
   - **Active Window:** Captures the currently focused window in one click.
   - **Full Screen:** Captures the active monitor in one click.
4. *(Optional)* If **Preview & Redact** is enabled (or toggled on), a quick preview pops up where the user can drag a blackout/blur brush over sensitive info (SSN, account numbers, names) before sending.
5. ActionSnap sends the image + target language to the configured Gemma 4 provider (Gemini API or Local Ollama).
6. A **compact always-on-top Result Panel** opens next to the widget displaying the 3 structured sections.
7. User reads (or clicks **Read Aloud**), checks off items in *What to do next*, or asks 1–2 quick follow-up questions.

### Flow B: File Upload / Drag-and-Drop / Clipboard Paste
1. User opens the **Full Window** (from the floating widget or system tray) or drags a file directly onto the floating widget.
2. Supported inputs:
   - Images: `.png`, `.jpg`, `.jpeg`, `.webp`, `.bmp`
   - Documents: `.pdf` (rendered to page images; user can select specific pages or analyze up to N pages, default max 5 pages in v1)
   - Clipboard: `Ctrl+V` pastes an image from the Windows clipboard.
3. User optionally redacts sensitive regions, selects output language, and clicks **Analyze**.
4. Result appears in the Result Panel / Full Window and is saved to local history (unless **Incognito Snap** is active).

### Flow C: Revisit History & Resume Checklist
1. User opens the **Full Window → History** tab.
2. User filters by category (e.g., Bill/Finance, Lease/Legal, Medical, Tech Error, General) or searches by keyword.
3. Clicking a past snap restores its 3-part breakdown and checklist progress so the user can check off completed steps (e.g., "Called utility provider", "Paid balance before Friday").

---

## 5. Functional Requirements

### 5.1 Input & Screen Capture
| ID | Requirement | Priority |
|---|---|---|
| FR-01 | **Floating Always-on-Top Widget:** Compact, draggable mini-pill that stays above other Windows applications without stealing focus until clicked. Must exclude itself from screen captures (`WDA_EXCLUDEFROMCAPTURE`). | P0 |
| FR-02 | **Region Snip:** Crosshair overlay supporting multi-monitor setups and Windows per-monitor DPI scaling. `Esc` cancels cleanly. | P0 |
| FR-03 | **Active Window & Full Screen Capture:** One-click capture of the foreground window or current display. | P0 |
| FR-04 | **Global Hotkey:** Configurable Windows global hotkey (default `Ctrl+Shift+Space`) to trigger capture even when the widget is minimized to tray. | P1 |
| FR-05 | **File Upload & Drag-and-Drop:** Support PNG, JPG/JPEG, WEBP, BMP, and PDF files via file picker or drag-and-drop onto the Full Window or floating widget. | P0 |
| FR-06 | **PDF Page Handling:** Render PDF pages to images locally; for multi-page PDFs, allow selecting pages (up to 5 pages per analysis in v1 to stay within latency/context budgets). | P0 |
| FR-07 | **Clipboard Paste:** Support `Ctrl+V` to analyze an image currently in the Windows clipboard. | P0 |

### 5.2 Privacy & Pre-Send Redaction
| ID | Requirement | Priority |
|---|---|---|
| FR-08 | **Redaction Brush Preview:** Lightweight preview dialog allowing users to draw solid black/blur rectangles or brush strokes over sensitive areas before sending the image to an AI provider. | P0 |
| FR-09 | **Incognito Snap Mode:** One-click toggle (on both widget and preview) that guarantees zero local disk writes (no SQLite record, no saved thumbnail) and optionally prefers Local Ollama if configured. | P0 |
| FR-10 | **Local-Only Provider Option:** Users can switch from Google Gemini API to a local Ollama Gemma 4 endpoint in Settings or per-snap so sensitive documents never leave the device. | P0 |

### 5.3 AI Analysis & Structured Output (Gemma 4)
| ID | Requirement | Priority |
|---|---|---|
| FR-11 | **Structured 3-Part Output:** Every analysis must return a validated JSON structure rendered as three distinct UI cards: **What it says**, **What to watch out for**, and **What to do next**. | P0 |
| FR-12 | **Risk & Deadline Highlighting:** *What to watch out for* items include a severity tag (`high` / `medium` / `low`), type (`fee`, `penalty`, `deadline`, `risk_clause`, `warning`), and extracted date/amount when present. | P0 |
| FR-13 | **Interactive Checklist:** *What to do next* returns 2–6 concise, imperative steps rendered as checkable items whose state persists in local SQLite (when not in Incognito mode). | P0 |
| FR-14 | **Document Category Detection:** Automatically classify the snap (`error_message`, `rental_legal`, `bank_finance`, `medicine_health`, `utility_bill`, `other`) to tailor tone, badges, and disclaimers. | P1 |
| FR-15 | **Domain Safety Disclaimers:** Automatically display a clear, non-intrusive disclaimer banner when a document is classified as medical, legal, or financial (e.g., *"Informational summary only—verify dosage with your pharmacist/doctor"*). | P0 |
| FR-16 | **Quality / Unreadable Image Handling:** If the image is too blurry, cropped, or contains no readable text/UI, return a friendly guidance message explaining what to re-capture instead of hallucinating. | P0 |
| FR-17 | **Contextual Follow-Up Q&A:** Allow the user to ask 1–2 short follow-up questions about the current snap (e.g., *"What happens if I pay 2 days late?"*) directly inside the Result Panel, grounded in the original image and analysis. | P1 |
| FR-18 | **Re-translate / Switch Language:** Changing the language dropdown in the Result Panel re-runs or translates the current snap into the newly chosen language without re-capturing. | P1 |

### 5.4 Languages & Accessibility
| ID | Requirement | Priority |
|---|---|---|
| FR-19 | **Language Picker:** Searchable dropdown supporting any language Gemma 4 handles, with a pinned **Top 15** section (English, Spanish, Hindi, Mandarin Chinese, Arabic, Tagalog, Vietnamese, French, Portuguese, Russian, Korean, Japanese, Urdu, Bengali, Punjabi) + recently used languages. | P0 |
| FR-20 | **Plain-Language Reading Level:** Prompts enforce short sentences, everyday vocabulary (roughly 6th–8th grade reading level), and explicit explanations of any unavoidable jargon (e.g., *"deductible (the amount you pay before insurance starts)"*). | P0 |
| FR-21 | **Read-Aloud (Windows TTS):** Play/Pause/Stop button on the Result Panel (and per-section) using native Windows Speech / `QTextToSpeech` matching the selected output language where an installed voice is available, with graceful fallback messaging if a language voice pack is missing. | P1 |
| FR-22 | **Copy & Export:** One-click copy of the plain-language summary + checklist as clean text/Markdown. | P1 |

### 5.5 Local History, Settings & System Integration
| ID | Requirement | Priority |
|---|---|---|
| FR-23 | **Local SQLite History:** Store past snaps (timestamp, category, language, structured JSON result, checklist completion state, and optional compressed thumbnail—togglable in Settings). | P0 |
| FR-24 | **History Management:** Search by text, filter by category, delete individual entries, or **Clear All History**. | P1 |
| FR-25 | **Settings & API Key Management:** Configure Google Gemini API key (stored securely in Windows Credential Manager via `keyring`, never plaintext), select Gemini Gemma 4 model ID, configure Local Ollama base URL & model name, test connection, set default language, toggle thumbnail saving, and toggle pre-send redaction preview. | P0 |
| FR-26 | **System Tray Integration:** Minimize to Windows system tray with quick actions (Snip Screen, Open Full Window, Toggle Floating Widget, Incognito Mode, Quit). | P1 |

---

## 6. Non-Functional Requirements

| Category | Target / Constraint |
|---|---|
| **Responsiveness (UI)** | All screen captures, PDF renders, and AI API calls run off the Qt main thread (`QThreadPool` / `QRunnable` or `QThread`). The UI must never freeze. |
| **Latency** | Screen snip to preview: `< 300ms`. Gemini API Gemma 4 analysis: target `2–6s` (with clear animated loading state + cancel button). Local Ollama: depends on user hardware; show progress & allow cancellation. |
| **Privacy & Security** | API keys stored in Windows Credential Manager (`keyring`). Incognito snaps leave zero traces on disk (in-memory bytes only). No telemetry or analytics sent anywhere. |
| **Reliability** | Graceful error messages for invalid API keys, rate limits (429), offline network, or unreachable Ollama server—with a one-click prompt to switch providers or open Settings. |
| **Display Support** | Correct coordinate mapping on Windows multi-monitor setups with mixed DPI scaling (e.g., 100% + 150% displays). |

---

## 7. Success Metrics (Prototype Evaluation)

- **Time-to-Clarity:** Under 10 seconds from clicking the widget to reading the 3-part result (cloud API).
- **Schema Compliance:** >98% of Gemma 4 responses parse cleanly into the 3-section JSON schema without user-visible formatting errors.
- **Accuracy on Core Scenarios:** Verified on a test suite of 15+ real-world samples across all 5 target categories (Windows/app error dialogs, rental lease clauses, bank fee notices, prescription labels, utility bills) in at least 3 non-English languages.
- **Zero Accidental Leaks in Incognito:** Verified that Incognito Snap creates 0 SQLite rows and 0 temp files left on disk.

---

## 8. Phased Delivery Plan

### Phase 1 — Core Vertical Slice (MVP)
- Project scaffold (`uv`, `pyproject.toml`, PySide6 app shell).
- Floating mini-pill widget + Region Snip overlay + Image upload + Clipboard paste.
- Provider abstraction with Google Gemini API (Gemma 4) + structured JSON schema parsing.
- Compact always-on-top Result Panel (3 cards + interactive checklist + language picker + disclaimers).
- Settings dialog with `keyring` API key storage.

### Phase 2 — Privacy, PDFs & Local Mode
- Pre-send Redaction Brush preview dialog.
- Incognito Snap mode.
- Local Ollama Gemma 4 provider + connection test.
- PDF rendering & page selection.
- Local SQLite history + Full Window (Upload / History / Settings).

### Phase 3 — Polish & Accessibility
- Active Window & Full Screen one-click capture + Global Hotkey + System Tray.
- Contextual Follow-Up Q&A (1–2 turns) inside the Result Panel.
- Windows Read-Aloud (TTS) integration.
- Multi-monitor DPI hardening & end-to-end testing across the 5 document categories.

### Post-v1 Roadmap (Deferred)
- Standalone Windows installer (PyInstaller / Nuitka + Inno Setup).
- Optional automatic PII detection (highlight phone/account numbers for one-click redaction).
- Full UI localization (app menus/buttons in user's chosen language).
- Export checklist to Windows To Do / Reminders.
