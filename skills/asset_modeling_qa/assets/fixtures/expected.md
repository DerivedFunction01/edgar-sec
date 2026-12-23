# Gate fixtures — expected verdicts

Broken fixtures the gate must convict; a gate change that lets either pass has broken the check it names.

- `cube-stub.obj` — a single 8-vertex, 6-face cube. Expected: P0 `DETAIL-CUBE-001`, verdict blocked, exit 1.
- `overlap-envelope.obj` — a real chassis group beside a two-plate harness envelope spanning the whole asset. Expected: P1 `GEOM-ENVELOPE-001` and P2 `GEOM-OVERLAP-001` (the envelope's top plate also correctly draws the floater finding), exit 1.

Run: `python3 scripts/mesh_quality_gate.py assets/fixtures/<fixture>` from the skill root.
