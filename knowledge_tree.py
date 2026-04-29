"""
knowledge_tree.py – Parses the SCM PDF into a hierarchical node tree.
No vectors. Pure structural parsing + text storage.
"""
import re, json, fitz
from pathlib import Path

CACHE = Path("knowledge_tree_cache.json")
PDF   = Path("supply chain management.pdf")

# ── regex patterns ──────────────────────────────────────────────────────────
RE_UNIT   = re.compile(r'^Unit\s+(\d+)\s*$', re.I)
RE_SEC    = re.compile(r'^(\d+\.\d+)\s+(.+)$')
RE_SUBSEC = re.compile(r'^(\d+\.\d+\.\d+)\s+(.+)$')

def _clean(t: str) -> str:
    return re.sub(r'\s+', ' ', t).strip()

def build_tree(force: bool = False) -> dict:
    if not force and CACHE.exists():
        return json.loads(CACHE.read_text(encoding="utf-8"))

    doc = fitz.open(str(PDF))
    tree = {"title": "Supply Chain Management – Theory and Practice",
            "units": []}

    cur_unit = cur_sec = cur_subsec = None
    pending_unit_num = None   # we saw "Unit N", waiting for title on next line

    for page_num in range(len(doc)):
        raw_lines = doc[page_num].get_text().splitlines()
        lines = [_clean(l) for l in raw_lines if _clean(l)]

        for i, line in enumerate(lines):
            # ── skip header/footer noise ──────────────────────────────────
            if re.match(r'^(Supply Chain Management|i{1,4}v?|v?i{0,3}|[ivxlcdm]+\s*)$', line, re.I):
                continue
            if re.match(r'^\d{1,3}\s*$', line):
                continue

            # ── Unit heading (two-line: "Unit N" then title) ─────────────
            m = RE_UNIT.match(line)
            if m:
                pending_unit_num = int(m.group(1))
                continue

            if pending_unit_num is not None:
                # next non-empty line is the unit title
                unit_node = {
                    "id": f"unit_{pending_unit_num}",
                    "number": pending_unit_num,
                    "title": line,
                    "sections": [],
                    "content": ""
                }
                tree["units"].append(unit_node)
                cur_unit   = unit_node
                cur_sec    = None
                cur_subsec = None
                pending_unit_num = None
                continue

            # ── Sub-section  e.g. "1.1.1 Definition" ─────────────────────
            m = RE_SUBSEC.match(line)
            if m and cur_unit:
                subsec = {"id": m.group(1), "title": m.group(2), "content": ""}
                if cur_sec:
                    cur_sec.setdefault("subsections", []).append(subsec)
                else:
                    cur_unit.setdefault("misc_subsections", []).append(subsec)
                cur_subsec = subsec
                continue

            # ── Section  e.g. "1.2 Functions" ────────────────────────────
            m = RE_SEC.match(line)
            if m and cur_unit:
                sec = {"id": m.group(1), "title": m.group(2),
                       "subsections": [], "content": ""}
                cur_unit["sections"].append(sec)
                cur_sec    = sec
                cur_subsec = None
                continue

            # ── Body text ─────────────────────────────────────────────────
            if cur_subsec:
                cur_subsec["content"] += " " + line
            elif cur_sec:
                cur_sec["content"] += " " + line
            elif cur_unit:
                cur_unit["content"] += " " + line

    # trim whitespace
    def _trim(node):
        node["content"] = node["content"].strip()
        for s in node.get("sections", []):
            s["content"] = s["content"].strip()
            for ss in s.get("subsections", []):
                ss["content"] = ss["content"].strip()
    for u in tree["units"]:
        _trim(u)

    CACHE.write_text(
    json.dumps(tree, ensure_ascii=False, indent=2),
    encoding="utf-8"
)
    return tree

def get_all_nodes(tree: dict) -> list[dict]:
    """Flatten tree into a list of searchable nodes."""
    nodes = []
    for unit in tree["units"]:
        nodes.append({"id": unit["id"], "path": unit["title"],
                       "title": unit["title"], "content": unit["content"],
                       "level": "unit"})
        for sec in unit.get("sections", []):
            path = f"{unit['title']} > {sec['title']}"
            nodes.append({"id": sec["id"], "path": path,
                           "title": sec["title"], "content": sec["content"],
                           "level": "section"})
            for ss in sec.get("subsections", []):
                spath = f"{path} > {ss['title']}"
                nodes.append({"id": ss["id"], "path": spath,
                               "title": ss["title"], "content": ss["content"],
                               "level": "subsection"})
    return nodes

if __name__ == "__main__":
    t = build_tree(force=True)
    print(f"Units: {len(t['units'])}")
    for u in t["units"]:
        print(f"  [{u['id']}] {u['title']}  sections={len(u['sections'])}")
        for s in u["sections"][:3]:
            print(f"      [{s['id']}] {s['title']}  subsections={len(s.get('subsections',[]))}")
