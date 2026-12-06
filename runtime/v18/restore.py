"""Reconstruct and verify the exact fixed-preset V18 browser geometry."""
from hashlib import sha256
from pathlib import Path
import lzma

root = Path(__file__).resolve().parent
parts = sorted((root / "parts").glob("body-rear-v14.xz.*"))
data = lzma.decompress(b"".join(p.read_bytes() for p in parts))
digest = "594a1c72aa2c1979c68b91c7bc9ae6bfe13b1d60c036e39fb7107012a377edee"
if sha256(data).hexdigest() != digest:
    raise SystemExit("Restored geometry checksum mismatch")
checks = {
    "ao-rear-v14.bin": "965ca86e0fd6c6d93192b48f1c9f12c43c4804ca9b3ca1cba6bc8ed49038d7bb",
    "curl-morph-rear-v14.bin": "d4995100c85c85e03ed9fd84020da72c527310522d0aaf63d63aec0471fbed6f",
    "elbow-contact-v18.bin": "fd182c2521ba9937a846026c059e2319ed75ea686cc2d5e27cf6f52bf09d99ee",
}
for name, expected in checks.items():
    if sha256((root / name).read_bytes()).hexdigest() != expected:
        raise SystemExit(f"Checksum mismatch: {name}")
(root / "body-rear-v14.bin").write_bytes(data)
print("Verified all four V18 binary assets.")
