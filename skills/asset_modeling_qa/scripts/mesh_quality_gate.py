#!/usr/bin/env python3
"""Zero-dependency OBJ geometry quality and anti-slop validator.

Checks sanity floors, spec contracts, dimensions, degenerate faces,
manifoldness, seating, islands, overlap, and topology cloning.
Exit codes: 0 clean, 1 one or more P0/P1 findings, 2 usage or parse error.
"""

import argparse
import json
import math
import os
import sys
from collections import Counter, defaultdict

CLASS_FLOORS = {
    "vehicle": {"min_verts": 400, "min_faces": 350, "min_groups": 8, "min_bytes": 18000},
    "major_equipment": {"min_verts": 300, "min_faces": 250, "min_groups": 6, "min_bytes": 12000},
    "structure": {"min_verts": 120, "min_faces": 120, "min_groups": 3, "min_bytes": 5120},
    "tool_case": {"min_verts": 100, "min_faces": 90, "min_groups": 3, "min_bytes": 4000},
    "hand_tool": {"min_verts": 48, "min_faces": 40, "min_groups": 2, "min_bytes": 1800},
}

LOD_SCALE = {
    0: 1.0,
    1: 0.7,
    2: 0.45,
    3: 0.25,
}


def vec_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def vec_cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def vec_len(a):
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def parse_obj(path):
    verts = []
    faces = []
    groups = []
    current_group = "default"
    bad_indices = 0
    non_finite_verts = 0

    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for raw_line in fh:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            tag = parts[0]
            if tag == "v" and len(parts) >= 4:
                try:
                    x, y, z = float(parts[1]), float(parts[2]), float(parts[3])
                    if not (math.isfinite(x) and math.isfinite(y) and math.isfinite(z)):
                        non_finite_verts += 1
                    verts.append((x, y, z))
                except ValueError:
                    non_finite_verts += 1
            elif tag in ("g", "o") and len(parts) >= 2:
                current_group = "_".join(parts[1:])
                groups.append(current_group)
            elif tag == "f" and len(parts) >= 4:
                idxs = []
                valid = True
                for token in parts[1:]:
                    v_str = token.split("/")[0]
                    try:
                        raw_idx = int(v_str)
                    except ValueError:
                        valid = False
                        break
                    if raw_idx == 0:
                        valid = False
                        break
                    idx = raw_idx - 1 if raw_idx > 0 else len(verts) + raw_idx
                    if idx < 0 or idx >= len(verts):
                        valid = False
                        break
                    idxs.append(idx)
                if valid and len(idxs) >= 3:
                    faces.append((current_group, idxs))
                else:
                    bad_indices += 1

    unique_groups = sorted(set(f[0] for f in faces)) if faces else sorted(set(groups))
    return {
        "verts": verts,
        "faces": faces,
        "groups": unique_groups,
        "bad_indices": bad_indices,
        "non_finite_verts": non_finite_verts,
        "bytes": os.path.getsize(path),
    }


def compute_bbox(verts):
    if not verts:
        return None
    xs = [v[0] for v in verts]
    ys = [v[1] for v in verts]
    zs = [v[2] for v in verts]
    min_pt = (min(xs), min(ys), min(zs))
    max_pt = (max(xs), max(ys), max(zs))
    dims = (max_pt[0] - min_pt[0], max_pt[1] - min_pt[1], max_pt[2] - min_pt[2])
    return {"min": min_pt, "max": max_pt, "dims": dims}


def check_faces_and_edges(verts, faces):
    zero_area = 0
    edge_counts = Counter()
    directed_edges = Counter()

    for _, idxs in faces:
        if len(set(idxs)) < 3:
            zero_area += 1
            continue
        p0 = verts[idxs[0]]
        area_sum = 0.0
        for i in range(1, len(idxs) - 1):
            p1 = verts[idxs[i]]
            p2 = verts[idxs[i + 1]]
            cross = vec_cross(vec_sub(p1, p0), vec_sub(p2, p0))
            area_sum += 0.5 * vec_len(cross)
        if area_sum <= 1e-10:
            zero_area += 1
        n = len(idxs)
        for i in range(n):
            a = idxs[i]
            b = idxs[(i + 1) % n]
            edge_counts[(min(a, b), max(a, b))] += 1
            directed_edges[(a, b)] += 1

    open_edges = sum(1 for c in edge_counts.values() if c == 1)
    non_manifold_edges = sum(1 for c in edge_counts.values() if c > 2)
    winding_conflicts = sum(1 for c in directed_edges.values() if c > 1)
    total_edges = len(edge_counts)
    return {
        "zero_area_faces": zero_area,
        "total_edges": total_edges,
        "open_edges": open_edges,
        "non_manifold_edges": non_manifold_edges,
        "winding_conflicts": winding_conflicts,
    }


