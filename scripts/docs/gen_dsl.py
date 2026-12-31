"""Generate the as-code DSL reference (docs/dsl/*.md) from the as-code JSON schemas.

The schemas and compatibility.json come from Neotys-Labs/neoload-models (branch v3).
DOC_VERSION is documented (the version shipped with the current NeoLoad release).
Every element or field missing from the previous version gets a version badge; the
3.0 schema is organised differently, so a 3.1 reference has no badge.

Usage: python scripts/docs/gen_dsl.py [--offline] [--report-missing]

--offline reuses the schemas cached in .cache/schemas/.
--report-missing lists the fields of the schema that have no description.
"""
import json
import os
import sys
import urllib.request

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/docs/ -> repository root
CACHE = os.path.join(ROOT, ".cache", "schemas")
OUT = os.path.join(ROOT, "docs", "dsl")
BASE = "https://raw.githubusercontent.com/Neotys-Labs/neoload-models/refs/heads/v3/schemas"
MODELS = "https://github.com/Neotys-Labs/neoload-models/blob/v3"
DOC_VERSION = "3.1"          # schema documented: the one of NeoLoad 2026.3
COMPARABLE_FROM = "3.1"      # older schemas are organised differently


def fetch(name):
    path = os.path.join(CACHE, name.replace("/", "-"))
    if "--offline" not in sys.argv or not os.path.exists(path):
        os.makedirs(CACHE, exist_ok=True)
        with urllib.request.urlopen(BASE + "/" + name, timeout=30) as r, open(path, "wb") as f:
            f.write(r.read())
    with open(path) as f:
        return json.load(f)


class Schema:
    def __init__(self, data):
        self.data = data

    def resolve(self, node, seen=None):
        """Follow $ref and merge allOf, keeping the description of the referring node."""
        seen = seen or set()
        if not isinstance(node, dict):
            return node
        out = dict(node)
        while "$ref" in out:
            ref = out.pop("$ref")
            if ref in seen:
                break
            seen.add(ref)
            target = self.data
            for part in ref.lstrip("#/").split("/"):
                target = target[part]
            merged = dict(target)
            merged.update({k: v for k, v in out.items() if k in ("description", "default", "examples", "title")})
            out = merged
        if "allOf" in out:
            props, req = dict(out.get("properties", {})), list(out.get("required", []))
            for part in out["allOf"]:
                p = self.resolve(part, set(seen))
                props.update(p.get("properties", {}))
                req += p.get("required", [])
            out = dict(out, properties=props, required=req)
        return out

    def ref_name(self, node):
        return node["$ref"].split("/")[-1] if isinstance(node, dict) and "$ref" in node else None

    def type_of(self, node, depth=0):
        if not isinstance(node, dict) or depth > 4:
            return ""
        name = self.ref_name(node)
        n = self.resolve(node)
        if "const" in n:
            return "`%s`" % json.dumps(n["const"])
        if "enum" in n:
            return " \\| ".join("`%s`" % e for e in n["enum"])
        for key in ("oneOf", "anyOf"):
            if key in n:
                parts = [self.type_of(x, depth + 1) for x in n[key]]
                parts = [p for i, p in enumerate(parts) if p and p not in parts[:i]]
                return " or ".join(parts)
        t = n.get("type")
        if t == "array":
            inner = self.type_of(n.get("items", {}), depth + 1)
            return "list of " + inner if inner else "list"
        if t == "object" or "properties" in n:
            return "object" if not name else "object (%s)" % name.replace("_", " ")
        if isinstance(t, list):
            return " or ".join(t)
        if t:
            return t
        return name.replace("_", " ") if name else ""


def clean(text):
    return " ".join(str(text).split()).replace("|", "\\|") if text else ""


def anchor(text):
    return "".join(c if c.isalnum() else "-" for c in text.lower()).strip("-")


