"""Generuje README.md, NOVELY.md, METODIKA.md a další soubory dokumentace."""
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch  # noqa: E402

REPO = "https://github.com/martinsuchan/zakony"
WEB = "https://e-sbirka.gov.cz"

DOCS_COMMIT_MSG = """Dokumentace, přehled novel a nástroje pro reprodukci

- README.md: úvod a navigace v repozitáři
- NOVELY.md: přehled všech novel s odkazy na diffy a znění k datu
- METODIKA.md: zdroj dat, převod, ověření a známá omezení
- nastroje/: skripty, kterými byl repozitář sestaven
- LICENSE: CC0 pro převod a skripty (texty zákonů nejsou předmětem autorského práva)"""

# Vybrané novely pro úvodní stránku (obsah ověřen podle diffu)
HIGHLIGHTS = [
    ("267/1994 Sb.", "1995", "nová úprava nájmu bytů (písemná nájemní smlouva, výpověď z nájmu)"),
    ("115/2006 Sb.", "2006", "registrované partnerství: partner jako osoba blízká, dědění, nájem bytu"),
    ("REKODIFIKACE", "2014", "nový občanský zákoník 89/2012 Sb. nahrazuje zákon z roku 1964"),
    ("268/2025 Sb.", "2026", "mj. nová úprava rozvodu manželství (smluvený rozvod)"),
]


def cz_date(iso):
    y, m, d = iso[:10].split("-")
    return f"{int(d)}. {int(m)}. {y}"


def stale_of(kod):
    n, y = kod.split()[0].split("/")
    return f"/sb/{y}/{n}"


def short_name(nazev, limit=110):
    n = re.split(r",? ve znění ", nazev)[0].strip().rstrip(",")
    if len(n) <= limit:
        return n
    return n[:limit].rsplit(" ", 1)[0].rstrip(",;") + " …"


def shortstat(git, e):
    if e["kind"] == "initial":
        return None
    # jen text zákona, bez rozcestníků README.md
    out = git("diff", "--shortstat", e["commit"] + "~1", e["commit"], "--", "sb",
              ":(exclude,glob)sb/*/*/README.md")
    ins = re.search(r"(\d+) insertion", out)
    dels = re.search(r"(\d+) deletion", out)
    return (int(ins.group(1)) if ins else 0, int(dels.group(1)) if dels else 0)


def commit_url(sha):
    return f"{REPO}/commit/{sha}"


def tree_url(sha, folder):
    return f"{REPO}/tree/{sha}/{folder}"


def law_title(law):
    return fetch.meta(law)["uplnaCitace"]


