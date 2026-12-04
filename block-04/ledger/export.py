"""CSV export a havi bruttó költségösszesítésből.

Szerződés (a feladatleírás szerint): fejléc ``provider,gross_huf``,
szolgáltatónév szerint rendezett sorok, két tizedes, szabványos CSV
időzések, ``LF`` sorvég.
"""

from __future__ import annotations

import csv
import io
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

__all__ = ["to_csv", "HEADER"]

HEADER = ("provider", "gross_huf")
CENT = Decimal("0.01")


def _format_gross(value):
    """Két tizedesre kerekített (ROUND_HALF_UP) összeg szövegként."""
    if isinstance(value, bool):
        raise ValueError(f"gross_huf: logikai érték nem lehet összeg: {value!r}")
    if isinstance(value, Decimal):
        number = value
    else:
        try:
            number = Decimal(str(value))
        except InvalidOperation as exc:
            raise ValueError(f"gross_huf: nem decimális szám: {value!r}") from exc
    if not number.is_finite():
        raise ValueError(f"gross_huf: nem véges szám: {value!r}")
    rounded = number.quantize(CENT, rounding=ROUND_HALF_UP)
    return f"{rounded:.2f}"


def to_csv(summary):
    """A ``{provider: gross_huf}`` összesítésből CSV szöveget készít.

    :param summary: szolgáltató -> bruttó összeg leképezés.
    :return: CSV szöveg ``provider,gross_huf`` fejléccel, ``LF`` sorvéggel.
    :raises ValueError: ha a bemenet nem leképezés vagy hibás értéket tartalmaz.
    """
    if summary is None:
        raise ValueError("summary: szótár szükséges")
    try:
        items = list(summary.items())
    except AttributeError as exc:
        raise ValueError("summary: szótár szükséges") from exc

    rows = []
    for provider, gross in items:
        if not isinstance(provider, str) or not provider:
            raise ValueError(f"provider: nem üres szöveg szükséges: {provider!r}")
        rows.append((provider, _format_gross(gross)))
    rows.sort(key=lambda row: row[0])

    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(HEADER)
    writer.writerows(rows)
    return buffer.getvalue()
