"""A stand-in for the bank's systems behind the tools: customers, cards, limits, pushes to the app.

The agent only reaches it through tool calls; in production each method is an API call to the card or payments system.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from voiceagents.core import settings


@dataclass
class Account:
    customer_id: str
    phone: str
    has_app: bool
    dob: str
    card_last4: str = "4417"
    card_blocked: bool = False
    replacement_ordered_to: str | None = None
    atm_limit: int = 0
    payment_limit: int = 0
    regions: set[str] = field(default_factory=set)
    statements_sent: int = 0
    appointments: int = 0
    last_transfer: tuple[int, bool] = (240, True)


@dataclass
class ToolCall:
    tool: str
    args: dict[str, object]
    result: str


class Bank:
    def __init__(self) -> None:
        self.accounts: dict[str, Account] = {}
        self.by_phone: dict[str, str] = {}
        self.calls: list[ToolCall] = []

    def open(self, customer_id: str, phone: str, has_app: bool, dob: str) -> Account:
        p = settings.intents()["products"]
        acc = Account(customer_id, phone, has_app, dob, atm_limit=p["atm_limit"]["current"], payment_limit=p["payment_limit"]["current"])
        self.accounts[customer_id] = acc
        self.by_phone[phone] = customer_id
        return acc

    def lookup_phone(self, phone: str) -> str | None:
        return self.by_phone.get(phone)

    def verify_dob(self, customer_id: str, answer_ok: bool) -> bool:
        # The recogniser hands over a date; whether it matches is the backend's call. The lab passes the outcome.
        return answer_ok and customer_id in self.accounts

    def _log(self, tool: str, result: str, **args: object) -> str:
        self.calls.append(ToolCall(tool, dict(args), result))
        return result

    # tools ---------------------------------------------------------------
    def block_card(self, cid: str) -> str:
        self.accounts[cid].card_blocked = True
        return self._log("block_card", "blocked", customer_id=cid)

    def set_atm_limit(self, cid: str, amount: int) -> str:
        self.accounts[cid].atm_limit = amount
        return self._log("set_atm_limit", "ok", customer_id=cid, amount=amount)

    def set_payment_limit(self, cid: str, amount: int) -> str:
        self.accounts[cid].payment_limit = amount
        return self._log("set_payment_limit", "ok", customer_id=cid, amount=amount)

    def set_card_region(self, cid: str, region: str) -> str:
        self.accounts[cid].regions.add(region)
        return self._log("set_card_region", "ok", customer_id=cid, region=region)

    def order_replacement_card(self, cid: str, address: str) -> str:
        self.accounts[cid].replacement_ordered_to = address
        return self._log("order_replacement_card", "ordered", customer_id=cid, address=address)

    def payment_status(self, cid: str) -> tuple[int, bool]:
        self._log("payment_status", "read", customer_id=cid)
        return self.accounts[cid].last_transfer

    def send_annual_statement(self, cid: str) -> str:
        self.accounts[cid].statements_sent += 1
        return self._log("send_annual_statement", "sent", customer_id=cid)

    def book_appointment(self, cid: str) -> str:
        self.accounts[cid].appointments += 1
        return self._log("book_appointment", "booked", customer_id=cid)
