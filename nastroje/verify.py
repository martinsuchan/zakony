"""Ověří sestavený repozitář proti zdrojovým datům e-Sbírky.

Pro každý stav (výchozí commit, každý merge na main a nemergnuté větve) znovu
vyrenderuje znění a porovná ho bajt po bajtu se soubory v gitu. Kontroluje
také data commitů a identitu autora.

Použití:  python nastroje/verify.py <složka repozitáře>
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import fetch  # noqa: E402
import to_md  # noqa: E402


def main(repo):
    def git(*a):
        return subprocess.run(["git", *a], cwd=repo, capture_output=True, encoding="utf-8").stdout

    acts_by_stale = {}
    for law, folder, since in build.LAWS:
        for stale, (acts, extra) in build.novely_for(build.versions(law)).items():
            acts_by_stale[stale] = acts
    folders = {law: folder for law, folder, _ in build.LAWS}

    merged = set(git("branch", "--merged", "main", "--format=%(refname:short)").split())
    unmerged = [b for b in git("branch", "--format=%(refname:short)").split() if b not in merged]
    refs = git("rev-list", "--first-parent", "main").split() + [git("rev-parse", b).strip() for b in unmerged]

    ok = bad = docs = 0
    for c in refs:
        body = git("log", "-1", "--format=%B", c)
        m = re.search(r"^ELI: /eli/cz(/sb/\d+/\d+/[\d-]+)$", body, re.M)
        if not m:
            docs += 1
            continue
        stale = m.group(1)
        uc = re.search(r"^Ucinnost: ([\d-]+)$", body, re.M).group(1)
        law = "/".join(stale.split("/")[:4])
        folder = folders[law]
        info = {"od": uc, "acts": acts_by_stale[stale], "source": build.WEB + stale,
                "novely_url": build.REPO_URL + "/blob/main/NOVELY.md"}
        expected = {f"{folder}/{fn}": t for fn, t in
                    to_md.render_split(fetch.fragmenty(stale), fetch.meta(stale), info).items()}
        tree = [f for f in git("ls-tree", "-r", "--name-only", c).split() if f.startswith("sb/")]
        same = sorted(tree) == sorted(expected) and all(
            git("show", f"{c}:{f}") == expected[f] for f in tree)
        adate, cdate = git("log", "-1", "--format=%aI|%cI", c).strip().split("|")
        date_ok = adate == cdate and ("neúčinná" in body or adate[:10] == uc)
        if same and date_ok:
            ok += 1
        else:
            bad += 1
            print("FAIL", c[:8], stale, "obsah" if not same else "", "datum" if not date_ok else "")
    print(f"Stavy zákona OK: {ok}, chyby: {bad} (commity dokumentace: {docs})")

    idents = set(git("log", "--all", "--format=%an <%ae>|%cn <%ce>").replace("|", "\n").split("\n")) - {""}
    print("Identity v historii:", idents)
    expected_ident = f"{build.IDENTITY['GIT_AUTHOR_NAME']} <{build.IDENTITY['GIT_AUTHOR_EMAIL']}>"
    if idents != {expected_ident}:
        bad += 1
        print("FAIL: neočekávaná identita autora/committera")
    return bad == 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(0 if main(sys.argv[1]) else 1)
