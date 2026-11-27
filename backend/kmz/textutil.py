"""Textové utility: normalizace se ZACHOVÁNÍM délky (offsety sedí na originál), citace, negace."""
from __future__ import annotations

import re
from functools import lru_cache

_SRC = "áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽäöüÄÖÜ"
_DST = "acdeeinorstuuyzACDEEINORSTUUYZaouAOU"
_TABLE = str.maketrans(_SRC, _DST)


def norm(text: str) -> str:
    """lowercase + bez diakritiky, stejná délka jako vstup."""
    out = text.translate(_TABLE).lower()
    # .lower() může u exotických znaků změnit délku – pojistka
    return out if len(out) == len(text) else text.lower()


@lru_cache(maxsize=4096)
def rx(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.IGNORECASE | re.MULTILINE)


def sentence_around(text: str, start: int, end: int, max_len: int = 240) -> tuple[int, int]:
    """Rozšíří shodu na celou větu/řádek (pro čitelnou citaci)."""
    left = max(text.rfind(". ", 0, start), text.rfind("\n", 0, start))
    s = 0 if left < 0 else left + 1
    while s < start and text[s] in " \n":
        s += 1
    candidates = [i for i in (text.find(". ", end), text.find("\n", end)) if i >= 0]
    e = min(candidates) + 1 if candidates else len(text)
    if e - s > max_len:  # ořízni okolo shody
        s = max(s, start - max_len // 2)
        e = min(e, end + max_len // 2)
    return s, e


def is_negated(ntext: str, start: int, negations: list[str], window: int = 30) -> bool:
    pre = ntext[max(0, start - window) : start]
    # negace platí jen v rámci stejné věty
    cut = max(pre.rfind(". "), pre.rfind("\n"), pre.rfind(", d+"))
    if cut >= 0:
        pre = pre[cut + 1 :]
    return any(rx(n).search(pre) for n in negations)


def find_all(text: str, patterns: list[str], negations: list[str] | None = None, window: int = 30):
    """Vrátí [(pattern, start, end)] pro nenegované shody v `text` (originál)."""
    nt = norm(text)
    hits = []
    for p in patterns:
        for m in rx(p).finditer(nt):
            if negations and is_negated(nt, m.start(), negations, window):
                continue
            hits.append((p, m.start(), m.end()))
    return hits


def verify_quote(source: str, quote: str) -> tuple[bool, int | None, int | None]:
    """Ověří, že citace (např. od LLM) je skutečně ve zdroji. Tolerantní k bílým znakům/diakritice."""
    if not quote:
        return False, None, None
    i = source.find(quote)
    if i >= 0:
        return True, i, i + len(quote)
    ns, nq = norm(source), norm(re.sub(r"\s+", " ", quote.strip()))
    flat = re.sub(r"\s+", " ", ns)
    j = flat.find(nq)
    if j < 0:
        return False, None, None
    # přepočet offsetu z "flat" zpět na originál
    k = n = 0
    while k < len(ns) and n < j:
        if ns[k].isspace():
            while k + 1 < len(ns) and ns[k + 1].isspace():
                k += 1
        k += 1
        n += 1
    return True, k, min(len(source), k + len(quote))
