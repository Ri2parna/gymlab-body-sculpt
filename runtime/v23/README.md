# V23 welded hand corrective

Offline hand and thumb-web correction across original skin, forearm and brachioradialis material seams. This is a fixed illustrative grip, not full hand articulation. Original neutral and curl meshes unchanged on disk. GLG2: 145,312 bytes / 12,108 records; SHA-256 `97b225633c49693f16c54e3ceb0c2587554db362a2afbc89dcdd092571edfb2c`.

Rebuild: `python runtime/v18/restore.py`, then `python runtime/v23/bake-grip-v23.py` (NumPy and SciPy). `python runtime/v23/audit-grip-v23.py` compares shared seam positions and projected shaft clearance to V22. No new triangles. Minimum shaft triangle radius 12.782mm vs 12mm shaft; same-face non-neighbor intersection sample V22 208/205 vs V23 56/56. Residual skin self-contact possible.

GLG2 little-endian header: magic, uint16 manifest part count, uint16 record count, two float32 shaft offsets in metres; sorted records each uint8 part index, uint16 vertex index, three int16 absolute position components at manifest scale, three int8 absolute normal components at scale 127.
