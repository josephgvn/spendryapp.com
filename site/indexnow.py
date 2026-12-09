#!/usr/bin/env python3
"""Tells Bing, Yandex, Naver and Seznam (IndexNow) about the pages that changed since the last time they were told, or
about the pages named.

    python3 site/indexnow.py                                     the pages whose content changed since the last run
    python3 site/indexnow.py --dry-run                           which those are, sending nothing
    python3 site/indexnow.py https://spendryapp.com/a/ ...       those pages

Only what changed is sent, a few hundred at most at a time. Sending every page of the sitemaps again and again (15.1K
addresses for a site of about 2.7K, in sends of 7.1K, 2.6K and 5.2K, Oct-Nov 2026) is what Bing Webmaster Tools flags
as "IndexNow batch mode" and warns may slow indexing down: Bing then served almost none of the site (10 Dec 2026).

What counts as a change is the page's own HTML without its dates (dateModified, lastmod), asset versions (?v=, which
change on every page when a stylesheet or script does) and footer year, kept per address in site/indexnow-state.json.
The first run only writes that file down and sends nothing.

The key is the name of the <key>.txt file at the site root (public by design: it only proves the site is ours)."""
import glob
import hashlib
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "site", "indexnow-state.json")
LIMIT = 300
keys = [os.path.basename(p)[:-4] for p in glob.glob(os.path.join(ROOT, "*.txt")) if re.fullmatch(r"[0-9a-f]{32}\.txt", os.path.basename(p))]
key = keys[0]
SITE = "https://spendryapp.com/"


def locs(name):
    return re.findall(r"<loc>(.*?)</loc>", open(os.path.join(ROOT, name), encoding="utf-8").read())


def file_of(url):
    path = url[len(SITE):]
    if not path or path.endswith("/"):
        path += "index.html"
    return os.path.join(ROOT, path)


DATES = re.compile(r'"dateModified"\s*:\s*"[^"]*"|<lastmod>[^<]*</lastmod>|"uploadDate"\s*:\s*"[^"]*"|\?v=[0-9a-f]{10}|© \d{4} ')


def fingerprint(url):
    try:
        text = open(file_of(url), encoding="utf-8", errors="ignore").read()
    except OSError:
        return None
    return hashlib.sha256(DATES.sub("", text).encode()).hexdigest()


def send(urls):
    for i in range(0, len(urls), 10000):   # at most 10,000 addresses per request
        body = {"host": "spendryapp.com", "key": key, "keyLocation": f"{SITE}{key}.txt", "urlList": urls[i:i + 10000]}
        req = urllib.request.Request("https://api.indexnow.org/indexnow", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json; charset=utf-8"})
        with urllib.request.urlopen(req, timeout=60) as r:
            print(r.status, len(body["urlList"]), "urls")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry-run" in sys.argv
    if args:
        if not dry:
            send(args)
        return
    urls = [u for f in locs("sitemap.xml") for u in locs(f.replace(SITE, ""))]
    known = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else None
    now = {u: fingerprint(u) for u in urls}
    if known is None:
        if not dry:
            json.dump(now, open(STATE, "w", encoding="utf-8"), indent=0, sort_keys=True)
        print(f"first run: {len(now)} pages written down, nothing sent")
        return
    changed = [u for u in urls if now[u] and known.get(u) != now[u]]
    print(f"{len(changed)} of {len(urls)} pages changed")
    if len(changed) > LIMIT:
        sys.exit(f"more than {LIMIT} pages changed at once: send the ones that matter by name, or raise LIMIT on purpose")
    if changed and not dry:
        send(changed)
    if not dry:
        known.update({u: now[u] for u in changed})
        json.dump(known, open(STATE, "w", encoding="utf-8"), indent=0, sort_keys=True)


if __name__ == "__main__":
    main()
