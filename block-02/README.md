# block-02 – szolgáltatóválasztó (router)

Egyetlen nyilvános függvény:

```python
from router import route

route(task, providers)  # -> szolgáltató neve (str) vagy None
```

A modul tisztán helyi számítás: nincs hálózati hívás, nincs automatikus fizetős
fallback, és a bemenetet nem módosítja.

## Bemenet

`task` kulcsai:

| kulcs | jelentés |
|---|---|
| `private` | igaz, ha a feladat csak helyi szolgáltatón futhat |
| `vision` | igaz, ha képi bemenet szükséges |
| `max_cost` | a megengedett legnagyobb költség |
| `min_quality` | az elvárt legkisebb minőség |

`providers` egy lista, melynek elemei:

| kulcs | jelentés |
|---|---|
| `name` | a szolgáltató neve (a visszatérési érték) |
| `local` | helyi (nem hálózati) szolgáltató |
| `vision` | képes képi bemenet kezelésére |
| `enabled` | engedélyezett-e |
| `cost` | költség |
| `quality` | minőség |
| `free_left` | hátralévő ingyenes keret |

## Kizárási szabályok

Egy szolgáltató nem választható, ha:

1. nem `enabled`;
2. `private` feladatnál nem `local`;
3. `vision` feladatnál nem `vision`;
4. `cost > max_cost`;
5. `quality < min_quality`;
6. ingyenes (`cost == 0`), nem helyi, és `free_left <= 0` (elfogyott az ingyenes keret).

A helyi ingyenes szolgáltatónak nem kell ingyenes keret, a fizetős nem helyi
szolgáltatót pedig a `free_left` értéke nem érinti.

## Sorrend

A jelöltek közül a **legkisebb `cost`** nyer; egyenlő költségnél a **nagyobb
`quality`**, azonosan egyenlőnél a **név szerinti növekvő** sorrend dönt. Ha
egyetlen jelölt sincs, a visszatérés `None`.

## Példa

```python
providers = [
    {"name": "cloud", "local": False, "vision": True, "enabled": True,
     "cost": 3, "quality": 8, "free_left": 0},
    {"name": "desktop", "local": True, "vision": True, "enabled": True,
     "cost": 1, "quality": 6, "free_left": 0},
]

route({"private": True, "vision": True, "max_cost": 5, "min_quality": 5}, providers)
# -> "desktop"
```

## Tesztek

```bash
cd block-02 && python -m unittest discover -s tests -v
```
