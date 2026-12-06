GymLab BMI-16 full-detail geometry (visual preset only, not a health target).
Derived from GymLab-BMI16-Sculpt.glb and its original sculpt source, Human Body 3D Asset.
The body and eye meshes are preserved at full resolution: 150,422 body triangles + 688 eye triangles.
No mesh decimation. Vertex coordinates use 1/16000 metre encoding, with a neutral A-pose and a separately rigged curl-ready pose sharing topology. Exercise-specific joint/hand deformation, shorts material and surface region tinting were added. Surface highlight boundaries and elbow constraints are illustrative, not medical grade.
Source sculpt and MakeHuman hm08 mesh, morphs, eye geometry and weights: CC0 1.0.
https://github.com/makehumancommunity/makehuman
The compact fixed-preset runtime omits adjustable BMI morph targets for now.

Anatomical refinement 01 (geometry only): continuous offline repositioning of existing
vertices for the chest, deltoids, abdomen, upper arms, back and legs, with updated
normals. Original topology, vertex count, indices, highlighting weights, elbow
weights, grip and garment geometry retained. Original and refined payloads are
both 2,409,384 bytes. No additional runtime meshes, textures or shader work.
Refinement is illustrative and not clinically validated.
Reproduce from the unrefined runtime asset using scripts/refine-sculpt.py.

Baked ambient occlusion (v1): ao-rear-v14.bin contains two 78,993-byte uint8 visibility
arrays in manifest part order (neutral first, curl-ready second); 157,986 bytes.
Rebuild using python scripts/bake-ao.py after geometry changes. Bake uses
64 local-radius hemisphere rays per welded vertex, 35 mm radius, distance falloff
and a seam-consistent adjacency smoothing pass. The asset is tied to this exact
refined topology; geometry SHA256 594a1c72aa2c1979c68b91c7bc9ae6bfe13b1d60c036e39fb7107012a377edee.
The renderer applies the values as subtle surface colour modulation, not a
physically exact indirect-light-only pass. Curl uses the baked starting pose;
dynamic contact shadows at intermediate angles are not simulated.

Curl contraction target (v14): curl-morph-rear-v14.bin is an independently optional,
62,838-byte sparse rest-space position/normal morph, baked by
scripts/bake-curl-morph.py against the exact body-rear-v14.bin SHA-256. The GLM1 format
contains a part count (u16 little-endian), then per-part record count (u16),
followed by records (index u16, 3 position offsets i16 in mesh-scale units,
3 normal offsets i16 in 1/16384 units). The original geometry and AO are not
rewritten. The field is a localized educational approximation, not a measured
physiological simulation. Curl only; preview can be toggled in Developer Mode.

Anatomical refinement 02 (v11): arm silhouette, shoulder cap, upper-arm
contours, elbow landmarks and forearm taper refined offline in both poses.
Reproduce from the v10 body.bin with scripts/refine-arms.py. 8,004 stored
vertices repositioned in each pose; no changes to joint weights, grips,
indices, vertex count, or body file size. Both poses and nine curl angles
were checked for new triangle flips and near-collapses. AO and contraction
target were rebaked for the updated shape. Filenames are versioned to avoid
mixing cached geometry, lighting, or morph data across revisions.

Anatomical refinement 03 (v12): localized elbow crease, distal biceps tendon
transition and forearm flexor/extensor/brachioradialis relief. Existing mesh
only: 3,023 stored vertices moved in each pose; maximum move 4.59 mm. No
changes to the vertex count, face indices, tint or weights. Contraction
target now also compresses the anterior crease subtly during flexion;
4,440 sparse entries (44 more than v11), no additional draw calls.
Reproduce with the preceding release asset directory: python scripts/refine-arm-detail.py
/path/to/v11/body-arms-v11.bin; python scripts/bake-ao.py; python
scripts/bake-curl-morph.py /path/to/v11; python scripts/audit-arm-detail.py
/path/to/v11 dist/assets/sculpt. The preceding release files are available
in the source revision preceding this change, not required at runtime.
Full animated geometry checked versus v11 at 25 sample angles; no new
triangle flips or near-collapses under the audit thresholds. Illustrative
surface features, not clinically validated or a physiological simulation.

