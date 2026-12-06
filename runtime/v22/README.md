# V22 optional dumbbell power grip corrective

Offline retarget of the original V18 hand surface. No original data overwritten. 11,640 sorted sparse records, 128,056 bytes (GLG1). SHA256 `409b5b8efca25b0d3b4ac00947c4cb63c3cf919346d2df1517f6a727a59ee31b`.

Rebuild: `python runtime/v18/restore.py`, then `python runtime/v22/bake-grip.py` (NumPy and SciPy). Run `python runtime/v22/audit-grip.py` to check shaft clearance and approximate skin intersections. The neutral atlas is unchanged; the curl-rest positions and normals only are corrected. The equipment shaft centers move by +30 mm y and -4 mm z in the rest frame. Fixed pose, not full hand articulation. Some residual thumb/finger self-contact remains.

GLG1 little-endian header: magic, uint16 skin count, uint16 record count, two float32 shaft offsets in metres; sorted records each uint16 vertex index, three int16 absolute position components at manifest scale, and three int8 absolute unit normal components at scale 127. Same body indices/weights and triangle count.
