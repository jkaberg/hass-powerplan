"""Romania (D13 §9.1): household electricity VAT 21 %, from TEDB; the state's per-kWh lines.

The cogeneration contribution, the green certificates and the excise are the
state's, per kWh excl. VAT, as ANRE's comparator states them for every zone
(D-0603). The green certificates are each supplier's pass-through of
one national quota and vary by a few tenths of a percent between suppliers; the
module holds the figure most offers state. `anre.disagreements` is the canary:
the adapter logs where the comparator has moved on from the module.
"""

from datetime import date
from decimal import Decimal

from .base import CountryModule, Levy, Rate, tedb
from .registry import register

COMPARATOR = "https://posf.ro/comparator"
READ = date(2026, 9, 24)
#: ANRE's orders 65/2026 (from November) and 72/2026 (from January), as reported.
ORDER_72 = (
    "https://alba24.ro/facturile-la-energie-electrica-in-2027-anre-reduce-una-dintre-"
    "contributiile-platite-de-consumatori-de-la-1-ianuarie-1173645.html"
)
READ_2027 = date(2026, 12, 30)

MODULE = register(
    CountryModule(
        code="RO",
        name="Romania",
        currency="RON",
        time_zones=("Europe/Bucharest",),
        vat=tedb("21"),
        tedb="RO",
        levies=(
            Levy(
                "cogenerare",
                (
                    Rate(None, Decimal("0.01450"), COMPARATOR, READ),
                    Rate(date(2026, 11, 1), Decimal("0.0157"), ORDER_72, READ_2027),
                    Rate(date(2027, 1, 1), Decimal("0.0122"), ORDER_72, READ_2027),
                ),
            ),
            Levy("certificate_verzi", (Rate(None, Decimal("0.07402"), COMPARATOR, READ),)),
            Levy("acciza", (Rate(None, Decimal("0.00768"), COMPARATOR, READ),)),
        ),
    )
)
