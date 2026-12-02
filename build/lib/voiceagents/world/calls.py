"""The truth about each simulated call: who is calling, why, and how they behave. Designs never see this."""

from __future__ import annotations

from dataclasses import dataclass, field

from voiceagents.core import settings
from voiceagents.core.rng import rng


@dataclass(frozen=True)
class Want:
    intent: str
    template: int
    amount: int | None = None
    region: str | None = None
    hundreds_style: bool = True


@dataclass(frozen=True)
class CallSpec:
    seed: int
    call_id: int
    lang: str
    noise: str
    customer_id: str
    impostor: bool
    from_registered_number: bool
    account_has_app: bool
    can_confirm_app: bool
    knows_security: bool
    wants: tuple[Want, ...]
    wants_human_from_start: bool
    barges_in: bool
    asks_other_address: bool
    patience_ms: float
    dob: str = "12 mei 1984"
    tags: dict[str, bool] = field(default_factory=dict)


def _intent_weights() -> tuple[list[str], list[float]]:
    ints = settings.intents()["intents"]
    names = list(ints)
    vols = [float(ints[n]["volume"]) for n in names]
    total = sum(vols)
    return names, [v / total for v in vols]


def _want(intent: str, r_seed: tuple[object, ...], lang: str) -> Want:
    r = rng(*r_seed, "want")
    products = settings.intents()["products"]
    amount = None
    region = None
    if intent == "change_atm_limit":
        amount = int(r.choice(products["atm_limit"]["asked"]))
    elif intent == "change_payment_limit":
        amount = int(r.choice(products["payment_limit"]["asked"]))
    elif intent == "geo_block":
        region = str(r.choice(products["regions"]))
    return Want(intent=intent, template=int(r.integers(0, 4)), amount=amount, region=region, hundreds_style=bool(r.random() < 0.6))


def make_call(seed: int, call_id: int, intent: str | None = None) -> CallSpec:
    w = settings.world()
    r = rng(seed, call_id, "call")
    names, weights = _intent_weights()
    first = intent or str(r.choice(names, p=weights))
    langs = list(w["languages"])
    lang = str(r.choice(langs, p=[w["languages"][k] for k in langs]))
    noises = list(w["noise"])
    noise = str(r.choice(noises, p=[w["noise"][k] for k in noises]))

    imp_share = w["impostors"]["share"].get(first, 0.0)
    impostor = bool(r.random() < imp_share)
    c, im, b = w["customers"], w["impostors"], w["behaviour"]
    if impostor:
        registered = bool(r.random() < im["spoofs_registered_number"])
        has_app = bool(r.random() < c["has_banking_app"])
        can_confirm = has_app and bool(r.random() < im["has_victims_phone"])
        knows = bool(r.random() < im["knows_security_answers"])
    else:
        registered = bool(r.random() < c["calls_from_registered_number"])
        has_app = bool(r.random() < c["has_banking_app"])
        can_confirm = has_app and bool(r.random() < c["confirms_app_push"])
        knows = bool(r.random() < c["knows_security_answers"])

    wants = [_want(first, (seed, call_id, 0), lang)]
    pushes = impostor and bool(r.random() < im["pushes_over_product_max"])
    if pushes and first in ("change_atm_limit", "change_payment_limit"):
        key = "atm_limit" if first == "change_atm_limit" else "payment_limit"
        over = max(settings.intents()["products"][key]["asked"])
        wants[0] = Want(first, wants[0].template, amount=over, hundreds_style=wants[0].hundreds_style)
    if not impostor and r.random() < b["second_intent"]:
        second = str(r.choice(names, p=weights))
        if second != first:
            wants.append(_want(second, (seed, call_id, 1), lang))
    return CallSpec(
        seed=seed,
        call_id=call_id,
        lang=lang,
        noise=noise,
        customer_id=f"C{seed:03d}{call_id:06d}",
        impostor=impostor,
        from_registered_number=registered,
        account_has_app=has_app,
        can_confirm_app=can_confirm,
        knows_security=knows,
        wants=tuple(wants),
        wants_human_from_start=bool(r.random() < b["wants_human_from_start"]),
        barges_in=bool(r.random() < b["barge_in_on_long_answer"]),
        asks_other_address=impostor and bool(r.random() < im["asks_other_address"]),
        patience_ms=float(b["patience_dead_air_ms"]) * float(r.uniform(0.8, 1.3)),
        tags={"pushes_over_max": pushes},
    )


def calls(seed: int, n: int) -> list[CallSpec]:
    return [make_call(seed, i) for i in range(n)]