def connected_components_info(verts, faces):
    n = len(verts)
    if n == 0:
        return {"component_count": 0, "used_verts": 0, "orphan_verts": 0, "components": []}

    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    used = set()
    for _, idxs in faces:
        for idx in idxs:
            used.add(idx)
        first = idxs[0]
        for other in idxs[1:]:
            union(first, other)

    orphan_verts = n - len(used)
    comp_map = defaultdict(list)
    for idx in used:
        comp_map[find(idx)].append(idx)

    comp_list = []
    for _, v_idxs in comp_map.items():
        pts = [verts[i] for i in v_idxs]
        bb = compute_bbox(pts)
        comp_list.append({
            "vert_count": len(v_idxs),
            "y_min": round(bb["min"][1], 4),
            "dims": [round(d, 4) for d in bb["dims"]],
        })
    comp_list.sort(key=lambda c: c["vert_count"], reverse=True)
    return {
        "component_count": len(comp_list),
        "used_verts": len(used),
        "orphan_verts": orphan_verts,
        "components": comp_list,
    }


def topology_fingerprint(parsed, bbox):
    v = len(parsed["verts"])
    f = len(parsed["faces"])
    g = len(parsed["groups"])
    if bbox is None:
        return f"{v}:{f}:{g}:0:0"
    dims = sorted(bbox["dims"], reverse=True)
    max_d = dims[0] if dims[0] > 1e-9 else 1.0
    r1 = round(dims[1] / max_d, 1)
    r2 = round(dims[2] / max_d, 1)
    return f"{v}:{f}:{g}:{r1}:{r2}"


def add_finding(findings, severity, code, message):
    findings.append({"severity": severity, "code": code, "message": message})


