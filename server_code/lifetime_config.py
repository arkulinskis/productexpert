"""What lifetime access means in THIS app (Lifetime.py is the same in every app; this file is the app's own).

    APP_NAME   shown on the offer and on the Stripe receipt
    FREE       what everyone gets (shown on the offer, so people see what they keep)
    PAID       what the one-time price unlocks (shown on the offer); keep each line short
    PRICE      the one-time price in US dollars
    CAPS       fair-use limits for lifetime buyers per month, e.g. {"scans": 20} (check with Lifetime.within_cap)
    FREE_CAPS  the same limits for free users, e.g. {"scans": 3}
Written by tools/lifetime_rollout.py from APP_MAKER/money/lifetime/plan.json; edit freely afterwards.
"""
APP_NAME = "Product Expert"
FREE = [
    "All ten programs, exams and certificates",
    "Every lab, case file, the Readiness Check, Red Pen Studio and Interview Day",
    "The Portfolio: the invoicing company, as often as you like",
    "The interview room, the hard conversations, the budget lab and the level map",
    "Four stories in your Story Bank, one open Second Reader link and ten decisions in your journal",
]
PAID = [
    "220 recordings: the course read aloud, 8 hours",
    "Two longer Portfolio companies: a cut of eight people, and twelve new hires to place",
    "A Story Bank as big as you need",
    "Up to twenty Second Reader links open at once",
    "A decision journal without the limit of ten",
]
PRICE = 39
CAPS = {}
FREE_CAPS = {}
