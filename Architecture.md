# ActionSnap — Software Architecture Document

**Version:** 1.0 (Prototype / v1)  
**Target OS:** Windows 10/11 (Windows-only)  
**Language & UI:** Python 3.12+, PySide6 (Qt 6)  
**AI Backend:** Gemma 4 via Google Gemini API (`google-genai`) + Optional Local Ollama (`httpx`)

---

## 1. Architectural Overview

ActionSnap is a **local-first, single-process Windows desktop application** built with **PySide6** following a clean **Layered / MVVM-inspired architecture**. All UI rendering happens on the Qt main thread, while screen/PDF processing, image redaction encoding, SQLite I/O, and Gemma 4 network calls execute asynchronously on worker threads via `QThreadPool` and Qt Signals/Slots.

### High-Level Component Diagram

```mermaid
flowchart TB
    subgraph UI["Presentation Layer (PySide6 - Main Thread)"]
        Widget["Floating Mini-Pill Widget\n(Always-on-Top, WDA_EXCLUDEFROMCAPTURE)"]
        Snip["Region Snip Overlay\n(Multi-Monitor DPI-Aware)"]
        Redact["Preview & Redact Dialog\n(Brush / Box Masking)"]
        Panel["Compact Result Panel\n(3 Cards, Checklist, TTS, Follow-up)"]
        MainWin["Full Window\n(Upload / History / Settings)"]
        Tray["Windows System Tray &\nGlobal Hotkey Listener"]
    end

    subgraph App["Application / Orchestration Layer"]
        Ctrl["SnapController\n(Workflow Coordinator)"]
        Worker["QThreadPool Workers\n(Async Capture, Render, Inference)"]
    end

    subgraph Services["Core Services Layer"]
        Capture["CaptureService\n(mss + Win32 Window/DPI)"]
        DocProc["DocumentService\n(Pillow + pypdfium2 PDF Render)"]
        TTS["SpeechService\n(PySide6 QTextToSpeech / Windows SAPI)"]
        AI["InferenceRouter\n(Prompting, Schema Validation, Repair)"]
    end

    subgraph Providers["AI Providers (Gemma 4)"]
        Gemini["GeminiGemmaProvider\n(google-genai SDK)"]
        Ollama["OllamaGemmaProvider\n(httpx -> localhost:11434)"]
    end

    subgraph Storage["Local Persistence & OS Security"]
        DB["SQLite Repository\n(%LOCALAPPDATA%\\ActionSnap\\actionsnap.db)"]
        Keyring["Windows Credential Manager\n(keyring)"]
        Config["Settings JSON\n(%LOCALAPPDATA%\\ActionSnap\\config.json)"]
    end

    Widget --> Ctrl
    Snip --> Ctrl
    Redact --> Ctrl
    Panel --> Ctrl
    MainWin --> Ctrl
    Tray --> Ctrl

    Ctrl --> Worker
    Worker --> Capture
    Worker --> DocProc
    Worker --> AI
    Panel --> TTS

    AI --> Gemini
    AI --> Ollama

    Ctrl --> DB
    Ctrl --> Config
    Gemini --> Keyring
```

---

## 2. Technology Stack & Dependencies

| Layer | Library / Tool | Rationale |
|---|---|---|
| **Runtime & Packaging** | Python 3.12+, `uv`, `pyproject.toml` | Fast, reproducible virtualenvs for prototype development. |
| **GUI Framework** | `PySide6` (+ `PySide6-Addons` for `QTextToSpeech`) | Native Windows look/feel, rich overlay/widget control, built-in Qt signals/slots and TTS. |
| **Windows Native APIs** | `ctypes` (`user32`, `dwmapi`, `shcore`) | Zero extra C-extension friction for `WDA_EXCLUDEFROMCAPTURE`, global hotkeys (`RegisterHotKey`), and foreground window bounds. |
| **Screen Capture** | `mss` | Ultra-fast, lightweight multi-monitor screen capture on Windows with exact virtual-screen coordinates. |
| **Image Processing** | `Pillow` | Image resizing/compression, applying redaction masks, thumbnail generation, PNG/JPEG encoding. |
| **PDF Rendering** | `pypdfium2` | Fast, permissively licensed (Apache-2.0) PDF-to-PIL-image rendering with no external binaries. |
| **Cloud Gemma 4 SDK** | `google-genai` | Official Google GenAI Python SDK for calling hosted Gemma 4 multimodal endpoints. |
| **Local Gemma 4 Client** | `httpx` | Clean HTTP client with timeouts and cancellation for local Ollama REST API (`/api/chat`). |
| **Schema Validation** | `pydantic` v2 | Strict validation of Gemma 4 structured JSON outputs, settings, and domain models. |
| **Local Database** | `sqlite3` (stdlib) | Zero-dependency, reliable local storage for history and interactive checklist state. |
| **Secret Storage** | `keyring` | Uses Windows Credential Manager natively for BYOK Gemini API keys. |

