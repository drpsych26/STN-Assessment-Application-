#!/usr/bin/env python3
"""Fail if the Android APK workflow and the Flutter web validation workflow copy different
maintained Dart sources or tests into the restored v4 project.

Both workflows rebuild the app from the same archive plus implementation-patches/flutter-v4.
If one list drifts (as happened when the crisis panel was added only to web validation),
the Android build fails at `flutter analyze` with missing imports.

    python tools/check_flutter_workflow_parity.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = {
    "flutter-validation": ROOT / ".github/workflows/flutter-validation.yml",
    "android-apk": ROOT / ".github/workflows/android-apk.yml",
}
# Only Dart sources and tests must match; brand assets are applied differently by design
# (apply_assets.py for web, inline copy for Android).
DART_COPY = re.compile(r'cp "\$patch_root/((?:lib|test)/[^"]+\.dart)"')


def copied(path: Path) -> set[str]:
    return set(DART_COPY.findall(path.read_text(encoding="utf-8")))


def main() -> int:
    sets = {name: copied(path) for name, path in WORKFLOWS.items()}
    web, android = sets["flutter-validation"], sets["android-apk"]
    if not web or not android:
        print("FAIL: could not find maintained Dart copies in one of the workflows", file=sys.stderr)
        return 1
    ok = True
    for name, missing in (("android-apk", web - android), ("flutter-validation", android - web)):
        for item in sorted(missing):
            ok = False
            print(f"FAIL: {name}.yml does not copy {item}", file=sys.stderr)
    for item in sorted(web | android):
        if not (ROOT / "implementation-patches/flutter-v4" / item).is_file():
            ok = False
            print(f"FAIL: copied file missing from implementation-patches/flutter-v4: {item}", file=sys.stderr)
    if ok:
        print(f"PASS: both Flutter workflows copy the same {len(web)} maintained Dart files")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
