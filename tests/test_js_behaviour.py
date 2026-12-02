"""Runs the real browser script (profile_form.js) against real Django-rendered pages inside jsdom.
Needs Node + jsdom:  npm install --no-save jsdom   (skipped automatically when unavailable)."""
import json, shutil, subprocess
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parent.parent
node = shutil.which("node")
has_jsdom = bool(node) and subprocess.run([node, "-e", "require('jsdom')"], capture_output=True, cwd=ROOT).returncode == 0


@pytest.mark.skipif(not has_jsdom, reason="Node.js + jsdom not installed")
@pytest.mark.django_db
def test_profile_form_javascript_behaviour(citizen, client, tmp_path):
    for n in (1, 2, 3, 5, 6, 7):
        (tmp_path / f"step{n}.html").write_text(client.get(f"/profile/step/{n}/").content.decode(), encoding="utf-8")
    r = subprocess.run([node, str(ROOT / "tests/js/form_behaviour.js"), str(tmp_path)], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout.strip().splitlines()[-1])
    assert out["checks"] >= 25 and not out["failures"], out["failures"]
