# V20 optional shoulder influence asset

Additive CC0 asset for the fixed-preset V18 browser geometry. No changes to the existing mesh, normals, elbow corrective, AO, morph targets, or adjustable sculpt. Experimental independent lateral shoulder elevation relative to the compact curl pose (0–60°). It is not a physically validated skeleton or clinical tissue model.

- `shoulder-weights-v20.bin`: GLS2, 278686 bytes, SHA-256 `188298b723ace60280c6f268ec1981b748246ab93825d077455af5df245168dd`.
- `bake-shoulder.py`: deterministic reconstruction from the exact V18 paired poses. From the repo root run `python runtime/v18/restore.py`, then `python runtime/v20/bake-shoulder.py` (numpy, scipy required). X/Y pivot recovered from the original signed 15-degree rotation; Z is a cross-sectional estimate. Fit and spatial/geodesic smoothing produce shared, welded influences. The asset includes four 15-degree normal correction keys; the small girdle glide is an illustrative authored displacement, not validated scapular rotation.

The header is GLS2, little-endian part count (uint16), positive-side pivot XYZ (float32). For each part, uint16 sparse count, then index/influence/glide uint16 triples, then uint16 normal-correction count followed by index uint16 and twelve int8 correction values (four keys × XYZ, scale 1/63). At rest or without this optional asset, use the exact V18 geometry. This asset repo includes no private GymLab app or user data.
