"""Parse the ILS TMS v0.2 HTML spec into spec.json (single source of truth for fields)."""
import html
import json
import re
import sys

SRC = "/home/erpadmin/bench-v16/ILS_TMS_Transport_Management_System_DocTypes_v0.2.html"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/spec.json"

s = open(SRC).read()
strip = lambda x: html.unescape(re.sub(r"<[^>]+>", "", x)).strip()

tok = []  # (pos, kind, payload)
for m in re.finditer(r'<div class="doctype-block ([a-z]+)"(?: id="(TMS-[MT]-\d+)")?><div class="doctype-header">(.*?)<span class="meta">(.*?)</span>(.*?)</div>', s):
    tok.append((m.start(), "doc", dict(kind=m.group(1), id=m.group(2), name=strip(m.group(3)), meta=strip(m.group(4)), badge=strip(m.group(5)))))
for m in re.finditer(r"Custom Fields to create on ([A-Za-z ]+?) \(patch", s):
    tok.append((m.start(), "cf", m.group(1).strip()))
for m in re.finditer(r"<table>.*?</table>", s, flags=re.S):
    tok.append((m.start(), "table", m.group(0)))
tok.sort(key=lambda t: t[0])


def parse_table(t):
    rows = []
    for tr in re.findall(r"<tr>(.*?)</tr>", t, flags=re.S)[1:]:
        tds = re.findall(r"<td[^>]*>(.*?)</td>", tr, flags=re.S)
        if len(tds) != 5:
            return None
        opts = [strip(x) for x in re.findall(r"<li>(.*?)</li>", tds[4], flags=re.S)]
        rows.append(dict(fieldname=strip(tds[0]), type=strip(tds[1]), reqd=strip(tds[2]), purpose=strip(tds[3]), options=opts))
    return rows


out = {"doctypes": {}, "custom_fields": {}}
cur = None
for pos, kind, p in tok:
    if kind == "doc":
        cur = ("doc", p)
    elif kind == "cf":
        cur = ("cf", p)
    elif kind == "table":
        rows = parse_table(p)
        if rows is None or cur is None:
            continue
        if cur[0] == "doc":
            d = cur[1]
            if d["name"] in out["doctypes"]:
                continue
            out["doctypes"][d["name"]] = dict(d, fields=rows)
        else:
            out["custom_fields"][cur[1]] = rows
        cur = None
json.dump(out, open(OUT, "w"), indent=1)
for n, d in out["doctypes"].items():
    print(f'{d["id"] or "child":10} {d["kind"]:12} {d["name"]:34} {d["meta"]:22} {len(d["fields"])}')
print({k: len(v) for k, v in out["custom_fields"].items()})
