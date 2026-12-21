"""Deployment preflight for the 13-company research website."""
from __future__ import annotations
import sys
import tempfile
import zipfile
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BUNDLE = ROOT / "esg_research_runtime.zip"
INDUSTRY = ROOT / "data_industry" / "行业采集与核验.xlsx"
BASELINE = ROOT / "data_2025" / "三家企业评分与核验基准.xlsx"

try:
    import pymupdf as fitz
except ImportError as exc:
    raise SystemExit(
        "缺少PDF处理依赖PyMuPDF。请先执行：python -m pip install -r requirements.txt"
    ) from exc
print(f"PASS PDF处理依赖 PyMuPDF {getattr(fitz, 'VersionBind', 'installed')}")

missing = [str(p.relative_to(ROOT)) for p in (BUNDLE, INDUSTRY, BASELINE) if not p.is_file()]
if missing:
    raise SystemExit("缺少部署文件：" + "、".join(missing))

runtime = Path(tempfile.mkdtemp(prefix="esg_preflight_"))
with zipfile.ZipFile(BUNDLE) as archive:
    archive.extractall(runtime)
assert (runtime / "research_pages.py").is_file()
assert (runtime / "esg_web_data_bundle.json.gz").is_file()
# Match app.py: the reviewed root modules override their packaged copies.
for module_name in ("latest_data.py", "latest_pages.py"):
    shutil.copy2(ROOT / module_name, runtime / module_name)
(runtime / "data_industry").mkdir(exist_ok=True)
shutil.copy2(INDUSTRY, runtime / "data_industry" / INDUSTRY.name)

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(runtime))

from baseline_data import validate as validate_baseline
from latest_data import validate_latest, evidence_display_frame, load_latest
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

visible = evidence_display_frame()
unsafe = {"报告年度", "数值单位", "统计边界", "核算方法"} & set(visible.columns)
if unsafe:
    checks["逐项证据展示字段安全"] = [f"仍显示原始标记列：{sorted(unsafe)}"]
else:
    checks["逐项证据展示字段安全"] = []
if len(load_latest("inventory")) != 43:
    checks["43份原件清单"] = ["原件行数不为43"]
else:
    checks["43份原件清单"] = []

for label, errors in checks.items():
    if label in {"逐项证据展示字段安全", "43份原件清单"}:
        print(("FAIL" if errors else "PASS"), label, errors if errors else "")
if any(checks.values()):
    raise SystemExit(1)
print("TOTAL 5 PASSED 0 FAILED")
