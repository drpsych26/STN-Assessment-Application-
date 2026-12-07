#!/usr/bin/env bash
# Run STN repository checks and the Flutter v4 web build locally, without GitHub Actions.
# Usage: bash tools/run-local-ci.sh [PR_NUMBER]
set -Eeuo pipefail

fail() { echo "ERROR: $*" >&2; exit 1; }
for cmd in git node flutter dart; do command -v "$cmd" >/dev/null 2>&1 || fail "Required command not found: $cmd"; done
if [[ -n "${PYTHON:-}" ]]; then
  command -v "$PYTHON" >/dev/null 2>&1 || fail "PYTHON points to a command that is not on PATH: $PYTHON"
elif command -v python3 >/dev/null 2>&1; then
  PYTHON=python3
elif command -v python >/dev/null 2>&1; then
  PYTHON=python
else
  fail "Python 3 is required (python3 or python)."
fi

ORIGINAL_ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || fail "Run this script from inside the STN app Git repository."
cd "$ORIGINAL_ROOT"
REF="$(git rev-parse HEAD)"
PR_NUMBER="${1:-}"
if [[ -n "$PR_NUMBER" ]]; then
  [[ "$PR_NUMBER" =~ ^[0-9]+$ ]] || fail "PR number must be numeric."
  echo "Fetching pull request #$PR_NUMBER from origin..."
  git fetch origin "pull/${PR_NUMBER}/head:refs/remotes/origin/pr/${PR_NUMBER}"
  REF="refs/remotes/origin/pr/${PR_NUMBER}"
fi

WORKDIR="$(mktemp -d)"
cleanup() {
  git -C "$ORIGINAL_ROOT" worktree remove --force "$WORKDIR" >/dev/null 2>&1 || true
  rm -rf "$WORKDIR"
}
trap cleanup EXIT

echo "Creating isolated worktree at $REF"
git worktree add --detach "$WORKDIR" "$REF" >/dev/null
cd "$WORKDIR"

FLUTTER_VERSION_OUTPUT="$(flutter --version 2>&1)" || fail "Flutter cannot start. If the error mentions dartdev_aot.dart.snapshot, repair/reinstall the Flutter SDK before continuing."
FLUTTER_VERSION_LINE="$(echo "$FLUTTER_VERSION_OUTPUT" | sed -n '1p')"
echo "Flutter: $FLUTTER_VERSION_LINE"
echo "$FLUTTER_VERSION_LINE" | grep -q '3.47.9' || fail "This repository's CI pins Flutter 3.47.9. Install/use Flutter 3.47.9 for a comparable result."
echo "Dart: $(dart --version 2>&1)"
echo "Node: $(node --version)"
PYTHON_VERSION="$("$PYTHON" --version 2>&1)"
echo "Python: $PYTHON_VERSION"

if ! "$PYTHON" -c 'import yaml' >/dev/null 2>&1; then
  fail "PyYAML is required. Install it with: ${PYTHON} -m pip install pyyaml==6.0.2"
fi

echo "=== Static repository checks ==="
"$PYTHON" tools/check_workflow_security.py
"$PYTHON" tools/prototype_strict_csp.py --check
node tests/brand-consistency.test.js
node tests/prototype-smoke.test.js
node tests/followup-smoke.test.js
node tests/crisis-panel.test.js
"$PYTHON" tools/export_crisis_resources.py --check
"$PYTHON" tools/check_flutter_workflow_parity.py
"$PYTHON" tools/static_quality_check.py
if [[ -f tools/check_deploy_workflows.py ]]; then "$PYTHON" tools/check_deploy_workflows.py; fi

echo "=== Restore and verify Flutter v4 source archive ==="
"$PYTHON" - <<'PY'
from pathlib import Path
import base64, hashlib, zipfile, io
root = Path.cwd()
parts = [root / 'flutter/source-archives/parts' / f'part{i}.txt' for i in (1, 2, 4)]
if not all(p.is_file() for p in parts):
    raise SystemExit('Missing one or more Flutter archive parts (part1, part2, part4).')
encoded = b''.join(p.read_bytes().strip() for p in parts)
if len(encoded) != 18404:
    raise SystemExit(f'Unexpected base64 archive length: {len(encoded)}')
data = base64.b64decode(encoded, validate=True)
expected = '4478e3e54131fdb94db943524a7aa00cef9239122e572eaad6d9e0d5ad95261c'
actual = hashlib.sha256(data).hexdigest()
if actual != expected:
    raise SystemExit(f'Archive SHA-256 mismatch: {actual}')
out = root / 'flutter/source'
out.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(io.BytesIO(data)) as zf:
    bad = zf.testzip()
    if bad:
        raise SystemExit(f'Corrupt ZIP member: {bad}')
    members = len(zf.namelist())
    zf.extractall(out)
