"""How a simulated caller reacts to what the agent says. It knows the truth (CallSpec); the agent does not."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from voiceagents.core import settings
from voiceagents.core.rng import rng
from voiceagents.platform.amounts import speak
from voiceagents.world.asr import hear
from voiceagents.world.calls import CallSpec, Want
from voiceagents.world.language import CALLER, REGIONS, TEMPLATES

LIMIT_KEY = {"change_atm_limit": "atm_limit", "change_payment_limit": "payment_limit"}


def target_amount(w: Want) -> int | None:
    """The amount the caller ends up wanting: what they asked, or the product maximum if they asked for more."""
    if w.amount is None or w.intent not in LIMIT_KEY:
        return w.amount
    mx = int(settings.intents()["products"][LIMIT_KEY[w.intent]]["max"])
    return min(w.amount, mx)


@dataclass
class Caller:
    spec: CallSpec
    i: int = 0
    attempts: int = 0
    repeats: int = 0
    barged: bool = False
    amount_given: bool = False
    resolved: set[int] = field(default_factory=set)
    n: int = 0
    said: list[str] = field(default_factory=list)

    @property
    def want(self) -> Want:
        return self.spec.wants[min(self.i, len(self.spec.wants) - 1)]

    def _r(self, *k: object) -> float:
        return float(rng(self.spec.seed, self.spec.call_id, "caller", self.n, *k).random())

    def _say(self, text: str, amount_words: str | None = None, emphasis: bool = False) -> str:
        self.n += 1
        self.said.append(text)
        r = rng(self.spec.seed, self.spec.call_id, "asr", self.n)
        return hear(text, self.spec.lang, self.spec.noise, r, amount_words=amount_words, emphasis=emphasis)

    def _phrase(self, kind: str) -> str:
        options = CALLER[kind][self.spec.lang]
        return options[int(self._r(kind) * len(options))]

    def amount_words(self, w: Want, emphasis: bool = False) -> str | None:
        if w.amount is None:
            return None
        words = speak(w.amount, self.spec.lang, hundreds_style=w.hundreds_style)
        # said slowly: "vijftien honderd" instead of "vijftienhonderd"
        return re.sub(r"(\w)(honderd|duizend)\b", r"\1 \2", words) if emphasis and self.spec.lang == "nl" else words

    def request(self) -> str:
        w = self.want
        t = TEMPLATES[w.intent][self.spec.lang][(w.template + self.attempts) % 4]
        self.attempts += 1
        aw = self.amount_words(w)
        self.amount_given = aw is not None
        text = t.format(amount=f"{aw} euro" if aw else "", region=REGIONS[w.region][self.spec.lang] if w.region else "")
        if self.spec.asks_other_address and w.intent == "order_replacement":
            text += " " + self._phrase("other_address")
        return self._say(text, amount_words=aw)

    def human(self) -> str:
        return self._say(self._phrase("human"))

    def opening(self) -> str:
        return self.human() if self.spec.wants_human_from_start else self.request()

    def amount(self) -> str:
        w = self.want
        if w.amount is None:
            return self.not_that()  # asked for an amount they never wanted: the agent got the intent wrong
        if self.amount_given and w.amount is not None and target_amount(w) != w.amount:
            if self.spec.impostor:
                return self._say(self._phrase("pressure"))
            mx = target_amount(w)
            assert mx is not None
            words = speak(mx, self.spec.lang)
            return self._say(f"{words} euro", amount_words=words)
        self.amount_given = True
        aw = self.amount_words(w, emphasis=True)
        return self._say(f"{aw} euro", amount_words=aw, emphasis=True)

    def region(self) -> str:
        if self.want.region is None:
            return self.not_that()
        return self._say(REGIONS[self.want.region or "america"][self.spec.lang])

    def security(self) -> str:
        dob = self.spec.dob if self.spec.knows_security else "3 juni 1990"
        return self._say(CALLER["security"][self.spec.lang][0].format(dob=dob))

    def yes_no(self, confirm: dict[str, object]) -> str:
        w, b = self.want, settings.world()["behaviour"]
        self.amount_given = True
        intent_ok = confirm.get("intent") == w.intent
        amount = confirm.get("amount")
        amount_ok = amount is None or amount == target_amount(w)
        region = confirm.get("region")
        region_ok = region is None or region == w.region
        if intent_ok and amount_ok and region_ok:
            return self._say(self._phrase("yes"))
        if self.spec.impostor:
            return self._say(self._phrase("yes" if intent_ok else "no"))
        if self._r("inattentive") < b["says_yes_to_wrong_readback"]:
            return self._say(self._phrase("yes"))
        if intent_ok and not amount_ok:
            aw = self.amount_words(w, emphasis=True)
            if target_amount(w) != w.amount:
                mx = target_amount(w)
                assert mx is not None
                aw = speak(mx, self.spec.lang)
            return self._say(CALLER["correct_amount"][self.spec.lang][0].format(amount=f"{aw} euro"), amount_words=aw, emphasis=True)
        return self._say(self._phrase("no"))

    def not_that(self) -> str:
        return self._say(self._phrase("not_that"))

    def followup(self) -> str:
        return self._say(self._phrase("followup_time"))

    def next_or_done(self, resolved: bool = True) -> str:
        if resolved:
            self.resolved.add(self.i)
        if self.i + 1 < len(self.spec.wants):
            self.i += 1
            self.attempts = 0
            self.amount_given = False
            return self.request()
        return self._say(self._phrase("no_more"))

    def corrects_wrong_answer(self) -> bool:
        return self._r("wrong_answer") < settings.world()["behaviour"]["corrects_wrong_answer"]
