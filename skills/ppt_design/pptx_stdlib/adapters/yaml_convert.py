"""YAML -> JSON conversion adapter. Dependency: PyYAML.
Converts a YAML deck source into the JSON spec the core consumes; layout and theme are inputs, never assumptions (conversion-config keys: the convert verb's --help).
Source-vocabulary field names are normalised here ("signal" -> "level_panel"; exhibit "pictograms" -> "symbol_grid"; theme "signal_levels" -> "level_panels") so the core sees only the general schema.
Comments are carried, never dropped: leading a mapping -> its _about; leading or trailing a field -> the parent mapping's _field_notes[field]; leading a sequence item -> the item's _about, or the sequence field's notes when the item is a scalar; the spec is emitted in specform's wrapped form and conversion raises unless comments_in == comments_carried. Without PyYAML the adapter raises AdapterUnavailable; previously converted JSON still builds.
"""

import json
import re
import shutil
import zipfile
from pathlib import Path

from ..core import specform

DEPENDENCY = {
    "name": "PyYAML (pip: pyyaml)",
    "provides": "one-time YAML deck/theme -> JSON spec conversion",
    "degrades": "no conversion; existing JSON specs still build",
}


class AdapterUnavailable(RuntimeError):
    pass


class CommentAttributionError(RuntimeError):
    """A source comment could not be attributed to a spec position."""


class CommentAccountingError(RuntimeError):
    """Comments counted in the sources != comments carried in the spec."""


def _load_yaml():
    try:
        import yaml
    except ImportError as exc:
        raise AdapterUnavailable(
            "yaml_convert: PyYAML not installed; cannot convert YAML deck "
            "sources. Install pyyaml or supply the deck spec as JSON.") from exc
    return yaml


def _resolve_refs(obj, labels):
    if isinstance(obj, str):
        return re.sub(r"\{(\w+)\}", lambda m: labels.get(m.group(1), m.group(0)), obj)
    if isinstance(obj, list):
        return [_resolve_refs(v, labels) for v in obj]
    if isinstance(obj, dict):
        return {k: (v if k in specform.RESERVED_FIELDS
                    else _resolve_refs(v, labels))
                for k, v in obj.items()}
    return obj


def _comment_index(line):
    """Index of the # starting a comment on this line, or None.
    A # starts a comment at a word boundary (line start or after whitespace) outside single/double quotes.
    """
    in_s = in_d = False
    i = 0
    while i < len(line):
        ch = line[i]
        if in_s:
            if ch == "'":
                if line[i + 1:i + 2] == "'":
                    i += 1
                else:
                    in_s = False
        elif in_d:
            if ch == "\\":
                i += 1
            elif ch == '"':
                in_d = False
        elif ch == "'":
            in_s = True
        elif ch == '"':
            in_d = True
        elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
            return i
        i += 1
    return None


def _comment_text(raw):
    text = raw[1:]
    if text.startswith(" "):
        text = text[1:]
    return text.rstrip()


_BLOCK_OPEN = re.compile(r"[:\-]\s*[|>](?:[+-]?\d*|\d*[+-]?)\s*$")


def _opens_block_scalar(line):
    idx = _comment_index(line)
    code = line if idx is None else line[:idx]
    return bool(_BLOCK_OPEN.search(code.rstrip()))


def _scan_comments(text):
    """Scan raw YAML text for comments: [(line, kind, text)].
    kind is "full" (the line is only a comment) or "trailing" (after content on its line). Lines inside a literal or folded block scalar are content, never comments: the scan tracks block scalars by header indentation and skips them.
    """
    comments = []
    block_indent = None
    for lineno, raw in enumerate(text.splitlines()):
        indent = len(raw) - len(raw.lstrip(" "))
        if block_indent is not None:
            if not raw.strip() or indent > block_indent:
                continue
            block_indent = None
        idx = _comment_index(raw)
        if idx is not None:
            kind = "full" if not raw[:idx].strip() else "trailing"
            comments.append((lineno, kind, _comment_text(raw[idx:])))
        if _opens_block_scalar(raw):
            block_indent = indent
    return comments