def novely_md(log):
    out = ["# Přehled novel občanského zákoníku", "← [Zpět na úvod](README.md)",
           "Každý řádek odpovídá jedné větvi a jednomu merge do `main` v den, kdy změna "
           "nabyla účinnosti. Novější změny jsou nahoře.",
           "- **diff** otevře commit novely, tedy přesně to, co novela v textu změnila. "
           "U každého souboru lze tlačítkem *Display the rich diff* (ikona dokumentu vpravo "
           "nahoře) přepnout z řádkového porovnání na vykreslený text se zvýrazněnými změnami. "
           "Jako první se v diffu ukazuje rozcestník `README.md` s údajem, od kdy znění platí.\n"
           "- **znění** otevře celý zákoník tak, jak platil od daného dne.\n"
           "- Odkaz na číslo předpisu vede do e-Sbírky.\n"
           "- Změny = počet přidaných / odebraných řádků (1 řádek ≈ 1 odstavec, písmeno nebo nadpis)."]
    for folder in ("sb/2012/89", "sb/1964/40"):
        entries = [e for e in log if e["folder"] == folder]
        law = entries[0]["law"]
        first, last = entries[0]["od"], [e for e in entries if not e.get("future")][-1]
        if folder == "sb/2012/89":
            rozsah = f"účinný od {cz_date(first)}"
        else:
            rozsah = f"v repozitáři od {cz_date(first)}, zrušen k 1. 1. 2014"
        out.append(f"## {law_title(law)}")
        out.append(f"*{rozsah}*")
        rows = ["| Účinnost | Předpis | Název | Změny | Odkazy |", "|---|---|---|---|---|"]
        for e in reversed(entries):
            if e["kind"] == "initial":
                rows.append(f"| {cz_date(e['od'])} | výchozí stav | Znění platné při vzniku samostatné ČR "
                            f"(poslední předchozí novela {', '.join(e['acts'])}) | – | "
                            f"[znění]({tree_url(e['merge'], folder)}) |")
                continue
            if e["kind"] == "rekodifikace":
                predpis = f"[{fetch.meta(law)['kodDokumentuSbirky']}]({WEB}{law})"
                nazev = "**Nový občanský zákoník** (rekodifikace soukromého práva) nahrazuje zákon č. 40/1964 Sb."
            else:
                predpis = "<br>".join(f"[{k}]({WEB}{stale_of(k)})" for k in e["acts"])
                names = []
                for k in e["acts"]:
                    n = short_name(fetch.meta(stale_of(k))["nazev"])
                    if k in e.get("staged", []):
                        n += " *(další etapa účinnosti)*"
                    names.append(n)
                nazev = "<br>".join(names)
            ins, dels = e["stat"]
            zmeny = "beze změny textu" if e.get("empty") else f"+{ins} −{dels}"
            od = cz_date(e["od"])
            if e.get("future"):
                od += "<br>⏳ *zatím neúčinné*"
            links = f"[diff]({commit_url(e['commit'])}) · [znění]({tree_url(e['merge'] or e['commit'], folder)})"
            rows.append(f"| {od} | {predpis} | {nazev} | {zmeny} | {links} |")
        out.append("\n".join(rows))
    return "\n\n".join(out) + "\n"


def find(log, kod):
    for e in log:
        if kod == "REKODIFIKACE" and e["kind"] == "rekodifikace":
            return e
        if kod in e["acts"] and not e.get("future"):
            return e
    raise KeyError(kod)


def readme_md(log):
    cur = [e for e in log if not e.get("future")][-1]
    old_last = [e for e in log if e["folder"] == "sb/1964/40"][-1]
    future = [e for e in log if e.get("future")]
    merged = [e for e in log if e["kind"] != "initial" and not e.get("future")]
    example = "sb/2012/89/cast-2-rodinne-pravo.md"

    hl = []
    for kod, year, desc in HIGHLIGHTS:
        e = find(log, kod)
        label = "Rekodifikace" if kod == "REKODIFIKACE" else kod
        hl.append(f"- **{cz_date(e['od'])}** – {label}: {desc} → [diff]({commit_url(e['commit'])})")
    fut = ""
    if future:
        f = future[0]
        fut = (f"\n- **{cz_date(f['od'])}** – {', '.join(f['acts'])}: zatím neúčinné změny, "
               f"připravené jako otevřená větev → [diff]({commit_url(f['commit'])})")

    return f"""# Občanský zákoník v Gitu

**Celá historie českého občanského zákoníku od roku 1993 do dneška, verzovaná v Gitu.
Každá novela je větev a každé nabytí účinnosti je merge do `main`.**

Tento repozitář je ukázka (proof of concept), jak by mohla vypadat legislativa, kdyby se
spravovala jako zdrojový kód: text zákona v Markdownu, změny jako diffy, historie v gitu.

| | |
|---|---|
| 📖 **Aktuální znění** | [zákon č. 89/2012 Sb., občanský zákoník](sb/2012/89/) (účinné od {cz_date(cur['od'])}) |
| 📜 **Starý zákoník** | [zákon č. 40/1964 Sb., poslední znění]({tree_url(old_last['merge'], 'sb/1964/40')}) (účinné do 31. 12. 2013; v `main` už není, protože byl zrušen) |
| 📋 **Přehled novel** | [NOVELY.md](NOVELY.md) – všech {len(merged)} změn s odkazy na diff a znění k danému dni |
| 🔍 **Jak to vzniklo** | [METODIKA.md](METODIKA.md) – zdroj dat, převod, ověření, omezení |

## Vybrané novely

{chr(10).join(hl)}{fut}

## Jak se v repozitáři orientovat

- **`main` = účinné znění.** V den, kdy novela nabyla účinnosti, je do `main` mergnuta
  její větev. Data commitů a merge odpovídají dni účinnosti (00:00 pražského času).
- **Větev = novela**, např. `novela/267-1994` (zákon č. 267/1994 Sb.). Více novel účinných
  týž den sdílí jednu větev (`novela/125-2002+136-2002+320-2002`), další etapa účinnosti
  novely má příponu `-etapa-2`, nález Ústavního soudu je `nalez-us/…` a nový zákoník
  `rekodifikace/89-2012`.
- **Tag `stav/RRRR-MM-DD`** označuje stav k danému dni (např. `stav/2005-01-01`).
- **Otevřená větev** `{future[0]['branch'] if future else ''}` obsahuje změny, které jsou
  vyhlášené, ale ještě nenabyly účinnosti. Do `main` bude mergnuta v den účinnosti.

Zákon je rozdělen do souborů podle částí (`cast-1-….md`, `cast-2-….md`, …). Každá složka
zákona má rozcestník `README.md` s obsahem a odkazy na jednotlivé hlavy.

## Jak procházet historii na GitHubu

| Chci… | Kde |
|---|---|
| vidět, co změnila konkrétní novela | [NOVELY.md](NOVELY.md) → *diff* (pak *Display the rich diff* pro vykreslený text) |
| historii jedné části zákona | tlačítko *History* u souboru, např. [rodinné právo]({REPO}/commits/main/{example}) |
| zjistit, která novela naposledy změnila daný odstavec | *Blame*, např. [rodinné právo]({REPO}/blame/main/{example}) |
| zákoník tak, jak platil k určitému dni | přepínač větví → záložka *Tags* → `stav/…`, nebo [NOVELY.md](NOVELY.md) → *znění* |
| porovnat dva libovolné stavy | např. [{cz_date('2021-07-01')} → {cz_date(cur['od'])}]({REPO}/compare/stav/2021-07-01...stav/{cur['od']}) |
| vidět větve a merge graficky | [Insights → Network]({REPO}/network) |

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
"""