class Renderer:
    """Renders elements; also records the keys (element/field paths) it sees, for the version diff."""

    def __init__(self, schema, previous_keys=None, badge=""):
        self.s = schema
        self.keys = set()
        self.prev = previous_keys
        self.badge = badge
        self.missing = []

    def is_new(self, key):
        return self.prev is not None and key not in self.prev

    def tag(self, key):
        """Badge a new key, unless its parent is new too (the parent carries the badge)."""
        parent = key.rsplit(".", 1)[0] if "." in key.split(":", 1)[-1] else None
        if self.is_new(key) and not (parent and self.is_new(parent)):
            return ' <span class="dsl-badge">%s</span>' % self.badge
        return ""

    def element(self, title, node, wrap=None, level=2, key=None):
        key = key or title
        self.keys.add(key)
        n = self.s.resolve(node)
        lines = ['%s `%s`%s { #%s data-toc-label="%s" }' % ("#" * level, title, self.tag(key), anchor(title), title), ""]
        desc = clean(n.get("description") or (node.get("description") if isinstance(node, dict) else ""))
        if desc:
            lines += [desc, ""]
        if n.get("type") == "array" and "properties" not in n:
            items = self.s.resolve(n.get("items", {}))
            if "properties" in items:
                lines += ["A list. Each item:", ""]
                n = items
            else:
                lines += ["Type: %s" % self.s.type_of(node), ""]
        sub = []
        if "properties" in n:
            lines += self.table(n, key, title, sub)
        elif n.get("type") or "oneOf" in n or "anyOf" in n:
            if not lines[-2].startswith("Type:"):
                lines += ["Type: %s" % self.s.type_of(node), ""]
        lines += self.examples(n, wrap)
        out = lines
        for name, child in sub:
            out += self.element("%s.%s" % (title, name), child, None, min(level + 1, 4), "%s.%s" % (key, name))
        return out

    def table(self, n, key, title, sub):
        req = set(n.get("required", []))
        rows = ["| Field | Type | Description |", "|---|---|---|"]
        for name, prop in n["properties"].items():
            k = "%s.%s" % (key, name)
            self.keys.add(k)
            r = self.s.resolve(prop)
            typ = self.s.type_of(prop) or "any"  # no type in the schema: any value is accepted
            default = "`%s`" % json.dumps(r["default"]) if "default" in r else ""
            desc = clean(prop.get("description") if isinstance(prop, dict) and prop.get("description") else r.get("description"))
            if not desc:
                self.missing.append("%s.%s" % (key, name))
            target = r if "properties" in r else self.s.resolve(r.get("items", {})) if r.get("type") == "array" else {}
            if "properties" in target and len(target["properties"]) > 1 and len(key.split(".")) < 3:
                sub.append((name, prop))
                desc = (desc.rstrip(".") + ". " if desc else "") + "See [`%s.%s`](#%s)." % (title, name, anchor("%s.%s" % (title, name)))
            if default:
                desc = (desc.rstrip(".") + ". " if desc else "") + "Default: %s." % default
            mark = "<br>*required*" if name in req else ""
            # break long field names only after an underscore
            # (&#95; so that Markdown does not read the underscores as emphasis)
            field = "<code>%s</code>" % name.replace("_", "&#95;<wbr>")
            rows.append("| %s%s%s | %s | %s |" % (field, self.tag(k), mark, typ, desc))
        return rows + [""]

    def examples(self, n, wrap):
        ex = n.get("examples")
        if not ex:
            return []
        out = ["??? example \"Example%s\"" % ("s" if len(ex) > 1 else ""), ""]
        for e in ex[:3]:
            doc = [{wrap: e}] if wrap else e
            text = yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=100).rstrip()
            out += ["    ```yaml"] + ["    " + l for l in text.splitlines()] + ["    ```", ""]
        return out


def pages(s):
    d = s.data["definitions"]
    top = s.data["properties"]
    steps = d["user_paths"]["steps"]["items"]["oneOf"][1]["properties"]
    variables = {k: v for k, v in d["variables"].items() if k != "description"}
    step = lambda names: [(n, steps[n], n) for n in names if n in steps]
    http = ["transaction", "web_page", "request", "soap_request"]
    ws = ["websocket_channel", "websocket_request"]
    browser = sorted(n for n in steps if n.startswith("browser_"))
    logic = [n for n in steps if n not in http + ws + browser + ["shared_element"]]
    return [
        ("index", "Project root", "The keys at the root of an as-code file.",
         [(k, top[k], None) for k in ("schemaVersion", "$schema", "name", "includes") if k in top]),
        ("servers", "Servers", "Target servers and Web Services Security.",
         [("servers", top["servers"], None)] + ([("web_services_security", top["web_services_security"], None)] if "web_services_security" in top else [])),
        ("variables", "Variables", "Each item of `variables` is one of these types.",
         [(k, v, k) for k, v in variables.items()]),
        ("user-paths", "User paths", "A user path: its `init`, `actions` and `end` containers and its settings.",
         [("user_paths", top["user_paths"], None)]),
        ("steps-http", "HTTP steps", "Transactions, pages and requests, with their extractors and assertions.", step(http)),
        ("steps-logic", "Logic steps", "Timers, conditions, loops, error handling and scripting.", step(logic)),
        ("steps-websocket", "WebSocket steps", "WebSocket channels and messages.", step(ws)),
        ("steps-browser", "RealBrowser steps", "Browser actions of a RealBrowser user path.", step(browser)),
        ("shared-elements", "Shared elements", "Steps declared once and reused in user paths.",
         ([("shared_elements", top["shared_elements"], None)] if "shared_elements" in top else []) + step(["shared_element"])),
        ("populations-scenarios", "Populations and scenarios", "Who runs, and how much load.",
         [("populations", top["populations"], None), ("scenarios", top["scenarios"], None)]),
        ("slas", "SLA profiles", "Service level agreements and their thresholds.", [("sla_profiles", top["sla_profiles"], None)]),
        ("project-settings", "Project settings", "Project-wide settings.", [("project_settings", top["project_settings"], None)]),
    ]