---

## 3. Repository & Module Structure

```text
actionsnap/
├── pyproject.toml
├── README.md
├── PRD.md
├── Architecture.md
├── src/
│   └── actionsnap/
│       ├── __init__.py
│       ├── main.py                  # App bootstrap, DPI policy, single-instance lock
│       ├── models/
│       │   ├── snap.py              # Pydantic models: SnapAnalysis, RiskItem, ChecklistItem, FollowUpTurn
│       │   └── settings.py          # AppSettings Pydantic model + defaults
│       ├── core/
│       │   ├── controller.py        # SnapController: coordinates capture -> redact -> AI -> DB -> UI
│       │   ├── workers.py           # QRunnable workers + Signal emitters
│       │   ├── win32_utils.py       # ctypes wrappers: WDA_EXCLUDEFROMCAPTURE, RegisterHotKey, active window rect
│       │   └── languages.py         # Top 15 pinned languages + full searchable list + BCP-47 tags for TTS
│       ├── services/
│       │   ├── capture_service.py   # Full screen, active window, region crop via mss
│       │   ├── document_service.py  # File validation, PDF page rendering (pypdfium2), image resizing/redaction
│       │   ├── speech_service.py    # QTextToSpeech wrapper with language voice matching
│       │   └── ai/
│       │       ├── base.py          # InferenceProvider Protocol + custom exceptions
│       │       ├── prompts.py       # System prompt, JSON schema instructions, follow-up prompt
│       │       ├── parser.py        # JSON extraction, Pydantic validation, single-shot repair
│       │       ├── gemini_provider.py # Hosted Gemma 4 via google-genai
│       │       ├── ollama_provider.py # Local Gemma 4 via Ollama /api/chat
│       │       └── router.py        # Selects active provider, handles retries & Incognito preference
│       ├── storage/
│       │   ├── database.py          # SQLite schema initialization, migrations, CRUD
│       │   ├── credentials.py       # keyring wrapper for Gemini API key
│       │   └── config_store.py      # Load/save config.json in %LOCALAPPDATA%\ActionSnap
│       └── ui/
│           ├── theme.py             # QSS stylesheet, color tokens (severity badges, cards, dark/light)
│           ├── floating_widget.py   # Always-on-top draggable mini-pill + quick action menu
│           ├── snip_overlay.py      # Full virtual-desktop rubber-band selector
│           ├── redact_dialog.py     # Interactive canvas to draw blackout/blur masks before send
│           ├── result_panel.py      # Compact always-on-top panel (3 cards, checklist, TTS, follow-up)
│           ├── main_window.py       # Full window with Upload, History, and Settings tabs
│           └── tray.py              # QSystemTrayIcon + context menu
└── tests/
    ├── test_parser.py               # JSON extraction, malformed output repair, edge cases
    ├── test_database.py             # SQLite CRUD, checklist toggling, incognito guarantee
    ├── test_document_service.py     # Image resizing, PDF page rendering, redaction compositing
    └── fixtures/                    # Sample test images/JSONs for the 5 document categories
```

---

## 4. Key Architectural Flows

### 4.1 Screen Capture & Analysis Sequence

