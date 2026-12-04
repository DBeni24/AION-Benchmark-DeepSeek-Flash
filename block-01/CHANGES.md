# Block 01 – változásleírás

## Javított hibák a `scheduler.py` `pick()` függvényében

Az API (`pick(jobs, available, remaining)` → `id` vagy `None`) változatlan.

1. **Hiányzó állapotszűrés** – korábban bármely állapotú feladat jelölhető volt.
   Most csak a `state == "queued"` feladatok választhatók.
2. **Hiányzó költségellenőrzés** – a negatív költségű (és nem egész, illetve logikai)
   értékek kiszűrésre kerülnek; csak nem negatív egész költség választható.
3. **Hibás keretösszehasonlítás** – `<` helyett `<=`: a `remaining` kerettel pontosan
   megegyező költségű feladat is belefér.
4. **Fordított prioritási sorrend** – `min` helyett a legnagyobb `priority` nyer;
   egyenlőségnél a bemeneti sorrend dönt (az első jelölt marad).
5. A bemenet nem módosul (a lista és a szótárak érintetlenek).

## Tesztek

`tests/test_scheduler.py` – 20 `unittest` eset (elérhetőség, állapot, költség,
prioritás, szerződés/bemenet-módosítás). Futtatás:

```
cd block-01 && python -m unittest discover -s tests -v
```
