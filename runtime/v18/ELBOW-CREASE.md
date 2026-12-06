# V16: rounded elbow compression

The V14 body, baked AO, and contraction morph remain byte-identical. V16
refines only the pose-space contact deltas; the rest pose, posterior profile,
grip path, geometry counts, and GLC1 key interpolation remain unchanged.

Reproduce: `python scripts/refine-elbow-crease.py --audit` (NumPy/SciPy).
The baker reconstructs the V15 asset and verifies its SHA-256 first.
204 sampled flexion/morph combinations, including the exact 86% scrub
position, have zero proper transverse nonadjacent arm-triangle crossings.
Minimum local triangle area relative to extension: 0.111 (previous 0.0815);
no triangles below 10%. Does not test continuous time, coplanar overlaps,
or unrestricted full-body collisions.

Anterior crease dihedral p95/p99 at 86%: 50.68/104.11 to 34.09/74.75 degrees.
Contact size 229614 to 230252 bytes (+638); 3958 to 3969 sparse entries.
12 Node test files pass. Matched CPU benchmark (128 samples/configuration)
median pose 0.449 to 0.457 ms; pose + software raster 15.61 to 15.53 ms;
35 draw calls unchanged. Timing varies by hardware; not a GPU benchmark.
To repeat using the V15 contact asset, extract it from the prior revision and
pass the file path to `node scripts/benchmark-elbow-contact.mjs`.

Illustrative anatomical deformation, not a physical tissue simulation.

## V17: restore soft-tissue contour

V16's aggressive inner-radius reduction produced an undesirable hollow; the
intersection and face-angle metrics alone did not capture this regression.
V17 retains 80% of the V15 contact shape, uses only 20% of the broad-radius
corrective, and reshapes/relaxes the distal biceps lip in a bounded patch.
All these changes are baked offline; no additional per-frame algorithm.
Reproduce and audit: `python scripts/restore-elbow-contour.py --audit`.

The new contour regression samples the anterior surface envelope (upper-arm
branch, 1.24–1.27 m height at deep flexion). At 86% scrub with muscle morph
enabled, maximum recession vs V15 is 2.98 mm instead of V16's 12.56 mm;
all six sampled pose/morph combinations stay below 5 mm. This is a model
shape comparison, not an anatomical measurement. Side, front, rear
three-quarter and three-quarter renders checked at deep flexion.
The local fold still compresses some triangles: min area ratio 0.0834, at
most five local triangles below 10% of extension area. No proper
nonadjacent transverse crossings detected in the 204 sampled configurations.
No topology, grip, rest pose, base asset or draw-call changes. Contact asset
232456 bytes (+2204 vs V16); 4007 entries. The 12 automated Node tests pass.
Matched isolated CPU benchmark: median pose 0.474 to 0.475 ms; median
pose+raster 15.78 to 15.59 ms, p95 19.22 to 22.33 ms. Timing variability
means this is not a claim of identical performance across all devices.

## V18: rounded distal biceps edge

The V17 contour was retained as the baseline. Smooth the anterior envelope
of the upper-arm branch (both sides, averaged) using a bounded Gaussian
profile corrective, followed by four localized welded-ring relaxation steps.
Pin the inner crease below the lip and fade out above it and into the lateral
arm. These are offline operations; the runtime still interpolates the same
nine GLC1 keys. Reproduce: `python scripts/round-biceps-edge.py --audit`.

Actual CPU-rendered comparisons of both arms, front/oblique/rear views at
65%, 86%, and 100% checked. At 86% with contraction enabled, max sagittal
leading-edge shift vs V17 is 3.82 mm. Prior V15-reference hollow guard
continues to pass in both contraction states (max recession 4.90 mm).
204 sampled pose/morph cases: zero proper transverse nonadjacent crossings
in the elbow ROI. Min local triangle-area ratio 0.1087 (V17 0.0834);
zero triangles below 10% of extension area (V17 up to five).
12 Node tests pass. Contact asset 233268 bytes (+812 vs V17), 4021 entries;
151110 body triangles, 35 draw calls, unchanged rest pose and grip. Matched
CPU benchmark: median pose 0.457 to 0.466 ms; median pose+raster 15.47 to
15.54 ms (128 samples each). This does not prove equal GPU performance.
