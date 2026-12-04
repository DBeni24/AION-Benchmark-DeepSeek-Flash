"""Havi bruttó költségösszesítés a ledger tételeiből.

A modul egyetlen nyilvános függvényt ad: :func:`summarize`.

Szerződés (a feladatleírás szerint):

* ``rows`` tételek: ``id``, ``timestamp`` (ISO dátum ``YYYY-MM-DD``),
  ``provider``, ``net_huf``, ``status``.
* Csak a kért ``YYYY-MM`` hónap és a ``success`` / ``failed`` státusz számít,
  mert a sikertelen kérés is kerülhet pénzbe.
* Azonos ``id`` esetén az első előfordulás számít (a későbbi ismétlődések
  kimaradnak), a ``cancelled`` (és minden más, nem számító státusz) nem számít.
* A bruttó összeg ``net_huf * (1 + vat)``, szolgáltatónként a végösszeg
  két tizedesre kerekítve ``Decimal`` ``ROUND_HALF_UP`` módban.
* Hibás adat, dátum, hiányzó kulcs vagy negatív összeg esetén ``ValueError``.
* Üres lista üres szótárat ad. A ``vat`` nem lehet negatív.

A bemenet minden sora validálva van (kulcsok, típusok, dátum, összeg),
függetlenül attól, hogy az adott sor végül beszámít-e az összesítésbe.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

__all__ = ["summarize"]

REQUIRED_FIELDS = ("id", "timestamp", "provider", "net_huf", "status")
COUNTED_STATUSES = frozenset({"success", "failed"})
CENT = Decimal("0.01")

_MONTH_RE = re.compile(r"^(\d{4})-(\d{2})$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _as_decimal(value, field):
    """Decimálissá alakít egy értéket, vagy ValueError-t dob."""
    if isinstance(value, bool):
        raise ValueError(f"{field}: logikai érték nem lehet összeg: {value!r}")
    if isinstance(value, Decimal):
        number = value
    elif isinstance(value, int):
        number = Decimal(value)
    elif isinstance(value, float):
        number = Decimal(str(value))
    elif isinstance(value, str):
        try:
            number = Decimal(value.strip())
        except InvalidOperation as exc:
            raise ValueError(f"{field}: nem decimális szám: {value!r}") from exc
    else:
        raise ValueError(f"{field}: nem decimális szám: {value!r}")
    if not number.is_finite():
        raise ValueError(f"{field}: nem véges szám: {value!r}")
    return number


def _as_month(month):
    """Ellenőrzi a ``YYYY-MM`` hónapot és normalizált alakját adja vissza."""
    if not isinstance(month, str):
        raise ValueError(f"month: 'YYYY-MM' szöveg szükséges: {month!r}")
    match = _MONTH_RE.match(month)
    if match is None:
        raise ValueError(f"month: 'YYYY-MM' szöveg szükséges: {month!r}")
    year, number = int(match.group(1)), int(match.group(2))
    if not 1 <= number <= 12:
        raise ValueError(f"month: érvénytelen hónap: {month!r}")
    return f"{year:04d}-{number:02d}"


def _as_day(value, field):
    """ISO dátumot (``YYYY-MM-DD``) ``date`` objektummá alakít."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not isinstance(value, str) or _DATE_RE.match(value) is None:
        raise ValueError(f"{field}: ISO dátum (YYYY-MM-DD) szükséges: {value!r}")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field}: érvénytelen dátum: {value!r}") from exc


def summarize(rows, month, vat=0.27):
    """Havi bruttó költségösszesítés szolgáltatónként.

    :param rows: tételek iterálható sorozata (szótárak).
    :param month: ``YYYY-MM`` alakú hónap.
    :param vat: áfa kulcs, nem negatív szám (alapértelmezés: 0.27).
    :return: ``{provider: Decimal}``, szolgáltatónként 2 tizedesre kerekítve.
    :raises ValueError: hibás adat, dátum, hiányzó kulcs vagy negatív érték.
    """
    month_key = _as_month(month)
    vat_value = _as_decimal(vat, "vat")
    if vat_value < 0:
        raise ValueError(f"vat: nem lehet negatív: {vat!r}")

    if rows is None:
        raise ValueError("rows: a tételek sorozata kötelező")
    try:
        items = list(rows)
    except TypeError as exc:
        raise ValueError("rows: a tételek sorozata kötelező") from exc

    seen_ids = set()
    net_totals = {}

    for index, row in enumerate(items):
        field = f"rows[{index}]"
        if not isinstance(row, dict):
            raise ValueError(f"{field}: a tétel nem szótár: {row!r}")
        for key in REQUIRED_FIELDS:
            if key not in row:
                raise ValueError(f"{field}: hiányzó kulcs: {key!r}")

        row_id = row["id"]
        if isinstance(row_id, bool) or not isinstance(row_id, (str, int)):
            raise ValueError(
                f"{field}.id: szöveg vagy egész szám szükséges: {row_id!r}"
            )
        provider = row["provider"]
        if not isinstance(provider, str) or not provider:
            raise ValueError(
                f"{field}.provider: nem üres szöveg szükséges: {provider!r}"
            )

        day = _as_day(row["timestamp"], f"{field}.timestamp")
        net = _as_decimal(row["net_huf"], f"{field}.net_huf")
        if net < 0:
            raise ValueError(
                f"{field}.net_huf: nem lehet negatív: {row['net_huf']!r}"
            )

        if row_id in seen_ids:
            # Azonos id esetén csak az első előfordulás számít.
            continue
        seen_ids.add(row_id)

        if row["status"] not in COUNTED_STATUSES:
            continue
        if day.strftime("%Y-%m") != month_key:
            continue

        net_totals[provider] = net_totals.get(provider, Decimal(0)) + net

    factor = Decimal(1) + vat_value
    summary = {}
    for provider, total in net_totals.items():
        summary[provider] = (total * factor).quantize(CENT, rounding=ROUND_HALF_UP)
    return summary