```mermaid
sequenceDiagram
    actor User
    participant Widget as FloatingWidget / Hotkey
    participant Overlay as SnipOverlay
    participant Redact as RedactDialog (Optional)
    participant Ctrl as SnapController
    participant Worker as AnalysisWorker (QThreadPool)
    participant AI as InferenceRouter (Gemma 4)
    participant DB as SQLiteRepository
    participant Panel as ResultPanel

    User->>Widget: Click Snip (or Ctrl+Shift+Space)
    Widget->>Overlay: Open full virtual-desktop overlay
    Note over Widget,Overlay: Widget uses WDA_EXCLUDEFROMCAPTURE so it never appears in captures
    User->>Overlay: Drag selection rectangle
    Overlay->>Ctrl: Emit cropped PIL Image (in memory)
    alt Redaction Preview Enabled
        Ctrl->>Redact: Show image preview + blackout brush
        User->>Redact: Paint sensitive areas & click Analyze
        Redact->>Ctrl: Emit redacted image bytes + language + incognito flag
    end
    Ctrl->>Panel: Show compact panel in Loading state
    Ctrl->>Worker: Dispatch AnalysisWorker(images, language, provider)
    Worker->>AI: Call Gemma 4 (Gemini API or Ollama)
    AI-->>Worker: Validated SnapAnalysis (Pydantic)
    Worker-->>Ctrl: Emit analysis_ready(SnapAnalysis)
    alt Not Incognito
        Ctrl->>DB: Save snap + checklist items (+ optional thumbnail)
    end
    Ctrl->>Panel: Render 3 cards, disclaimers & interactive checklist
```

---

## 5. Detailed Component Design

### 5.1 Windows-Native Integration (`core/win32_utils.py`)
Because ActionSnap is Windows-only, we directly leverage three lightweight Win32 capabilities via `ctypes`:
1. **Self-Hiding from Captures:** Apply `SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE)` (`0x00000011`, supported on Windows 10 2004+ / Windows 11) to the Floating Widget and Result Panel. This prevents ActionSnap's own UI from appearing in full-screen or active-window captures without needing to hide/flicker windows.
2. **Global Hotkey Registration:** Register a system-wide hotkey (default `Ctrl+Shift+Space`) via `RegisterHotKey` and intercept `WM_HOTKEY` in a `QAbstractNativeEventFilter` installed on `QApplication`. This avoids polling or external keyboard-hook libraries that trigger antivirus false positives.
3. **Active Window Bounds & DPI:** Use `GetForegroundWindow()` + `DwmGetWindowAttribute(DWMWA_EXTENDED_FRAME_BOUNDS)` to capture the exact visible frame of the foreground window (excluding invisible Windows drop-shadow borders). Qt 6 enables Per-Monitor V2 DPI awareness by default; `SnipOverlay` maps logical Qt coordinates to physical `mss` pixel coordinates using each screen's `devicePixelRatio()`.

### 5.2 Document & Image Pipeline (`services/document_service.py`)
- **Normalization:** Before sending to Gemma 4, images are converted to RGB and downscaled if the longest edge exceeds `2048px` (preserving readability of small medicine/bill text while keeping payload size and latency low).
- **PDF Handling:** `pypdfium2` renders selected pages (default up to 5 pages, at ~150–200 DPI) into in-memory `PIL.Image` objects. No temporary image files are written to disk.
- **Pre-Send Redaction:** `RedactDialog` maintains a list of user-drawn rectangles/brush strokes in image coordinates. On confirm, Pillow composites solid opaque black blocks (or heavy Gaussian blur) directly onto an in-memory copy of the image before encoding to PNG/JPEG bytes.

### 5.3 Gemma 4 AI Layer (`services/ai/`)

#### Provider Abstraction
```python
class InferenceProvider(Protocol):
    name: str

    def analyze(
        self,
        images: list[bytes],
        target_language: str,
        system_prompt: str,
        user_prompt: str,
    ) -> str: ...

    def follow_up(
        self,
        images: list[bytes],
        prior_analysis_json: str,
        history: list[FollowUpTurn],
        question: str,
        target_language: str,
    ) -> str: ...

    def health_check(self) -> tuple[bool, str]: ...
```