def metodika_md(log):
    n_merged = len([e for e in log if e["kind"] != "initial" and not e.get("future")])
    extra = [k for e in log for k in e.get("extra", [])]
    extra_dates = [cz_date(e["od"]) for e in log if e.get("extra")]
    empty = [e for e in log if e.get("empty")]
    return f"""# Metodika

← [Zpět na úvod](README.md)

## Zdroj dat

Všechna znění pocházejí z veřejného API [e-Sbírky](https://e-sbirka.gov.cz) (`sbr-cache`):

- `/dokumenty-sbirky/{{zákon}}/historie` – seznam všech časových znění zákona,
- `/dokumenty-sbirky/{{znění}}/fragmenty` – text znění jako seznam strukturních fragmentů,
- `/dokumenty-sbirky/{{předpis}}` – metadata (název, datum vyhlášení a účinnosti).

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
  (`--no-ff`) do `main`. Celkem {n_merged} merge.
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
- **Neúplné údaje v e-Sbírce.** U znění k {', '.join(extra_dates)} e-Sbírka v historii novelu
  neuvádí (nebo ne všechny), ač se text změnil. Novely {', '.join(extra)} byly přiřazeny
  podle data účinnosti novelizujícího předpisu; commit zpráva to vždy uvádí.
- **Novela {', '.join(', '.join(e['acts']) for e in empty)}**: e-Sbírka k {', '.join(cz_date(e['od']) for e in empty)}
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
"""


def write_docs(root, log, tools_dir):
    def w(name, text):
        with open(os.path.join(root, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    w("README.md", readme_md(log))
    w("NOVELY.md", novely_md(log))
    w("METODIKA.md", metodika_md(log))
    w(".gitignore", "_cache/\n__pycache__/\n")
    shutil.copyfile(os.path.join(tools_dir, "licence_cc0.txt"), os.path.join(root, "LICENSE"))
    dst = os.path.join(root, "nastroje")
    if os.path.abspath(dst) != os.path.abspath(tools_dir):
        os.makedirs(dst, exist_ok=True)
        for fn in os.listdir(tools_dir):
            if fn.endswith((".py", ".md", ".txt")):
                shutil.copyfile(os.path.join(tools_dir, fn), os.path.join(dst, fn))
