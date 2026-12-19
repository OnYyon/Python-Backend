import hmac
from time import time

from src.infrastructure.config import Settings
from src.models.errors import ServiceError


def verify_webhook(
    settings: Settings,
    timestamp: str,
    signature: str,
    body: bytes,
) -> None:
    secret = settings.webhook_secret
    invalid = ServiceError(401, "INVALID_WEBHOOK", "Invalid webhook signature")

    if secret is None or not timestamp.isascii() or not timestamp.isdecimal():
        raise invalid

    if len(timestamp) > 12 or abs(time() - int(timestamp)) > settings.webhook_tolerance:
        raise invalid

    message = timestamp.encode() + b"." + body
    digest = hmac.digest(secret.get_secret_value().encode(), message, "sha256")
    expected = f"sha256={digest.hex()}".encode()

    if not hmac.compare_digest(expected, signature.encode()):
        raise invalid
