"""Background QRunnable workers for non-blocking inference and connection checks."""

from __future__ import annotations

from collections.abc import Callable
import threading

from PySide6.QtCore import QObject, QRunnable, Signal

from actionsnap.models.snap import SnapAnalysis
from actionsnap.services.ai.base import AIProviderError, InferenceCancelledError
from actionsnap.services.ai.gemini_provider import GeminiGemmaProvider
from actionsnap.services.ai.router import InferenceRouter


class CancellationToken:
    """Thread-safe cancellation flag shared between controller and worker."""

    def __init__(self) -> None:
        self._event = threading.Event()

    def cancel(self) -> None:
        self._event.set()

    def is_cancelled(self) -> bool:
        return self._event.is_set()


class AnalysisWorkerSignals(QObject):
    finished = Signal(int, object, str)       # request_id, SnapAnalysis, provider_name
    failed = Signal(int, str, str)            # request_id, error_code, message
    cancelled = Signal(int)                   # request_id


class AnalysisWorker(QRunnable):
    """Runs Gemma 4 image analysis off the Qt main thread."""

    def __init__(
        self,
        request_id: int,
        router: InferenceRouter,
        images: list[bytes],
        target_language: str,
        token: CancellationToken,
    ) -> None:
        super().__init__()
        self.setAutoDelete(True)
        self.request_id = request_id
        self.router = router
        self.images = images
        self.target_language = target_language
        self.token = token
        self.signals = AnalysisWorkerSignals()

    def run(self) -> None:
        if self.token.is_cancelled():
            self.signals.cancelled.emit(self.request_id)
            return

        try:
            analysis, provider_name = self.router.analyze_images(
                images=self.images,
                target_language=self.target_language,
                is_cancelled=self.token.is_cancelled,
            )
            if self.token.is_cancelled():
                self.signals.cancelled.emit(self.request_id)
                return
            self.signals.finished.emit(self.request_id, analysis, provider_name)
        except InferenceCancelledError:
            self.signals.cancelled.emit(self.request_id)
        except AIProviderError as exc:
            self.signals.failed.emit(self.request_id, exc.error_code, str(exc))
        except Exception as exc:
            self.signals.failed.emit(
                self.request_id,
                "unknown",
                f"Something unexpected went wrong during analysis: {exc}",
            )


class HealthCheckSignals(QObject):
    finished = Signal(bool, str)


class HealthCheckWorker(QRunnable):
    """Verifies Gemini API key and model connectivity asynchronously."""

    def __init__(
        self,
        api_key: str,
        model: str,
        timeout_seconds: float = 20.0,
        provider_factory: Callable[[], object] | None = None,
    ) -> None:
        super().__init__()
        self.setAutoDelete(True)
        self.api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.provider_factory = provider_factory
        self.signals = HealthCheckSignals()

    def run(self) -> None:
        try:
            if self.provider_factory is not None:
                provider = self.provider_factory()
                ok, message = provider.health_check()  # type: ignore[attr-defined]
            else:
                provider = GeminiGemmaProvider(
                    api_key=self.api_key,
                    model=self.model,
                    timeout_seconds=self.timeout_seconds,
                )
                ok, message = provider.health_check()
            self.signals.finished.emit(ok, message)
        except Exception as exc:
            self.signals.finished.emit(False, f"Connection test failed: {exc}")


# Ensure SnapAnalysis is referenced cleanly for type checkers
_TYPE_ANCHOR = SnapAnalysis