print(f'PASS: SHA-256 {actual}; restored {members} archive members')
PY

PROJECT="$WORKDIR/flutter/source/supportive_therapy_network_v4"
PATCH_ROOT="$WORKDIR/implementation-patches/flutter-v4"
[[ -f "$PROJECT/pubspec.yaml" ]] || fail "Restored Flutter project is missing pubspec.yaml."
[[ -d "$PATCH_ROOT" ]] || fail "Maintained Flutter patch directory is missing."

cd "$PROJECT"
echo "=== Generate web platform and apply maintained STN sources ==="
flutter create --platforms=web .
mkdir -p lib/api lib/screens lib/widgets test
FILES=(
  lib/main.dart
  lib/screens/crisis_resources_panel.dart
  lib/api/crisis_resources_api.dart
  test/crisis_resources_panel_test.dart
  test/crisis_resources_api_test.dart
  test/crisis_resources_navigation_test.dart
  lib/screens/clinical_formulation_screen.dart
  test/clinical_formulation_screen_test.dart
  lib/logic/scoring_engine.dart
  lib/logic/report_builder.dart
  lib/storage/secure_hive.dart
  lib/widgets/stn_page_frame.dart
  lib/screens/home_screen.dart
  lib/screens/whole_person_initial_assessment_screen.dart
  lib/models/core_intake.dart
  lib/screens/module_screen.dart
  lib/screens/results_screen.dart
  lib/screens/profiles_screen.dart
  lib/screens/result_detail_screen.dart
  test/scoring_engine_test.dart
  test/whole_person_intake_rules_test.dart
  test/widget_test.dart
)
for f in "${FILES[@]}"; do
  [[ -f "$PATCH_ROOT/$f" ]] || fail "Maintained source missing: $PATCH_ROOT/$f"
  mkdir -p "$(dirname "$f")"
  cp "$PATCH_ROOT/$f" "$f"
done
"${PYTHON}" "$PATCH_ROOT/apply_assets.py" .
"${PYTHON}" "$PATCH_ROOT/apply_clinician_api.py" . --variant default

echo "=== A-07: check maintained Dart formatting BEFORE formatter can rewrite it ==="
MAINTAINED=()
while IFS= read -r f; do
  [[ -f "$f" ]] && MAINTAINED+=("$f")
done < <(cd "$PATCH_ROOT" && find lib test -name '*.dart' | sort)
(("${#MAINTAINED[@]}" > 0)) || fail "No maintained Dart files found."
dart format --output=none --set-exit-if-changed "${MAINTAINED[@]}"

echo "=== Flutter analysis, tests and web release build ==="
flutter pub get
dart format lib test
flutter analyze
flutter test --reporter expanded
flutter build web --release
[[ -s build/web/index.html ]] || fail "Flutter web build did not produce build/web/index.html."
OUTPUT_DIR="$ORIGINAL_ROOT/build/local-ci/${PR_NUMBER:-current}"
mkdir -p "$OUTPUT_DIR"
cp -R build/web "$OUTPUT_DIR/web"
printf 'ref=%s\nflutter=%s\nresult=PASS\n' "$REF" "$FLUTTER_VERSION_LINE" > "$OUTPUT_DIR/result.txt"
echo "PASS: local STN Flutter web validation, analysis, tests and release build completed."
echo "Build output retained at: $OUTPUT_DIR/web"
echo "Result record: $OUTPUT_DIR/result.txt"
echo "This is a local engineering build only; it does not authorise clinical use or deploy to Azure."
\n'*}"
echo "Flutter: $FLUTTER_VERSION_LINE"
echo "$FLUTTER_VERSION_LINE" | grep -q '3.47.9' || fail "This repository's CI pins Flutter 3.47.9. Install/use Flutter 3.47.9 for a comparable result."
echo "Dart: $(dart --version 2>&1)"
echo "Node: $(node --version)"
echo "Python: $(python3 --version)"

if ! "$PYTHON" -c 'import yaml' >/dev/null 2>&1; then
  fail "PyYAML is required. Install it with: "$PYTHON" -m pip install pyyaml==6.0.2"
fi

echo "=== Static repository checks ==="
"$PYTHON" tools/check_workflow_security.py
"$PYTHON" tools/prototype_strict_csp.py --check
node tests/brand-consistency.test.js
node tests/prototype-smoke.test.js
node tests/followup-smoke.test.js
node tests/crisis-panel.test.js
"$PYTHON" tools/export_crisis_resources.py --check
"$PYTHON" tools/check_flutter_workflow_parity.py
"$PYTHON" tools/static_quality_check.py
if [[ -f tools/check_deploy_workflows.py ]]; then "$PYTHON" tools/check_deploy_workflows.py; fi

