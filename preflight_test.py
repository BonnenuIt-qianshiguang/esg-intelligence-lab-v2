"""Deployment preflight for the 13-company research website."""
from __future__ import annotations
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BUNDLE = ROOT / "esg_research_runtime.zip"
INDUSTRY = ROOT / "data_industry" / "行业采集与核验.xlsx"
BASELINE = ROOT / "data_2025" / "三企业V6双报告与评分收尾核验.xlsx"

missing = [str(p.relative_to(ROOT)) for p in (BUNDLE, INDUSTRY, BASELINE) if not p.is_file()]
if missing:
    raise SystemExit("缺少部署文件：" + "、".join(missing))

runtime = Path(tempfile.mkdtemp(prefix="esg_preflight_"))
with zipfile.ZipFile(BUNDLE) as archive:
    archive.extractall(runtime)
assert (runtime / "research_pages.py").is_file()
assert (runtime / "esg_web_data_bundle.json.gz").is_file()
(runtime / "data_industry").mkdir(exist_ok=True)
import shutil
shutil.copy2(INDUSTRY, runtime / "data_industry" / INDUSTRY.name)

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(runtime))

from baseline_data import validate as validate_baseline
from latest_data import validate_latest
from industry_data import validate_industry

checks = {
    "原三家限定评分基准": validate_baseline(),
    "13家企业及规则数据": validate_latest(),
    "历史行业台账": validate_industry(),
}
for label, errors in checks.items():
    if errors:
        print("FAIL", label, errors)
    else:
        print("PASS", label)
if any(checks.values()):
    raise SystemExit(1)
print("TOTAL 3 PASSED 0 FAILED")