Anatomical refinement 04 (v13): repair the asymmetric anterior/lateral upper-arm
surface dent seen from negative-X side, identified by a close-up and reproduced
with AO off. A robust cylindrical surface fit to the intact opposite side
reconstructs the damaged patch, retaining its broad surrounding contour.
2,920 stored vertices moved in each pose, max 5.86 mm; distal tendon and
forearm relief are refined without deepening the elbow crease. Independent
local leave-one-out height residual p95 fell from 2.496 to 0.253 mm.
25 curl angles checked versus v12, including contraction; no new flips or
near-collapses under the audit thresholds. Same triangle and vertex count,
indices, weights and encoded body size. Contraction asset 4,428 entries.
Reproduce using python scripts/repair-arm-surface.py /path/to/v12/body-detail-v12.bin
(with preceding morph in same folder), python scripts/bake-ao.py, python
scripts/bake-curl-morph.py /path/to/v12, then python scripts/audit-arm-surface.py
/path/to/v12 dist/assets/sculpt. Clinical anatomical validity not established.

Anatomical refinement 05 (v14): soften the rear medial elbow notch,
reduce the abrupt proximal forearm flare, and refine the triceps-to-elbow
and extensor contours on both arms. 3,906 neutral and 3,917 curl-ready stored
vertices changed, max displacement under 8 mm. Exact triangle-plane sections
of the curl-ready mesh showed a forearm-to-elbow width gap reduction from
26.4–26.6 mm to 10.6–10.8 mm and medial notch depth from 15.2 to 7.6 mm.
The v13 dent patch residual p95 remains 0.253 mm; unchanged indices, original
tint bytes, weights, garment, equipment and mesh size. Curl-only assist
tint localization uses smoothed rest-space normal direction at setup,
preserving anterior/lateral colour and suppressing rear-facing elbow colour.
AO and sparse morph rebaked (4,485 entries; 798 extra bytes). 25 fully
animated poses checked relative to v13, no new flips or near-collapses
under the audit thresholds. Reproduce from v13 with:
python scripts/refine-rear-arms.py /path/to/v13/body-repair-v13.bin
python scripts/bake-ao.py
python scripts/bake-curl-morph.py /path/to/v13
python scripts/audit-rear-arms.py /path/to/v13 dist/assets/sculpt
node scripts/benchmark-rear-arms.mjs /path/to/v13
The renderer has the same draw-call count and triangle count. This is
illustrative surface refinement, not a clinically validated anatomy model.

Elbow contact correction (v15): the v14 bend skin can interpenetrate the
lower biceps/brachialis and forearm during flexion. At 86% movement (~119.43
degrees) an offline welded triangle test detected 387 proper intersecting
pairs with contraction enabled and 384 without. The previous orientation
audit did not test self-intersections. The neutral, curl-ready, AO and
contraction assets from v14 are retained byte-for-byte.

elbow-contact-v15.bin stores sparse pose-space Y/Z and normal offsets,
based on a smoothly blended curved bend with a compressed inner radius.
Eight nonzero angle keys plus the exact zero starting pose; 3,958 stored
vertices, 229,614 bytes, SHA256
8b3d09a64036e9bf4b99d42eec2d1d9f041efca5810f2d571187d69a9ada4fe0.
The GLC1 header stores the u16 part count, u8 nonzero key count and reserved
u8, then each part's u16 active count and sorted u16 indices, followed by
key-major records (dy/dz int16 in mesh units, normal offsets int8/63).
The loader checks header, bounds and exact length. Interpolation is linear
in elbow angle and independent of optional muscle contraction. Restoration
of the original pose attributes before each update prevents cumulative
drift. No new triangles, draw calls, per-frame collision detection, full
normal reconstruction, changes to the grip trajectory or runtime shadow
passes; the separate moving-forearm overlay also uses the corrective.

Reproduce: OPENBLAS_NUM_THREADS=1 python scripts/bake-elbow-contact.py --audit
Quantized pose audit: 11,918 local source triangles, welded region seams,
204 cases including the exact 86% and both contraction settings (101
uniform angle samples per setting plus the precise reported pose).
Zero proper nonadjacent transverse intersections found in the local region.
Minimum face area relative to extension 8.15%; at most four local faces
below 10%, reflecting strong compression; no claim of physical tissue
simulation or exhaustive continuous collision freedom. The software
renderer's actual posed mesh was also checked at 0, 50, 86 and 100%.
Source triangles/draw calls remain unchanged. Run
node scripts/benchmark-elbow-contact.mjs for matched CPU measurements.
