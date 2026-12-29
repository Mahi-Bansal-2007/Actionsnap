"""Windows Credential Manager wrapper for sensitive secrets via keyring."""

from __future__ import annotations

import logging
import os

import keyring
from keyring.errors import KeyringError, PasswordDeleteError

logger = logging.getLogger(__name__)

SERVICE_NAME = "ActionSnap"
GEMINI_KEY_USERNAME = "gemini_api_key"
COLAB_TOKEN_USERNAME = "colab_access_token"


def get_gemini_api_key() -> str | None:
    """Retrieve the Gemini API key from Windows Credential Manager (or env fallback)."""
    try:
        stored = keyring.get_password(SERVICE_NAME, GEMINI_KEY_USERNAME)
        if stored and stored.strip():
            return stored.strip()
    except KeyringError as exc:
        logger.warning("Failed to read Gemini API key from keyring: %s", exc)

    env_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if env_key and env_key.strip():
        return env_key.strip()
    return None


def set_gemini_api_key(api_key: str) -> None:
    """Persist the Gemini API key securely in Windows Credential Manager."""
    cleaned = api_key.strip()
    if not cleaned:
        delete_gemini_api_key()
        return
    keyring.set_password(SERVICE_NAME, GEMINI_KEY_USERNAME, cleaned)


def delete_gemini_api_key() -> None:
    """Remove the Gemini API key from Windows Credential Manager if present."""
    try:
        keyring.delete_password(SERVICE_NAME, GEMINI_KEY_USERNAME)
    except PasswordDeleteError:
        return
    except KeyringError as exc:
        logger.warning("Failed to delete Gemini API key from keyring: %s", exc)


def has_gemini_api_key() -> bool:
    """Check whether a Gemini API key is configured."""
    return bool(get_gemini_api_key())


def get_colab_token() -> str | None:
    """Retrieve the optional Google Colab bearer token from Windows Credential Manager."""
    try:
        stored = keyring.get_password(SERVICE_NAME, COLAB_TOKEN_USERNAME)
        if stored and stored.strip():
            return stored.strip()
    except KeyringError as exc:
        logger.warning("Failed to read Colab access token from keyring: %s", exc)

    env_token = os.environ.get("ACTIONSNAP_COLAB_TOKEN")
    if env_token and env_token.strip():
        return env_token.strip()
    return None


def set_colab_token(token: str) -> None:
    """Persist the optional Google Colab bearer token securely in Windows Credential Manager."""
    cleaned = token.strip()
    if not cleaned:
        delete_colab_token()
        return
    keyring.set_password(SERVICE_NAME, COLAB_TOKEN_USERNAME, cleaned)


def delete_colab_token() -> None:
    """Remove the Colab bearer token from Windows Credential Manager if present."""
    try:
        keyring.delete_password(SERVICE_NAME, COLAB_TOKEN_USERNAME)
    except PasswordDeleteError:
        return
    except KeyringError as exc:
        logger.warning("Failed to delete Colab access token from keyring: %s", exc)
