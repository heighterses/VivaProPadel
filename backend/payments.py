"""
VivaProPadel — pricing + (stub) payment gateway.

In production you would swap `charge()` for a real Stripe / Adyen / Redsys
call. Here it just validates a fake card and always succeeds, returning a
transaction id — enough to wire the whole flow end-to-end.
"""
import random
import string

# Rates in PKR
OFF_PEAK_RATE = 3000
PEAK_RATE = 3500
PREMIUM_SURCHARGE = 500
PEAK_HOURS = range(17, 21)   # 17:00–20:00 inclusive start


def is_peak(start_hour: int) -> bool:
    return start_hour in PEAK_HOURS


def quote(start_hour: int, duration_hours: float, is_premium: bool) -> dict:
    """Return a price breakdown for a slot. Money is computed server-side
    so the client price can never be trusted/tampered with."""
    base = PEAK_RATE if is_peak(start_hour) else OFF_PEAK_RATE
    hourly = base + (PREMIUM_SURCHARGE if is_premium else 0)
    total = round(hourly * duration_hours)
    return {
        "rate_type": "peak" if is_peak(start_hour) else "off_peak",
        "hourly_rate": hourly,
        "premium_surcharge": PREMIUM_SURCHARGE if is_premium else 0,
        "total": total,
        "total_cents": total * 100,
    }


def new_reference() -> str:
    return "VPP-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=5))


class PaymentError(Exception):
    pass


def charge(amount_cents: int, method: str, card: dict | None = None) -> dict:
    """Stub charge. Replace the body with a real PSP call.

    `card` is expected only for method == "card":
        {"name": str, "number": str, "exp": str, "cvv": str}
    """
    if method == "card":
        if not card:
            raise PaymentError("Card details required")
        number = (card.get("number") or "").replace(" ", "")
        if len(number) < 15 or not number.isdigit():
            raise PaymentError("Invalid card number")
        if len(card.get("cvv", "")) < 3:
            raise PaymentError("Invalid CVV")
    # apple / google / bizum -> assume the wallet handshake succeeded

    return {
        "ok": True,
        "transaction_id": "txn_" + "".join(random.choices(string.hexdigits.lower(), k=16)),
        "amount_cents": amount_cents,
        "method": method,
    }
