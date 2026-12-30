"""Package only tracked release sources from HEAD, never user data."""

from pathlib import Path
import subprocess
import io
import zipfile

root = Path(__file__).resolve().parents[1]
out = root / "distribution/ERTH-Windows.zip"
out.parent.mkdir(exist_ok=True)
files = "agents ai api tools/pyrevit_gen.py asd_addin core fonts monitoring prompts rag revit_addin static desktop.py desktop.bat setup_python.bat config.json requirements.txt webapp.py main.py make_demo.py demo_plan.dxf install_windows.ps1 run.bat README.md README_REVIT_AR.md DESIGN_SYSTEM.md AI_ARCHITECTURE.md ERTH_APK_INSTALL_AR.md .env.example SYSTEM_DESIGN.md".split()
data = subprocess.check_output(
    ["git", "archive", "--format=zip", "HEAD", *files], cwd=root
)
with zipfile.ZipFile(io.BytesIO(data)) as z:
    for p in z.namelist():
        assert not set(Path(p).parts).intersection(
            {
                ".env",
                ".access_token",
                ".erth_sessions.json",
                "agent_assignments.json",
                "__pycache__",
                "output",
                "uploads",
            }
        )
out.write_bytes(data)
print(out, len(data))