- **`GeminiGemmaProvider`:** Uses `google-genai` (`genai.Client(api_key=...)`) targeting the user-configured Gemma 4 model ID (default configurable in Settings, e.g., `gemma-4-31b-it` / latest available hosted Gemma 4 multimodal ID on Gemini API). Passes image bytes as `types.Part.from_bytes(data=..., mime_type="image/jpeg")`.
- **`OllamaGemmaProvider`:** Uses `httpx.Client` to `POST http://localhost:11434/api/chat` with base64-encoded images and a user-configured local Gemma 4 vision model (e.g., `gemma4:latest` or user's pulled tag). Supports clean request timeouts and cancellation.

#### Structured Output Schema (`models/snap.py`)
Gemma 4 is prompted to return strict JSON matching this Pydantic schema:

```python
class RiskItem(BaseModel):
    title: str
    detail: str
    severity: Literal["high", "medium", "low"]
    kind: Literal["fee", "penalty", "deadline", "risk_clause", "warning", "other"]
    extracted_value: str | None = None  # e.g., "$45.00" or "Oct 15, 2026"

class ChecklistItem(BaseModel):
    step: str
    is_urgent: bool = False

class SnapAnalysis(BaseModel):
    readable: bool
    unreadable_reason: str | None = None
    category: Literal[
        "error_message",
        "rental_legal",
        "bank_finance",
        "medicine_health",
        "utility_bill",
        "other",
    ]
    title: str                          # Short 3-7 word heading in target language
    language: str                       # Output language name
    what_it_says: list[str]             # 2-4 plain-language bullet points
    what_to_watch_out_for: list[RiskItem]
    what_to_do_next: list[ChecklistItem] # 2-6 short imperative steps
    disclaimer_needed: bool             # True for medical, legal, financial docs
    disclaimer_text: str | None = None  # Plain-language disclaimer in target language
```

#### Parsing & Reliability Strategy (`parser.py`)
1. Strip markdown code fences (` ```json ... ``` `) if present and extract the outermost JSON object.
2. Validate against `SnapAnalysis.model_validate_json(...)`.
3. **Fallback / Repair:** If JSON parsing fails, run a single lightweight repair call (or fallback plain-text parser) so the user never sees raw JSON or a crash.
4. **Unreadable Guard:** If `readable == False`, the Result Panel displays a friendly re-capture tip using `unreadable_reason` (e.g., *"The photo is too blurry to read the dosage amount. Try holding the camera steady in brighter light."*).

#### Prompting Guardrails
- Enforce plain everyday language (6th–8th grade reading level) in the chosen `target_language`.
- Instruct the model to explain domain jargon in parentheses when it cannot be avoided.
- Instruct the model to **never invent** dates, fees, or dosages not visible in the image; if a number is partially cut off, flag it in `what_to_watch_out_for`.
- Always set `disclaimer_needed = true` for `medicine_health`, `rental_legal`, and `bank_finance`.

### 5.4 Speech / Read-Aloud (`services/speech_service.py`)
- Uses `PySide6.QtTextToSpeech.QTextToSpeech` backed by the native Windows SAPI / WinRT speech engine.
- Maps the selected output language to a BCP-47 locale (e.g., `es-ES`/`es-MX`, `hi-IN`, `zh-CN`, `ar-SA`).
- If Windows has a matching voice installed, reads the active section or full 3-part result aloud with Play/Pause/Stop controls. If no matching Windows voice pack is installed, shows a subtle tooltip explaining how to add the language voice in Windows Settings.

### 5.5 Local Persistence & Privacy (`storage/`)

#### Storage Locations
All persistent files live under `%LOCALAPPDATA%\ActionSnap\`:
- `actionsnap.db` — SQLite database
- `config.json` — Non-sensitive preferences (default language, active provider, model IDs, hotkey, save_thumbnails flag, show_redact_preview flag)
- **API Key:** Stored exclusively in **Windows Credential Manager** via `keyring.set_password("ActionSnap", "gemini_api_key", key)`. Never written to `config.json` or logs.

#### SQLite Schema (`actionsnap.db`)
```sql
CREATE TABLE snaps (
    id TEXT PRIMARY KEY,              -- UUIDv4
    created_at TEXT NOT NULL,         -- ISO-8601 UTC
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    language TEXT NOT NULL,
    provider TEXT NOT NULL,           -- 'gemini' | 'ollama'
    analysis_json TEXT NOT NULL,      -- Serialized SnapAnalysis
    thumbnail_blob BLOB NULL          -- Optional small WebP/JPEG thumbnail (<= 320px), NULL if disabled
);

CREATE TABLE checklist_states (
    snap_id TEXT NOT NULL,
    step_index INTEGER NOT NULL,
    completed INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (snap_id, step_index),
    FOREIGN KEY (snap_id) REFERENCES snaps(id) ON DELETE CASCADE
);

CREATE TABLE follow_ups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    snap_id TEXT NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (snap_id) REFERENCES snaps(id) ON DELETE CASCADE
);
```

#### Incognito Snap Guarantee
When `incognito=True`:
- Captured/uploaded images remain strictly in RAM (`bytes` / `PIL.Image`) and are dereferenced when the Result Panel closes.
- `SnapController` skips all `SQLiteRepository` writes (including history, checklist persistence, and follow-up logs).
- If Local Ollama is configured and healthy, `InferenceRouter` can optionally auto-route Incognito snaps to Ollama (controlled by a setting, enabled by default when Ollama is configured).

---

## 6. UI Architecture & Window Behavior (PySide6)

| Window / Widget | Qt Window Flags | Responsibility |
|---|---|---|
| **Floating Mini-Pill** | `FramelessWindowHint \| WindowStaysOnTopHint \| Tool` | Compact draggable pill (Snap button, Upload drop target, Incognito dot, Expand button). Excluded from screen capture via Win32. |
| **Snip Overlay** | `FramelessWindowHint \| WindowStaysOnTopHint \| Tool` spanning virtual desktop | Displays frozen desktop snapshot across all monitors so even transient hover tooltips/menus can be snipped cleanly; draws translucent dim mask + selection box. |
| **Redact Dialog** | Modal `QDialog` | Shows captured/uploaded image with Blackout Brush, Undo, Reset, Language selector, Incognito toggle, and **Analyze** button. |
| **Compact Result Panel** | `WindowStaysOnTopHint \| Tool` (collapsible/pinnable) | Positioned near the floating pill without going off-screen. Displays 3 color-coded cards, severity badges, interactive checkboxes, Read-Aloud button, Copy button, Language switcher, Disclaimer banner, and 1–2 turn Follow-Up input. |
| **Full Window** | Standard `QMainWindow` | Tabbed interface: **Upload / Dropzone** (images, PDFs, clipboard), **History** (search, category filter, delete/clear), and **Settings** (API key, Gemini/Ollama config + Test Connection, language, privacy toggles). |
| **System Tray** | `QSystemTrayIcon` | Keeps app accessible when Full Window is closed; exposes quick actions and clean exit. |

---

## 7. Error Handling & Edge Cases

| Scenario | Handling Strategy |
|---|---|
| **Missing / Invalid Gemini API Key** | Detect before request (or on 401/403); show clear inline card in Result Panel with a button that opens Settings → API Key. |
| **Network Offline / Rate Limit (429)** | Surface friendly retry message; if Ollama is configured, offer a one-click **"Retry with Local Ollama"** button. |
| **Ollama Not Running / Model Missing** | Catch `httpx.ConnectError` / 404; display actionable message (e.g., *"Ollama isn't running on localhost:11434 — start Ollama or switch to Gemini API"*). |
| **Malformed JSON from Model** | Automatic single-shot JSON extraction + repair pass; if still invalid, fall back to displaying raw text in *What it says* with a warning banner. |
| **Blurry / Empty / Non-Text Image** | Model sets `readable: false`; UI shows a friendly re-capture card with tips instead of empty sections. |
| **Multi-Monitor Mixed DPI** | `SnipOverlay` queries `QGuiApplication.screens()` and maps logical selection rects via per-screen `devicePixelRatio()` into `mss` physical monitor coordinates. |
| **User Cancels Mid-Request** | Worker checks a cancellation token; late responses from cancelled jobs are ignored by `SnapController` via a monotonic `request_id`. |

---

## 8. Testing & Verification Strategy

1. **Unit Tests (`pytest`):**
   - `test_parser.py`: Valid JSON, fenced JSON, trailing commas/malformed JSON repair, `readable: false`, missing optional fields.
   - `test_document_service.py`: Large image downscaling, PDF multi-page rendering, redaction mask pixel verification (confirming redacted pixels are solid black).
   - `test_database.py`: CRUD, checklist persistence, cascade delete, and verifying Incognito mode performs zero writes.
2. **Provider Contract Tests (Mocked + Optional Live Smoke):**
   - Mocked `google-genai` and `httpx` responses in CI/local pytest.
   - Manual/optional live smoke script against 5 representative fixtures (error dialog, lease clause, bank notice, medicine label, utility bill) in English, Spanish, and Hindi.
3. **Manual Windows UI Verification:**
   - Verify `WDA_EXCLUDEFROMCAPTURE` hides the floating widget during full-screen capture.
   - Verify region snip accuracy on dual monitors with 100% and 150% DPI scaling.
   - Verify global hotkey `Ctrl+Shift+Space` triggers from background apps.
