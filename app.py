"""中国汽车行业ESG信息披露研究在线系统。"""
from __future__ import annotations

import hashlib
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

import streamlit as st

st.set_page_config(
    page_title="中国汽车行业ESG信息披露研究",
    page_icon="🌿",
    layout="wide",
)

ROOT = Path(__file__).resolve().parent
BUNDLE = ROOT / "esg_research_runtime.zip"

if not BUNDLE.is_file():
    st.error(
        "研究系统运行组件尚未上传：请在当前部署分支根目录添加 "
        "esg_research_runtime.zip。原网站和 main 分支未受影响。"
    )
    st.stop()

digest = hashlib.sha256(BUNDLE.read_bytes()).hexdigest()
RUNTIME = Path(tempfile.gettempdir()) / f"esg_research_runtime_{digest[:16]}"

if not (RUNTIME / "research_pages.py").is_file():
    shutil.rmtree(RUNTIME, ignore_errors=True)
    RUNTIME.mkdir(parents=True, exist_ok=True)
    try:
        with zipfile.ZipFile(BUNDLE) as archive:
            archive.extractall(RUNTIME)
    except Exception as exc:
        st.error(f"运行组件解压失败：{type(exc).__name__}: {exc}")
        st.stop()

# 行业工作簿放在运行目录内，避免临时运行目录与仓库根目录路径不一致。
industry_source = ROOT / "data_industry" / "行业采集与核验.xlsx"
industry_target = RUNTIME / "data_industry" / "行业采集与核验.xlsx"
if industry_source.is_file():
    industry_target.parent.mkdir(parents=True, exist_ok=True)
    if (
        not industry_target.is_file()
        or hashlib.sha256(industry_target.read_bytes()).hexdigest()
        != hashlib.sha256(industry_source.read_bytes()).hexdigest()
    ):
        shutil.copy2(industry_source, industry_target)

# 研究页面从运行目录定位报告；将仓库中的正式报告复制到该目录并使用网页展示名。
report_source = ROOT / "research_docs" / "2025中国汽车企业双报告研究_正式报告.pdf"
report_target = RUNTIME / "research_docs" / "中国汽车行业ESG信息披露研究.pdf"
if report_source.is_file():
    report_target.parent.mkdir(parents=True, exist_ok=True)
    if (
        not report_target.is_file()
        or hashlib.sha256(report_target.read_bytes()).hexdigest()
        != hashlib.sha256(report_source.read_bytes()).hexdigest()
    ):
        shutil.copy2(report_source, report_target)

# PyMuPDF的规范导入名是pymupdf；旧运行组件仍使用import fitz。
# 在导入研究页面前注册兼容别名，避免不同Python/打包环境下找不到fitz。
try:
    import pymupdf as _pymupdf
    sys.modules.setdefault("fitz", _pymupdf)
except ImportError as exc:
    st.error(
        "PDF处理依赖PyMuPDF未安装。请检查requirements.txt中的 "
        "PyMuPDF版本及云端依赖安装日志。"
    )
    st.stop()

# 运行组件优先；原仓库保留的 v2_data.py 和 data_2025 工作簿作为评分基准。
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(RUNTIME))

try:
    from research_pages import render
except Exception as exc:
    st.error(f"研究页面加载失败：{type(exc).__name__}: {exc}")
    st.stop()

st.markdown(
    "<style>.block-container{max-width:1380px;padding-top:1.8rem}"
    "h1,h2,h3{color:#173D45}</style>",
    unsafe_allow_html=True,
)
render()
