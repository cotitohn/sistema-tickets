from email.message import EmailMessage

import pytest

from app.services.mail import deliver, sanitize_header


def test_sanitize_header_sustituye_controles_y_recorta() -> None:
    assert sanitize_header("  Hola\r\nBcc: x@y.com\t") == "Hola Bcc: x@y.com"
    assert sanitize_header("Hola\u2028mundo") == "Hola mundo"
    assert sanitize_header("\n\n") == ""


def test_asunto_sin_sanear_lanza_value_error() -> None:
    message = EmailMessage()
    with pytest.raises(ValueError):
        message["Subject"] = "El ticket necesita aprobación\nBcc: attacker@evil.com"


def test_asunto_saneado_es_aceptado() -> None:
    message = EmailMessage()
    limpio = sanitize_header("El ticket necesita aprobación\nBcc: attacker@evil.com")
    message["Subject"] = limpio
    assert message["Subject"] == "El ticket necesita aprobación Bcc: attacker@evil.com"


class FakeSettings:
    smtp_host = "smtp.example.com"
    smtp_port = 587
    smtp_from = "tickets@example.com"
    smtp_tls = False
    smtp_user = ""
    smtp_password = ""


class FakeSMTP:
    sent: list[EmailMessage] = []

    def __init__(self, host: str, port: int, timeout: int = 20) -> None:
        self.host = host
        self.port = port
        self.timeout = timeout

    def __enter__(self) -> "FakeSMTP":
        return self

    def __exit__(self, *_exc: object) -> None:
        return None

    def send_message(self, message: EmailMessage) -> None:
        self.sent.append(message)


def test_deliver_sanea_el_asunto(monkeypatch: pytest.MonkeyPatch) -> None:
    FakeSMTP.sent = []

    def settings() -> FakeSettings:
        return FakeSettings()

    monkeypatch.setattr("app.services.mail.get_settings", settings)
    monkeypatch.setattr("app.services.mail.smtplib.SMTP", FakeSMTP)
    asunto = "El ticket necesita aprobación\nBcc: attacker@evil.com"
    assert deliver(["aprobador@example.com"], asunto, "Revisa la solicitud") is True
    assert len(FakeSMTP.sent) == 1
    assert FakeSMTP.sent[0]["Subject"] == (
        "El ticket necesita aprobación Bcc: attacker@evil.com"
    )
