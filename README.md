# GymLab Body Sculpt

A standalone human body sculpt with adjustable BMI and muscle definition. Run `python restore.py` once, then open `viewer/index.html` in a modern browser. The adjacent `model.js` contains the model data, so the viewer also works offline.

The BMI slider spans 16–40 and blends three illustrative body shapes at a reference height of 1.78 m. Muscle definition is independently adjustable. The viewer exports GLB models with editable morph targets and 16-view SVG turntables.

`assets/GymLab-Adjustable-Body.glb` is the original editable model. The earlier BMI 16 sculpt is included for the build process. The model is a visual concept and is not a personalized prediction of body shape.

## Build the model

Install Python, NumPy and SciPy. Compile the raster helper used by the renderer, then run the builder from the repository root.

```sh
g++ -shared -fPIC -O3 work/raster.cpp -o work/raster.so
python sculpt/bmi_shapes.py
```

The viewer in `viewer/` is ready to use. Its authoring template and export code are in `sculpt/review.html` and `sculpt/bmi/`. The prototype is a standalone model study and has no animation rig.

## License and attribution

Released under CC0 1.0. The sculpt uses MakeHuman's hm08 mesh, morph targets, eye geometry and skeleton weights, also released under CC0. See [MakeHuman](https://github.com/makehumancommunity/makehuman). Source files retain their original attribution.

## Browser anatomy runtime (V18)

The separate [V18 fixed-preset runtime](runtime/v18/README.md) contains the approved browser geometry, AO, curl contraction and elbow-contact corrective. Existing adjustable sculpt assets and viewer are unchanged.
