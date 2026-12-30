#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Use a clean checkout. selftest regenerates the sample and creates outputs.
python -m compileall -q agents ai api core monitoring rag tools webapp.py desktop.py
python main.py --selftest
for suite in verify_exports verify_provider_local rag_TEST engineering_TEST downloads_TEST link_TEST community_TEST; do
    python "tools/$suite.py"
done
python tools/acceptance_TEST.py
if [[ $# -gt 0 ]]; then
    python tools/knowledge_ui_TEST.py "$1"
    python tools/check_release.py "$1"
fi
