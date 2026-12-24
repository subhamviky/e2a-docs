#!/usr/bin/env bash
# Installs the versions in pins.json. The provider and orchestration packages are installed without their own pin on E2A,
# because those pins can name a tag that does not exist yet while a release is being prepared.
set -euo pipefail
cd "$(dirname "$0")/.."
pin() { python -c "import json; p = json.load(open('pins.json'))['$1']; print(f\"git+https://github.com/{p['repo']}.git@{p['ref']}\")"; }
pip install -q -r tools/requirements.txt
pip install -q "e2a-framework @ $(pin core)"
pip install -q --no-deps "e2a-adapters @ $(pin core)#subdirectory=adapters" "e2a-managed-providers @ $(pin providers)" "e2a-orchestration @ $(pin orchestration)" "a2c-framework @ $(pin a2c)"
# the build quickstart runs the tests of the service it creates in that service's own environment
command -v poetry > /dev/null || pipx install "poetry>=2.0,<3"