def _events(root_node, yaml):
    """Structural events from a composed YAML tree.
    Key events: (line, mapping path, key, is_first, open_line), open_line being the line that opened the mapping (parent key's line, item's line, -1 at the root). Item events: (line, sequence path, index, item node, owner), owner being the (mapping path, field) the sequence hangs from, through nesting.
    """
    key_events, item_events = [], []

    def walk(node, path, open_line, owner):
        if isinstance(node, yaml.MappingNode):
            for i, (k, v) in enumerate(node.value):
                key_events.append(
                    (k.start_mark.line, path, k.value, i == 0, open_line))
                child_owner = (path, k.value) \
                    if isinstance(v, yaml.SequenceNode) else owner
                walk(v, path + (k.value,), k.start_mark.line, child_owner)
        elif isinstance(node, yaml.SequenceNode):
            for j, item in enumerate(node.value):
                item_events.append(
                    (item.start_mark.line, path, j, item, owner))
                walk(item, path + (j,), item.start_mark.line, owner)

    if root_node is not None:
        walk(root_node, (), -1, None)
    combined = [(e[0], 1, "key", e) for e in key_events] \
        + [(e[0], 0, "item", e) for e in item_events]
    combined.sort(key=lambda e: (e[0], e[1]))
    return key_events, item_events, combined


def _attribute(root_node, comments, yaml):
    """Attribute each comment to a mapping position in the tree.
    Returns (abouts, notes): abouts maps a mapping path to its comment lines; notes maps a mapping path to {field: [lines]}.
    """
    key_events, item_events, combined = _events(root_node, yaml)
    key_by_line, item_by_line = {}, {}
    for ev in key_events:
        key_by_line.setdefault(ev[0], ev)
    for ev in item_events:
        item_by_line.setdefault(ev[0], ev)
    abouts, notes = {}, {}

    def add_note(path, field, text):
        notes.setdefault(path, {}).setdefault(field, []).append(text)

    def item_target(ev, text):
        _, seq_path, index, node, owner = ev
        if isinstance(node, yaml.MappingNode):
            abouts.setdefault(seq_path + (index,), []).append(text)
        elif owner is not None:
            add_note(owner[0], owner[1], text)
        else:
            raise CommentAttributionError(
                "yaml_convert: comment at line %d leads a sequence item "
                "with no parent mapping to carry it" % (ev[0] + 1))

    for line, kind, text in comments:
        if kind == "trailing":
            if line in key_by_line:
                ev = key_by_line[line]
                add_note(ev[1], ev[2], text)
            elif line in item_by_line:
                item_target(item_by_line[line], text)
            else:
                prev = [ev for ev in key_events if ev[0] < line]
                if prev:
                    ev = max(prev, key=lambda e: e[0])
                    add_note(ev[1], ev[2], text)
                else:
                    abouts.setdefault((), []).append(text)
            continue
        nxt = next((e for e in combined if e[0] > line), None)
        if nxt is None:
            abouts.setdefault((), []).append(text)
        elif nxt[2] == "item":
            item_target(nxt[3], text)
        else:
            ev = nxt[3]
            if ev[3] and line > ev[4]:
                abouts.setdefault(ev[1], []).append(text)
            else:
                add_note(ev[1], ev[2], text)
    return abouts, notes


def _resolve_target(structure, path):
    node = structure
    for step in path:
        try:
            node = node[step]
        except (KeyError, IndexError, TypeError) as exc:
            raise CommentAttributionError(
                "yaml_convert: comment target %r not present in the "
                "loaded structure" % (path,)) from exc
    if not isinstance(node, dict):
        raise CommentAttributionError(
            "yaml_convert: comment target %r is not a mapping" % (path,))
    return node


