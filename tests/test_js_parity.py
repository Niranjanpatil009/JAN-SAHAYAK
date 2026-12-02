"""Proves the show/hide rules behave identically in Python (server) and JavaScript (browser)."""
import itertools, json, shutil, subprocess
from pathlib import Path
import pytest
from apps.profiles import spec

ROOT = Path(__file__).resolve().parent.parent
node = shutil.which("node")


def referenced(rule):
    if "all" in rule or "any" in rule: return set().union(*(referenced(r) for r in rule.get("all", rule.get("any"))))
    return {rule["f"]}


def cases():
    out = []
    for f in spec.FIELDS:
        if not f.show: continue
        refs = sorted(referenced(f.show))
        pools = [[v for v, _l in spec.BY_KEY[r].options] + ["", "zzz"] for r in refs]
        for combo in itertools.product(*pools):
            out.append({"rule": f.show, "values": dict(zip(refs, combo))})
    return out


@pytest.mark.skipif(not node, reason="Node.js not installed")
def test_python_and_javascript_rule_evaluators_agree():
    cs = cases()
    assert len(cs) > 400
    r = subprocess.run([node, str(ROOT / "tests/js/eval_cases.js")], input=json.dumps(cs), capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr
    js = json.loads(r.stdout)
    wrong = [c for c, j in zip(cs, js) if spec.evaluate(c["rule"], c["values"]) != j]
    assert not wrong, wrong[:3]
