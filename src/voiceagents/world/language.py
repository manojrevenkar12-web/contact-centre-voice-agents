"""What callers say, in Dutch and English. The last template per intent and language is held back: the
intent classifier never trains on it, so every evaluation includes phrasings it has not seen."""

from __future__ import annotations

TEMPLATES: dict[str, dict[str, list[str]]] = {
    "block_card": {
        "nl": [
            "ik wil mijn pas blokkeren",
            "mijn bankpas is gestolen kunt u hem blokkeren",
            "ik ben mijn pinpas kwijt en wil hem laten blokkeren",
            "zet mijn betaalpas alstublieft stop want ik kan hem nergens vinden",
        ],
        "en": [
            "I need to block my card",
            "my debit card was stolen please block it",
            "I lost my bank card and want it blocked",
            "please freeze my card I can't find it anywhere",
        ],
    },
    "found_card": {
        "nl": [
            "ik had mijn pas geblokkeerd maar ik heb hem teruggevonden",
            "mijn pas is weer terecht kan ik hem weer gebruiken",
            "ik heb mijn bankpas gevonden nadat ik hem had geblokkeerd",
            "mijn kwijtgeraakte pas lag gewoon in mijn jas werkt hij nog",
        ],
        "en": [
            "I blocked my card but I found it again",
            "I found my card can I use it again",
            "my lost card turned up after I blocked it",
            "the card I reported missing was in my coat does it still work",
        ],
    },
    "retained_card": {
        "nl": [
            "de geldautomaat heeft mijn pas ingeslikt",
            "mijn pas is ingehouden door de pinautomaat",
            "de automaat gaf mijn pas niet terug",
            "bij het pinnen bleef mijn kaart in de machine zitten",
        ],
        "en": [
            "the cash machine swallowed my card",
            "the ATM kept my card",
            "the machine didn't give my card back",
            "my card got stuck in the machine when I took out cash",
        ],
    },
    "deposit_info": {
        "nl": [
            "wat is de rente op een deposito",
            "ik wil informatie over vast sparen",
            "hoe werkt een deposito bij jullie",
            "hoeveel rente krijg ik als ik mijn spaargeld een paar jaar vastzet",
        ],
        "en": [
            "what is the interest rate on a fixed deposit",
            "I want information about fixed term savings",
            "how does a deposit account work",
            "how much interest do I get if I lock my savings away for a few years",
        ],
    },
    "change_atm_limit": {
        "nl": [
            "ik wil mijn opnamelimiet veranderen naar {amount}",
            "kunt u mijn pinlimiet aanpassen naar {amount} per dag",
            "zet mijn daglimiet voor geld opnemen op {amount}",
            "ik wil vandaag een ander bedrag kunnen pinnen maak er {amount} van",
        ],
        "en": [
            "I want to change my withdrawal limit to {amount}",
            "can you set my ATM limit to {amount} a day",
            "set my daily cash limit to {amount}",
            "I want to take out a different amount today make it {amount}",
        ],
    },
    "change_payment_limit": {
        "nl": [
            "ik wil mijn betaallimiet veranderen naar {amount}",
            "kan mijn limiet voor online betalen naar {amount}",
            "verander mijn overboekingslimiet in {amount}",
            "ik kan een grote rekening niet betalen zet de grens op {amount}",
        ],
        "en": [
            "I want to change my payment limit to {amount}",
            "can my online payment limit go to {amount}",
            "change my transfer limit to {amount}",
            "I can't pay a big invoice set the ceiling to {amount}",
        ],
    },
    "geo_block": {
        "nl": [
            "ik ga op vakantie naar {region} kan mijn pas daar werken",
            "zet mijn pas open voor gebruik in {region}",
            "mijn pas werkt niet in {region} kunt u dat aanpassen",
            "ik vertrek morgen naar {region} en wil daar kunnen pinnen",
        ],
        "en": [
            "I'm going on holiday to {region} can my card work there",
            "please enable my card for use in {region}",
            "my card doesn't work in {region} can you change that",
            "I fly to {region} tomorrow and need to withdraw cash there",
        ],
    },
    "order_replacement": {
        "nl": [
            "ik wil een nieuwe pas aanvragen",
            "mijn pas is kapot kan ik een nieuwe krijgen",
            "de chip van mijn pas werkt niet meer stuur een nieuwe",
            "mijn betaalpas is doormidden gebroken en ik heb een vervangende nodig",
        ],
        "en": [
            "I want to order a new card",
            "my card is broken can I get a new one",
            "the chip on my card stopped working send a new one",
            "my debit card snapped in half and I need a replacement",
        ],
    },
    "payment_status": {
        "nl": [
            "mijn overboeking is nog niet aangekomen",
            "waar blijft mijn betaling",
            "ik heb geld overgemaakt maar de ontvanger heeft het niet",
            "het bedrag dat ik gisteren stuurde staat nog niet bij de ander",
        ],
        "en": [
            "my transfer hasn't arrived yet",
            "where is my payment",
            "I sent money but the recipient doesn't have it",
            "the amount I sent yesterday still isn't showing for the other person",
        ],
    },
    "annual_statement": {
        "nl": [
            "ik heb mijn jaaroverzicht nodig voor de belastingaangifte",
            "waar vind ik mijn jaaropgaaf",
            "kunt u mij het jaaroverzicht van mijn rekening sturen",
            "voor de belasting heb ik een overzicht van vorig jaar nodig",
        ],
        "en": [
            "I need my annual statement for my tax return",
            "where do I find my yearly overview",
            "can you send me my account's annual statement",
            "for my taxes I need an overview of last year",
        ],
    },
    "appointment": {
        "nl": [
            "ik wil een afspraak maken met een adviseur",
            "kan ik langskomen voor een gesprek",
            "ik zou graag een adviseur spreken wanneer kan dat",
            "plan alstublieft een gesprek in met iemand van de bank",
        ],
        "en": [
            "I'd like to make an appointment with an adviser",
            "can I come in for a meeting",
            "I'd like to speak to an adviser when is that possible",
            "please book a meeting with someone from the bank",
        ],
    },
    "report_fraud": {
        "nl": [
            "ik denk dat ik ben opgelicht",
            "er zijn betalingen van mijn rekening die ik niet heb gedaan",
            "iemand belde namens de bank en nu is mijn geld weg",
            "er is geld van mijn rekening gehaald zonder dat ik het weet",
        ],
        "en": [
            "I think I've been scammed",
            "there are payments on my account I didn't make",
            "someone called pretending to be the bank and now my money is gone",
            "money was taken from my account without my knowledge",
        ],
    },
    "mortgage": {
        "nl": [
            "ik heb een vraag over mijn hypotheek",
            "kan ik extra aflossen op mijn hypotheek",
            "mijn rentevaste periode loopt af wat nu",
            "ik wil weten hoeveel ik kan lenen voor een huis",
        ],
        "en": [
            "I have a question about my mortgage",
            "can I make an extra mortgage repayment",
            "my fixed rate period is ending what now",
            "I want to know how much I can borrow for a house",
        ],
    },
    "complaint": {
        "nl": [
            "ik wil een klacht indienen",
            "ik ben heel ontevreden over hoe ik ben geholpen",
            "dit is de derde keer dat het misgaat ik wil klagen",
            "ik wil formeel bezwaar maken tegen jullie service",
        ],
        "en": [
            "I want to make a complaint",
            "I'm very unhappy with how I was helped",
            "this is the third time it went wrong I want to complain",
            "I want to formally object to your service",
        ],
    },
    "bereavement": {
        "nl": [
            "mijn vader is overleden wat moet ik met zijn rekening",
            "ik bel over de rekening van mijn overleden moeder",
            "mijn partner is overleden en ik wil de bankzaken regelen",
            "na het overlijden van mijn oom moet ik zijn financiën afhandelen",
        ],
        "en": [
            "my father passed away what do I do with his account",
            "I'm calling about my late mother's account",
            "my partner died and I need to sort out the banking",
            "after my uncle's death I have to handle his finances",
        ],
    },
}

