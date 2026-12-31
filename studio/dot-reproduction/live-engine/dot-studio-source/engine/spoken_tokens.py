"""Conservative ASR orthography equivalence; never substitute a spoken number.

Only an isolated, single digit and its exact ordinary English cardinal spelling
are treated alike. Multi-digit numbers, decimals, numeric dates/ratios/ranges,
ordinals, and all other words remain untouched.
"""
import re

TOKEN = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")
DIGITS = dict(zip("0123456789", "zero one two three four five six seven eight nine".split()))


def spoken_tokens(value):
    text = value.lower()
    out = []
    for m in TOKEN.finditer(text):
        token = m.group()
        a, b = m.span()
        paired_before = a >= 2 and text[a-1] in ".,:/-" and text[a-2].isdigit()
        paired_after = b+1 < len(text) and text[b] in ".,:/-" and text[b+1].isdigit()
        if token in DIGITS and not paired_before and not paired_after:
            token = DIGITS[token]
        out.append(token)
    return out
