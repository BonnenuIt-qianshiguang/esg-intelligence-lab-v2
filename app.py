"""中国汽车行业ESG信息披露研究在线系统。"""
from __future__ import annotations

import hashlib
import importlib
import importlib.metadata
import importlib.util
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

# Root-level reviewed modules override the copies inside the runtime ZIP.
# This allows a small, reviewable patch to be deployed without replacing the
# binary ZIP, while keeping the actual data bundle and other modules intact.
for _module_name in ("latest_data.py", "latest_pages.py", "latest_issue_data.py"):
    _source = ROOT / _module_name
    _target = RUNTIME / _module_name
    if _source.is_file():
        if not _target.is_file() or _source.read_bytes() != _target.read_bytes():
            shutil.copy2(_source, _target)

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

# 兼容运行组件中的旧式 import fitz；同时显示云端真实依赖状态，避免盲目猜测。
_pdf_module = None
_pdf_errors = []
for _module_name in ("pymupdf", "fitz"):
    try:
        _pdf_module = importlib.import_module(_module_name)
        break
    except Exception as _exc:
        _pdf_errors.append(
            f"{_module_name}: {type(_exc).__name__}: {_exc}"
        )

if _pdf_module is None:
    try:
        _dist_version = importlib.metadata.version("PyMuPDF")
    except importlib.metadata.PackageNotFoundError:
        _dist_version = "未安装（distribution metadata not found）"
    _specs = {}
    for _name in ("pymupdf", "fitz"):
        try:
            _spec = importlib.util.find_spec(_name)
            _specs[_name] = None if _spec is None else _spec.origin
        except Exception as _exc:
            _specs[_name] = f"{type(_exc).__name__}: {_exc}"
    st.error("PDF处理引擎无法导入。下面是云端诊断信息，请据此修复。")
    st.code(
        f"Python: {sys.version}\n"
        f"PyMuPDF distribution: {_dist_version}\n"
        f"Module locations: {_specs}\n"
        f"Import attempts: {_pdf_errors}\n"
        f"requirements.txt: {(ROOT / 'requirements.txt').read_text(encoding='utf-8') if (ROOT / 'requirements.txt').is_file() else 'NOT FOUND'}",
        language="text",
    )
    st.stop()

sys.modules.setdefault("fitz", _pdf_module)

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(RUNTIME))

try:
    from research_pages import render
except Exception as exc:
    st.error(f"研究页面加载失败：{type(exc).__name__}: {exc}")
    st.exception(exc)
    st.stop()

st.markdown(
    "<style>.block-container{max-width:1380px;padding-top:1.8rem}"
    "h1,h2,h3{color:#173D45}</style>",
    unsafe_allow_html=True,
)
render()
