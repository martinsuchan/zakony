"""Převod fragmentů znění z e-Sbírky do Markdownu.

Zákon se rozdělí na soubory podle částí (ČÁST PRVNÍ, ČÁST DRUHÁ, …) a ke
každému znění se vygeneruje rozcestník README.md. Každý fragment (odstavec,
písmeno, bod) je jeden řádek Markdownu, takže diff jedné změny = jeden řádek.
"""
import html
import re
import unicodedata

# Úroveň nadpisu v souboru části (pevně podle typu prvku)
HEADING = {
    "Cast": 1,
    "Clanek": 1,
    "Hlava": 2,
    "Dil": 3,
    "Oddil": 4,
    "Pododdil": 5,
    "Paragraf": 6,
}

SKIP = {
    "Virtual_Document", "Virtual_Prefix", "Virtual_Norma", "Virtual_Novela",
    "Virtual_Postfix", "Virtual_PPC", "Virtual_Zaver", "Virtual_Priloha",
    "Block_Ucinnostni_Ustanoveni", "Block_Prechodne_Ustanoveni_Nov",
    "Block_Zrusovaci_Ustanoveni", "Prefix_Type",
}

ORDINAL = {
    "PRVNÍ": 1, "DRUHÁ": 2, "TŘETÍ": 3, "ČTVRTÁ": 4, "PÁTÁ": 5, "ŠESTÁ": 6,
    "SEDMÁ": 7, "OSMÁ": 8, "DEVÁTÁ": 9, "DESÁTÁ": 10,
}

TAG_RE = re.compile(r"<[^>]+>")
SUP_RE = re.compile(r"<sup>(.*?)</sup>\s*\)?", re.S)
BR_RE = re.compile(r"<br\s*/?>", re.I)

PPC_FILE = "poznamky-pod-carou.md"


def inline(xhtml: str) -> str:
    """XHTML fragmentu -> řádek Markdownu."""
    s = xhtml or ""
    # poznámky pod čarou: <sup>1</sup>) -> <sup>1)</sup>
    s = SUP_RE.sub(lambda m: "\x01" + TAG_RE.sub("", m.group(1)).strip() + ")\x02", s)
    s = BR_RE.sub("\x03", s)
    s = TAG_RE.sub("", s)
    s = html.unescape(s)
    s = s.replace("\xa0", " ")
    s = re.sub(r"[ \t\r\n]+", " ", s).strip()
    # escapování znaků, které by Markdown interpretoval
    s = s.replace("\\", "\\\\").replace("*", "\\*").replace("_", "\\_").replace("`", "\\`")
    s = s.replace("<", "&lt;").replace(">", "&gt;")
    s = s.replace("|", "\\|")
    s = re.sub(r"^([#+>-])", r"\\\1", s)
    s = s.replace("\x01", "<sup>").replace("\x02", "</sup>")
    s = re.sub(r"\s*\x03\s*", "\\\n", s).strip("\\\n ")
    return s


def slugify(text: str) -> str:
    """ASCII slug pro název souboru."""
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


class GithubSlugger:
    """Kotvy nadpisů tak, jak je generuje GitHub (github-slugger)."""

    def __init__(self):
        self.seen = {}

    def slug(self, heading_text: str) -> str:
        t = heading_text.lower()
        t = re.sub(r"<[^>]+>", "", t)
        t = re.sub(r"[^\w\- ]", "", t)  # \w v Pythonu = písmena vč. diakritiky, číslice, _
        t = t.replace(" ", "-")
        base = t
        n = self.seen.get(base, 0)
        self.seen[base] = n + 1
        return base if n == 0 else f"{base}-{n}"


def parse(fragments):
    """Fragmenty -> hlavička, seznam bloků (typ, text), podpisy, poznámky."""
    head = {}
    prefix = []
    blocks = []
    postfix = []
    ppc = []
    for f in fragments:
        t = f["kodTypuFragmentu"]
        x = f.get("xhtml", "")
        if t in SKIP:
            continue
        if t in ("Prefix_Number", "Prefix_Title", "Prefix_Date"):
            head[t] = inline(x)
            continue
        if t == "Prefix":
            prefix.append(inline(x))
            continue
        if t == "Postfix":
            postfix.append(inline(x))
            continue
        if t == "PPC":
            ppc.append(inline(x))
            continue
        text = inline(x)
        if t in HEADING:
            blocks.append([t, text])
            continue
        if t == "Nadpis_pod" and blocks and blocks[-1][0] in HEADING and "\x04" not in blocks[-1][1]:
            # podnadpis části/hlavy/paragrafu připojíme k nadpisu
            blocks[-1][1] += "\x04" + text
            continue
        if not text:
            continue
        blocks.append([t, text])
    for b in blocks:
        b[1] = b[1].replace("\x04", " – ")
    return head, prefix, blocks, postfix, ppc


