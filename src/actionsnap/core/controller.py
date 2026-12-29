"""Central application controller orchestrating captures, AI workers, and UI."""

from __future__ import annotations

import logging
from pathlib import Path

from PIL import Image
from PySide6.QtCore import QObject, QThreadPool, QTimer, Signal
from PySide6.QtGui import QGuiApplication

from actionsnap.core.workers import AnalysisWorker, CancellationToken
from actionsnap.models.settings import AppSettings
from actionsnap.models.snap import SnapAnalysis, SnapRecord
from actionsnap.services.ai.router import InferenceRouter
from actionsnap.services.capture_service import CaptureService, VirtualCapture
from actionsnap.services.document_service import (
    DocumentError,
    encode_image_jpeg,
    load_image_file,
    qimage_to_pil,
)
from actionsnap.storage.config_store import ConfigStore
from actionsnap.storage.credentials import (
    get_colab_token,
    get_gemini_api_key,
    has_gemini_api_key,
    set_colab_token,
    set_gemini_api_key,
)

logger = logging.getLogger(__name__)


class SnapController(QObject):
    """Coordinates capture/upload/paste -> async Gemma 4 analysis -> Result Panel."""

    settings_changed = Signal(object)             # AppSettings
    snip_requested = Signal(object)               # VirtualCapture
    analysis_started = Signal(str, str)           # language, source_label
    analysis_succeeded = Signal(object)           # SnapRecord
    analysis_failed = Signal(str, str)            # error_code, message
    analysis_cancelled = Signal()
    status_message = Signal(str, str)             # message, level ('info'|'success'|'warning'|'error')

    def __init__(
        self,
        config_store: ConfigStore | None = None,
        capture_service: CaptureService | None = None,
        thread_pool: QThreadPool | None = None,
        router_override: InferenceRouter | None = None,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self.config_store = config_store or ConfigStore()
        self.capture_service = capture_service or CaptureService()
        self.thread_pool = thread_pool or QThreadPool.globalInstance()
        self._router_override = router_override

        self.settings: AppSettings = self.config_store.load()
        self._active_token: CancellationToken | None = None
        self._request_id: int = 0
        self._last_image_bytes: list[bytes] | None = None
        self._last_source_label: str = "Screen Snip"
        self._last_language: str = self.settings.default_language
        self._current_record: SnapRecord | None = None

    @property
    def current_record(self) -> SnapRecord | None:
        return self._current_record

    @property
    def has_active_image(self) -> bool:
        return bool(self._last_image_bytes)

    def start_region_snip(self) -> None:
        """Freeze virtual desktop and signal the snip overlay to display."""
        QTimer.singleShot(80, self._capture_and_emit_snip)

    def _capture_and_emit_snip(self) -> None:
        try:
            capture: VirtualCapture = self.capture_service.capture_virtual_desktop()
        except Exception as exc:
            logger.exception("Virtual desktop capture failed.")
            self.status_message.emit(f"Could not capture screen: {exc}", "error")
            return
        self.snip_requested.emit(capture)

    def analyze_pil_image(
        self,
        image: Image.Image,
        *,
        source_label: str = "Screen Snip",
        language: str | None = None,
    ) -> None:
        """Encode a PIL image to JPEG bytes in memory and start async analysis."""
        try:
            jpeg_bytes = encode_image_jpeg(image)
        except DocumentError as exc:
            self.status_message.emit(str(exc), "error")
            self.analysis_failed.emit("invalid_image", str(exc))
            return
        except Exception as exc:
            self.status_message.emit(f"Could not process image: {exc}", "error")
            self.analysis_failed.emit("invalid_image", f"Could not process image: {exc}")
            return

        self._dispatch_analysis([jpeg_bytes], source_label=source_label, language=language)

    def analyze_file(self, path: str | Path, *, language: str | None = None) -> None:
        """Validate, load, and analyze an image file dropped or picked by the user."""
        file_path = Path(path)
        try:
            image = load_image_file(file_path)
        except DocumentError as exc:
            self.status_message.emit(str(exc), "warning")
            self.analysis_failed.emit("invalid_image", str(exc))
            return
        self.analyze_pil_image(image, source_label=file_path.name, language=language)

    def analyze_clipboard(self, *, language: str | None = None) -> bool:
        """Read an image from the Windows clipboard and analyze it. Returns True if found."""
        clipboard = QGuiApplication.clipboard()
        if clipboard is None:
            self.status_message.emit("Clipboard is unavailable.", "warning")
            return False

        qimage = clipboard.image()
        if qimage.isNull():
            self.status_message.emit(
                "No image found in clipboard. Copy a screenshot first, then press Ctrl+V.",
                "info",
            )
            return False

        try:
            pil_image = qimage_to_pil(qimage)
        except DocumentError as exc:
            self.status_message.emit(str(exc), "warning")
            return False

        self.analyze_pil_image(pil_image, source_label="Clipboard Paste", language=language)
        return True

    def reanalyze(self, *, language: str | None = None) -> None:
        """Re-run analysis on the most recent image (e.g., after switching language or retry)."""
        if not self._last_image_bytes:
            self.status_message.emit("Capture or upload an image first.", "info")
            return
        target_lang = language or self._last_language
        self._dispatch_analysis(
            self._last_image_bytes,
            source_label=self._last_source_label,
            language=target_lang,
        )

    def cancel_active_analysis(self) -> None:
        """Cancel the currently running analysis worker, if any."""
        if self._active_token is not None:
            self._active_token.cancel()
            self._active_token = None
            self._request_id += 1
            self.analysis_cancelled.emit()

    def toggle_step_checked(self, index: int, checked: bool) -> None:
        """Update in-memory checklist completion state immediately (optimistic UI)."""
        if self._current_record is None:
            return
        if checked:
            self._current_record.checked_steps.add(index)
        else:
            self._current_record.checked_steps.discard(index)

    def save_settings(
        self,
        updated: AppSettings,
        new_api_key: str | None = None,
        new_colab_token: str | None = None,
    ) -> None:
        """Persist non-sensitive preferences to config.json and secrets to keyring."""
        self.settings = updated
        self.config_store.save(self.settings)
        if new_api_key is not None:
            set_gemini_api_key(new_api_key)
        if new_colab_token is not None:
            set_colab_token(new_colab_token)
        self.settings_changed.emit(self.settings)

    def save_pill_position(self, x: int, y: int) -> None:
        """Persist floating mini-pill location across launches."""
        self.settings.pill_pos_x = int(x)
        self.settings.pill_pos_y = int(y)
        self.config_store.save(self.settings)

    def is_provider_configured(self) -> bool:
        """Return True when the active backend has its required URL or API key."""
        if self.settings.active_provider == "gemini":
            return has_gemini_api_key()
        return bool(self.settings.colab_base_url.strip())

    def has_api_key(self) -> bool:
        return has_gemini_api_key()

    def current_api_key(self) -> str:
        return get_gemini_api_key() or ""

    def current_colab_token(self) -> str:
        return get_colab_token() or ""

    def _dispatch_analysis(
        self,
        images: list[bytes],
        *,
        source_label: str,
        language: str | None,
    ) -> None:
        if self._active_token is not None:
            self._active_token.cancel()

        target_language = (language or self.settings.default_language or "English").strip()
        self.settings.record_recent_language(target_language)
        self.config_store.save(self.settings)

        self._last_image_bytes = list(images)
        self._last_source_label = source_label
        self._last_language = target_language
        self._request_id += 1
        req_id = self._request_id
        token = CancellationToken()
        self._active_token = token

        self.analysis_started.emit(target_language, source_label)

        if self._router_override is None and not self.is_provider_configured():
            self._active_token = None
            if self.settings.active_provider == "gemini":
                self.analysis_failed.emit(
                    "missing_api_key",
                    "Add your Google Gemini API key in Settings to analyze this snap.",
                )
            else:
                self.analysis_failed.emit(
                    "missing_endpoint",
                    "Run colab/actionsnap_gemma4_colab.ipynb in Google Colab, then paste "
                    "the Colab Server URL in Settings.",
                )
            return

        router = self._router_override or InferenceRouter(settings=self.settings)
        worker = AnalysisWorker(
            request_id=req_id,
            router=router,
            images=list(images),
            target_language=target_language,
            token=token,
        )
        worker.signals.finished.connect(self._on_worker_finished)
        worker.signals.failed.connect(self._on_worker_failed)
        worker.signals.cancelled.connect(self._on_worker_cancelled)
        self.thread_pool.start(worker)

    def _on_worker_finished(self, req_id: int, analysis: object, provider_name: str) -> None:
        if req_id != self._request_id:
            return
        self._active_token = None
        if not isinstance(analysis, SnapAnalysis):
            self.analysis_failed.emit("unknown", "Received unexpected response object.")
            return
        record = SnapRecord(
            provider=provider_name,
            analysis=analysis,
            source_label=self._last_source_label,
        )
        self._current_record = record
        self.analysis_succeeded.emit(record)

    def _on_worker_failed(self, req_id: int, error_code: str, message: str) -> None:
        if req_id != self._request_id:
            return
        self._active_token = None
        self.analysis_failed.emit(error_code, message)

    def _on_worker_cancelled(self, req_id: int) -> None:
        if req_id != self._request_id:
            return
        self._active_token = None
        self.analysis_cancelled.emit()
