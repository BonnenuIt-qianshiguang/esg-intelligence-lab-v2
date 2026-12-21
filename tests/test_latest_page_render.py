"""Mock-render the 13-company page to verify its visible tables and caveats."""
from __future__ import annotations
import sys, tempfile, types, zipfile, shutil
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = Path(tempfile.mkdtemp(prefix='esg_page_test_'))
with zipfile.ZipFile(ROOT / 'esg_research_runtime.zip') as archive:
    archive.extractall(RUNTIME)
for module_name in ('latest_data.py', 'latest_pages.py', 'latest_issue_data.py'):
    shutil.copy2(ROOT / module_name, RUNTIME / module_name)

class Ctx:
    def __enter__(self): return self
    def __exit__(self, *args): return False

class DummyCol(Ctx):
    def __getattr__(self, name):
        if name in {'metric','caption','write','markdown','info','warning','success','error','dataframe','download_button'}:
            return lambda *a, **k: None
        if name == 'multiselect': return lambda *a, **k: []
        if name == 'text_input': return lambda *a, **k: ''
        return lambda *a, **k: None

class FakeStreamlit(types.ModuleType):
    def __init__(self):
        super().__init__('streamlit')
        self.session_state = {}
        self.frames = []
        self.messages = []
    def __getattr__(self, name):
        if name in {'subheader','caption','markdown','info','warning','write','success','error'}:
            return lambda *a, **k: self.messages.append((name, str(a[0]) if a else ''))
        if name == 'dataframe':
            return lambda df, *a, **k: self.frames.append(df.copy() if isinstance(df, pd.DataFrame) else df)
        if name == 'download_button': return lambda *a, **k: None
        if name == 'columns': return lambda n, *a, **k: [DummyCol() for _ in range(n if isinstance(n, int) else len(n))]
        if name == 'tabs': return lambda labels, *a, **k: [Ctx() for _ in labels]
        if name in {'spinner','expander','container'}: return lambda *a, **k: Ctx()
        if name == 'selectbox': return lambda label, options, *a, **k: list(options)[0] if options else None
        if name == 'multiselect': return lambda *a, **k: []
        if name == 'text_input': return lambda *a, **k: ''
        if name == 'file_uploader': return lambda *a, **k: None
        if name == 'button': return lambda *a, **k: False
        return lambda *a, **k: None

st = FakeStreamlit()
sys.modules['streamlit'] = st
sys.path.insert(0, str(RUNTIME))
from latest_pages import render_latest
render_latest()

evidence_view = next(df for df in st.frames if isinstance(df, pd.DataFrame) and '数值核定状态' in df.columns)
assert len(evidence_view) == 130
assert not ({'报告年度','数值单位','统计边界','核算方法'} & set(evidence_view.columns))
inventory_view = next(df for df in st.frames if isinstance(df, pd.DataFrame) and '来源链接补录说明' in df.columns)
assert inventory_view['来源链接'].notna().all()
gaps_view = next(df for df in st.frames if isinstance(df, pd.DataFrame) and '复核分类' in df.columns)
assert len(gaps_view) == 42
assert any('42条记录不等于42个未核定研究位置' in msg for _, msg in st.messages)
assert any('万向钱潮当前0/10' in msg for _, msg in st.messages)

issue_view = next(df for df in st.frames if isinstance(df, pd.DataFrame) and '议题序号' in df.columns and '在线定量记录数' in df.columns)
issue_rows = issue_view.set_index('议题序号')
assert int(issue_rows.loc[2, '在线定量记录数']) == 21
assert int(issue_rows.loc[6, '在线定量记录数']) == 19
assert int(issue_rows.loc[7, '在线定量记录数']) == 16
assert int(issue_rows.loc[12, '定性证据记录数']) == 3
assert int(issue_rows.loc[12, '覆盖企业数']) == 2
assert int(issue_rows.loc[17, '本地定量记录数']) == 98
assert int(issue_rows.loc[17, '在线定量记录数']) == 51
assert int(issue_rows.loc[20, '本地定量记录数']) == 2
assert int(issue_rows.loc[20, '在线定量记录数']) == 3
assert any('多议题记录可在多个议题重复计数' in msg for _, msg in st.messages)

print('PASS latest page mock render')
print('PASS evidence table excludes raw metadata markers')
print('PASS inventory table includes source URL provenance notes')
print('PASS gap count and Wanxiang caveats rendered')
print('TOTAL 4 PASSED 0 FAILED')
