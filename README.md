# ActionSnap

**ActionSnap** is a lightweight, always-on-top Windows desktop assistant powered by **Gemma 4** that turns confusing screens, error dialogs, leases, bank notices, bills, and medicine labels into clear, plain-language, actionable guidance.

Every snap returns three structured cards designed with **Google Material Design 3**:
1. **What it says** — plain-language summary in everyday words.
2. **What to watch out for** — highlighted fees, penalties, deadlines, and risky clauses with severity badges.
3. **What to do next** — interactive step-by-step checklist.

## Phase 1 Features (MVP Core Vertical Slice)

- Always-on-top draggable **Floating Mini-Pill** (`WDA_EXCLUDEFROMCAPTURE` so it hides itself from screen captures)
- Multi-monitor DPI-aware **Region Snip** overlay (`Esc` to cancel)
- **Image Upload / Drag-and-Drop** (`.png`, `.jpg`, `.jpeg`, `.webp`, `.bmp`) onto the floating pill
- **Clipboard Paste** (`Ctrl+V`)
- **Gemma 4 via Google Gemini API** (`google-genai`, configurable model IDs such as `gemma-4-31b-it` and `gemma-4-26b-a4b-it`)
- Validated structured JSON schema parsing with fence stripping & JSON repair fallback
- **Compact Always-on-Top Result Panel** with Material Design 3 tonal cards, category chip, domain disclaimers, interactive checklist, progress indicator, searchable language picker (pinned Top 15 + recently used), Copy as Markdown, and skeleton loading states
- **Settings Dialog** with secure API key storage in **Windows Credential Manager** (`keyring`), connection test, model selection, default language, and Light/Dark/System theme switching

## Quick Start (Windows 10/11, Python 3.12+)

Using `uv`:
```powershell
uv venv
uv pip install -e ".[dev]"
uv run actionsnap
```

Or using standard `python`:
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
python -m actionsnap
```

## Running Tests

```powershell
pytest
```

## Project Documentation

- [PRD.md](PRD.md) — Product Requirements Document
- [Architecture.md](Architecture.md) — Software Architecture Document

## Roadmap

- **Phase 1 (Current):** Core vertical slice — floating pill, region snip, upload/paste, Gemini Gemma 4 analysis, M3 Result Panel, Settings (`keyring`).
- **Phase 2:** Pre-send Redaction Brush, Incognito Snap mode, Local Ollama Gemma 4 backend, PDF rendering & page selection, SQLite History + Full Window.
- **Phase 3:** Active Window & Full Screen one-click capture, global hotkey (`Ctrl+Shift+Space`), System Tray, Contextual Follow-Up Q&A, Windows Read-Aloud (TTS).
