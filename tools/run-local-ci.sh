#!/usr/bin/env bash
# Run STN static checks and Flutter web validation locally, without GitHub Actions.
# Usage from the STN app repository: bash tools/run-local-ci.sh 125 (or 126)
set -Eeuo pipefail

fail() { echo "ERROR: $*" >&2; exit 1; }
for cmd in git node flutter dart; do command -v "$cmd" >/dev/null 2>&1 || fail "Required command not found: $cmd"; done
if command -v python3 >/dev/null 2>&1; then PYTHON=python3; elif command -v python >/dev/null 2>&1; then PYTHON=python; else fail "Python 3 is required."; fi
[ "$#" -eq 1 ] || fail "Supply the PR number to test: 125 or 126."
PR="$1"
[[ "$PR" =~ ^[0-9]+$ ]] || fail "PR number must be numeric."
ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"
git fetch origin "+pull/$PR/head:refs/remotes/origin/pr/$PR"
WORKDIR="$(mktemp -d)"
cleanup() { cd "$ROOT"; git worktree remove --force "$WORKDIR" >/dev/null 2>&1 || true; rm -rf "$WORKDIR"; }
trap cleanup EXIT
git worktree add --detach "$WORKDIR" "refs/remotes/origin/pr/$PR" >/dev/null
cd "$WORKDIR"

FLUTTER_VERSION="$(flutter --version 2>&1)" || fail "Flutter cannot start. Repair/reinstall the SDK if dartdev_aot.dart.snapshot is missing."
echo "$FLUTTER_VERSION" | sed -n '1p' | grep -q '3.47.9' || fail "Use Flutter 3.47.9 to match repository CI."
"$PYTHON" -c 'import yaml' >/dev/null 2>&1 || fail "Install PyYAML: python -m pip install pyyaml==6.0.2"

"$PYTHON" tools/check_workflow_security.py
"$PYTHON" tools/prototype_strict_csp.py --check
node tests/brand-consistency.test.js
node tests/prototype-smoke.test.js
node tests/followup-smoke.test.js
node tests/crisis-panel.test.js
"$PYTHON" tools/export_crisis_resources.py --check
"$PYTHON" tools/check_flutter_workflow_parity.py
"$PYTHON" tools/static_quality_check.py
if [ -f tools/check_deploy_workflows.py ]; then "$PYTHON" tools/check_deploy_workflows.py; fi

"$PYTHON" - <<'PY'
from pathlib import Path
import base64, hashlib, io, zipfile
root = Path.cwd()
parts = [root / 'flutter/source-archives/parts' / ('part%d.txt' % i) for i in (1, 2, 4)]
if not all(p.is_file() for p in parts): raise SystemExit('Missing Flutter source archive parts.')
encoded = b''.join(p.read_bytes().strip() for p in parts)
if len(encoded) != 18404: raise SystemExit('Unexpected base64 archive length: %d' % len(encoded))
data = base64.b64decode(encoded, validate=True)
expected = '4478e3e54131fdb94db943524a7aa00cef9239122e572eaad6d9e0d5ad95261c'
actual = hashlib.sha256(data).hexdigest()
if actual != expected: raise SystemExit('Flutter archive SHA-256 mismatch: ' + actual)
out = root / 'flutter/source'
out.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(io.BytesIO(data)) as zf:
    if zf.testzip(): raise SystemExit('Flutter ZIP integrity check failed.')
    members = len(zf.namelist())
    zf.extractall(out)
print('PASS: Flutter source archive SHA-256; restored %d members' % members)
PY

PROJECT="$WORKDIR/flutter/source/supportive_therapy_network_v4"
PATCH_ROOT="$WORKDIR/implementation-patches/flutter-v4"
cd "$PROJECT"
flutter create --platforms=web .
"$PYTHON" - "$PATCH_ROOT" <<'PY'
from pathlib import Path
import shutil, subprocess, sys
patch = Path(sys.argv[1])
files = [
'lib/main.dart','lib/screens/crisis_resources_panel.dart','lib/api/crisis_resources_api.dart',
'test/crisis_resources_panel_test.dart','test/crisis_resources_api_test.dart','test/crisis_resources_navigation_test.dart',
'lib/screens/clinical_formulation_screen.dart','test/clinical_formulation_screen_test.dart',
'lib/logic/scoring_engine.dart','lib/logic/report_builder.dart','lib/storage/secure_hive.dart',
'lib/widgets/stn_page_frame.dart','lib/screens/home_screen.dart','lib/screens/whole_person_initial_assessment_screen.dart',
'lib/models/core_intake.dart','lib/screens/module_screen.dart','lib/screens/results_screen.dart',
'lib/screens/profiles_screen.dart','lib/screens/result_detail_screen.dart','test/scoring_engine_test.dart',
'test/whole_person_intake_rules_test.dart','test/widget_test.dart']
for name in files:
    source = patch / name
    if not source.is_file(): raise SystemExit('Missing maintained source: ' + str(source))
    target = Path(name)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
maintained = [str(Path('lib') / p.relative_to(patch / 'lib')) for p in (patch / 'lib').rglob('*.dart') if (Path('lib') / p.relative_to(patch / 'lib')).is_file()]
maintained += [str(Path('test') / p.relative_to(patch / 'test')) for p in (patch / 'test').rglob('*.dart') if (Path('test') / p.relative_to(patch / 'test')).is_file()]
if not maintained: raise SystemExit('No maintained Dart files found.')
subprocess.run(['dart','format','--output=none','--set-exit-if-changed',*sorted(maintained)], check=True)
PY
"$PYTHON" "$PATCH_ROOT/apply_assets.py" .
"$PYTHON" "$PATCH_ROOT/apply_clinician_api.py" . --variant default
flutter pub get
dart format lib test
flutter analyze
flutter test --reporter expanded
flutter build web --release
[ -s build/web/index.html ] || fail "Flutter web build output is missing."
OUTPUT="$ROOT/build/local-ci/pr-$PR"
mkdir -p "$OUTPUT"
cp -R build/web "$OUTPUT/web"
echo "PASS: local PR #$PR static checks, Flutter analysis, tests and web build."
echo "Build retained at: $OUTPUT/web"
echo "Engineering validation only; no Azure deployment or clinical release authorisation."
