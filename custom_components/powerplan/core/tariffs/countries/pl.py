"""Poland (D13 §9.1): household electricity VAT 23 %, from TEDB; OZE and cogeneration.

The OZE fee and the cogeneration fee are national, per kWh excl. VAT, collected
on the grid bill: 2026's 7.30 and 3.00 PLN/MWh, as Tauron's card states them
with VAT (0.009 and 0.0037 PLN/kWh ÷ 1.23, D-0606); 2027's 6.40 and 3.41, from URE.
"""

from datetime import date
from decimal import Decimal

from .base import CountryModule, Levy, Rate, tedb
from .registry import register

TAURON = "https://taniej.tauron-dystrybucja.pl/"
URE = (
    "https://www.ure.gov.pl/pl/urzad/informacje-ogolne/aktualnosci/13572,Prezes-Urzedu-Regulacji-"
    "Energetyki-zatwierdzila-taryfy-na-sprzedaz-przesyl-i-dys.html"
)
READ_2027 = date(2026, 12, 30)
END_2027 = date(2027, 12, 31)

MODULE = register(
    CountryModule(
        code="PL",
        name="Poland",
        currency="PLN",
        time_zones=("Europe/Warsaw",),
        vat=tedb("23"),
        tedb="PL",
        levies=(
            Levy(
                "oze",
                (
                    Rate(date(2026, 1, 1), Decimal("0.0073"), TAURON),
                    Rate(date(2027, 1, 1), Decimal("0.0064"), URE, READ_2027, until=END_2027),
                ),
            ),
            Levy(
                "kog",
                (
                    Rate(date(2026, 1, 1), Decimal("0.0030"), TAURON),
                    Rate(date(2027, 1, 1), Decimal("0.00341"), URE, READ_2027, until=END_2027),
                ),
            ),
        ),
    )
)
