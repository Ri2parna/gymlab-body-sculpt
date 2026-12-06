# GymLab V18 browser anatomy runtime

An additive CC0 release of the fixed-preset browser anatomy assets, not a replacement for the adjustable body sculpt or its viewer. It is the exact geometry, AO, contraction morph and elbow contact data used by GymLab V18.

**Restore:** run `python3 runtime/v18/restore.py` from the repository root. The script joins the losslessly compressed parts, writes the original body binary and validates the SHA-256 of all four binary payloads. No third-party dependencies are required.

The runtime uses 151,110 triangles (including eyes), with no mesh decimation. The curl-ready pose and neutral pose share topology. The V18 corrective retains the fuller V17 arm contour and rounds the distal biceps edge. See README.txt for formats, provenance and refinement history; see ELBOW-CREASE.md for the sampled validation and benchmark scope. The visual model is illustrative and not a clinically validated tissue simulation.

The root CC0 license and upstream MakeHuman attribution apply to these body-derived assets. Existing adjustable GLB/NPZ/source files and the standalone viewer are unchanged. This runtime does not include adjustable morph targets or the private GymLab application.
