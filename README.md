# ActionSnap

**ActionSnap** is a lightweight, always-on-top Windows desktop assistant powered by **Gemma 4** that turns confusing screens, error dialogs, leases, bank notices, bills, and medicine labels into clear, plain-language, actionable guidance.

Every snap returns three structured cards designed with **Google Material Design 3**:
1. **What it says** — plain-language summary in everyday words.
2. **What to watch out for** — highlighted fees, penalties, deadlines, and risky clauses with severity badges.
3. **What to do next** — interactive step-by-step checklist.

## Phase 1 Features (MVP Core Vertical Slice)

- **Google Colab Gemma 4 Backend (Default — Free GPU):** Ready-to-run [colab/actionsnap_gemma4_colab.ipynb](colab/actionsnap_gemma4_colab.ipynb) notebook running Ollama + Gemma 4 (`gemma4:e4b` / `gemma4:e2b` / `gemma4:12b` / `gemma4:26b` / `gemma4:31b`) over a secure Cloudflare Quick Tunnel with bearer-token auth (optional Gemini API switch also supported in Settings)
- Always-on-top draggable **Floating Mini-Pill** (`WDA_EXCLUDEFROMCAPTURE` so it hides itself from screen captures)
- Multi-monitor DPI-aware **Region Snip** overlay (`Esc` to cancel)
- **Image Upload / Drag-and-Drop** (`.png`, `.jpg`, `.jpeg`, `.webp`, `.bmp`) onto the floating pill
- **Clipboard Paste** (`Ctrl+V`)
- Validated structured JSON schema parsing with fence stripping & single-shot JSON repair fallback
- **Compact Always-on-Top Result Panel** with Material Design 3 tonal cards, category chip, domain disclaimers, interactive checklist, progress indicator, searchable language picker (pinned Top 15 + recently used), Copy as Markdown, and skeleton loading states
- **Settings Dialog** with secure token/key storage in **Windows Credential Manager** (`keyring`), async connection test, model selection, default language, and Light/Dark/System Material 3 theme switching

## Quick Start (Google Colab + Windows Desktop)

### 1. Start Gemma 4 in Google Colab
1. Upload [colab/actionsnap_gemma4_colab.ipynb](colab/actionsnap_gemma4_colab.ipynb) to [Google Colab](https://colab.research.google.com/).
2. Select **Runtime → Change runtime type → T4 GPU** (or L4 / A100).
3. Click **Runtime → Run all**.
4. Copy the **Colab Server URL** (`https://....trycloudflare.com`) and **Access Token** printed in **Step 5**.

### 2. Run ActionSnap on Windows (Command Prompt)
```cmd
cd /d "c:\Users\mahib\OneDrive\Desktop\Actionsnap" && .venv\Scripts\python.exe -m actionsnap.main
```
Open **Settings (⚙) → Google Colab (GPU)**, paste the Colab Server URL and Access Token, click **Test Connection**, and click **Save Settings**.

## Running Tests

```cmd
cd /d "c:\Users\mahib\OneDrive\Desktop\Actionsnap" && .venv\Scripts\python.exe -m pytest
```

## Project Documentation

- [PRD.md](PRD.md) — Product Requirements Document
- [Architecture.md](Architecture.md) — Software Architecture Document
- [colab/actionsnap_gemma4_colab.ipynb](colab/actionsnap_gemma4_colab.ipynb) — Google Colab Gemma 4 GPU Server Notebook
