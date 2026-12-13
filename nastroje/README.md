# Nástroje

Skripty, kterými byl repozitář sestaven. Stačí Python 3.10+ a git, žádné další závislosti.

| Skript | Co dělá |
|---|---|
| `build.py` | stáhne data z e-Sbírky a sestaví celý git repozitář (větve, merge, tagy, dokumentace) |
| `fetch.py` | klient API e-Sbírky s cache na disku (`_cache/`) |
| `to_md.py` | převod fragmentů znění do Markdownu (soubory podle částí + rozcestník) |
| `gen_docs.py` | vygeneruje `README.md`, `NOVELY.md` a `METODIKA.md` |
| `verify.py` | ověří každý stav repozitáře proti zdrojovým datům, datům účinnosti a identitě autora |
| `crosscheck.py` | nezávislé porovnání znění s textem ze zakonyprolidi.cz |

## Sestavení

```sh
python nastroje/build.py ../obcansky-zakonik
python nastroje/verify.py ../obcansky-zakonik
```

První běh stáhne asi 330 MB dat (několik set požadavků na API, desítky minut). Data se
uloží do `_cache/` vedle složky `nastroje/` a další běhy už je jen čtou. Cílová složka nesmí
obsahovat `.git`.

Adresa repozitáře použitá v odkazech dokumentace je v konstantách `REPO_URL` (`build.py`)
a `REPO` (`gen_docs.py`).

## Rozšíření na další zákony

Seznam zákonů je v `LAWS` v `build.py` (cesta v e-Sbírce, složka v repozitáři, datum
prvního zahrnutého znění). Převod počítá s typy fragmentů, které se vyskytují v občanských
zákonících; jiné předpisy mohou obsahovat přílohy, tabulky nebo obrázky, které by bylo
potřeba doplnit do `to_md.py`. Dokumentace v `gen_docs.py` je psaná pro občanský zákoník.
