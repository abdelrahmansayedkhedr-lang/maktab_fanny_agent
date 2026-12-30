"""Bundle the real catalog, without probing the build host for installed agents."""

import json
import shutil
import sys
from pathlib import Path

app = Path(__file__).resolve().parent
root = app.parent
sys.path.insert(0, str(root))
from core.local_agents import (
    get_cloud_catalog,
    CLI_AGENTS,
    CLOUD_COLLAPSED_COUNT,
    LOCAL_COLLAPSED_COUNT,
)

out = app / "www"
out.mkdir(exist_ok=True)
for file in ["erth_onboarding.css", "erth_onboarding.js", "erth_logo_pro.jpg", "dome.svg"]:
    (out / "static").mkdir(exist_ok=True)
    shutil.copy(root / "static" / file, out / "static")
shutil.copytree(root / "fonts", out / "fonts", dirs_exist_ok=True)
shutil.copy(app / "index.html", out / "index.html")
catalog = dict(
    cloud=get_cloud_catalog(),
    local=[dict(id=a, label=b, cmd=c) for a, b, c, *_ in CLI_AGENTS],
    cloud_collapsed=CLOUD_COLLAPSED_COUNT,
    local_collapsed=LOCAL_COLLAPSED_COUNT,
    custom=[],
)
(out / "catalog.js").write_text(
    "window.ERTH_OFFLINE=" + json.dumps(catalog) + ";", encoding="utf8"
)
