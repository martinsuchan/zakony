# Metodika

← [Zpět na úvod](README.md)

## Zdroj dat

Všechna znění pocházejí z veřejného API [e-Sbírky](https://e-sbirka.gov.cz) (`sbr-cache`):

- `/dokumenty-sbirky/{zákon}/historie` – seznam všech časových znění zákona,
- `/dokumenty-sbirky/{znění}/fragmenty` – text znění jako seznam strukturních fragmentů,
- `/dokumenty-sbirky/{předpis}` – metadata (název, datum vyhlášení a účinnosti).

e-Sbírka zpětně převedla všechna historická znění do jednotného datového modelu, takže
znění z roku 1993 má stejnou strukturu jako to dnešní. Jde o konsolidovaná znění sestavená
e-Sbírkou, ne o původní dokumenty z dané doby.

## Převod do Markdownu

Převod je plně automatický, žádný text nebyl upravován ručně
([nastroje/to_md.py](nastroje/to_md.py)). Každý fragment má typ (část, hlava, díl, oddíl,
paragraf, odstavec, písmeno, bod, poznámka pod čarou…) a krátký text v XHTML:

- Zákon je rozdělen do souborů podle částí. Úrovně nadpisů: `#` část, `##` hlava, `###` díl,
  `####` oddíl, `#####` pododdíl, `######` paragraf.
- Každý odstavec, písmeno a bod je samostatný řádek, takže diff jedné změny je jeden řádek.
- Nadpisy nad paragrafy jsou **tučně**, odkazy na poznámky pod čarou `<sup>1)</sup>`.
- Odkazy na jiná ustanovení a předpisy jsou převedeny jen jako text.
- Zrušená ustanovení ze souboru zmizí, stejně jako z konsolidovaného znění.

## Sestavení historie

- **Výchozí commit** je znění zákona č. 40/1964 Sb. účinné od 1. 1. 1993 do 31. 12. 1994,
  tedy znění platné při vzniku samostatné ČR.
- Pro každé další znění vznikne větev z `main` s jedním commitem (nové znění) a merge
  (`--no-ff`) do `main`. Celkem 67 merge.
- **Data**: commit i merge mají datum nabytí účinnosti, 00:00 pražského času (vč. letního
  času). Datum vyhlášení novely ve Sbírce zákonů (nabytí platnosti) je v textu commit zprávy.
  Commit zprávy končí strojově čitelnými řádky `Ucinnost:` a `ELI:`.
- **Autor commitů** je neutrální identita „Import z e-Sbírky“: commity představují
  převzatý stav ze Sbírky zákonů, ne práci konkrétního člověka.
- **Rekodifikace** k 1. 1. 2014 (větev `rekodifikace/89-2012`) odstraní složku starého
  zákoníku a přidá nový.
- **Budoucí znění**, které je vyhlášené, ale ještě neúčinné, je otevřená (nemergnutá) větev.
  Její commit nese datum vyhlášení novely.

## Ověření

- Obsah každého stavu v repozitáři (výchozí commit, každý merge a otevřená větev) byl po
  sestavení automaticky porovnán se zdrojovými daty e-Sbírky
  ([nastroje/verify.py](nastroje/verify.py)): shodují se přesně.
- Nezávislé porovnání se [zakonyprolidi.cz](https://www.zakonyprolidi.cz) (jen bezplatně
  dostupná znění, [nastroje/crosscheck.py](nastroje/crosscheck.py)):
  - 89/2012 Sb. ve znění od 1. 1. 2026: shoda 100 % odstavců (5 931),
  - 40/1964 Sb. v posledním znění (2013): shoda 99,5 % odstavců (1 424 z 1 431). Zbylých
    7 odstavců se liší jen tím, zda je značka poznámky pod čarou před interpunkcí, nebo za ní.
    Jediný věcný rozdíl je jedna čárka v § 628 odst. 2, kterou zakonyprolidi.cz má
    a e-Sbírka ne.

## Známá omezení

- **Více novel účinných týž den** tvoří jednu větev. e-Sbírka poskytuje jen výsledné znění,
  ne příspěvek jednotlivých novel, takže změny nelze spolehlivě rozdělit.
- **Neúplné údaje v e-Sbírce.** U znění k 1. 1. 2008, 1. 7. 2010, 27. 5. 2011, 1. 1. 2012, 1. 1. 2018 e-Sbírka v historii novelu
  neuvádí (nebo ne všechny), ač se text změnil. Novely 296/2007 Sb., 227/2009 Sb., 139/2011 Sb., 420/2011 Sb., 303/2017 Sb. byly přiřazeny
  podle data účinnosti novelizujícího předpisu; commit zpráva to vždy uvádí.
- **Novela 88/2003 Sb.**: e-Sbírka k 1. 4. 2003
  vede samostatné znění, ale jeho text je shodný s předchozím. Commit proto mění jen údaj
  o znění v rozcestníku.
- Přechodná ustanovení novel nejsou součástí konsolidovaného textu, a proto ani repozitáře.
- Neoficiální převod pro demonstraci; právně závazné je znění vyhlášené ve Sbírce zákonů.

## Reprodukce

Repozitář lze celý znovu sestavit (Python 3.10+ a git, bez dalších závislostí):

```sh
python nastroje/build.py ../obcansky-zakonik     # stáhne data (~330 MB do _cache/) a sestaví repo
python nastroje/verify.py ../obcansky-zakonik    # ověří každý stav proti zdrojovým datům
```

Podrobnosti v [nastroje/README.md](nastroje/README.md).
