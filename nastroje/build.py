"""Sestaví git repozitář s historií občanského zákoníku.

main = účinné znění; každá novela = samostatná větev, která se do main
mergne (--no-ff) v den nabytí účinnosti. Data commitů i merge = datum
účinnosti (00:00 Europe/Prague). Commity mají neutrální identitu autora.

Použití:  python nastroje/build.py <cílová složka>
          (cílová složka nesmí obsahovat .git; stažená data se ukládají do _cache/)
"""
import datetime as dt
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch  # noqa: E402
import to_md  # noqa: E402
import gen_docs  # noqa: E402

TOOLS = os.path.dirname(os.path.abspath(__file__))
WEB = "https://e-sbirka.gov.cz"
REPO_URL = "https://github.com/martinsuchan/zakony"

IDENTITY = {
    "GIT_AUTHOR_NAME": "Import z e-Sbírky",
    "GIT_AUTHOR_EMAIL": "import@zakony.invalid",
    "GIT_COMMITTER_NAME": "Import z e-Sbírky",
    "GIT_COMMITTER_EMAIL": "import@zakony.invalid",
}

LAWS = [
    # (stale url, složka v repu, od kdy brát znění)
    ("/sb/1964/40", "sb/1964/40", "1993-01-01"),
    ("/sb/2012/89", "sb/2012/89", "2014-01-01"),
]

ROOT = None  # cílová složka (nastaví main)

# pathspec: text zákona bez rozcestníků (sb/<rok>/<číslo>/README.md)
TEXT_ONLY = ":(exclude,glob)sb/*/*/README.md"


def cz_date(iso):
    y, m, d = iso[:10].split("-")
    return f"{int(d)}. {int(m)}. {y}"


def _last_sunday(year, month):
    d = dt.date(year, month + 1, 1) - dt.timedelta(days=1)
    return d - dt.timedelta(days=(d.weekday() - 6) % 7)


def prague_offset(day):
    """UTC offset v Praze o půlnoci daného dne (letní čas: od 1996 do konce
    října, 1993–1995 do konce září)."""
    start = _last_sunday(day.year, 3)
    end = _last_sunday(day.year, 9 if day.year <= 1995 else 10)
    return 2 if start < day <= end else 1


def git_date(iso):
    day = dt.date.fromisoformat(iso[:10])
    return f"{day.isoformat()}T00:00:00+0{prague_offset(day)}:00"


