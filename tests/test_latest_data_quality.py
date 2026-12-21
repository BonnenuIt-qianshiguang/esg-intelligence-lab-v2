"""Regression checks for the 13-company evidence data and inventory."""
from __future__ import annotations
import sys, tempfile, zipfile, shutil
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = Path(tempfile.mkdtemp(prefix='esg_runtime_test_'))
with zipfile.ZipFile(ROOT / 'esg_research_runtime.zip') as archive:
    archive.extractall(RUNTIME)
for module_name in ('latest_data.py', 'latest_pages.py'):
    shutil.copy2(ROOT / module_name, RUNTIME / module_name)
sys.path.insert(0, str(RUNTIME))
from latest_data import load_latest, validate_latest, evidence_display_frame

errors = validate_latest()
assert not errors, errors

evidence = load_latest('evidence')
display = evidence_display_frame(evidence)
assert len(evidence) == len(display) == 130
assert display['数值核定状态'].value_counts().to_dict() == {'已核定': 89, '待复核': 41}
assert not ({'报告年度', '数值单位', '统计边界', '核算方法'} & set(display.columns))
assert display.loc[display['数值核定状态'] == '已核定', ['数值', '单位', 'PDF页', '原文证据', '来源链接']].notna().all().all()

inventory = load_latest('inventory')
assert len(inventory) == 43
assert inventory['来源链接'].notna().all()
assert inventory['来源链接'].astype(str).str.strip().ne('').all()

expected_links = {
    ('601238', '年报', 'GAC_2025_annual.pdf'): 'https://static.cninfo.com.cn/finalpage/2026-03-28/1225047542.PDF',
    ('601633', 'ESG', 'GWM_2025_ESG.pdf'): 'https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0327/2026032702258_c.pdf',
    ('600104', '年报', 'SAIC_2025_annual.pdf'): 'https://static.cninfo.com.cn/finalpage/2026-04-02/1225071780.PDF',
}
for (code, report_type, filename), url in expected_links.items():
    row = inventory[(inventory['证券代码'].astype(str) == code) &
                    (inventory['报告类型'] == report_type) &
                    (inventory['文件名'] == filename)]
    assert len(row) == 1, (code, report_type, filename, len(row))
    assert row.iloc[0]['来源链接'] == url
    assert str(row.iloc[0]['来源链接补录说明']).strip()

unverified_pairs = set(map(tuple, evidence.loc[pd.to_numeric(evidence['数值已核定'], errors='coerce').eq(0), ['证券代码', '指标']].astype(str).values))
gap_pairs = set(map(tuple, load_latest('gaps')[['证券代码', '指标']].astype(str).values))
assert len(unverified_pairs) == 41
assert len(gap_pairs) == 42
assert gap_pairs - unverified_pairs == {('000550', '因工死亡人数（按原表范围）')}
assert not (unverified_pairs - gap_pairs)

print('PASS latest data validation')
print('PASS 130 evidence rows; 89 verified; 41 pending')
print('PASS raw marker fields excluded from user-facing evidence export')
print('PASS all 43 inventory rows have source URLs')
print('PASS 3 supplemental source URLs and provenance notes')
print('PASS 42 review records = 41 pending positions + 1 supplementary review')
print('TOTAL 6 PASSED 0 FAILED')
