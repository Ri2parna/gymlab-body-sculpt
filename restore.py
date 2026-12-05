from pathlib import Path
root = Path(__file__).resolve().parent
for prefix, destination in [('viewer-model.', 'viewer/model.js'), ('adjustable-glb.', 'assets/GymLab-Adjustable-Body.glb'), ('bmi16-glb.', 'assets/GymLab-BMI16-Sculpt.glb'), ('body-npz.', 'sculpt/Body.npz')]:
    paths = sorted((root / 'parts').glob(prefix + '*'))
    if not paths:
        raise FileNotFoundError(prefix)
    output = root / destination
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('wb') as target:
        for part in paths:
            target.write(part.read_bytes())
    print('Restored', destination)
