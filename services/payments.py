"""Payment gateway & pricing helpers for CLAY CART.

Supports:
1. Razorpay Standard Checkout (Cards, UPI, Netbanking, Wallets) via REST API
   when RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET are configured.
2. Direct NPCI UPI QR (scannable SVG generated server-side via segno) when
   UPI_QR_ENABLED is true (live mode requires UPI_MERCHANT_VPA).
3. Cash on Delivery (configurable threshold & toggle).
4. Transparent test/sandbox flow strictly outside production (or when
   ALLOW_DEMO_ONLINE_PAYMENTS=true) so every checkout path can be tested
   end-to-end without falsely claiming real money was charged.
"""

import base64
import hashlib
import hmac
import json
import os
import urllib.error
import urllib.request
from urllib.parse import quote, urlencode
import segno
from config import Config

RAZORPAY_API_BASE = "https://api.razorpay.com/v1"


def calculate_shipping(subtotal):
    """Compute shipping charge in INR based on configured threshold."""
    try:
        sub = float(subtotal or 0)
    except (TypeError, ValueError):
        sub = 0.0
    if sub <= 0:
        return 0.0
    if Config.FREE_SHIPPING_THRESHOLD <= 0 or sub >= Config.FREE_SHIPPING_THRESHOLD:
        return 0.0
    return round(float(Config.FLAT_SHIPPING_CHARGE), 2)


def build_upi_payment_context(amount, note="Clay Cart Order"):
    """Build an NPCI-compliant upi://pay URI and scannable SVG QR code."""
    enabled = bool(Config.UPI_QR_ENABLED)
    merchant_vpa = (Config.UPI_MERCHANT_VPA or "").strip()
    merchant_name = (Config.UPI_MERCHANT_NAME or "CLAY CART").strip() or "CLAY CART"
    is_prod = os.environ.get("FLASK_ENV") == "production"
    amount_str = f"{max(0.0, float(amount or 0)):.2f}"

    if not enabled:
        return {
            "enabled": False,
            "is_live": False,
            "vpa": "",
            "merchant_name": merchant_name,
            "upi_uri": "",
            "qr_svg": "",
            "amount_str": amount_str,
            "notice": "UPI QR payment is currently disabled in store settings.",
        }

    is_live = bool(merchant_vpa)
    if not is_live and is_prod and not Config.ALLOW_DEMO_ONLINE_PAYMENTS:
        return {
            "enabled": False,
            "is_live": False,
            "vpa": "",
            "merchant_name": merchant_name,
            "upi_uri": "",
            "qr_svg": "",
            "amount_str": amount_str,
            "notice": "UPI QR payment is not yet configured. Set UPI_MERCHANT_VPA to enable live UPI payments.",
        }

    active_vpa = merchant_vpa if is_live else "claycart-demo@upi"
    def _upi_quote(s, safe, encoding, errors):
        # Keep '@' unencoded in pa= for maximum compatibility across GPay, PhonePe, Paytm & BHIM.
        return quote(s, safe="@", encoding=encoding, errors=errors)

    query = urlencode(
        {
            "pa": active_vpa,
            "pn": merchant_name,
            "am": amount_str,
            "cu": "INR",
            "tn": (note or "Clay Cart Order")[:50],
        },
        quote_via=_upi_quote,
    )
    upi_uri = f"upi://pay?{query}"
    qr = segno.make(upi_uri, error="m")
    qr_svg = qr.svg_inline(scale=5, border=4, dark="#2D1B14", light="#FFFFFF")

    return {
        "enabled": True,
        "is_live": is_live,
        "vpa": active_vpa,
        "merchant_name": merchant_name,
        "upi_uri": upi_uri,
        "qr_svg": qr_svg,
        "amount_str": amount_str,
        "notice": "" if is_live else "Test QR mode — set UPI_MERCHANT_VPA before accepting real payments.",
    }


def _razorpay_auth_header():
    token = f"{Config.RAZORPAY_KEY_ID}:{Config.RAZORPAY_KEY_SECRET}".encode("utf-8")
    return "Basic " + base64.b64encode(token).decode("ascii")


def create_razorpay_order(amount_inr, receipt, notes=None):
    """Create a Razorpay order via REST API. Amount is converted to paise."""
    if not Config.razorpay_configured():
        return None, "Razorpay credentials are not configured."

    amount_paise = int(round(float(amount_inr) * 100))
    if amount_paise < 100:
        return None, "Order amount must be at least ₹1.00 for online payment."

    payload = {
        "amount": amount_paise,
        "currency": "INR",
        "receipt": str(receipt)[:40],
        "payment_capture": 1,
    }
    if notes:
        payload["notes"] = {str(k): str(v)[:200] for k, v in notes.items()}

    req = urllib.request.Request(
        f"{RAZORPAY_API_BASE}/orders",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": _razorpay_auth_header(),
            "Content-Type": "application/json",
            "User-Agent": "ClayCart/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data, None
    except urllib.error.HTTPError as exc:
        try:
            err_body = json.loads(exc.read().decode("utf-8"))
            msg = err_body.get("error", {}).get("description") or f"Payment gateway error ({exc.code})"
        except Exception:
            msg = f"Payment gateway error ({exc.code})"
        return None, msg
    except Exception:
        return None, "Unable to reach the payment gateway right now. Please try again or use Cash on Delivery."


def fetch_razorpay_payment(payment_id):
    """Fetch payment details from Razorpay to verify captured amount & status."""
    if not Config.razorpay_configured() or not payment_id:
        return None, "Razorpay credentials or payment ID missing."

    req = urllib.request.Request(
        f"{RAZORPAY_API_BASE}/payments/{quote(str(payment_id), safe='')}",
        headers={
            "Authorization": _razorpay_auth_header(),
            "User-Agent": "ClayCart/1.0",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            return json.loads(resp.read().decode("utf-8")), None
    except urllib.error.HTTPError as exc:
        return None, f"Could not verify payment with gateway ({exc.code})."
    except Exception:
        return None, "Unable to reach the payment gateway to verify payment."


def verify_razorpay_signature(razorpay_order_id, razorpay_payment_id, razorpay_signature):
    """Constant-time HMAC-SHA256 verification of Razorpay checkout response."""
    if not (Config.RAZORPAY_KEY_SECRET and razorpay_order_id and razorpay_payment_id and razorpay_signature):
        return False
    body = f"{razorpay_order_id}|{razorpay_payment_id}".encode("utf-8")
    expected = hmac.new(
        Config.RAZORPAY_KEY_SECRET.encode("utf-8"),
        body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, str(razorpay_signature).strip())


def verify_razorpay_webhook_signature(raw_body, signature_header):
    """Verify X-Razorpay-Signature header against raw webhook payload bytes."""
    secret = Config.RAZORPAY_WEBHOOK_SECRET or Config.RAZORPAY_KEY_SECRET
    if not (secret and raw_body is not None and signature_header):
        return False
    expected = hmac.new(
        secret.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, str(signature_header).strip())
