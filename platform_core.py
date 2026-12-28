from __future__ import annotations
from pathlib import Path
import pandas as pd
import base64, io, zipfile

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
DOWNLOAD_DIR = ROOT / "downloads"

DATA_FILES = {
    "core": "V50.12_Article3主体筛查.csv",
    "indicator": "V50.13_ESG风险指标库.csv",
    "diro": "V50.13_TNFD_DIRO汽车价值链指标库.csv",
    "evidence": "V50.32_1021条证据平台轻量版.csv",
    "coverage": "V50.14_36项风险指标候选覆盖汇总.csv",
    "company_matrix": "V50.32_企业覆盖矩阵平台轻量版.csv",
    "p1": "V50.32_P1_235条全量合并审计_平台轻量版.csv",
    "pdf_audit": "V50.32_38份PDF原件独立复验.csv",
    "extension_audit": "V50.32_2775条候选页码与摘录核验_平台轻量版.csv",
    "extension_candidates": "V50.32_2775条候选页码与摘录核验_平台轻量版.csv",
    "pair_matrix": "V50.18_11家扩展样本_17指标双报告候选矩阵.csv",
    "g05g06": "V50.28_G05_G06治理风险24家数据.csv",
    "g_weights": "V50.28_G05_G06熵权与CRITIC客观赋权.csv",
    "g_dimension_weights": "V50.28_G维度权重约束与剩余分配.csv",
    "g07": "V50.31_G07_直接材料成本暴露20家候选.csv",
    "g07_scenarios": "V50.31_G07_5pct与10pct价格冲击情景.csv",
    "g14": "V50.30_G14_20家董事会独立性候选数据.csv",
    "annual_crosscheck": "V50.32_四家年报交叉核验11项.csv",
    "annual_crosscheck21": "V50.32_四家年报交叉核验21项.csv",
    "esg_sources4": "V50.32_四家ESG官方来源状态.csv",
    "candidates106": "V50.32_四家106条候选复核状态_平台轻量版.csv",
    "audit_summary": "V50.32_全量核验摘要.csv",
    "g_summary": "V50.32_G05_G06_G07_G14核验摘要.csv",
    "gri305_note": "V50.32_GRI305专项资料定位记录.csv",
    "progress": "V50.32_项目进度与交付验收.csv",
    "platform_update": "platform_update_v2.csv",
}