def git(*args, date=None, check=True):
    env = dict(os.environ)
    env.update(IDENTITY)
    if date:
        env["GIT_AUTHOR_DATE"] = date
        env["GIT_COMMITTER_DATE"] = date
    r = subprocess.run(["git", *args], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8")
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed:\n{r.stdout}\n{r.stderr}")
    return r.stdout


def cited(m):
    return re.findall(r"(?:zákona|nálezu Ústavního soudu, vyhlášeného pod) č\. (\d+/\d{4} Sb\.)",
                      m.get("uplnaCitaceSNovelami") or "")


def stale_of(kod):
    n, y = kod.split()[0].split("/")
    return f"/sb/{y}/{n}"


def slug(kod):
    n, y = kod.split()[0].split("/")
    return f"{n}-{y}"


def versions(law):
    h = [v for v in fetch.historie(law)["historie"] if v["typZneni"] in ("MINULE", "AKTUALNI", "BUDOUCI")]
    return sorted(h, key=lambda v: v["datumUcinnostiZneniOd"])


def novely_for(vers):
    """Novely každého znění. e-Sbírka je v historii znění občas neuvádí;
    takové novely (z výčtu „ve znění zákona č. …“) přiřadíme podle data
    účinnosti novelizujícího předpisu."""
    api = {n["kodDokumentuSbirky"] for v in vers for n in v["novely"]}
    allc = []
    for v in vers:
        for k in cited(fetch.meta(v["staleUrl"])):
            if k not in allc:
                allc.append(k)
    by_date = {}
    for k in allc:
        if k in api:
            continue
        uc = fetch.meta(stale_of(k)).get("datumUcinnostiOd")
        if uc:
            by_date.setdefault(uc, []).append(k)
    result = {}
    for v in vers:
        ks = [n["kodDokumentuSbirky"] for n in v["novely"]]
        extra = [k for k in by_date.get(v["datumUcinnostiZneniOd"], []) if k not in ks]
        result[v["staleUrl"]] = (ks + extra, extra)
    return result


def render(stale, info):
    return to_md.render_split(fetch.fragmenty(stale), fetch.meta(stale), info)


def write_law(folder, files):
    """Nahradí obsah složky zákona soubory daného znění."""
    p = os.path.join(ROOT, folder)
    if os.path.isdir(p):
        shutil.rmtree(p)
    os.makedirs(p)
    for fn, text in files.items():
        with open(os.path.join(p, fn), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)


def short_name(nazev, limit=90):
    """Zkrácený název předpisu pro předmět commitu."""
    n = re.split(r",? ve znění ", nazev)[0].strip().rstrip(",")
    if len(n) <= limit:
        return n
    return n[:limit].rsplit(" ", 1)[0].rstrip(",;") + " …"


def novela_line(kod):
    m = fetch.meta(stale_of(kod))
    # od 2024 vychází Sbírka elektronicky bez částek (číslo „částky“ = číslo předpisu)
    castka = (f", částka {m['cisloCastky']}/{m['rokCastky']}"
              if m.get("cisloCastky") and int(m.get("rokCastky", 0)) < 2024 else "")
    return (f"- {kod} – {m['nazev']}\n"
            f"  vyhlášeno (platnost): {cz_date(m['datumCasVyhlaseni'])}{castka}\n"
            f"  {WEB}{stale_of(kod)}")


def main(out_dir):
    global ROOT
    ROOT = os.path.abspath(out_dir)
    os.makedirs(ROOT, exist_ok=True)
    if os.path.exists(os.path.join(ROOT, ".git")):
        sys.exit(f"{ROOT} už obsahuje .git – smaž ho, pokud chceš repozitář sestavit znovu.")
    git("init", "-q", "-b", "main")
    git("config", "core.autocrlf", "false")
    git("config", "core.quotepath", "false")

    seen_acts = {}
    events = []
    for i, (law, folder, since) in enumerate(LAWS):
        vers = versions(law)
        nov = novely_for(vers)
        for v in vers:
            if v["datumUcinnostiZneniOd"] >= since:
                events.append((i, v, nov[v["staleUrl"]]))
    events.sort(key=lambda e: e[1]["datumUcinnostiZneniOd"])

    log = []  # záznamy pro dokumentaci
    current_law = None
    for idx, (i, v, (acts, extra)) in enumerate(events):
        law, folder, since = LAWS[i]
        d = v["datumUcinnostiZneniOd"]
        do = v.get("datumUcinnostiZneniDo")
        meta = fetch.meta(v["staleUrl"])
        info = {"od": d, "acts": acts, "source": WEB + v["staleUrl"],
                "novely_url": REPO_URL + "/blob/main/NOVELY.md"}
        files = render(v["staleUrl"], info)
        zneni = (f"Znění: {meta['uplnaCitace']}, ve znění účinném "
                 f"od {cz_date(d)}" + (f" do {cz_date(do)}" if do else "") + "\n"
                 f"Zdroj: {WEB}{v['staleUrl']} (e-Sbírka, konsolidované znění)")
        trailers = f"Ucinnost: {d}\nELI: {meta['eli']}"
        future = v["typZneni"] == "BUDOUCI"
        entry = {"od": d, "do": do, "acts": acts, "extra": extra, "law": law, "folder": folder,
                 "stale": v["staleUrl"], "future": future}

        if idx == 0:
            write_law(folder, files)
            git("add", "-A", "sb")
            msg = (f"Občanský zákoník ve znění účinném od {cz_date(d)}\n\n"
                   f"Výchozí stav: znění platné v den vzniku samostatné České republiky "
                   f"(účinné od {cz_date(d)} do {cz_date(do)}).\n"
                   f"Poslední novela promítnutá do znění: {', '.join(acts)}\n\n{zneni}\n\n{trailers}")
            git("commit", "-q", "-m", msg, date=git_date(d))
            sha = git("rev-parse", "HEAD").strip()
            git("tag", f"stav/{d}")
            entry.update(kind="initial", branch="main", commit=sha, merge=sha)
            log.append(entry)
            current_law = i
            continue

        recod = i != current_law
        labels = []
        for k in acts:
            seen_acts[k] = seen_acts.get(k, 0) + 1
            labels.append(slug(k) + (f"-etapa-{seen_acts[k]}" if seen_acts[k] > 1 else ""))
        staged = [k for k in acts if seen_acts[k] > 1]
        if recod:
            branch, kind = "rekodifikace/" + slug(meta["kodDokumentuSbirky"]), "rekodifikace"
        elif acts and all(fetch.meta(stale_of(k))["nazev"].startswith("Nález") for k in acts):
            branch, kind = "nalez-us/" + "+".join(labels), "nalez"
        else:
            branch, kind = "novela/" + ("+".join(labels) if labels else d), "novela"

        git("checkout", "-q", "-b", branch, "main")
        if recod:
            old_folder = LAWS[current_law][1]
            git("rm", "-q", "-r", old_folder)
        write_law(folder, files)
        git("add", "-A", "sb")

        if recod:
            old_law = LAWS[current_law][0].split("/")
            subject = f"Rekodifikace: nový občanský zákoník {meta['kodDokumentuSbirky']}"
            body = (f"Zákon č. {meta['kodDokumentuSbirky']}, občanský zákoník, nahrazuje zákon "
                    f"č. {old_law[3]}/{old_law[2]} Sb. (zrušen § 3080 nového zákoníku).\n"
                    f"Vyhlášen {cz_date(meta['datumCasVyhlaseni'])}, účinnost od {cz_date(d)}.")
            if acts:
                body += "\nZnění zahrnuje změny provedené před nabytím účinnosti:\n" + \
                    "\n".join(novela_line(k) for k in acts)
        else:
            if len(acts) == 1:
                subject = f"Novela {acts[0]}: {short_name(fetch.meta(stale_of(acts[0]))['nazev'])}"
            elif acts:
                subject = "Novely " + ", ".join(acts)
            else:
                subject = f"Změna znění k {cz_date(d)}"
            body = ("Novelizující předpis:\n" if len(acts) == 1 else "Novelizující předpisy:\n") + \
                "\n".join(novela_line(k) for k in acts)
            if staged:
                body += "\n\nČást novely s odloženou účinností (další etapa): " + ", ".join(staged)
            if extra:
                body += ("\n\nPozn.: e-Sbírka u tohoto znění novelu neuvádí; přiřazena podle data "
                         "účinnosti novelizujícího předpisu: " + ", ".join(extra))
        if future:
            pub = max((fetch.meta(stale_of(k))["datumCasVyhlaseni"][:10] for k in acts
                       if seen_acts[k] == 1), default=d)
            body += (f"\n\nNovela je platná, ale dosud neúčinná (účinnost od {cz_date(d)}). "
                     f"Větev proto zatím není mergnuta do main – jde o otevřený „merge request“. "
                     f"Commit nese datum vyhlášení novely ({cz_date(pub)}).")
            cdate = git_date(pub)
            entry["published"] = pub
        else:
            cdate = git_date(d)

        # beze změny textu = mění se nanejvýš rozcestník README.md (údaj o znění)
        empty = subprocess.run(["git", "diff", "--cached", "--quiet", "--", "sb", TEXT_ONLY],
                               cwd=ROOT).returncode == 0
        if empty:
            body += ("\n\nPozn.: e-Sbírka k tomuto datu vede samostatné znění, jeho text je však "
                     "shodný s předchozím zněním (změna se nepromítla do konsolidovaného textu "
                     "zákoníku). Commit proto mění jen údaj o znění v rozcestníku README.md.")
        nothing = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode == 0
        msg = f"{subject}\n\n{body}\n\n{zneni}\n\n{trailers}"
        git("commit", "-q", *(["--allow-empty"] if nothing else []), "-m", msg, date=cdate)
        commit = git("rev-parse", "HEAD").strip()
        git("checkout", "-q", "main")
        entry.update(kind=kind, branch=branch, commit=commit, empty=empty, staged=staged)

        if future:
            entry["merge"] = None
            log.append(entry)
            continue
        verb = ("Rekodifikace nabývá" if recod else
                "Novely nabývají" if len(acts) > 1 else "Novela nabývá")
        merge_msg = (f"Merge branch '{branch}'\n\n"
                     f"{verb} účinnosti {cz_date(d)}: "
                     f"{', '.join(acts) if acts else meta['kodDokumentuSbirky']}\n\n"
                     f"{zneni}\n\n{trailers}")
        git("merge", "-q", "--no-ff", branch, "-m", merge_msg, date=git_date(d))
        entry["merge"] = git("rev-parse", "HEAD").strip()
        git("tag", f"stav/{d}")
        log.append(entry)
        current_law = i

    for e in log:
        e["stat"] = gen_docs.shortstat(git, e)
    gen_docs.write_docs(ROOT, log, TOOLS)
    git("add", "-A")
    git("commit", "-q", "-m", gen_docs.DOCS_COMMIT_MSG)  # dnešní datum
    for e in log:
        print(e["od"], e["branch"], ", ".join(e["acts"]), "(nemergnuto)" if e.get("future") else "")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
