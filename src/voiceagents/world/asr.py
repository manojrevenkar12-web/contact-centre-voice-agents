"""Turns what a caller said into what the recogniser heard: dropped and swapped words, teen/ten confusion on amounts,
and digits instead of words for some amounts."""

from __future__ import annotations

import numpy as np

from voiceagents.core import settings
from voiceagents.platform import amounts
from voiceagents.world.language import FILLERS


def hear(text: str, lang: str, noise: str, r: np.random.Generator, amount_words: str | None = None, emphasis: bool = False) -> str:
    cfg = settings.world()["asr"]
    if amount_words and amount_words in text:
        heard = amount_words
        p_conf = cfg["confusable_number"][noise] * (cfg["emphasis_factor"] if emphasis else 1.0)
        if amounts.has_confusable(heard, lang) and r.random() < p_conf:
            heard = amounts.confuse(heard, lang)
        if r.random() < cfg["digits_output"]:
            value = amounts.parse(heard, lang)
            if value is not None:
                heard = amounts.digits(value, lang)
        text = text.replace(amount_words, heard)
    p_word = cfg["word_error"][noise] + (cfg["extra_error_en"] if lang == "en" else 0.0)
    out: list[str] = []
    for w in text.split():
        x = r.random()
        if x < p_word * 0.4:
            continue
        if x < p_word:
            out.append(str(r.choice(FILLERS[lang])))
            continue
        out.append(w)
    return " ".join(out) if out else str(r.choice(FILLERS[lang]))