def _inject_comments(structure, root_node, comments, yaml,
                     root_is_carrier=False):
    """Write attributed comments into the loaded structure.
    Attributions aimed at the document root (path ()) are returned as a {_about/_field_notes} dict for the caller to place on the root's carrier in the emitted spec; with root_is_carrier (the theme) they are written into the structure itself.
    """
    abouts, notes = _attribute(root_node, comments, yaml)
    deferred = {}
    for path, texts in abouts.items():
        if path or root_is_carrier:
            _resolve_target(structure, path)["_about"] = "\n".join(texts)
        else:
            deferred["_about"] = "\n".join(texts)
    for path, fields in notes.items():
        joined = {f: "\n".join(ts) for f, ts in fields.items()}
        if path or root_is_carrier:
            _resolve_target(structure, path)["_field_notes"] = joined
        else:
            deferred["_field_notes"] = joined
    return deferred


def _rename_note(mapping, old, new):
    notes = mapping.get("_field_notes")
    if isinstance(notes, dict) and old in notes:
        notes[new] = notes.pop(old)


def _comments_carried(spec):
    total = 0
    stack = [spec]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            for key in ("_about", "_description"):
                if isinstance(node.get(key), str):
                    total += len(node[key].split("\n"))
            notes = node.get("_field_notes")
            if isinstance(notes, dict):
                total += sum(len(v.split("\n")) for v in notes.values()
                             if isinstance(v, str))
            stack.extend(node.values())
        elif isinstance(node, list):
            stack.extend(node)
    return total


def _viewbox(svg_path):
    m = re.search(rb'viewBox="([\d.\s-]+)"', Path(svg_path).read_bytes())
    if not m:
        return None
    parts = [float(x) for x in m.group(1).split()]
    return [parts[2], parts[3]]


