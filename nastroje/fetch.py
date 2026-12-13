"""Stahuje historii a fragmenty znění z e-Sbírky (s cache na disku)."""
import json, os, sys, time, urllib.request, urllib.parse

BASE = "https://e-sbirka.gov.cz/sbr-cache/dokumenty-sbirky/"
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_cache")
UA = "Mozilla/5.0 (zakony-git POC)"

def get(path, cache_name):
    fn = os.path.join(CACHE, cache_name)
    if os.path.exists(fn):
        with open(fn, encoding="utf-8") as f:
            return json.load(f)
    url = BASE + path
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = json.loads(r.read().decode("utf-8"))
            break
        except Exception as e:
            print("  retry", attempt, url, e, file=sys.stderr)
            time.sleep(3 * (attempt + 1))
    else:
        raise RuntimeError("failed " + url)
    os.makedirs(os.path.dirname(fn), exist_ok=True)
    tmp = fn + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, fn)
    time.sleep(0.3)
    return data

def enc(stale):
    return urllib.parse.quote(stale, safe="")

def meta(stale):
    return get(enc(stale), "meta/" + stale.strip("/").replace("/", "_") + ".json")

def historie(stale):
    return get(enc(stale) + "/historie", "hist/" + stale.strip("/").replace("/", "_") + ".json")

def fragmenty(stale):
    """Vrátí všechny fragmenty znění (všechny stránky)."""
    key = stale.strip("/").replace("/", "_")
    first = get(enc(stale) + "/fragmenty?cisloStranky=0", f"frag/{key}/p0000.json")
    out = list(first["seznam"])
    for p in range(1, first["pocetStranek"]):
        d = get(enc(stale) + f"/fragmenty?cisloStranky={p}", f"frag/{key}/p{p:04d}.json")
        out.extend(d["seznam"])
    return out

if __name__ == "__main__":
    for law in sys.argv[1:]:
        h = historie(law)["historie"]
        for v in sorted(h, key=lambda x: x["datumUcinnostiZneniOd"]):
            if v["typZneni"] == "VYHLASENE":
                continue
            fr = fragmenty(v["staleUrl"])
            meta(v["staleUrl"])
            print(v["staleUrl"], len(fr), flush=True)
