from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.login_attempt import LoginAttempt


def get(db: Session, subject: str) -> LoginAttempt | None:
    return db.get(LoginAttempt, subject)


def is_locked(attempt: LoginAttempt | None, now: datetime) -> bool:
    return bool(
        attempt is not None
        and attempt.locked_until is not None
        and attempt.locked_until > now
    )


def register_failure(db: Session, subject: str, *, lock_after: int) -> None:
    settings = get_settings()
    now = datetime.now(UTC)
    window = timedelta(minutes=settings.login_window_minutes)
    attempt = db.get(LoginAttempt, subject)
    if attempt is None:
        attempt = LoginAttempt(
            subject=subject,
            failed_count=1,
            window_started_at=now,
            locked_until=None,
        )
        db.add(attempt)
    elif attempt.window_started_at < now - window:
        attempt.failed_count = 1
        attempt.window_started_at = now
        attempt.locked_until = None
    else:
        attempt.failed_count += 1
        if attempt.failed_count >= lock_after:
            attempt.locked_until = now + timedelta(
                minutes=settings.login_lockout_minutes
            )
    db.commit()


def clear(db: Session, subject: str) -> None:
    attempt = db.get(LoginAttempt, subject)
    if attempt is not None:
        db.delete(attempt)
        db.commit()