def block_md(t, text, level_shift=0):
    if t in HEADING:
        return "#" * (HEADING[t] + level_shift) + " " + text
    if t in ("Nadpis_nad", "Nadpis_pod"):
        return "**" + text + "**"
    if t == "Po_Odrazka":
        return "- " + text
    return text


def part_filename(heading_text):
    label, _, title = heading_text.partition(" – ")
    m = re.match(r"ČÁST (\S+)", label)
    num = ORDINAL.get(m.group(1)) if m else None
    prefix = f"cast-{num}" if num else slugify(label)
    return f"{prefix}-{slugify(title)}.md" if title else f"{prefix}.md"


def render_split(fragments, meta, info):
    """Vrátí {název souboru: obsah} pro jedno znění.

    info: {"od": "YYYY-MM-DD", "acts": [...], "source": url, "novely_url": url}
    """
    head, prefix, blocks, postfix, ppc = parse(fragments)
    citace = meta["uplnaCitace"]
    back = f"← [{citace}](README.md) · obsah"

    # rozdělení podle částí
    parts = []  # [heading_text, [blocks]]
    preamble = []
    for t, text in blocks:
        if t in ("Cast", "Clanek"):
            parts.append([text, []])
        elif parts:
            parts[-1][1].append((t, text))
        else:
            preamble.append((t, text))

    files = {}
    toc = []
    for i, (heading, body) in enumerate(parts):
        fn = part_filename(heading)
        assert fn not in files, fn
        lines = [back, block_md("Cast", heading)]
        slugger = GithubSlugger()
        slugger.slug(heading)
        outline = []
        pars = []
        for t, text in body:
            md = block_md(t, text)
            lines.append(md)
            if t in HEADING:
                anchor = slugger.slug(md.lstrip("#").strip())
                if t == "Hlava":
                    outline.append((text, anchor))
                if t == "Paragraf":
                    pars.append(text.split(" – ")[0])
        if i == len(parts) - 1 and postfix:
            lines.append("---")
            lines.extend(postfix)
        files[fn] = "\n\n".join(lines) + "\n"
        rng = f"{pars[0]} – {pars[-1]}" if len(pars) > 1 else (pars[0] if pars else "")
        toc.append((heading, fn, rng, outline))

    if ppc:
        files[PPC_FILE] = "\n\n".join([back, "# Poznámky pod čarou"] + ppc) + "\n"

    # rozcestník
    acts = info.get("acts") or []
    zmena = (" · poslední změna: " + ", ".join(acts)) if acts else ""
    idx = [f"# {citace}"]
    if "Prefix_Date" in head:
        idx.append(head["Prefix_Date"])
    idx.append(f"> **Znění účinné od {cz_date(info['od'])}**{zmena}  \n"
               f"> Zdroj: [e-Sbírka]({info['source']}) · "
               f"[přehled všech novel a jejich změn]({info['novely_url']})")
    idx.extend(prefix)
    idx.extend(block_md(t, x) for t, x in preamble)
    idx.append("## Obsah")
    rows = ["| Část | Ustanovení |", "|---|---|"]
    for heading, fn, rng, _ in toc:
        rows.append(f"| [{heading}]({fn}) | {rng} |")
    if ppc:
        rows.append(f"| [Poznámky pod čarou]({PPC_FILE}) | |")
    idx.append("\n".join(rows))
    for heading, fn, rng, outline in toc:
        if not outline:
            continue
        idx.append(f"### [{heading}]({fn})")
        idx.append("\n".join(f"- [{text}]({fn}#{anchor})" for text, anchor in outline))
    files["README.md"] = "\n\n".join(idx) + "\n"
    return files


def cz_date(iso):
    y, m, d = iso[:10].split("-")
    return f"{int(d)}. {int(m)}. {y}"
