#!/usr/bin/env python3
"""Repair the PowerPoint strictness class in a built PPTX package.
Run with no arguments for usage. The cure catalogue and the
argv contract this script parses through live in workflows.md,
in the PPTX workflow's repair bullet.
"""

import importlib.util as _importlib_util
import os
import re
import sys
import zipfile

# The unified argv contract home (pipeline/platform/argv.py),
# loaded by location under a private name: the tree's standing
# seam for platform modules (the stdlib owns the bare `platform`).
_argv_spec = _importlib_util.spec_from_file_location(
    "pipeline_platform_argv",
    os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 "..", "..", "pipeline", "platform", "argv.py"))
platform_argv = _importlib_util.module_from_spec(_argv_spec)
_argv_spec.loader.exec_module(platform_argv)

# The declared surface, parsed by the unified argv module:
# both value forms are one flag, unknown flags and surplus
# positionals refuse at exit 2, help generated from this.
DECLARATION = {
    "name": "repair_pptx",
    "summary": "repair the PowerPoint strictness class "
               "in a built PPTX package",
    "flags": {
        "check": {"help": "report what would change and "
                          "write nothing"},
        "output": {"takes_value": True, "short": "o",
                   "help": "output path (default: repair "
                           "in place)"},
    },
    "positionals": [
        {"name": "deck", "required": True,
         "help": "the PPTX package to repair"},
    ],
    "verdict_codes": {"check-findings": 1},
}

CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
REL_TYPE_THEME = "/theme"
MEDIA_PREFIX = "ppt/media/"
THUMBNAIL = "docProps/thumbnail.jpeg"


def is_master(part):
    base = part.rsplit("/", 1)[-1]
    return base.endswith("Master.xml") or base in (
        "slideMaster.xml", "notesMaster.xml", "handoutMaster.xml")


def master_parts(names):
    return sorted(n for n in names
                  if "/masters/" in n or n.startswith("ppt/slideMasters/")
                  or n.startswith("ppt/notesMasters/")
                  or n.startswith("ppt/handoutMasters/")
                  or is_master(n) and n.startswith("ppt/"))


def rels_name(part):
    head, _, tail = part.rpartition("/")
    return "%s/_rels/%s.rels" % (head, tail) if head else "_rels/%s.rels" % tail


def resolve(base_part, target):
    if target.startswith("/"):
        return target[1:]
    head = base_part.rpartition("/")[0]
    out = []
    for seg in (head + "/" + target).split("/"):
        if seg in ("", "."):
            continue
        if seg == "..":
            if out:
                out.pop()
        else:
            out.append(seg)
    return "/".join(out)


def theme_target(part, data):
    text = data.decode("utf-8", "replace")
    for m in re.finditer(r"<Relationship\b[^>]*>", text):
        tag = m.group(0)
        if REL_TYPE_THEME in tag:
            t = re.search(r'Target="([^"]+)"', tag)
            if t:
                return t.group(1), resolve(part, t.group(1))
    return None, None


def cure_theme_sharing(parts, report):
    masters = [n for n in master_parts(list(parts))
               if n in parts]
    masters.sort(key=lambda n: (0 if "slideMaster" in n else 1, n))
    seen = {}
    for master in masters:
        rp = rels_name(master)
        if rp not in parts:
            continue
        raw_target, resolved = theme_target(master, parts[rp])
        if resolved is None:
            continue
        if resolved not in seen:
            seen[resolved] = master
            continue
        idx = 2
        existing = set(parts)
        while "ppt/theme/theme%d.xml" % idx in existing:
            idx += 1
        clone = "ppt/theme/theme%d.xml" % idx
        parts[clone] = parts[resolved]
        text = parts[rp].decode("utf-8", "replace")
        head = master.rpartition("/")[0]
        rel_target = clone[len(head) + 1:] if clone.startswith(head + "/") \
            else "../theme/theme%d.xml" % idx
        text = text.replace('Target="%s"' % raw_target,
                            'Target="%s"' % rel_target, 1)
        parts[rp] = text.encode("utf-8")
        ct = parts["[Content_Types].xml"].decode("utf-8", "replace")
        add = ('<Override PartName="/%s" ContentType='
               '"application/vnd.openxmlformats-officedocument.theme+xml"/>'
               % clone)
        if add not in ct:
            ct = ct.replace("</Types>", add + "</Types>")
            parts["[Content_Types].xml"] = ct.encode("utf-8")
        seen[clone] = master
        report.append("theme sharing: %s cloned to %s for %s"
                      % (resolved, clone, master))


def cure_dangling_overrides(parts, report):
    ct = parts["[Content_Types].xml"].decode("utf-8", "replace")
    names = set(parts)

    def drop(m):
        part = m.group(1).lstrip("/")
        if part not in names:
            report.append("dangling override dropped: %s" % m.group(1))
            return ""
        return m.group(0)

    ct2 = re.sub(r'<Override PartName="([^"]+)"[^>]*/>', drop, ct)
    if ct2 != ct:
        parts["[Content_Types].xml"] = ct2.encode("utf-8")


