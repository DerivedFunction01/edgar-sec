# Format validation boundaries

Which instrument owns which check class. The governing fact: spec validity never equals visual quality, and no format's validator checks what an asset depicts.

| Check class | glTF / GLB | OBJ | Embedded mesh JSON |
|---|---|---|---|
| Container and schema conformance | The Khronos glTF Validator — it owns this entire class, against glTF 2.0 only | No official validator exists; the format is a convention, and this skill's gate owns what checking there is | No conformance validator exists; a JSON-schema check plus a loader smoke-load is the available floor, and loading is not validation |
| Internal references, accessor and binary sanity (bounds, NaN, ranges) | The validator | The gate (index bounds, degenerate faces including collinear zero-area, which repeated-index checks miss) | The gate, over the parsed arrays |
| Topology quality (non-manifold, winding, islands, floaters) | The gate — the validator does not check looks or topology quality | The gate | The gate |
| Scale, units, budgets, naming, viewer profiles | Nobody's validator: units are the contract's (OBJ carries no units at all), budgets are this skill's gate, and viewer-specific profiles are the viewer's own additional gate where one exists | The gate and the contract | The gate and the contract |
| Fidelity to the real object | The blind critic and the measurement protocol — no validator touches this class in any format | Same | Same |

Rules that follow:

- A glTF asset runs the Khronos validator for its class and the gate for the rest; citing a validator pass as geometry or fidelity evidence is a category error the critic rejects.
- Extensions outside the validator's listed set are reported as unsupported and unchecked — an asset depending on an unlisted extension carries that as an unverified zone in its contract.
- The validator's report is structured (severity, code, pointer into the JSON, asset statistics) and is filed with the asset's gate report, not summarised from memory.
- An OBJ candidate's units are whatever the contract declares; a mesh authored in millimetres against a metres contract is a scale finding the gate's dimension check exists to catch.
