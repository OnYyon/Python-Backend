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

    def invalid(reason: str) -> ServiceError:
        return ServiceError(401, "INVALID_WEBHOOK", "Invalid webhook signature", log_reason=reason)

    if secret is None:
        raise invalid("webhook_secret_missing")
    if len(timestamp) > 12 or not timestamp.isascii() or not timestamp.isdecimal():
        raise invalid("invalid_timestamp")
    if abs(time() - int(timestamp)) > settings.webhook_tolerance:
        raise invalid("timestamp_outside_tolerance")

    message = timestamp.encode() + b"." + body
    digest = hmac.digest(secret.get_secret_value().encode(), message, "sha256")
    expected = f"sha256={digest.hex()}".encode()

    if not hmac.compare_digest(expected, signature.encode()):
        raise invalid("signature_mismatch")