echo "=== Restore and verify Flutter v4 source archive ==="
"$PYTHON" - <<'PY'
from pathlib import Path
import base64, hashlib, zipfile, io
root = Path.cwd()
parts = [root / 'flutter/source-archives/parts' / f'part{i}.txt' for i in (1, 2, 4)]
if not all(p.is_file() for p in parts):
    raise SystemExit('Missing one or more Flutter archive parts (part1, part2, part4).')
encoded = b''.join(p.read_bytes().strip() for p in parts)
if len(encoded) != 18404:
    raise SystemExit(f'Unexpected base64 archive length: {len(encoded)}')
data = base64.b64decode(encoded, validate=True)
expected = '4478e3e54131fdb94db943524a7aa00cef9239122e572eaad6d9e0d5ad95261c'
actual = hashlib.sha256(data).hexdigest()
if actual != expected:
    raise SystemExit(f'Archive SHA-256 mismatch: {actual}')
out = root / 'flutter/source'
out.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(io.BytesIO(data)) as zf:
    bad = zf.testzip()
    if bad:
        raise SystemExit(f'Corrupt ZIP member: {bad}')
    members = len(zf.namelist())
    zf.extractall(out)
print(f'PASS: SHA-256 {actual}; restored {members} archive members')
PY

PROJECT="$WORKDIR/flutter/source/supportive_therapy_network_v4"
PATCH_ROOT="$WORKDIR/implementation-patches/flutter-v4"
[[ -f "$PROJECT/pubspec.yaml" ]] || fail "Restored Flutter project is missing pubspec.yaml."
[[ -d "$PATCH_ROOT" ]] || fail "Maintained Flutter patch directory is missing."

cd "$PROJECT"
echo "=== Generate web platform and apply maintained STN sources ==="
flutter create --platforms=web .
mkdir -p lib/api lib/screens lib/widgets test
FILES=(
  lib/main.dart
  lib/screens/crisis_resources_panel.dart
  lib/api/crisis_resources_api.dart
  test/crisis_resources_panel_test.dart
  test/crisis_resources_api_test.dart
  test/crisis_resources_navigation_test.dart
  lib/screens/clinical_formulation_screen.dart
  test/clinical_formulation_screen_test.dart
  lib/logic/scoring_engine.dart
  lib/logic/report_builder.dart
  lib/storage/secure_hive.dart
  lib/widgets/stn_page_frame.dart
  lib/screens/home_screen.dart
  lib/screens/whole_person_initial_assessment_screen.dart
  lib/models/core_intake.dart
  lib/screens/module_screen.dart
  lib/screens/results_screen.dart
  lib/screens/profiles_screen.dart
  lib/screens/result_detail_screen.dart
  test/scoring_engine_test.dart
  test/whole_person_intake_rules_test.dart
  test/widget_test.dart
)
for f in "${FILES[@]}"; do
  [[ -f "$PATCH_ROOT/$f" ]] || fail "Maintained source missing: $PATCH_ROOT/$f"
  mkdir -p "$(dirname "$f")"
  cp "$PATCH_ROOT/$f" "$f"
done
"${PYTHON}" "$PATCH_ROOT/apply_assets.py" .
"${PYTHON}" "$PATCH_ROOT/apply_clinician_api.py" . --variant default

echo "=== A-07: check maintained Dart formatting BEFORE formatter can rewrite it ==="
MAINTAINED=()
while IFS= read -r f; do
  [[ -f "$f" ]] && MAINTAINED+=("$f")
done < <(cd "$PATCH_ROOT" && find lib test -name '*.dart' | sort)
(("${#MAINTAINED[@]}" > 0)) || fail "No maintained Dart files found."
dart format --output=none --set-exit-if-changed "${MAINTAINED[@]}"

echo "=== Flutter analysis, tests and web release build ==="
flutter pub get
dart format lib test
flutter analyze
flutter test --reporter expanded
flutter build web --release
[[ -s build/web/index.html ]] || fail "Flutter web build did not produce build/web/index.html."
OUTPUT_DIR="$ORIGINAL_ROOT/build/local-ci/${PR_NUMBER:-current}"
mkdir -p "$OUTPUT_DIR"
cp -R build/web "$OUTPUT_DIR/web"
printf 'ref=%s\nflutter=%s\nresult=PASS\n' "$REF" "$FLUTTER_VERSION_LINE" > "$OUTPUT_DIR/result.txt"
echo "PASS: local STN Flutter web validation, analysis, tests and release build completed."
echo "Build output retained at: $OUTPUT_DIR/web"
echo "Result record: $OUTPUT_DIR/result.txt"
echo "This is a local engineering build only; it does not authorise clinical use or deploy to Azure."
