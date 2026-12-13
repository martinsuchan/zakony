"""Nezávislá kontrola: porovná odstavce znění v repozitáři s textem stránky
zakonyprolidi.cz (uloženou jako HTML).

Použití:
  python nastroje/crosscheck.py <stránka.html> <složka repozitáře> <git ref> <složka zákona> [max. výpis]
Příklad:
  curl -o zpl.html https://www.zakonyprolidi.cz/cs/2012-89
  python nastroje/crosscheck.py zpl.html . main sb/2012/89
"""
import html
import re
import subprocess
import sys


def main(page, repo, ref, folder, show=8):
    t = open(page, encoding="utf-8", errors="replace").read()
    t = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", " ", t)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t)).replace("\xa0", " ")

    def norm(s):
        return re.sub(r"[\s„“”\"]+", "", s)

    T = norm(t)

    def git(*a):
        return subprocess.run(["git", *a], cwd=repo, capture_output=True, encoding="utf-8").stdout

    files = [f for f in git("ls-tree", "--name-only", f"{ref}:{folder}").split()
             if f.startswith("cast-")]
    md = "\n\n".join(git("show", f"{ref}:{folder}/{f}") for f in files)
    paras = [p.strip() for p in md.split("\n\n")]
    paras = [p for p in paras if p and not p.startswith(("#", "**", "---", "<sup>", "←"))]
    miss = []
    for p in paras:
        variants = []
        for sup in ("", r"\1"):
            q = re.sub(r"<sup>(.*?)</sup>", sup, p).replace("\\", "")
            q = re.sub(r"^\([0-9a-z]+\)\s*|^[a-z]{1,2}\)\s*|^\d+[a-z]?\.\s*|^- ", "", q)
            variants.append(norm(q))
        if not any(v in T for v in variants):
            miss.append(p)
    print(f"{ref}:{folder}: {len(paras)} odstavců, nenalezeno {len(miss)} "
          f"({100 * len(miss) / len(paras):.2f} %)")
    for m in miss[:show]:
        print("  x", m[:240])


if __name__ == "__main__":
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    main(*sys.argv[1:5], *(int(x) for x in sys.argv[5:6]))
