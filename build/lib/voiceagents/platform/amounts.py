"""Spoken amounts in Dutch and English: how to say them and how to read them back out of a transcript.

Handles what a recogniser actually produces: "vijftienhonderd", "tweeduizend vijfhonderd", "1.500", "€ 1.500,-",
"fifteen hundred", "2,500". The article "een"/"a"/"one" alone is never read as an amount.
"""

from __future__ import annotations

import re
import unicodedata

NL_UNITS = ["nul", "een", "twee", "drie", "vier", "vijf", "zes", "zeven", "acht", "negen", "tien", "elf", "twaalf", "dertien", "veertien",
            "vijftien", "zestien", "zeventien", "achttien", "negentien"]  # fmt: skip
NL_TENS = {20: "twintig", 30: "dertig", 40: "veertig", 50: "vijftig", 60: "zestig", 70: "zeventig", 80: "tachtig", 90: "negentig"}
EN_UNITS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen",
            "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]  # fmt: skip
EN_TENS = {20: "twenty", 30: "thirty", 40: "forty", 50: "fifty", 60: "sixty", 70: "seventy", 80: "eighty", 90: "ninety"}

# Pairs a recogniser confuses: the teen and the matching ten.
CONFUSABLE = {
    "nl": {"dertien": "dertig", "veertien": "veertig", "vijftien": "vijftig", "zestien": "zestig", "zeventien": "zeventig"},
    "en": {"thirteen": "thirty", "fourteen": "forty", "fifteen": "fifty", "sixteen": "sixty", "seventeen": "seventy"},
}


def _strip(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()


# ---------------------------------------------------------------- speaking


def _nl_below_100(n: int) -> str:
    if n < 20:
        return NL_UNITS[n]
    t, u = divmod(n, 10)
    if u == 0:
        return NL_TENS[t * 10]
    unit = NL_UNITS[u]
    joiner = "ën" if unit.endswith("e") else "en"
    return f"{unit}{joiner}{NL_TENS[t * 10]}"


def _nl_below_1000(n: int) -> str:
    h, r = divmod(n, 100)
    head = "" if h == 0 else ("honderd" if h == 1 else f"{NL_UNITS[h]}honderd")
    return head + (_nl_below_100(r) if r else "")


def _en_below_100(n: int) -> str:
    if n < 20:
        return EN_UNITS[n]
    t, u = divmod(n, 10)
    return EN_TENS[t * 10] + (f" {EN_UNITS[u]}" if u else "")


def _en_below_1000(n: int) -> str:
    h, r = divmod(n, 100)
    parts = []
    if h:
        parts.append(f"{EN_UNITS[h]} hundred")
    if r:
        parts.append(_en_below_100(r))
    return " ".join(parts)


def speak(amount: int, lang: str, hundreds_style: bool = True) -> str:
    """Words for a whole-euro amount below 100,000. `hundreds_style` says 1500 as 'fifteen hundred'."""
    if not 0 < amount < 100_000:
        raise ValueError(amount)
    th, rest = divmod(amount, 1000)
    if hundreds_style and 1000 < amount < 10_000 and amount % 100 == 0 and amount % 1000 != 0:
        h = amount // 100
        return f"{_nl_below_100(h)}honderd" if lang == "nl" else f"{_en_below_100(h)} hundred"
    if lang == "nl":
        head = "" if th == 0 else ("duizend" if th == 1 else f"{_nl_below_100(th)}duizend")
        tail = _nl_below_1000(rest) if rest else ""
        return " ".join(x for x in (head, tail) if x)
    head = "" if th == 0 else f"{_en_below_100(th)} thousand"
    tail = _en_below_1000(rest) if rest else ""
    return " ".join(x for x in (head, tail) if x)


def digits(amount: int, lang: str) -> str:
    s = f"{amount:,}"
    return s.replace(",", ".") if lang == "nl" else s


# ---------------------------------------------------------------- reading

_NL_UNIT = {w: i for i, w in enumerate(NL_UNITS)}
_NL_TEN = {w: v for v, w in NL_TENS.items()}


def _nl_word(w: str) -> int | None:
    """Parse one Dutch compound number word, e.g. 'vijfentwintighonderd' -> 2500."""
    w = _strip(w)
    if not w:
        return None
    if "duizend" in w:
        left, _, right = w.partition("duizend")
        lv = 1 if left == "" else _nl_word(left)
        rv = 0 if right == "" else _nl_word(right)
        return None if lv is None or rv is None else lv * 1000 + rv
    if "honderd" in w:
        left, _, right = w.partition("honderd")
        lv = 1 if left == "" else _nl_word(left)
        rv = 0 if right == "" else _nl_word(right)
        return None if lv is None or rv is None else lv * 100 + rv
    if w in _NL_UNIT:
        return _NL_UNIT[w]
    if w in _NL_TEN:
        return _NL_TEN[w]
    for ten_word, ten in _NL_TEN.items():
        if w.endswith(ten_word) and w[: -len(ten_word)].endswith("en"):
            unit = w[: -len(ten_word) - 2]
            if unit in _NL_UNIT and 0 < _NL_UNIT[unit] < 10:
                return ten + _NL_UNIT[unit]
    return None


_EN_SMALL = {w: i for i, w in enumerate(EN_UNITS)} | {w: v for v, w in EN_TENS.items()}
_ARTICLES = {"een", "één", "a", "an", "one", "nul", "zero"}
_DIGITS = re.compile(r"€?\s?(\d{1,3}(?:[.,]\d{3})+|\d+)(?:[.,](?:\d{2}|-))?")


def _parse_digits(text: str, lang: str) -> int | None:
    m = _DIGITS.search(text)
    if not m:
        return None
    raw = m.group(1)
    return int(re.sub(r"[.,]", "", raw))


def parse(text: str, lang: str) -> int | None:
    """The first amount in a transcript, or None. Digits win over words when both appear."""
    d = _parse_digits(text, lang)
    if d is not None:
        return d
    tokens = re.findall(r"[a-zA-Zëéèïöü-]+", text.lower())
    if lang == "nl":
        total, current, seen = 0, 0, False
        for t in tokens:
            if t in _ARTICLES:
                if seen:
                    break
                continue
            if t == "honderd" and seen:
                current = (current or 1) * 100
                continue
            if t == "duizend" and seen:
                total += (current or 1) * 1000
                current = 0
                continue
            v = _nl_word(t)
            if v is None:
                if seen:
                    break
                continue
            seen = True
            if v >= 1000:
                total += v
            else:
                current += v
        value = total + current
        return value if seen and value > 1 else None
    total, current, seen = 0, 0, False
    for t in tokens:
        if t in ("and",) and seen:
            continue
        if t in ("a", "one") and not seen:
            current, seen = 1, True
            continue
        if t in _EN_SMALL and t not in ("zero",):
            current += _EN_SMALL[t]
            seen = True
        elif t == "hundred" and seen:
            current *= 100
        elif t == "thousand" and seen:
            total += current * 1000
            current = 0
        elif seen:
            break
    value = total + current
    return value if seen and value > 1 else None


def confuse(text: str, lang: str) -> str:
    """The recogniser hears the ten instead of the teen (vijftien -> vijftig)."""
    for teen, ten in CONFUSABLE[lang].items():
        if teen in text:
            return text.replace(teen, ten, 1)
    return text


def has_confusable(text: str, lang: str) -> bool:
    return any(teen in text for teen in CONFUSABLE[lang])