def convert(deck_repo, out_dir, existing_pptx=None, config=None):
    yaml = _load_yaml()
    cfg = dict(config or {})
    if not cfg.get("theme_file"):
        raise AdapterUnavailable(
            "yaml_convert: no theme_file in the conversion config; the "
            "theme a deck builds in is a build input, not a default. "
            "Pass --theme <path-in-repo> or set theme_file in --config.")
    repo = Path(deck_repo)
    out = Path(out_dir)
    (out / "assets" / "diagrams").mkdir(parents=True, exist_ok=True)
    deck_text = (repo / cfg.get("deck_file", "content/deck.yaml")) \
        .read_text(encoding="utf-8")
    theme_text = (repo / cfg["theme_file"]).read_text(encoding="utf-8")
    deck_doc = yaml.safe_load(deck_text)
    theme = yaml.safe_load(theme_text)
    deck_comments = _scan_comments(deck_text)
    theme_comments = _scan_comments(theme_text)
    root_notes = _inject_comments(
        deck_doc, yaml.compose(deck_text), deck_comments, yaml)
    _inject_comments(theme, yaml.compose(theme_text), theme_comments, yaml,
                     root_is_carrier=True)
    # Source-schema normalisation (see module docstring).
    if "signal_levels" in theme:
        theme["level_panels"] = theme.pop("signal_levels")
        _rename_note(theme, "signal_levels", "level_panels")
    deck_meta = dict(deck_doc[cfg.get("deck_key", "deck")])
    deck_meta.update(cfg.get("deck_extra", {}))
    main = deck_doc[cfg.get("slides_key", "slides")]
    appendix = deck_doc.get(cfg.get("appendix_key", "appendix"), [])
    slides = []
    for part_name, group in (("main", main), ("appendix", appendix)):
        for slide in group:
            slide = dict(slide)
            slide.setdefault("part", part_name)
            slides.append(slide)
    labels = {s["id"]: s["label"] for s in slides}
    slides = _resolve_refs(slides, labels)
    pointer_template = cfg.get("pointer_template")
    for slide in slides:
        if "signal" in slide:
            slide["level_panel"] = slide.pop("signal")
            _rename_note(slide, "signal", "level_panel")
        if slide.get("pointers"):
            resolved = [labels.get(p, p) for p in slide["pointers"]]
            slide["pointers"] = resolved
            if pointer_template:
                slide["pointers_text"] = pointer_template.format(
                    labels=" · ".join(resolved))
        ex = slide.get("exhibit") or {}
        if ex.get("type") == "pictograms":
            ex["type"] = "symbol_grid"
    raster_report = {}
    try:
        from . import svg_raster
        raster_ok = svg_raster.available()
    except Exception:
        raster_ok = False
    diagrams_dir = cfg.get("diagrams_dir", "content/diagrams")
    for slide in slides:
        ex = slide.get("exhibit") or {}
        if ex.get("type") == "contents":
            for entry in ex.get("entries", []):
                entry["ref_label"] = labels.get(entry.get("ref_slide", ""), "")
        if ex.get("type") == "diagram":
            name = ex["diagram"]
            src = repo / diagrams_dir / ("%s.svg" % name)
            dst = out / "assets" / "diagrams" / ("%s.svg" % name)
            # Diagram SVGs are templates: {{token}} placeholders take the theme
            # colours (every declared colour role), and the root gets explicit
            # pixel dimensions at 2x viewBox so rasterizers honour the aspect.
            raw = src.read_text(encoding="utf-8")
            for tok, val in theme.get("colors", {}).items():
                if val and tok not in specform.RESERVED_FIELDS:
                    raw = raw.replace("{{%s}}" % tok, "#" + val)
            vb = _viewbox(src)
            if vb:
                ex["viewbox"] = vb
                raw = re.sub(r"<svg\b([^>]*)>",
                             lambda m: '<svg%s width="%d" height="%d">' % (
                                 re.sub(r'\s(?:width|height)="[^"]*"', "", m.group(1)),
                                 int(vb[0] * 2), int(vb[1] * 2)),
                             raw, count=1)
            dst.write_text(raw, encoding="utf-8")
            png = out / "assets" / "diagrams" / ("%s.png" % name)
            if raster_ok:
                from . import svg_raster
                try:
                    svg_raster.rasterize(dst, png)
                    raster_report[name] = "ffmpeg"
                    continue
                except Exception as exc:  # adapter failed loudly; degrade per rule
                    raster_report[name] = "failed: %s" % exc
            raster_report[name] = "no rasterizer; picture omitted" if not png.exists() \
                else "pre-rasterized PNG"
        if ex.get("type") == "symbol_grid":
            for item in ex.get("items", []):
                src = repo / item["image"]
                if src.exists():
                    shutil.copyfile(src, out / "assets" / src.name)
    spec = {"deck": deck_meta, "theme": theme, "slides": slides}
    if "_about" in root_notes:
        spec["_about"] = root_notes["_about"]
    if "_field_notes" in root_notes:
        spec["_field_notes"] = root_notes["_field_notes"]
    spec = specform.wrap(spec)
    comments_in = len(deck_comments) + len(theme_comments)
    comments_carried = _comments_carried(spec)
    if comments_in != comments_carried:
        raise CommentAccountingError(
            "yaml_convert: comment accounting mismatch: %d comment "
            "lines in the sources, %d carried into the spec"
            % (comments_in, comments_carried))
    spec_path = out / "deck.json"
    spec_path.write_text(json.dumps(spec, indent=1, ensure_ascii=False), encoding="utf-8")
    thumb = None
    if existing_pptx and Path(existing_pptx).exists():
        with zipfile.ZipFile(existing_pptx) as zf:
            if "docProps/thumbnail.jpeg" in zf.namelist():
                thumb = out / "thumbnail.jpeg"
                thumb.write_bytes(zf.read("docProps/thumbnail.jpeg"))
    return {"spec": str(spec_path), "slides": len(slides),
            "theme": cfg["theme_file"],
            "comments_in": comments_in, "comments_carried": comments_carried,
            "raster": raster_report, "thumbnail": str(thumb) if thumb else None}
