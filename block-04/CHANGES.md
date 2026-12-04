# block-04 – változásleírás

## Módosított fájlok

- `ledger/report.py` – a `summarize(rows, month, vat=0.27)` implementálva.
- `ledger/export.py` – a `to_csv(summary)` implementálva.
- `ledger/__init__.py` – **változatlan** (a public API megmarad).
- `tests/test_ledger.py` – új unittest tesztcsomag.
- `CHANGES.md` – ez a leírás.

## `summarize` viselkedése

- Soronként kötelező kulcsok: `id`, `timestamp`, `provider`, `net_huf`,
  `status`; bármelyik hiánya `ValueError`.
- `timestamp`: szigorú ISO dátum `YYYY-MM-DD` (`date.fromisoformat`);
  `datetime`/`date` objektumot is elfogad. Hibás dátum `ValueError`.
- `net_huf`: `int`, `float`, `str` vagy `Decimal`, `Decimal(str(...))`
  konverzióval. Nem konvertálható, nem véges vagy negatív összeg `ValueError`.
- Csak a kért `YYYY-MM` hónap és a `success` / `failed` státusz számít;
  `cancelled` és minden más státusz kimarad.
- Azonos `id` esetén az **első előfordulás** számít. Az `id` a bemeneti
  sorrendben, a státusz- és hónapszűrés előtt regisztrálódik, így egy későbbi
  ismétlődés akkor sem számít, ha az első előfordulás kimaradt (pl. `cancelled`
  vagy más hónap). Ez a „csak az első előfordulás számít” szabály szigorú,
  determinisztikus értelmezése.
- A validáció minden sorra lefut, akkor is, ha a sor végül nem számít bele az
  összesítésbe (a „hibás adat → `ValueError`” szerződés globális).
- Összegzés: szolgáltatónként a nettó összegek pontos `Decimal` összege, majd
  `net_total * (1 + vat)`, végül `quantize(Decimal("0.01"), ROUND_HALF_UP)`.
  A kerekítés tehát a szolgáltatói végösszegen történik, nem soronként.
- `vat`: nem negatív, decimálissá alakítható (alapértelmezés `0.27`).
- Üres lista → `{}`. A visszaadott értékek `Decimal` példányok.
- `rows=None` vagy nem iterálható bemenet `ValueError`.

## `to_csv` viselkedése

- Fejléc: `provider,gross_huf`, majd a sorok szolgáltatónév szerint növekvő
  sorrendben.
- Összeg: két tizedes, `ROUND_HALF_UP`, tizedesponttal (`12.34`).
- `csv.writer` `QUOTE_MINIMAL` idézése: a vesszőt, idézőjelet vagy újsor
  karaktert tartalmazó szolgáltatónév automatikusan idézőjelbe kerül,
  `lineterminator="\n"` miatt `LF` sorvég, `CR` nélkül.
- Üres összesítés → csak a fejlécsor. A visszatérési érték `str`.

## Tesztek

`tests/test_ledger.py`, `unittest` alapú, külső függőség nélkül:

```
cd block-04
python -m unittest discover -s tests -v
```

Lefedés: üres bemenet, hónap- és státuszszűrés, `cancelled` kihagyása,
duplikált `id` első előfordulása (státusz- és hónaphatáron át is), több sor
összegzése szolgáltatónként, `ROUND_HALF_UP` határeset (a bankári kerekítéstől
eltérő eredmény), végösszegen történő kerekítés, egyedi és nulla `vat`,
hibás kulcs/dátum/hónap/összeg/`vat`, `Decimal` visszatérési típus, public API
import, valamint a CSV fejléc, rendezés, idézés, `LF` sorvég és két tizedes.
