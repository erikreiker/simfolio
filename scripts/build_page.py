#!/usr/bin/env python3
"""Build index.html: a single self-contained page (data and Chart.js inlined) that
works from GitHub Pages or straight from disk.

Usage: python3 scripts/build_page.py
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CDN_TAG = '<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>'


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


def main():
    src = read("src", "planner.html")
    data = read("data", "monthly.json")
    chart = read("vendor", "chart.umd.js").replace("</script", "<\\/script")
    assert src.count("__DATA__") == 1 and src.count(CDN_TAG) == 1
    body = src.replace("__DATA__", data).replace(
        CDN_TAG, "<script>/*! Chart.js v4.4.1 | MIT License */\n" + chart + "\n</script>")
    i = body.index("</style>") + len("</style>")
    html = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            + body[:i] + "\n</head>\n<body>\n" + body[i:] + "\n</body>\n</html>\n")
    out = os.path.join(ROOT, "index.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Wrote {out} ({len(html):,} bytes)")


if __name__ == "__main__":
    main()
