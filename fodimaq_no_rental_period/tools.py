import re

_DT = r"\d{1,2}/\d{1,2}/\d{2,4}(?:\s+\d{1,2}:\d{2}(?::\d{2})?)?"

# Alquiler: "del 24/11/2026 12:00 al 31/12/2027 00:00"
RENTAL_PERIOD_RE = re.compile(r"[ \t]*\n?[ \t]*(?:del\s+)?" + _DT + r"\s+(?:al|to)\s+" + _DT)

# Suscripción (factura): "1 mes 20/11/2026 hasta 19/12/2026", "3 meses ...", "1 año ..."
SUBSCRIPTION_PERIOD_RE = re.compile(
    r"[ \t]*\n?[ \t]*\d+\s+[^\W\d_]+\s+" + _DT + r"\s+(?:hasta|to|al|-)\s+" + _DT
)


def _strip(text, patterns):
    if not text or not isinstance(text, str):
        return text
    cleaned = text
    for pattern in patterns:
        cleaned = pattern.sub("", cleaned)
    cleaned = cleaned.rstrip()
    return cleaned or text


def strip_rental_period(text):
    """Para líneas de orden."""
    return _strip(text, [RENTAL_PERIOD_RE])


def strip_invoice_periods(text):
    """Para líneas de factura que vienen de una orden: alquiler + suscripción."""
    return _strip(text, [SUBSCRIPTION_PERIOD_RE, RENTAL_PERIOD_RE])
