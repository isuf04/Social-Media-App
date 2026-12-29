"""2FA helper — TOTP via pyotp (works with Google/Microsoft Authenticator)."""

import io
import pyotp
import qrcode
import base64


def generate_totp_secret():
    """Generate a new random TOTP secret key."""
    return pyotp.random_base32()


def get_totp_uri(secret, username):
    """Build the otpauth:// URI that QR code apps can scan."""
    totp = pyotp.TOTP(secret)
    return totp.provisioning_uri(name=username, issuer_name="MiniSocial")


def generate_qr_base64(secret, username):
    """Return a base64-encoded PNG QR code the frontend can display inline."""
    uri = get_totp_uri(secret, username)
    img = qrcode.make(uri)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("utf-8")


def verify_totp(secret, code):
    """Check a 6-digit code. Returns True if valid (30-second window ±1)."""
    totp = pyotp.TOTP(secret)
    return totp.verify(code, valid_window=1)
