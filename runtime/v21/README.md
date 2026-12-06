# V21 optional tissue response asset

Additive asset for the approved fixed-preset V18 browser mesh. No original geometry, AO, curl morph, contact data or V20 shoulder files are modified.

- `tissue-response-v21.bin` — GLT1, 69,630 bytes, 2,673 sparse entries, SHA-256 `1b39158c4186b358c6b6a1e14d4e3eb9d2698e6349a68071a98902e7e301ed0a`.
- `bake-tissue.py` — deterministic offline generation. From the repository root run `python runtime/v18/restore.py` followed by `python runtime/v21/bake-tissue.py` (NumPy required). The V18 input is hash-checked.

Header magic GLT1, little-endian uint16 part count. Each manifest part contains three records (biceps, triceps, deltoid). Each record has a uint16 count, then sorted uint16 vertex index and twelve int16 coefficients per entry: axial position XYZ, axial normal XYZ, radial position XYZ, radial normal XYZ. Position units 10 micrometers, normals 1/16384. Local strain uses L and radius sqrt(1/L); the spatially feathered skin is illustrative, not a segmented muscle volume, measured activation, or clinical model. The distal elbow crease is excluded. No private GymLab application code or user data is included.
