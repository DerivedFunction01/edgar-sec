# Budgets, LOD, and derivatives

What published practice grounds, what it does not, and the rules this skill states on that basis. The evidence lives in the research archive; this file carries the operative form.

## Ceilings are grounded; floors are sanity checks

- Published practice sets **ceilings and frame budgets**, and prescribes the minimum geometry necessary — it does not publish per-class minimum detail floors. Context-matched ceilings a programme may adopt: a widely used web/AR viewer recommends 100k triangles per model with 30–50k ideal and a small material count; a mobile AR/catalog publishing target stands at 150k triangles and a desktop-web target at 250k, both under tight file-size caps. A programme names its delivery context and adopts its ceiling in the contract.
- The gate's per-class floors are therefore **sanity floors, declared as owner determinations**: they exist to convict stubs and blockouts masquerading as finished assets, not to certify detail. A floor is set low — an order of magnitude below a real asset of its class — and a build near its floor is a finding for the critic, not a pass to celebrate. Counts far above the class band are findings too (wasted density is a defect class, and subdivision gaming is named in the failure modes).
- Group and part counts are capped from above in practice (part counts and draw calls), never floored; the gate checks them as ceilings where the contract declares them.

## Dimensional tolerance

- A blanket percentage tolerance on overall dimensions is contradicted by practice: metrology and product-QA tolerances are absolute and shrink as percentages with size. The grounded form for overall and key dimensions is **the larger of ±5mm and ±1%**. Placement tolerances are likewise absolute in practice (floor contact within a few millimetres). A looser band is a previz-grade choice: permitted where the contract declares the asset previz-grade, and labelled as such wherever the asset is consumed.

## LOD structure

- Two to three LOD levels plus a culled state is the shipped norm; the reduction between levels is roughly half — LOD1 near 50% of LOD0, LOD2 near 25%, a third near 10%. The ratios are grounded; the level count is the programme's, declared per asset class.
- **Reduction order is ruled:** interior and hidden detail reduces first, then flat-area detail; silhouette and defining features are protected last. A reduction that spends the silhouette to keep interior detail has produced a different object at distance.
- **A derivative is authored, never decimated by default:** a lower LOD or a simplified variant is built by applying the reduction order under the same contract, and is verified as its own asset. Automatic decimation may draft a derivative; it never ships one unverified. The clone-fingerprint check and this rule reconcile thus: derivatives of one asset share a contract and a name lineage, which is legitimate; distinct asset classes sharing one topology is the cloning the gate flags.

## Scenes and assemblies of assets

- A scene composing many assets carries a frame budget from its delivery context, allocated to assets by prominence: the hero assets take the ceiling share, background assets are authored at low detail by the reduction order. A scene with no declared frame budget has no budget defence when it stalls its viewer, and the absence is recorded at intake.