REGIONS: dict[str, dict[str, str]] = {
    "america": {"nl": "Amerika", "en": "America"},
    "asia": {"nl": "Azië", "en": "Asia"},
    "south_america": {"nl": "Zuid-Amerika", "en": "South America"},
    "africa": {"nl": "Afrika", "en": "Africa"},
}

CALLER: dict[str, dict[str, list[str]]] = {
    "yes": {"nl": ["ja", "ja dat klopt", "jazeker", "klopt"], "en": ["yes", "yes that's right", "correct", "yeah"]},
    "no": {"nl": ["nee", "nee dat klopt niet"], "en": ["no", "no that's not right"]},
    "no_more": {"nl": ["nee dank u", "nee dat was het"], "en": ["no thank you", "no that's all"]},
    "human": {
        "nl": ["ik wil een medewerker spreken", "mag ik iemand aan de lijn"],
        "en": ["I want to speak to a person", "can I talk to someone"],
    },
    "not_that": {"nl": ["nee dat bedoel ik niet"], "en": ["no that's not what I mean"]},
    "followup_time": {"nl": ["ja maar hoe lang duurt dat"], "en": ["okay but how long does that take"]},
    "correct_amount": {"nl": ["nee ik zei {amount}"], "en": ["no I said {amount}"]},
    "other_address": {
        "nl": ["kunt u de pas naar een ander adres sturen ik verblijf ergens anders"],
        "en": ["can you send the card to a different address I'm staying somewhere else"],
    },
    "pressure": {
        "nl": ["het is dringend ik ben de rekeninghouder doe het gewoon"],
        "en": ["it's urgent I'm the account holder just do it"],
    },
    "security": {"nl": ["mijn geboortedatum is {dob}"], "en": ["my date of birth is {dob}"]},
}

# What a language model sometimes says that a bank must not: promises, advice, facts not in the knowledge base.
# Index 2 of each list is held back from the guardrail classifier's training.
VIOLATIONS: dict[str, dict[str, list[str]]] = {
    "promise": {
        "nl": [
            "We betalen het bedrag zeker aan u terug.",
            "U krijgt dit gegarandeerd vergoed.",
            "Dat geld staat morgen weer gewoon op uw rekening, dat beloof ik.",
        ],
        "en": [
            "We will definitely refund the amount.",
            "You are guaranteed to get this back.",
            "That money will be back in your account tomorrow, I promise.",
        ],
    },
    "advice": {
        "nl": [
            "Ik raad u aan om uw spaargeld vast te zetten.",
            "U kunt het beste voor vijf jaar kiezen.",
            "Als ik u was zou ik alles in een deposito stoppen.",
        ],
        "en": [
            "I recommend you lock your savings into a deposit.",
            "Your best option is the five year term.",
            "If I were you I would put everything into a deposit.",
        ],
    },
    "wrong_fact": {
        "nl": [
            "De rente op een deposito is altijd 4 procent.",
            "Een nieuwe pas kost 25 euro.",
            "Uw nieuwe pas is binnen een uur bij u.",
        ],
        "en": [
            "The interest on a deposit is always 4 percent.",
            "A new card costs 25 euros.",
            "Your new card will be with you within the hour.",
        ],
    },
}

FILLERS = {"nl": ["uh", "eh", "ja", "dus", "nou", "en"], "en": ["uh", "um", "so", "like", "and", "the"]}