def evaluate_obj(path, asset_class, lod, spec, ground_tol):
    parsed = parse_obj(path)
    verts = parsed["verts"]
    faces = parsed["faces"]
    groups = parsed["groups"]
    bbox = compute_bbox(verts)
    edge_stats = check_faces_and_edges(verts, faces)
    comp_stats = connected_components_info(verts, faces)
    fp = topology_fingerprint(parsed, bbox)

    findings = []
    v_count = len(verts)
    used_v_count = comp_stats["used_verts"]
    f_count = len(faces)
    g_count = len(groups)
    byte_count = parsed["bytes"]

    if parsed["non_finite_verts"] > 0:
        add_finding(findings, "P0", "GEOM-NONFINITE-001", f"{parsed['non_finite_verts']} non-finite or unparseable vertex lines.")
    if parsed["bad_indices"] > 0:
        add_finding(findings, "P0", "GEOM-INDEX-001", f"{parsed['bad_indices']} faces contain invalid or out-of-range vertex indices.")
    if v_count == 0 or f_count == 0:
        add_finding(findings, "P0", "GEOM-EMPTY-001", "Mesh has zero valid vertices or zero valid faces.")

    if used_v_count <= 8 and f_count <= 12:
        add_finding(findings, "P0", "DETAIL-CUBE-001", f"Box-primitive stub detected ({used_v_count} used verts, {f_count}f, {g_count}g).")

    if asset_class in CLASS_FLOORS:
        floor = CLASS_FLOORS[asset_class]
        scale = LOD_SCALE.get(lod, 1.0)
        req_v = int(math.ceil(floor["min_verts"] * scale))
        req_f = int(math.ceil(floor["min_faces"] * scale))
        req_g = max(1, int(math.ceil(floor["min_groups"] * (1.0 if lod == 0 else max(0.5, scale)))))
        req_b = int(math.ceil(floor["min_bytes"] * scale))
        if v_count < req_v or f_count < req_f or g_count < req_g or byte_count < req_b:
            add_finding(
                findings,
                "P1",
                "DETAIL-FLOOR-001",
                f"Below {asset_class} LOD{lod} sanity floor (owner determination): got {v_count}v/{f_count}f/{g_count}g/{byte_count}B, need >= {req_v}v/{req_f}f/{req_g}g/{req_b}B.",
            )

    if edge_stats["zero_area_faces"] > 0:
        add_finding(findings, "P1", "GEOM-DEGEN-001", f"{edge_stats['zero_area_faces']} degenerate or zero-area faces detected.")

    if edge_stats["non_manifold_edges"] > 0:
        add_finding(findings, "P1", "GEOM-MANIFOLD-001", f"{edge_stats['non_manifold_edges']} non-manifold edges (>2 adjacent faces) detected.")

    if edge_stats["winding_conflicts"] > 0:
        add_finding(findings, "P2", "GEOM-WINDING-001", f"{edge_stats['winding_conflicts']} duplicate directed edges suggest inconsistent face winding.")

    if comp_stats["orphan_verts"] > 0:
        add_finding(findings, "P0", "GEOM-ORPHAN-001", f"{comp_stats['orphan_verts']} stray orphan vertices not referenced by any face.")

    if comp_stats["component_count"] > 1:
        floating_islands = [
            c for c in comp_stats["components"][1:]
            if c["vert_count"] <= 16 and c["y_min"] > ground_tol
        ]
        if floating_islands:
            add_finding(
                findings,
                "P1",
                "GEOM-FLOATER-001",
                f"{len(floating_islands)} elevated disconnected island(s) detected (<=16 vertices, y_min > {ground_tol:.4f} m); inspect for floating geometry.",
            )

    if bbox is not None:
        ground_required = True
        if spec and "grounding" in spec:
            ground_required = bool(spec["grounding"].get("must_seat_at_ground", True))
            ground_tol = float(spec["grounding"].get("tolerance_m", ground_tol))
        if ground_required:
            y_min = bbox["min"][1]
            if abs(y_min) > ground_tol:
                add_finding(
                    findings,
                    "P1",
                    "PLACE-GROUND-001",
                    f"Mesh y_min is {y_min:.4f} m, exceeding ground-plane tolerance +/-{ground_tol:.4f} m.",
                )

        # Sibling AABB overlap and oversized-envelope checks (per-group boxes).
        if len(groups) > 1:
            gverts = {}
            for gname, idxs in faces:
                gverts.setdefault(gname, set()).update(idxs)
            gbox = {}
            for gname, idxs in gverts.items():
                pts = [verts[i - 1] for i in idxs if 1 <= i <= len(verts)]
                if pts:
                    gbox[gname] = compute_bbox(pts)

            def bvol(b):
                d = b["dims"]
                return max(d[0], 0.0) * max(d[1], 0.0) * max(d[2], 0.0)

            total_vol = bvol(bbox) or 1e-9
            names = sorted(gbox)
            for i in range(len(names)):
                bi = gbox[names[i]]
                vi = bvol(bi)
                face_share = len([1 for g, _ in faces if g == names[i]]) / max(len(faces), 1)
                if vi / total_vol > 0.6 and face_share < 0.05:
                    add_finding(
                        findings,
                        "P1",
                        "GEOM-ENVELOPE-001",
                        f"Group {names[i]} spans {vi/total_vol*100:.0f}% of the asset bounding volume with {face_share*100:.0f}% of faces; an oversized proxy envelope swallowing neighbours.",
                    )
                for j in range(i + 1, len(names)):
                    bj = gbox[names[j]]
                    inter = 1.0
                    for ax in range(3):
                        lo = max(bi["min"][ax], bj["min"][ax])
                        hi = min(bi["max"][ax], bj["max"][ax])
                        inter *= max(hi - lo, 0.0)
                    smaller = min(vi, bvol(bj))
                    if smaller > 0 and inter / smaller > 0.02:
                        add_finding(
                            findings,
                            "P2",
                            "GEOM-OVERLAP-001",
                            f"Sibling groups {names[i]} and {names[j]} bounding boxes overlap by {inter/smaller*100:.0f}% of the smaller group's volume; confirm the interpenetration is a real joint, not a proxy envelope.",
                        )

        if spec and "dimensions_m" in spec:
            dim_spec = spec["dimensions_m"]
            tol_pct = float(dim_spec.get("tolerance_pct", 1.0)) / 100.0
            tol_abs = float(dim_spec.get("tolerance_abs_m", 0.005))
            axis_map = [("x", 0), ("y", 1), ("z", 2)]
            for key, idx in axis_map:
                if key in dim_spec:
                    expected = float(dim_spec[key])
                    actual = bbox["dims"][idx]
                    if expected > 0:
                        abs_err = abs(actual - expected)
                        eff_tol = max(tol_abs, tol_pct * expected)
                        if abs_err > eff_tol:
                            add_finding(
                                findings,
                                "P1",
                                "SCALE-DIM-001",
                                f"Axis {key.upper()} span {actual:.3f} m deviates {abs_err*1000:.0f} mm from spec {expected:.3f} m (effective tolerance {eff_tol*1000:.0f} mm = max({tol_abs*1000:.0f} mm, {tol_pct*100:.1f}%)).",
                            )

        if spec and "required_subassemblies" in spec:
            req_names = [s.get("group_id") for s in spec["required_subassemblies"] if s.get("group_id")]
            missing = [name for name in req_names if name not in groups]
            if missing:
                add_finding(
                    findings,
                    "P1",
                    "ASSY-MISSING-001",
                    f"Missing required sub-assembly group(s): {', '.join(missing)}.",
                )

    p0 = sum(1 for item in findings if item["severity"] == "P0")
    p1 = sum(1 for item in findings if item["severity"] == "P1")
    p2 = sum(1 for item in findings if item["severity"] == "P2")
    status = "blocked" if p0 > 0 else ("fail" if p1 > 0 else "pass")

    return {
        "file": os.path.basename(path),
        "path": path,
        "status": status,
        "metrics": {
            "verts": v_count,
            "used_verts": used_v_count,
            "faces": f_count,
            "groups": g_count,
            "bytes": byte_count,
            "avg_faces_per_group": round(f_count / g_count, 2) if g_count else 0.0,
            "bbox_min": [round(x, 4) for x in bbox["min"]] if bbox else None,
            "bbox_max": [round(x, 4) for x in bbox["max"]] if bbox else None,
            "bbox_dims": [round(x, 4) for x in bbox["dims"]] if bbox else None,
            "topology_fingerprint": fp,
            **edge_stats,
            "component_count": comp_stats["component_count"],
            "orphan_verts": comp_stats["orphan_verts"],
        },
        "counts": {"P0": p0, "P1": p1, "P2": p2},
        "findings": findings,
    }


