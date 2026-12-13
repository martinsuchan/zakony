# Občanský zákoník v Gitu

**Celá historie českého občanského zákoníku od roku 1993 do dneška, verzovaná v Gitu.
Každá novela je větev a každé nabytí účinnosti je merge do `main`.**

Tento repozitář je ukázka (proof of concept), jak by mohla vypadat legislativa, kdyby se
spravovala jako zdrojový kód: text zákona v Markdownu, změny jako diffy, historie v gitu.

| | |
|---|---|
| 📖 **Aktuální znění** | [zákon č. 89/2012 Sb., občanský zákoník](sb/2012/89/) (účinné od 1. 1. 2026) |
| 📜 **Starý zákoník** | [zákon č. 40/1964 Sb., poslední znění](https://github.com/martinsuchan/zakony/tree/ab731bb4d4f81a37f992a8b85e4d5bad8798eeb0/sb/1964/40) (účinné do 31. 12. 2013; v `main` už není, protože byl zrušen) |
| 📋 **Přehled novel** | [NOVELY.md](NOVELY.md) – všech 67 změn s odkazy na diff a znění k danému dni |
| 🔍 **Jak to vzniklo** | [METODIKA.md](METODIKA.md) – zdroj dat, převod, ověření, omezení |

## Vybrané novely

- **1. 1. 1995** – 267/1994 Sb.: nová úprava nájmu bytů (písemná nájemní smlouva, výpověď z nájmu) → [diff](https://github.com/martinsuchan/zakony/commit/0317806fabf6f5c17b9cde77dbd4a464effc1059)
- **1. 7. 2006** – 115/2006 Sb.: registrované partnerství: partner jako osoba blízká, dědění, nájem bytu → [diff](https://github.com/martinsuchan/zakony/commit/6d38dd68ba5849583052d6db711016c4b52f5c2c)
- **1. 1. 2014** – Rekodifikace: nový občanský zákoník 89/2012 Sb. nahrazuje zákon z roku 1964 → [diff](https://github.com/martinsuchan/zakony/commit/2c432720574295f8ea34eed8df1350ffdeb0598f)
- **1. 1. 2026** – 268/2025 Sb.: mj. nová úprava rozvodu manželství (smluvený rozvod) → [diff](https://github.com/martinsuchan/zakony/commit/0aa224ae00246c5084fe47fb976ccf2d30843cb6)
- **1. 1. 2027** – 460/2016 Sb., 159/2026 Sb.: zatím neúčinné změny, připravené jako otevřená větev → [diff](https://github.com/martinsuchan/zakony/commit/f6aa3cfc4af2ab85a81b03a82f97e8790e121ba4)

## Jak se v repozitáři orientovat

- **`main` = účinné znění.** V den, kdy novela nabyla účinnosti, je do `main` mergnuta
  její větev. Data commitů a merge odpovídají dni účinnosti (00:00 pražského času).
- **Větev = novela**, např. `novela/267-1994` (zákon č. 267/1994 Sb.). Více novel účinných
  týž den sdílí jednu větev (`novela/125-2002+136-2002+320-2002`), další etapa účinnosti
  novely má příponu `-etapa-2`, nález Ústavního soudu je `nalez-us/…` a nový zákoník
  `rekodifikace/89-2012`.
- **Tag `stav/RRRR-MM-DD`** označuje stav k danému dni (např. `stav/2005-01-01`).
- **Otevřená větev** `novela/460-2016-etapa-4+159-2026` obsahuje změny, které jsou
  vyhlášené, ale ještě nenabyly účinnosti. Do `main` bude mergnuta v den účinnosti.

Zákon je rozdělen do souborů podle částí (`cast-1-….md`, `cast-2-….md`, …). Každá složka
zákona má rozcestník `README.md` s obsahem a odkazy na jednotlivé hlavy.

## Jak procházet historii na GitHubu

| Chci… | Kde |
|---|---|
| vidět, co změnila konkrétní novela | [NOVELY.md](NOVELY.md) → *diff* (pak *Display the rich diff* pro vykreslený text) |
| historii jedné části zákona | tlačítko *History* u souboru, např. [rodinné právo](https://github.com/martinsuchan/zakony/commits/main/sb/2012/89/cast-2-rodinne-pravo.md) |
| zjistit, která novela naposledy změnila daný odstavec | *Blame*, např. [rodinné právo](https://github.com/martinsuchan/zakony/blame/main/sb/2012/89/cast-2-rodinne-pravo.md) |
| zákoník tak, jak platil k určitému dni | přepínač větví → záložka *Tags* → `stav/…`, nebo [NOVELY.md](NOVELY.md) → *znění* |
| porovnat dva libovolné stavy | např. [1. 7. 2021 → 1. 1. 2026](https://github.com/martinsuchan/zakony/compare/stav/2021-07-01...stav/2026-01-01) |
| vidět větve a merge graficky | [Insights → Network](https://github.com/martinsuchan/zakony/network) |

Lokálně po `git clone`:

```sh
git log --first-parent --oneline main          # novely v pořadí, jak nabývaly účinnosti
git diff novela/267-1994~1 novela/267-1994     # změny jedné novely
git log -p -S "registrované partnerství"       # kdy se v textu objevil daný výraz
git checkout stav/2005-01-01                   # celý repozitář ve stavu k 1. 1. 2005
```

## Struktura repozitáře

```
sb/2012/89/            zákon č. 89/2012 Sb. (aktuální občanský zákoník)
  README.md            rozcestník: znění, obsah, odkazy na hlavy
  cast-1-obecna-cast.md
  cast-2-rodinne-pravo.md
  …
  poznamky-pod-carou.md
NOVELY.md              přehled všech novel
METODIKA.md            jak repozitář vznikl a jak byl ověřen
nastroje/              skripty pro reprodukci (Python, bez závislostí)
```

## Zdroj a licence

Texty jsou konsolidovaná znění z [e-Sbírky](https://e-sbirka.gov.cz), automaticky převedená
do Markdownu. Jde o neoficiální převod pro demonstraci. Právně závazné je znění vyhlášené
ve Sbírce zákonů.

Právní předpisy nejsou předmětem autorského práva (§ 3 písm. a) zákona č. 121/2000 Sb.).
Převod, dokumentace a skripty jsou uvolněny jako volné dílo pod [CC0 1.0](LICENSE).
