"""A narrow, auditable Turkish grammar for synthetic banking utterances."""

import re
from unicodedata import normalize

_ONES = "sıfır bir iki üç dört beş altı yedi sekiz dokuz".split()
_TENS = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]
_GROUP = r"(?:[1-9][0-9]{0,2}(?:\.[0-9]{3})+|0|[1-9][0-9]{0,8})"
_MONEY = re.compile(rf"(?<![\w.,+\-])({_GROUP})(?:,([0-9]{{1,2}}))?\s*TL\b(?!['’])", re.I)
_RATE = re.compile(r"(?<![\w.,+\-])%\s*(0|[1-9][0-9]?|100)(?:,([0-9]{1,2}))?(?![\w'’]|[.,][0-9])")


def words(text):
    lowered = normalize("NFC", text).translate(str.maketrans("İI", "iı")).lower()
    return re.findall(r"[^\W_]+", lowered)


def integer(n):
    if type(n) is not int or not 0 <= n < 10**9:
        raise ValueError("number outside supported range")
    if n < 10:
        return _ONES[n]
    for scale, unit in ((10**6, "milyon"), (1000, "bin"), (100, "yüz"), (10, None)):
        if n >= scale:
            lead, rest = divmod(n, scale)
            if unit is None:
                prefix = _TENS[lead]
            elif lead == 1 and scale in (100, 1000):
                prefix = unit
            else:
                prefix = integer(lead) + " " + unit
            return prefix + (" " + integer(rest) if rest else "")


def spoken(text):
    # Do not silently improvise phone numbers, card details or ambiguous decimals.
    def money(m):
        lira = int(m[1].replace(".", ""))
        sub = int((m[2] or "").ljust(2, "0"))
        return integer(lira) + " Türk lirası" + (" " + integer(sub) + " kuruş" if sub else "")

    def rate(m):
        suffix = " virgül " + " ".join(_ONES[int(d)] for d in m[2]) if m[2] else ""
        return "yüzde " + integer(int(m[1])) + suffix

    text = normalize("NFC", text.strip())
    if not 1 <= len(text) <= 420 or not re.fullmatch(
        r"[A-Za-zçğıöşüÇĞİÖŞÜâîûÂÎÛ0-9 %'’.,?!]+", text
    ):
        raise ValueError("unsupported input")
    result = _RATE.sub(rate, _MONEY.sub(money, text))
    if any(c.isdigit() or c == "%" for c in result) or not words(result):
        raise ValueError("only TL and percentage notation are supported")
    return result