def ensure_data_bundle() -> None:
    """Extract base data once and refresh the versioned supplemental tables when the app is updated."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    sentinel = DATA_DIR / DATA_FILES["core"]
    bundle = ROOT / "data_bundle.b64"
    if not sentinel.exists() and bundle.exists():
        raw = base64.b64decode(bundle.read_bytes())
        with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
            zf.extractall(DATA_DIR)

    # A file-exists-only check can leave an obsolete platform_update_v2.csv in a
    # persistent Streamlit Cloud container. Use a version marker so a new app
    # release overwrites stale supplemental data and refreshes the score tables.
    patch_bundle = ROOT / "data_patch_bundle.b64"
    patch_marker = DATA_DIR / ".data_patch_bundle_version"
    patch_version = "V50.39-20261228-01"
    applied_version = patch_marker.read_text(encoding="utf-8").strip() if patch_marker.exists() else ""
    if patch_bundle.exists() and applied_version != patch_version:
        patch_raw = base64.b64decode(patch_bundle.read_bytes())
        with zipfile.ZipFile(io.BytesIO(patch_raw), "r") as zf:
            zf.extractall(DATA_DIR)
        expected = DATA_DIR / DATA_FILES["platform_update"]
        if not expected.exists():
            raise FileNotFoundError(f"补充数据包未包含评分结果文件：{expected.name}")
        patch_marker.write_text(patch_version, encoding="utf-8")


def locate_data(name: str) -> Path:
    """Resolve a CSV from the deployed data folder; supports plain and gzip CSV."""
    ensure_data_bundle()
    candidate = DATA_DIR / name
    if candidate.exists():
        return candidate
    gz = DATA_DIR / (name + ".gz")
    if gz.exists():
        return gz
    raise FileNotFoundError(f"数据文件不存在：{candidate.name}")


def load_csv(name: str, **kwargs) -> pd.DataFrame:
    p = locate_data(name)
    defaults = {"encoding": "utf-8-sig", "dtype": str, "keep_default_na": False}
    defaults.update(kwargs)
    return pd.read_csv(p, **defaults)


def load_key(key: str) -> pd.DataFrame:
    return load_csv(DATA_FILES[key])


def csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")


def filter_frame(df: pd.DataFrame, query: str = "", columns=None) -> pd.DataFrame:
    if not query:
        return df
    cols = columns or list(df.columns)
    cols = [c for c in cols if c in df.columns]
    if not cols:
        return df
    q = str(query).strip().lower()
    mask = pd.Series(False, index=df.index)
    for col in cols:
        mask |= df[col].astype(str).str.lower().str.contains(q, regex=False, na=False)
    return df.loc[mask].copy()


def safe_int(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce").fillna(0).astype(int)


def make_runtime_audit() -> pd.DataFrame:
    """One-pass data audit using the packaged, already independently checked PDF manifests."""
    checks = []
    def add(name, actual, expected, passed, note, status_override=None):
        status = status_override if status_override else ("通过" if passed else "待处理/异常")
        checks.append({"检查项": name, "实际结果": actual, "基准": expected,
                       "状态": status, "说明": note})
    core = load_key("core")
    evidence = load_key("evidence")
    indicators = load_key("indicator")
    diro = load_key("diro")
    p1 = load_key("p1")
    pdf = load_key("pdf_audit")
    ext = load_key("extension_audit")
    g07 = load_key("g07")
    g14 = load_key("g14")
    g05g06 = load_key("g05g06")
    summary = load_key("audit_summary")

    core_codes = set(core["证券代码"].astype(str).str.zfill(6))
    ev_codes = set(evidence["code6"].astype(str).str.zfill(6))
    missing = sorted(core_codes - ev_codes)
    add("核心候选池", f"{len(core)}家/{core['证券代码'].nunique()}个唯一代码", "50家",
        len(core) == 50 and core["证券代码"].nunique() == 50, "候选池不等于已完成Article 3准入核验")
    add("结构化核心证据", f"{len(evidence)}行/{evidence['evidence_id'].nunique()}个唯一ID/{evidence['企业'].nunique()}家",
        "1021行/46家", len(evidence) == 1021 and evidence["evidence_id"].nunique() == 1021 and evidence["企业"].nunique() == 46,
        "四家待补企业不在当前1021行中；不代表未披露")
    add("核心待补企业", f"{len(missing)}家", "4家", len(missing) == 4,
        "按代码差集复算，不使用名称猜测")
    add("指标体系", f"{len(indicators)}项；E{(indicators['维度']=='E').sum()}/S{(indicators['维度']=='S').sum()}/G{(indicators['维度']=='G').sum()}",
        "36项；E14/S8/G14", len(indicators) == 36, "上交所第14号为主，适配深交所第17号和北交所第11号")
    add("TNFD DIRO", f"{len(diro)}项", "18项", len(diro) == 18, "D/I/R/O进入价值链问题与指标设计")
    add("P1队列", f"{len(p1)}条/{p1['evidence_id'].nunique()}个唯一ID", "235条", len(p1) == 235 and p1["evidence_id"].nunique() == 235,
        "234条进入来源审查批次；EV-1018待补证")
    add("PDF原件复验", f"{len(pdf)}份；SHA通过{(pdf['SHA256一致'].astype(str).str.lower()=='true').sum()}；页数通过{(pdf['物理页数一致'].astype(str).str.lower()=='true').sum()}",
        "38/38", len(pdf) == 38 and (pdf["SHA256一致"].astype(str).str.lower() == "true").all() and (pdf["物理页数一致"].astype(str).str.lower() == "true").all(),
        "20份PDF增补包为38份原件的子集")
    add("扩展样本逐页追溯", f"{len(ext)}条；SHA通过{(ext['SHA256一致'].astype(str).str.lower()=='true').sum()}；页码有效{(ext['页码有效'].astype(str).str.lower()=='true').sum()}",
        "2775条", len(ext) == 2775 and (ext["SHA256一致"].astype(str).str.lower() == "true").all() and (ext["页码有效"].astype(str).str.lower() == "true").all(),
        "程序级追溯通过不等于全部候选内容已人工签核")
    add("G05/G06候选", f"{len(g05g06)}家", "24家", len(g05g06) == 24, "仅为两个治理集中度指标的子指数试算")
    add("G07候选", f"{len(g07)}家", "20家", len(g07) == 20, "16直接披露、4复算；价格冲击是静态情景")
    add("G14候选", f"{len(g14)}家", "20家", len(g14) == 20, "19家可复算；董事会结构不等于监督有效性")
    add("指标映射覆盖", "437/1021行已映射；584行未映射", "1021行均需完成适用指标映射", False, "未映射不等于未披露；当前映射覆盖约42.8%。", status_override="部分覆盖")
    add("Article 3适用性", "1家已确认应披露；49家仍有至少一项路径待核", "50家逐家确认指数持续纳入/境外上市身份", False, "核心样本30家上交所、20家深交所；不能将所有上市公司均判为强制披露。", status_override="待核")
    add("TNFD D/I/R/O企业级评分", "18项问题库；36项指标有D/I/R/O映射；企业级实测评分0", "D/I/R/O进入企业指标与评分步骤", False, "D/I/R/O已进入问题库和指标字段，但尚无企业级完整实测评分。", status_override="未完成")
    add("双报告同口径一致性", "四家年报11项事实核验；11家扩展样本187行关键词候选；完整同口径分母0", "企业级年报与ESG报告同口径比较", False, "关键词同时命中不等于数值一致；四家ESG报告本地原件未取得。", status_override="部分完成")
    add("多模态图像案例", "无锡振华12条图像视觉提取证据；3个PDF物理页", "至少完成一个图像/音视频案例（鼓励拓展）", True, "原件34页，SHA已核；目前无音频/视频实验。", status_override="案例完成")
    add("GRI 305专项矩阵", "历史记录17家/510行；当前包未找到原始510行矩阵", "可独立读取并追溯510行原始矩阵", False, "不补造历史矩阵；当前仅保留历史范围说明，510行不纳入本轮可核验数据。", status_override="待恢复源表")
    add("核心样本计数异常", "宇通客车一行未映射数为-1", "未映射行数不得为负", False, "历史行数与映射行数出现1行差异，需回查源表；平台展示已标注异常。", status_override="待回查")
    add("人工最终签核", "0条P1最终签核；候选指标均待签核", "逐条人工核验后方可准入", False, "来源追溯通过不等于内容签核通过。", status_override="未完成")
    add("正式风险评分准入", "0家/0条正式准入", "完成原件、页码、单位、组织边界、口径和人工签核", False, "当前不发布企业正式风险排名或官方MSCI评级。", status_override="未准入")
    return pd.DataFrame(checks)