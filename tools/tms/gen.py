"""Generate TMS DocType files from spec.json + plan.py.  Usage: python gen.py [--check] [--table]"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from plan import C, L, O  # noqa: E402
from plan_cf import CF  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(HERE, "..", ".."))
PKG = os.path.join(APP, "quantbit_3pl")
MODDIR = os.path.join(PKG, "transport_management_system(tms)")
MODULE = "Transport Management System(TMS)"
spec = json.load(open(os.path.join(HERE, "spec.json")))
DT = spec["doctypes"]

HRMS_MISSING = {"Expense Claim", "Employee Advance", "Additional Salary", "Salary Component", "Expense Claim Type"}
ACRONYMS = {"uom": "UOM", "pod": "POD", "dg": "DG", "un": "UN", "id": "ID", "teu": "TEU", "gps": "GPS", "po": "PO",
            "lat": "Lat", "lng": "Lng", "km": "Km", "vgm": "VGM", "pi": "PI", "tms": "TMS", "sku": "SKU", "iso": "ISO"}
SHORT = {"Date", "Check", "Int", "Link", "Time", "Percent", "Select"}
ID_FIELDS = {"stop_id", "line_id", "rate_line_id", "compartment_id", "request_line_id", "allocation_id",
             "trip_stop_id", "trip_expense_id", "pod_line_id", "allocation_line_id"}
AOS_CHILD = {"Transport Trip Stop", "Transport Trip Expense", "Transport Trip Allocation"}
TRIP_STOP_AOS_SKIP = {"sequence", "stop_type", "location", "trip_stop_id"}

PERMS = {  # key -> (roles with write, roles with submit/cancel)
    "admin": (["TMS Administrator"], []),
    "planner": (["Transport Planner", "TMS Administrator"], ["Transport Planner", "Transport Operations Manager"]),
    "fleet": (["Fleet Manager", "TMS Administrator"], ["Fleet Manager"]),
    "pricing": (["Transport Pricing Manager", "TMS Administrator"], ["Transport Pricing Manager"]),
    "pricing_req": (["Transport Pricing Manager", "Transport Pricing User", "Transport Planner", "TMS Administrator"], []),
    "pricing_finance": (["Transport Pricing Manager", "Transport Finance Manager", "TMS Administrator"], []),
    "request": (["Transport Request User", "Transport Planner", "Transport Operations Manager", "Credit Controller", "TMS Administrator"],
                ["Transport Request User", "Transport Planner", "Transport Operations Manager", "Credit Controller"]),
    "dispatcher": (["Transport Dispatcher", "Transport Planner", "Transport Operations User", "Transport Operations Manager", "Driver Portal User", "TMS Administrator"],
                   ["Transport Dispatcher", "Transport Operations Manager"]),
    "dispatch_ops": (["Transport Planner", "Transport Dispatcher", "Transport Operations User", "Transport Operations Manager", "TMS Administrator"], []),
    "ops": (["Transport Operations User", "Transport Operations Manager", "Driver Portal User", "TMS Administrator"],
            ["Transport Operations Manager"]),
    "finance": (["Transport Finance Manager", "Transport Payables User", "TMS Administrator"], ["Transport Finance Manager"]),
}
READ_ROLES = ["Transport Request User", "Transport Planner", "Transport Dispatcher", "Transport Operations User",
              "Transport Operations Manager", "Fleet User", "Fleet Manager", "Transport Pricing User", "Transport Pricing Manager",
              "Transport Billing User", "Transport Billing Manager", "Transport Payables User", "Transport Finance Manager",
              "Credit Controller", "TMS Integration User", "TMS Administrator"]

# core doctypes that carry an `active` check (scanned from logistics_core on disk)
CORE_DIR = os.path.join(PKG, "logistics_core", "doctype")


def core_active():
    out = set()
    for d in os.listdir(CORE_DIR):
        p = os.path.join(CORE_DIR, d, d + ".json")
        if os.path.exists(p):
            j = json.load(open(p))
            if any(f["fieldname"] == "active" for f in j["fields"]):
                out.add(j["name"])
    return out


ACTIVE_DT = core_active() | {n for n, c in C.items() if c.get("kind") == "master" and any(
    f["fieldname"] == "active" for f in DT[n]["fields"])}


def label(fn):
    return " ".join(ACRONYMS.get(w, w.capitalize()) for w in fn.split("_"))


def parse_type(raw):
    parts = re.split(r",\s*| · ", raw)
    base, flags = parts[0], set(p.strip() for p in parts[1:])
    opts = None
    if "/" in base:
        base, opts = base.split("/", 1)
    return base.strip(), opts, flags


CORE_V03_FETCH = {"location.address"}   # source field only exists once core v0.3 ships; filled in code when present


def build_field(dt, f, cfg, ov, is_child, errors):
    fn = f["fieldname"]
    if ov.get(fn, {}).get("fetch") in CORE_V03_FETCH:
        ov = {**ov, fn: {k: v for k, v in ov[fn].items() if k not in ("fetch", "fie")}}
    ftype, fopts, flags = parse_type(f["type"])
    o = ov.get(fn, {})
    d = {"fieldname": fn, "label": o.get("label") or label(fn), "fieldtype": ftype}
    if ftype in ("Link", "Table", "Table MultiSelect"):
        d["options"] = fopts
    elif ftype == "Dynamic Link":
        d["options"] = o.get("opts")
        if not d["options"]:
            errors.append(f"{dt}.{fn}: Dynamic Link needs opts")
    elif ftype == "Select":
        if f["options"]:
            d["options"] = "\n".join(f["options"])
        elif o.get("opts"):
            d["options"] = o["opts"]
        else:
            errors.append(f"{dt}.{fn}: Select without options")
    if o.get("opts") and ftype == "Data":
        d["options"] = o["opts"]
    if fopts in HRMS_MISSING or o.get("hrms"):
        d["fieldtype"] = "Data"
        d.pop("options", None)
        d["description"] = f"{fopts or o.get('hrms')} name (HRMS is not installed, so this is a plain reference)"
    if f["reqd"] == "Yes":
        d["reqd"] = 1
    if "read-only" in flags:
        d["read_only"] = 1
    if "unique" in flags:
        d["unique"] = 1
        d["set_only_once"] = 1
    if "immutable" in flags:
        d["set_only_once"] = 1
    if "fetch" in flags:
        if o.get("fetch"):
            d["fetch_from"] = o["fetch"]
            if o.get("fie"):
                d["fetch_if_empty"] = 1
        d["read_only"] = 1 if not o.get("rdep") and o.get("ro", 1) else d.get("read_only", 0)
    elif o.get("fetch"):
        d["fetch_from"] = o["fetch"]
        if o.get("fie"):
            d["fetch_if_empty"] = 1
        if o.get("ro"):
            d["read_only"] = 1
    if o.get("ro") == 1:
        d["read_only"] = 1
    if o.get("ro") == 0 and "fetch" not in flags:
        d.pop("read_only", None)
    if o.get("rdep"):
        d["read_only_depends_on"] = o["rdep"]
        if o["rdep"] != "eval:0":
            d.pop("read_only", None)
        else:
            d.pop("read_only_depends_on")
            d.pop("read_only", None)
    if o.get("dep"):
        d["depends_on"] = o["dep"]
    if o.get("mdep"):
        if "__" in o["mdep"]:
            d.setdefault("_server_cond", True)  # enforced in code (S-case), not by mandatory_depends_on
        else:
            d["mandatory_depends_on"] = o["mdep"]
            d.pop("reqd", None)
    if f["reqd"] == "Cond" and "mandatory_depends_on" not in d and not d.get("_server_cond"):
        d["_server_cond"] = True
    if "default" in o:
        d["default"] = o["default"]
    if o.get("desc"):
        d["description"] = o["desc"]
    if o.get("hidden"):
        d["hidden"] = 1
    if o.get("aos"):
        d["allow_on_submit"] = 1
    if o.get("bold"):
        d["bold"] = 1
    if o.get("idx"):
        d["search_index"] = 1
    if o.get("nocopy"):
        d["no_copy"] = 1
    if ftype in ("Float",) and "precision" not in d:
        pass
    if fn == "naming_series":
        d["default"] = o.get("opts", "").split("\n")[0]
        d["no_copy"] = 1
        d["print_hide"] = 1
        d["set_only_once"] = 1
    code = cfg.get("code")
    if code and fn == code:
        d.update(unique=1, set_only_once=1, bold=1, search_index=1)
    if fn in cfg.get("list", []) and not is_child:
        d["in_list_view"] = 1
    if fn in cfg.get("std", []):
        d["in_standard_filter"] = 1
    if fn in cfg.get("prev", []):
        d["in_preview"] = 1
    if cfg.get("status") == fn:
        d["read_only"] = 1
        d["no_copy"] = 1
        d["in_standard_filter"] = 1
    if "read_only" in d and fn.endswith(("_status", "_amount")) and ftype in ("Select",):
        d["no_copy"] = 1
    if d.get("read_only") and ftype in ("Select", "Check", "Int", "Float", "Currency", "Percent", "Datetime", "Link", "Date") \
            and not o.get("fetch") and "fetch" not in flags and ftype != "Link":
        d["no_copy"] = 1
    if is_child and cfg.get("kind") == "child":
        pass
    return d


def expand_layout(dt, layout, fields_by_name, cfg, errors):
    """Return ordered list of field dicts including breaks."""
    out, used = [], []
    n_tab = n_sec = 0
    first = True
    items = []
    # merge unlabeled non-first sections into previous section (hidden infra fields)
    for it in layout:
        if it["t"] == "S" and it["label"] is None and items and items[-1]["t"] == "S":
            items[-1]["cols"][0] = items[-1]["cols"][0] + it["cols"][0]
            continue
        items.append({**it, "cols": [list(c) for c in it["cols"]]} if it["t"] == "S" else it)
    for it in items:
        if it["t"] == "T":
            n_tab += 1
            out.append({"fieldname": f"layout_tab_{n_tab}", "label": it["name"], "fieldtype": "Tab Break"})
            continue
        n_sec += 1
        sb = {"fieldname": f"layout_section_{n_sec}", "fieldtype": "Section Break"}
        if it["label"]:
            sb["label"] = it["label"]
        if it.get("collapsible"):
            sb["collapsible"] = 1
            if it.get("cdep"):
                sb["collapsible_depends_on"] = it["cdep"]
        if it.get("dep"):
            sb["depends_on"] = it["dep"]
        out.append(sb)
        for ci, col in enumerate(it["cols"]):
            if ci:
                out.append({"fieldname": f"layout_column_{n_sec}_{ci + 1}", "fieldtype": "Column Break"})
            for fn in col:
                if fn not in fields_by_name:
                    errors.append(f"{dt}: layout field {fn!r} not in spec")
                    continue
                out.append(fields_by_name[fn])
                used.append(fn)
    return out, used


def aos_all(dt, fields):
    for d in fields:
        if d["fieldtype"] in ("Section Break", "Column Break", "Tab Break") or d.get("hidden"):
            continue
        if dt == "Transport Trip Stop" and d["fieldname"] in TRIP_STOP_AOS_SKIP:
            continue
        if dt == "Transport Trip Allocation" and d["fieldname"] not in ("allocation_status", "transferred_to_trip", "proof_of_delivery"):
            continue
        d["allow_on_submit"] = 1


def doctype_json(name, errors, notes):
    cfg, spec_dt = C[name], DT[name]
    layout, ov = L[name], O.get(name, {})
    is_child = cfg.get("kind") == "child"
    kind = cfg.get("kind")
    fields_by_name = {}
    for f in spec_dt["fields"]:
        d = build_field(name, f, cfg, ov, is_child, errors)
        fields_by_name[f["fieldname"]] = d
    submittable = bool(cfg.get("submittable"))
    if submittable:
        fields_by_name["amended_from"] = {"fieldname": "amended_from", "label": "Amended From", "fieldtype": "Link", "options": name,
                                          "read_only": 1, "no_copy": 1, "print_hide": 1, "hidden": 1}
    if cfg.get("workflow_state") or name in ("Transport Request",):
        fields_by_name["workflow_state"] = {"fieldname": "workflow_state", "label": "Workflow State", "fieldtype": "Link",
                                            "options": "Workflow State", "read_only": 1, "no_copy": 1, "allow_on_submit": 1,
                                            "in_list_view": 1 if name == "Transport Rate Exception" else 0,
                                            "in_standard_filter": 1, "hidden": 1 if name != "Transport Rate Exception" else 0}
    if name in AOS_CHILD:
        pass
    if kind == "child":
        # layouts for children: ids hidden fields merged
        pass
    # extra layout entry for workflow_state / amended_from
    lay = [dict(i) for i in layout]
    extra = [fn for fn in ("amended_from", "workflow_state") if fn in fields_by_name and not any(
        fn in c for i in layout if i["t"] == "S" for c in i["cols"])]
    if extra:
        if lay and lay[-1]["t"] == "S":
            lay[-1] = {**lay[-1], "cols": [list(c) for c in lay[-1]["cols"]]}
            lay[-1]["cols"][0].extend(extra)
        else:
            lay.append({"t": "S", "label": None, "cols": [extra]})
    flds, used = expand_layout(name, lay, fields_by_name, cfg, errors)
    missing = [f["fieldname"] for f in spec_dt["fields"] if f["fieldname"] not in used]
    if missing:
        errors.append(f"{name}: spec fields not placed: {missing}")
    dup = {u for u in used if used.count(u) > 1}
    if dup:
        errors.append(f"{name}: placed twice: {dup}")
    if name in AOS_CHILD:
        aos_all(name, [f for f in flds])
    # grid
    if is_child:
        grid = dict(cfg["grid"])
        if sum(grid.values()) != 10:
            errors.append(f"{name}: grid widths sum {sum(grid.values())} != 10")
        if len(grid) > 6:
            errors.append(f"{name}: more than 6 grid columns")
        for f in flds:
            if f["fieldname"] in grid:
                f["in_list_view"] = 1
                f["columns"] = grid[f["fieldname"]]
    # tabs
    tabs = [f for f in flds if f["fieldtype"] == "Tab Break"]
    if len(tabs) > 4:
        errors.append(f"{name}: {len(tabs)} tabs")
    for t in tabs:
        if " " in t["label"]:
            errors.append(f"{name}: tab name '{t['label']}' not one word")
    # unlabeled non-first sections
    secs = [f for f in flds if f["fieldtype"] == "Section Break"]
    for s in secs[1:]:
        if "label" not in s:
            errors.append(f"{name}: unlabeled section {s['fieldname']}")
    for f in flds:
        if f.pop("_server_cond", False):
            notes.append(f"{name}.{f['fieldname']}")
    for f in flds:
        f.pop("_server_cond", None)
    order = [f["fieldname"] for f in flds]
    # counts
    reqd = [f for f in flds if f.get("reqd") and not f.get("hidden")]
    j = {"doctype": "DocType", "name": name, "module": MODULE, "engine": "InnoDB", "creation": "2026-11-27 00:00:00.000000",
         "modified": "2026-11-27 00:00:00.000000", "owner": "Administrator", "modified_by": "Administrator",
         "field_order": order, "fields": flds}
    if is_child:
        j["istable"] = 1
        j["editable_grid"] = 1
    elif cfg.get("single"):
        j["issingle"] = 1
        j["track_changes"] = 1
    else:
        j["track_changes"] = 1
        if cfg.get("code"):
            j["autoname"] = f"field:{cfg['code']}"
            j["naming_rule"] = "By fieldname"
        else:
            j["autoname"] = "naming_series:"
            j["naming_rule"] = "By \"Naming Series\" field"
        j["title_field"] = cfg.get("title") or cfg.get("code")
        j["show_title_field_in_link"] = 1 if kind == "master" else 0
        search = cfg.get("search") or []
        j["search_fields"] = ",".join(search)
        j["sort_field"] = "name" if kind == "master" else "creation"
        j["sort_order"] = "ASC" if kind == "master" else "DESC"
        if kind == "master" and len(reqd) <= 6 and not submittable and not any(f["fieldtype"] == "Table" and f.get("reqd") for f in flds):
            j["quick_entry"] = 1
        if submittable:
            j["is_submittable"] = 1
        # permissions
        write, sub = PERMS[cfg["write"]] if cfg.get("write") else (["TMS Administrator"], [])
        perms = []
        full = {"read": 1, "write": 1, "create": 1, "delete": 1, "report": 1, "export": 1, "print": 1, "email": 1, "share": 1}
        for r in write:
            p = {"role": r, "permlevel": 0, **full}
            if r == "Driver Portal User":
                p.pop("delete")
            if submittable and r in sub:
                p.update(submit=1, cancel=1, amend=1)
            perms.append(p)
        if submittable:
            for r in sub:
                if r not in write:
                    perms.append({"role": r, "permlevel": 0, "read": 1, "write": 1, "create": 1, "submit": 1, "cancel": 1, "amend": 1, "report": 1, "print": 1})
        perms.append({"role": "System Manager", "permlevel": 0, **full, **({"submit": 1, "cancel": 1, "amend": 1} if submittable else {})})
        have = {p["role"] for p in perms}
        for r in READ_ROLES:
            if r not in have:
                perms.append({"role": r, "permlevel": 0, "read": 1, "report": 1, "export": 1, "print": 1})
        j["permissions"] = perms
    if cfg.get("single"):
        perms = [{"role": "TMS Administrator", "read": 1, "write": 1, "create": 1, "delete": 1, "print": 1, "email": 1, "share": 1},
                 {"role": "System Manager", "read": 1, "write": 1, "create": 1, "delete": 1, "print": 1, "email": 1, "share": 1}]
        perms += [{"role": r, "read": 1} for r in READ_ROLES if r != "TMS Administrator"]
        j["permissions"] = perms
    return j


# ------------------------------------------------------------------------------------------------
def build_cf(errors):
    from plan_cf import EXTRA
    out = {}
    for tgt, c in CF.items():
        src = spec["doctypes"][c["src"]]
        by_name = {f["fieldname"]: f for f in src["fields"]}
        ov = {k: dict(v) for k, v in c["ov"].items()}
        for v in ov.values():
            v.pop("std", None)
            v.pop("search", None)
        fields = []
        prev = None
        n = 0
        sections = c["layout"]
        # tab / section anchor
        if c["mode"] == "tab":
            fields.append({"fieldname": "tms_tab_transport", "label": "Transport", "fieldtype": "Tab Break"})
        for i, it in enumerate(sections):
            n += 1
            sb = {"fieldname": f"tms_section_{n}", "fieldtype": "Section Break",
                  "label": it["label"] if (c["mode"] == "tab" or i or it["label"] != "Transport") else "Transport"}
            if c["mode"] == "section" and i == 0:
                sb["label"] = "Transport"
                sb["collapsible"] = 1
                first_fields = [fn for col in it["cols"] for fn in col]
                sb["collapsible_depends_on"] = "eval:" + " || ".join(f"doc.{fn}" for fn in first_fields[:6])
            if it.get("collapsible"):
                sb["collapsible"] = 1
                if it.get("cdep"):
                    sb["collapsible_depends_on"] = it["cdep"]
            fields.append(sb)
            for ci, col in enumerate(it["cols"]):
                if ci:
                    fields.append({"fieldname": f"tms_column_{n}_{ci + 1}", "fieldtype": "Column Break"})
                for fn in col:
                    d = build_field(tgt, by_name[fn], {}, ov, False, errors)
                    for k in ("in_list_view", "in_standard_filter", "in_preview", "bold", "search_index", "set_only_once", "allow_on_submit"):
                        d.pop(k, None)
                    o = ov.get(fn, {})
                    if o.get("unique"):
                        d["unique"] = 1
                        d["search_index"] = 1
                    if o.get("reqd0"):
                        d.pop("reqd", None)
                    if d.get("unique") and "unique" not in parse_type(by_name[fn]["type"])[2] and not o.get("unique"):
                        d.pop("unique", None)
                    if d.pop("_server_cond", False):
                        pass
                    fields.append(d)
        for f in fields:
            f.pop("_server_cond", None)
            f["module"] = MODULE
        out[tgt] = fields
    for tgt, rows in EXTRA.items():
        out.setdefault(tgt, []).extend(dict(r, module=MODULE) for r in rows)
    return out


def snake(n):
    return re.sub(r"[^a-z0-9_]+", "_", n.lower()).strip("_")


def write_doctype(name, j):
    folder = os.path.join(MODDIR, "doctype", snake(name))
    os.makedirs(folder, exist_ok=True)
    open(os.path.join(folder, "__init__.py"), "a").close()
    json.dump(j, open(os.path.join(folder, snake(name) + ".json"), "w"), indent=1)
    cls = name.replace(" ", "").replace("-", "")
    py = os.path.join(folder, snake(name) + ".py")
    if not os.path.exists(py):
        base = "TMSDocument"
        open(py, "w").write(f"from quantbit_3pl.ils_tms.base import {base}\n\n\nclass {cls}({base}):\n\tpass\n")


# ------------------------------------------------------------------------------------------------
def layout_table():
    rows = ["| DocType | Tab | Section | Col 1 | Col 2 |", "|---|---|---|---|---|"]
    for name in C:
        tabname = "-"
        for it in L[name]:
            if it["t"] == "T":
                tabname = it["name"]
                continue
            cols = it["cols"]
            rows.append(f"| {name} | {tabname} | {it['label'] or '(identity)'}{' ▾' if it.get('collapsible') else ''} | "
                        f"{', '.join(cols[0])} | {', '.join(cols[1]) if len(cols) > 1 else ''} |")
    return "\n".join(rows)


def cf_table():
    rows = ["| Target | Mode | Section | Col 1 | Col 2 |", "|---|---|---|---|---|"]
    for tgt, c in CF.items():
        for it in c["layout"]:
            cols = it["cols"]
            rows.append(f"| {tgt} | {c['mode']} | {it['label']} | {', '.join(cols[0])} | {', '.join(cols[1]) if len(cols) > 1 else ''} |")
    return "\n".join(rows)


if __name__ == "__main__":
    errors, notes = [], []
    out = {}
    for name in C:
        out[name] = doctype_json(name, errors, notes)
    # custom-field coverage check
    for tgt, c in CF.items():
        spec_fields = [f["fieldname"] for f in spec["doctypes"][c["src"]]["fields"]]
        used = [fn for it in c["layout"] for col in it["cols"] for fn in col]
        miss = [f for f in spec_fields if f not in used]
        extra = [f for f in used if f not in spec_fields]
        if miss or extra:
            errors.append(f"CF {tgt}: missing {miss} extra {extra}")
    if "--table" in sys.argv:
        print(layout_table())
        print()
        print(cf_table())
    if errors:
        print("ERRORS:")
        print("\n".join(errors))
        sys.exit(1)
    if "--check" in sys.argv:
        print(f"OK {len(out)} doctypes; server-enforced conditional fields: {len(notes)}")
        sys.exit(0)
    for name, j in out.items():
        write_doctype(name, j)
    json.dump(notes, open(os.path.join(HERE, "server_conditions.json"), "w"), indent=1)
    cf = build_cf(errors)
    if errors:
        print("\n".join(errors))
        sys.exit(1)
    with open(os.path.join(PKG, "ils_tms", "custom_fields_data.py"), "w") as fh:
        fh.write('"""Generated by tools/tms/gen.py from the TMS v0.2 spec. Do not edit by hand."""\n\nCUSTOM_FIELDS = ')
        fh.write(json.dumps(cf, indent=1).replace("true", "True").replace("false", "False").replace("null", "None"))
        fh.write("\n")
    os.makedirs(os.path.join(APP, "docs"), exist_ok=True)
    open(os.path.join(APP, "docs", "layout_plan.md"), "w").write("# TMS layout plan\n\n## DocTypes\n\n" + layout_table() + "\n\n## Custom-field groups\n\n" + cf_table() + "\n")
    print("written", len(out), "doctypes; server-enforced conditionals:", notes)
