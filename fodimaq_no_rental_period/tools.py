import re

# "del 24/11/2026 12:00 al 31/12/2027 00:00" (también "... to ..." en inglés).
# No toca "1 mes 19/11/2026 hasta 18/12/2026" del abono.
_DT = r"\d{1,2}/\d{1,2}/\d{2,4}(?:\s+\d{1,2}:\d{2}(?::\d{2})?)?"
RENTAL_PERIOD_RE = re.compile(r"[ \t]*\n?[ \t]*(?:del\s+)?" + _DT + r"\s+(?:al|to)\s+" + _DT)


def strip_rental_period(text):
    if not text or not isinstance(text, str):
        return text
    cleaned = RENTAL_PERIOD_RE.sub("", text).rstrip()
    return cleaned or text