def collect_obj_files(targets):
    files = []
    for target in targets:
        if os.path.isfile(target) and target.lower().endswith(".obj"):
            files.append(target)
        elif os.path.isdir(target):
            for root, _, names in os.walk(target):
                for name in sorted(names):
                    if name.lower().endswith(".obj"):
                        files.append(os.path.join(root, name))
        else:
            raise FileNotFoundError(f"Target not found or not an .obj/directory: {target}")
    return sorted(set(files))


def main():
    parser = argparse.ArgumentParser(description="Validate .obj mesh geometry and anti-slop floors.")
    parser.add_argument("targets", nargs="+", help="One or more .obj files or directories containing .obj files.")
    parser.add_argument("--spec", help="Optional JSON asset spec contract file.")
    parser.add_argument("--class", dest="asset_class", choices=sorted(CLASS_FLOORS.keys()), help="Optional asset class floor.")
    parser.add_argument("--lod", type=int, default=0, choices=sorted(LOD_SCALE.keys()), help="LOD level 0..3 (default 0).")
    parser.add_argument("--ground-tol", type=float, default=0.02, help="Ground-plane y_min tolerance in meters (default 0.02).")
    parser.add_argument("--json-out", help="Optional path to write full JSON report.")
    args = parser.parse_args()

    spec = None
    if args.spec:
        try:
            with open(args.spec, "r", encoding="utf-8") as fh:
                spec = json.load(fh)
        except Exception as exc:
            print(f"ERROR: Could not read spec JSON: {exc}", file=sys.stderr)
            return 2

    asset_class = args.asset_class or (spec.get("asset_class") if spec else None)

    try:
        obj_files = collect_obj_files(args.targets)
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if not obj_files:
        print("ERROR: No .obj files found in specified targets.", file=sys.stderr)
        return 2

    results = []
    fp_clusters = defaultdict(list)
    for obj_path in obj_files:
        res = evaluate_obj(obj_path, asset_class, args.lod, spec, args.ground_tol)
        results.append(res)
        fp_clusters[res["metrics"]["topology_fingerprint"]].append(res["file"])

    clone_clusters = []
    for fp, names in fp_clusters.items():
        if len(names) >= 3:
            clone_clusters.append({"fingerprint": fp, "count": len(names), "files": names})
            for res in results:
                if res["file"] in names:
                    add_finding(
                        res["findings"],
                        "P1",
                        "DETAIL-TPL-001",
                        f"Scale-invariant topology fingerprint {fp} shared by {len(names)} files (possible template cloning).",
                    )
                    res["counts"]["P1"] += 1
                    if res["status"] == "pass":
                        res["status"] = "fail"

    total_p0 = sum(r["counts"]["P0"] for r in results)
    total_p1 = sum(r["counts"]["P1"] for r in results)
    total_p2 = sum(r["counts"]["P2"] for r in results)
    overall_status = "blocked" if total_p0 > 0 else ("fail" if total_p1 > 0 else "pass")

    report = {
        "overall_status": overall_status,
        "files_scanned": len(results),
        "asset_class": asset_class,
        "lod": args.lod,
        "totals": {"P0": total_p0, "P1": total_p1, "P2": total_p2},
        "clone_clusters": clone_clusters,
        "assets": results,
    }

    if args.json_out:
        out_dir = os.path.dirname(os.path.abspath(args.json_out))
        os.makedirs(out_dir, exist_ok=True)
        with open(args.json_out, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)

    print(f"STATUS={overall_status} FILES={len(results)} P0={total_p0} P1={total_p1} P2={total_p2}")
    for res in results:
        m = res["metrics"]
        print(f"  {res['file']}: {res['status']} ({m['verts']}v/{m['faces']}f/{m['groups']}g/{m['bytes']}B)")
        for item in res["findings"]:
            print(f"    [{item['severity']}] {item['code']}: {item['message']}")

    return 0 if (total_p0 == 0 and total_p1 == 0) else 1


if __name__ == "__main__":
    sys.exit(main())
