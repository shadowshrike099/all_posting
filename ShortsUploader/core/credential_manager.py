"""
credential_manager.py - AES-256 encrypted credential storage using Fernet.

On first run, generates a secret.key file. Credentials are serialized as JSON,
encrypted, and saved to credentials.enc.  Works fully offline.
"""

import json
import os
import logging

from cryptography.fernet import Fernet, InvalidToken

logger = logging.getLogger("ShortsUploader.credentials")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY_FILE = os.path.join(BASE_DIR, "secret.key")
CRED_FILE = os.path.join(BASE_DIR, "credentials.enc")


def _ensure_key() -> bytes:
    """Return the Fernet key, generating one if it doesn't exist."""
    if os.path.exists(KEY_FILE):
        with open(KEY_FILE, "rb") as f:
            key = f.read()
        logger.debug("Loaded existing secret.key")
        return key

    key = Fernet.generate_key()
    with open(KEY_FILE, "wb") as f:
        f.write(key)
    logger.info("Generated new secret.key")
    return key


def key_exists() -> bool:
    """Check whether the encryption key file exists."""
    return os.path.exists(KEY_FILE)


def save_credentials(data: dict) -> None:
    """Encrypt *data* as JSON and write to credentials.enc."""
    key = _ensure_key()
    fernet = Fernet(key)
    plaintext = json.dumps(data).encode("utf-8")
    encrypted = fernet.encrypt(plaintext)
    with open(CRED_FILE, "wb") as f:
        f.write(encrypted)
    logger.info("Credentials saved (encrypted)")


def load_credentials() -> dict:
    """Decrypt credentials.enc and return the dict. Returns {} on any error."""
    if not os.path.exists(CRED_FILE):
        logger.warning("credentials.enc not found — returning empty dict")
        return {}

    key = _ensure_key()
    fernet = Fernet(key)
    try:
        with open(CRED_FILE, "rb") as f:
            encrypted = f.read()
        plaintext = fernet.decrypt(encrypted)
        data = json.loads(plaintext.decode("utf-8"))
        logger.debug("Credentials loaded successfully")
        return data
    except InvalidToken:
        logger.error(
            "Failed to decrypt credentials.enc — key may have been regenerated"
        )
        return {}
    except Exception as exc:
        logger.error("Error loading credentials: %s", exc)
        return {}