def render_all(schema, prev_keys, badge):
    r = Renderer(schema, prev_keys, badge)
    result = {}
    for slug, title, lead, elements in pages(schema):
        body = []
        for name, node, wrap in elements:
            body += r.element(name, node, wrap, 2, "%s:%s" % (slug, name))
        result[slug] = (title, lead, body)
    render_all.missing = r.missing
    return result, r.keys


def main():
    compat = fetch("compatibility.json")
    num = lambda v: [int(x) for x in v.split(".")]
    versions = sorted(compat, key=num)
    latest = DOC_VERSION
    previous = versions[versions.index(latest) - 1]
    new = Schema(fetch("v%s/as-code.schema.json" % latest))
    if num(previous) >= num(COMPARABLE_FROM):
        _, old_keys = render_all(Schema(fetch("v%s/as-code.schema.json" % previous)), None, "")
    else:
        old_keys = None
    req = compat[latest]
    badge = "%s · NeoLoad %s" % (latest, req.get("NeoLoad", "*").replace(">=", "≥ "))
    content, new_keys = render_all(new, old_keys, badge)
    os.makedirs(OUT, exist_ok=True)
    added = len([k for k in new_keys if k not in old_keys]) if old_keys is not None else 0
    nice = lambda r: "all" if r in (None, "*") else r.replace(">=", "≥ ")
    rows = "\n".join("| %s | %s | %s | %s | %s |" % (v, nice(c.get("NeoLoad")), nice(c.get("NeoLoad CheckVU CLI")), nice(c.get("NeoLoad Web Onpremise")), nice(c.get("NeoLoad Web Saas"))) for v, c in compat.items())
    nav = "\n".join("- [%s](%s.md) — %s" % (t, slug, lead) for slug, (t, lead, _) in content.items() if slug != "index")
    for slug, (title, lead, body) in content.items():
        head = ["# %s" % ("As-code DSL" if slug == "index" else title), "",
                '!!! note "Generated page"',
                "    Generated from the as-code schema %s of [neoload-models](%s/schemas)." % (latest, MODELS), ""]
        if slug == "index":
            if old_keys is None:
                intro = "The as-code DSL is the YAML format of NeoLoad projects. This reference documents schema **%s**, the version of NeoLoad %s." % (latest, req.get("NeoLoad", "*").replace(">=", "≥ "))
            else:
                intro = "The as-code DSL is the YAML format of NeoLoad projects. This reference documents schema **%s**; elements and fields added since %s carry the badge <span class=\"dsl-badge\">%s</span> (%d in total)." % (latest, previous, badge, added)
            head += [intro, "",
                     "## Versions", "", "| Schema | NeoLoad | CheckVU | NeoLoad Web on-premise | NeoLoad Web SaaS |", "|---|---|---|---|---|", rows, "",
                     "Schema is the `schemaVersion` of the file. Without `schemaVersion`, a file is read as 3.0. The 3.0 schema is organised differently and is not compared here.", "",
                     "## Pages", "", nav, "",
                     "## See also", "",
                     "- [Naming rules, element pages written by hand](%s/neoload-project/doc/v3/README.md)" % MODELS,
                     "- [DSL changelog](%s/CHANGELOG.md) and [features the DSL cannot express yet](%s/FEATURE-COVERAGE.md)" % (MODELS, MODELS),
                     "- [As-code YAML format](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/write_as_code_yaml.htm) in the NeoLoad Web documentation", ""]
            head += ["## Root keys", ""]
            body = [l.replace("## `", "### `", 1) if l.startswith("## `") else l for l in body]
        else:
            head += [lead, ""]
        with open(os.path.join(OUT, slug + ".md"), "w") as f:
            f.write("\n".join(head + body).rstrip() + "\n")
    if "--report-missing" in sys.argv:
        missing = sorted(set(render_all.missing))
        print("Fields without description in schema %s: %d" % (latest, len(missing)))
        for k in missing:
            print("  " + k.split(":", 1)[1] + "  (page " + k.split(":", 1)[0] + ")")
    print("schema %s documented, %d keys, %s, %d pages in %s" % (latest, len(new_keys), "%d new since %s" % (added, previous) if old_keys is not None else "no badge (%s not comparable)" % previous, len(content), os.path.relpath(OUT, ROOT)))


if __name__ == "__main__":
    main()
