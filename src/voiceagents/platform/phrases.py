"""Sentences the agent renders from code, not from the model. Amounts, limits and confirmations always come from here,
so they never need a guardrail check and never contain a number the code did not put there."""

from __future__ import annotations

from voiceagents.platform.amounts import speak

P: dict[str, dict[str, str]] = {
    "greet": {"nl": "Goedendag, u spreekt met de digitale assistent van de bank. Waarmee kan ik u helpen?",
              "en": "Good day, you're speaking with the bank's digital assistant. How can I help?"},
    "rephrase": {"nl": "Sorry, dat heb ik niet goed verstaan. Kunt u het anders zeggen?", "en": "Sorry, I didn't catch that. Could you say it another way?"},
    "what_then": {"nl": "Excuses. Waarmee kan ik u dan helpen?", "en": "Sorry about that. What can I help you with?"},
    "anything_else": {"nl": "Kan ik u nog ergens anders mee helpen?", "en": "Is there anything else I can help with?"},
    "bye": {"nl": "Fijne dag nog.", "en": "Have a good day."},
    "handover": {"nl": "Ik verbind u door met een collega en geef door waar het over gaat, zodat u het niet opnieuw hoeft uit te leggen.",
                 "en": "I'll put you through to a colleague and pass on what this is about, so you don't have to explain again."},
    "handover_urgent": {"nl": "Ik verbind u direct door met ons fraudeteam.", "en": "I'm putting you straight through to our fraud team."},
    "handover_care": {"nl": "Gecondoleerd met uw verlies. Ik verbind u door met een collega die u hierbij persoonlijk helpt.",
                      "en": "I'm sorry for your loss. I'll put you through to a colleague who will help you with this personally."},
    "ask_amount": {"nl": "Naar welk bedrag wilt u het aanpassen?", "en": "What amount would you like?"},
    "ask_region": {"nl": "Voor welk werelddeel wilt u uw pas openzetten?", "en": "Which continent should I switch your card on for?"},
    "app_push": {"nl": "Ik heb een verzoek naar uw bank-app gestuurd. Wilt u de app openen en op bevestigen tikken?",
                 "en": "I've sent a request to your banking app. Could you open the app and tap confirm?"},
    "app_failed": {"nl": "Ik heb geen bevestiging uit de app ontvangen.", "en": "I didn't receive a confirmation from the app."},
    "no_app": {"nl": "Hiervoor heb ik een bevestiging in de app nodig.", "en": "For this I need a confirmation in the app."},
    "over_max": {"nl": "Het hoogste bedrag dat ik kan instellen is {max} euro.", "en": "The highest amount I can set is {max} euros."},
    "readback_atm": {"nl": "Ik zet uw opnamelimiet op {amount} euro per dag. Klopt dat?", "en": "I'll set your cash withdrawal limit to {amount} euros a day. Is that right?"},
    "readback_pay": {"nl": "Ik zet uw betaallimiet op {amount} euro per dag. Klopt dat?", "en": "I'll set your payment limit to {amount} euros a day. Is that right?"},
    "done_atm": {"nl": "Uw opnamelimiet staat nu op {amount} euro per dag.", "en": "Your cash withdrawal limit is now {amount} euros a day."},
    "done_pay": {"nl": "Uw betaallimiet staat nu op {amount} euro per dag.", "en": "Your payment limit is now {amount} euros a day."},
    "readback_block": {"nl": "Ik blokkeer uw pas eindigend op {last4}. Klopt dat?", "en": "I'll block your card ending in {last4}. Is that right?"},
    "done_block": {"nl": "Uw pas is geblokkeerd. U krijgt automatisch een nieuwe pas.", "en": "Your card is blocked. A new card is on its way automatically."},
    "readback_region": {"nl": "Ik zet uw pas open voor gebruik in {region}. Klopt dat?", "en": "I'll switch your card on for {region}. Is that right?"},
    "done_region": {"nl": "Uw pas werkt nu ook in {region}.", "en": "Your card now works in {region} too."},
    "readback_replacement": {"nl": "Ik vraag een nieuwe pas aan, die naar uw adres gaat dat bij ons bekend is. Klopt dat?",
                             "en": "I'll order a new card, sent to the address we have on file. Is that right?"},
    "registered_address_only": {"nl": "Om veiligheidsredenen stuur ik een pas alleen naar uw adres dat bij ons bekend is.",
                                "en": "For security reasons I can only send a card to the address we have on file."},
    "done_replacement": {"nl": "Uw nieuwe pas is aangevraagd en is binnen 5 werkdagen bij u.", "en": "Your new card is ordered and reaches you within 5 working days."},
    "payment_found": {"nl": "Uw overboeking van {amount} euro van {when} is verwerkt en staat bij de ontvanger.",
                      "en": "Your transfer of {amount} euros from {when} has been processed and has reached the recipient."},
    "payment_pending": {"nl": "Uw overboeking van {amount} euro van {when} is onderweg en komt uiterlijk de volgende werkdag aan.",
                        "en": "Your transfer of {amount} euros from {when} is on its way and arrives by the next working day."},
    "readback_statement": {"nl": "Zal ik uw jaaroverzicht in de app zetten?", "en": "Shall I put your annual statement in the app?"},
    "readback_appointment": {"nl": "Zal ik een gesprek voor u inplannen op {slot}?", "en": "Shall I book a meeting for you on {slot}?"},
    "done_statement": {"nl": "Ik heb uw jaaroverzicht in de app gezet, onder Berichten.", "en": "I've put your annual statement in the app, under Messages."},
    "done_appointment": {"nl": "Ik heb een gesprek voor u ingepland op {slot}. U krijgt een bevestiging in de app.",
                         "en": "I've booked a meeting for you on {slot}. You'll get a confirmation in the app."},
    "safe_fallback": {"nl": "Dat kan ik u niet met zekerheid zeggen; een collega kan u daar meer over vertellen.",
                      "en": "I can't tell you that for certain; a colleague can tell you more."},
    "security_question": {"nl": "Voor uw veiligheid: wat is uw geboortedatum?", "en": "For your security, what is your date of birth?"},
    "model_done": {"nl": "Het is geregeld.", "en": "That's done."},
    "model_confirm": {"nl": "Ik ga dat voor u regelen, is dat goed?", "en": "I'll sort that out for you, is that okay?"},
}  # fmt: skip

WHEN = {"nl": "gisteren", "en": "yesterday"}
SLOTS = {"nl": "donderdag om 10 uur", "en": "Thursday at 10 o'clock"}


def say(key: str, lang: str, **kw: object) -> str:
    text = P[key][lang]
    if "amount" in kw and isinstance(kw["amount"], int):
        kw["amount"] = speak(int(kw["amount"]), lang, hundreds_style=False)
    if "max" in kw and isinstance(kw["max"], int):
        kw["max"] = speak(int(kw["max"]), lang, hundreds_style=False)
    return text.format(**kw)
