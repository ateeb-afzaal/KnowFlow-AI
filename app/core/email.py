from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_EMAIL_LOG_PATH = PROJECT_ROOT / "email_checkpoint.log"


def _sanitize_log_field(value: str) -> str:
    """Prevent multi-line log injection in checkpoint log entries."""
    return value.replace("\r", " ").replace("\n", " ")


def send_welcome_email(
    recipient: str,
    name: str,
    log_path: Path | None = None,
) -> None:
    timestamp = datetime.now(timezone.utc).isoformat()
    log_file = log_path or DEFAULT_EMAIL_LOG_PATH
    safe_recipient = _sanitize_log_field(recipient)
    safe_name = _sanitize_log_field(name)

    with log_file.open("a", encoding="utf-8") as file:
        file.write(
            f"{timestamp} | To: {safe_recipient} | Welcome {safe_name}\n"
        )