def cure_unused_defaults(parts, report):
    ct = parts["[Content_Types].xml"].decode("utf-8", "replace")
    used = set()
    for name in parts:
        if "." in name.rsplit("/", 1)[-1]:
            used.add(name.rsplit(".", 1)[-1].lower())

    def drop(m):
        if m.group(1).lower() not in used:
            report.append("unused content-type default dropped: %s"
                          % m.group(1))
            return ""
        return m.group(0)

    ct2 = re.sub(r'<Default Extension="([^"]+)"[^>]*/>', drop, ct)
    if ct2 != ct:
        parts["[Content_Types].xml"] = ct2.encode("utf-8")


def cure_master_order(parts, report):
    name = "ppt/presentation.xml"
    if name not in parts:
        return
    text = parts[name].decode("utf-8", "replace")
    blocks = {}
    for tag in ("notesMasterIdLst", "handoutMasterIdLst"):
        m = re.search(r"<p:%s>.*?</p:%s>" % (tag, tag), text, re.S)
        if m:
            blocks[tag] = m.group(0)
            text = text.replace(m.group(0), "", 1)
    if not blocks:
        return
    anchor = re.search(r"(<p:sldMasterIdLst>.*?</p:sldMasterIdLst>)",
                       text, re.S)
    if not anchor:
        return
    insert = "".join(blocks[t] for t in
                     ("notesMasterIdLst", "handoutMasterIdLst")
                     if t in blocks)
    new = text[:anchor.end(1)] + insert + text[anchor.end(1):]
    if new != parts[name].decode("utf-8", "replace"):
        parts[name] = new.encode("utf-8")
        report.append("master list order: notes/handout lists hoisted "
                      "before the slide id list")


PPR_RE = re.compile(r"<a:pPr(?:\s[^>]*)?/>|<a:pPr(?:\s[^>]*)?>.*?</a:pPr>",
                    re.S)
PARA_RE = re.compile(r"<a:p>.*?</a:p>", re.S)


def cure_repeated_ppr(parts, report):
    for name in list(parts):
        if not name.endswith(".xml"):
            continue
        text = parts[name].decode("utf-8", "replace")
        if "<a:pPr" not in text:
            continue
        dropped = [0]

        def fix(m):
            para = m.group(0)
            found = list(PPR_RE.finditer(para))
            if len(found) <= 1:
                return para
            out, last = [], 0
            for i, f in enumerate(found):
                if i == 0:
                    continue
                out.append(para[last:f.start()])
                last = f.end()
                dropped[0] += 1
            out.append(para[last:])
            return "".join(out)

        new = PARA_RE.sub(fix, text)
        if dropped[0]:
            parts[name] = new.encode("utf-8")
            report.append("repeated pPr dropped: %d in %s"
                          % (dropped[0], name))


CNVPR_RE = re.compile(r'(<[^>]*?cNvPr[^>]*? id=")(\d+)(")')


def cure_duplicate_ids(parts, report):
    for name in list(parts):
        if not name.endswith(".xml"):
            continue
        text = parts[name].decode("utf-8", "replace")
        ids = [int(m.group(2)) for m in CNVPR_RE.finditer(text)]
        if len(ids) == len(set(ids)):
            continue
        seen = set()
        nxt = [max(ids) + 1 if ids else 1]
        count = [0]

        def renum(m):
            val = int(m.group(2))
            if val in seen:
                count[0] += 1
                fresh = nxt[0]
                nxt[0] += 1
                seen.add(fresh)
                return m.group(1) + str(fresh) + m.group(3)
            seen.add(val)
            return m.group(0)

        parts[name] = CNVPR_RE.sub(renum, text).encode("utf-8")
        report.append("duplicate shape ids renumbered: %d in %s"
                      % (count[0], name))


def read_package(path):
    parts = {}
    order = []
    with zipfile.ZipFile(path) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            parts[info.filename] = z.read(info.filename)
            order.append(info.filename)
    return parts, order


def write_package(path, parts, order):
    names = [n for n in order if n in parts]
    names += [n for n in parts if n not in names]
    first = [n for n in ("[Content_Types].xml", "_rels/.rels") if n in parts]
    rest = [n for n in names if n not in first]
    with zipfile.ZipFile(path, "w") as z:
        for name in first + rest:
            stored = name.startswith(MEDIA_PREFIX) or name == THUMBNAIL
            z.writestr(name, parts[name],
                       compress_type=zipfile.ZIP_STORED if stored
                       else zipfile.ZIP_DEFLATED)


def main(argv):
    try:
        parsed = platform_argv.parse(DECLARATION, list(argv[1:]))
    except platform_argv.UsageError as exc:
        print(f"repair_pptx: {exc}", file=sys.stderr)
        print(platform_argv.help_text(DECLARATION),
              file=sys.stderr, end="")
        return platform_argv.USAGE_EXIT
    if "help" in parsed:
        print(parsed["help"], end="")
        return 0
    check = parsed["flags"]["check"]
    out = parsed["flags"]["output"]
    path = parsed["positionals"]["deck"]
    parts, order = read_package(path)
    report = []
    cure_theme_sharing(parts, report)
    cure_dangling_overrides(parts, report)
    cure_master_order(parts, report)
    cure_repeated_ppr(parts, report)
    cure_duplicate_ids(parts, report)
    cure_unused_defaults(parts, report)
    if not report:
        print("clean: no repair-class defects found")
        return 0
    for line in report:
        print(line)
    if check:
        print("--check: nothing written")
        return 1
    write_package(out or path, parts, order)
    print("written: %s" % (out or path))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
