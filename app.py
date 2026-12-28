from pathlib import Path
import pandas as pd
import streamlit as st

from platform_core import ROOT, DATA_DIR, DATA_FILES, load_key, csv_bytes

st.set_page_config(page_title="汽车企业ESG研究平台", page_icon="🌱", layout="wide")
st.markdown("""
<style>
.block-container {max-width: 1500px; padding-top: 1.1rem; padding-bottom: 2rem}
[data-testid="stMetric"] {background: #f7faf9; border: 1px solid #e3ece8; padding: 12px 14px; border-radius: 12px}
.small-note {font-size: .88rem; color: #64748b}
</style>
""", unsafe_allow_html=True)

@st.cache_data(show_spinner=False)
def data(key, cache_version="V50.39-20261228-01"):
    # cache_version intentionally changes with the packaged data release.
    return load_key(key)

@st.cache_data(show_spinner=False)
def update_data(cache_version="V50.39-20261228-01"):
    return data("platform_update", cache_version)

def show_table(df, height=420):
    st.dataframe(df, use_container_width=True, hide_index=True, height=height)

def download_df(df, label, filename):
    st.download_button(label, csv_bytes(df), file_name=filename, mime="text/csv")

def metric_row(items):
    cols=st.columns(len(items))
    for c,(label,value,help_text) in zip(cols,items):
        c.metric(label,value,help=help_text)

def module(name):
    u=update_data()
    if "模块" not in u.columns:
        st.error("评分与核验数据文件格式不正确：缺少“模块”字段。请检查平台数据包版本。")
        return pd.DataFrame(columns=["项目", "数值或状态", "来源/说明", "核验状态"])
    labels=u["模块"].astype(str).str.strip()
    out=u.loc[labels.eq(name)].drop(columns=["模块"]).reset_index(drop=True)
    if out.empty:
        available="、".join(sorted(x for x in labels.unique() if x and x.lower()!="nan"))
        st.warning(f"暂未读取到“{name}”的数据。平台当前识别到的模块为：{available or '无'}。请刷新数据包或检查部署版本。")
    return out

def page_overview():
    st.title("中国汽车制造业2025年度ESG信息披露与实质风险研究")
    st.caption("以上交所第14号指引为主框架，适配深交所第17号指引，参考GRI与TNFD；自定义风险模型不代表官方MSCI评级。")
    evidence=data("evidence")
    metric_row([
        ("核心样本","50家","汽车制造业及产业链上市公司"),
        ("结构化证据","1,027条","V50.39映射证据池；评分数据另行核验"),
        ("49项候选单元","265/2,450","覆盖46家企业、29项要件"),
        ("本地PDF","38份","累计5,936个物理页"),
    ])
    st.divider()
    st.subheader("已完成的可复现评分")
    show_table(module("六家ESG评分"),300)
    show_table(module("17家G05G06评分"),420)
    st.subheader("关键研究边界")
    show_table(module("研究设计边界"),220)
    st.caption("进入评分的数据均保留来源链接与原文定位；自动候选映射单独展示，不直接转换为披露分数或风险分数。")

def page_companies():
    st.title("核心50家企业与结构化证据覆盖")
    core=data("core").copy()
    q=st.text_input("搜索企业名称或证券代码",key="company_q")
    if q:
        core=core[core.astype(str).apply(lambda c:c.str.contains(q,case=False,na=False)).any(axis=1)]
    show_table(core,500)
    st.caption("核心企业样本与候选证据覆盖是两个不同口径；未出现候选不代表企业未披露。")
    st.subheader("企业证据覆盖矩阵")
    show_table(data("company_matrix"),420)

def page_evidence():
    st.title("结构化ESG证据检索")
    df=data("evidence")
    c1,c2,c3=st.columns(3)
    companies=["全部"]+sorted(df["企业"].dropna().astype(str).unique().tolist())
    company=c1.selectbox("企业",companies)
    indicators=["全部"]+sorted(df["候选风险指标代码"].dropna().astype(str).unique().tolist())
    indicator=c2.selectbox("披露要件",indicators)
    tiers=["全部"]+sorted(df["证据来源级别_规范"].dropna().astype(str).unique().tolist())
    tier=c3.selectbox("来源等级",tiers)
    q=st.text_input("关键词（指标、披露值、报告定位、组织边界等）")
    out=df.copy()
    if company!="全部": out=out[out["企业"].astype(str)==company]
    if indicator!="全部": out=out[out["候选风险指标代码"].astype(str)==indicator]
    if tier!="全部": out=out[out["证据来源级别_规范"].astype(str)==tier]
    if q:
        mask=out.astype(str).apply(lambda c:c.str.contains(q,case=False,na=False)).any(axis=1)
        out=out[mask]
    st.write(f"筛选结果：{len(out):,} / {len(df):,} 条")
    show_table(out,560)
    download_df(out,"下载当前筛选证据","V50.39结构化证据筛选结果.csv")
    st.caption("本页展示平台基础可检索证据库；V50.39的1,027条映射证据明细另随最终研究工作簿提供。评分页仅使用已完成原文或计算复核的数据子集。")

def page_indicators():
    st.title("ESG风险指标、监管要件与TNFD价值链映射")
    indicators=data("indicator")
    c1,c2,c3=st.columns(3)
    dim=c1.selectbox("维度",["全部","E","S","G"])
    q=c2.text_input("搜索指标代码/名称/风险主题")
    chain=c3.selectbox("价值链环节",["全部"]+sorted(indicators["价值链位置"].dropna().astype(str).unique().tolist()))
    out=indicators.copy()
    if dim!="全部": out=out[out["维度"]==dim]
    if chain!="全部": out=out[out["价值链位置"].astype(str).str.contains(chain,regex=False,na=False)]
    if q:
        out=out[out.astype(str).apply(lambda c:c.str.contains(q,case=False,na=False)).any(axis=1)]
    show_table(out,500)
    st.subheader("36项实质风险指标候选覆盖")
    show_table(data("coverage"),320)
    st.caption("36项实质风险指标候选覆盖表与49项监管披露要件映射分属两套口径。")
    st.subheader("TNFD D/I/R/O汽车价值链问题库")
    diro=data("diro")
    d=st.selectbox("TNFD要素",["全部"]+sorted(diro["D/I/R/O"].dropna().astype(str).unique().tolist()))
    if d!="全部": diro=diro[diro["D/I/R/O"].astype(str)==d]
    show_table(diro,420)
    st.caption("D=依赖，I=影响，R=风险，O=机遇。问题库用于组织证据，不将关键词命中直接转换为企业级D/I/R/O得分。")

def page_scoring():
    st.title("已核验评分结果")
    st.subheader("六家共同样本E/S/G六指标相对风险暴露模型")
    show_table(module("六家ESG评分"),320)
    st.subheader("六家模型维度权重")
    show_table(module("六家ESG权重"),260)
    st.subheader("17家企业G05/G06集中依赖风险子指数")
    g=module("17家G05G06评分").copy()
    if not g.empty:
        g["风险暴露分"]=pd.to_numeric(g["数值或状态"],errors="coerce")
        st.bar_chart(g.set_index("项目")["风险暴露分"])
        show_table(g,420)
    st.subheader("17家模型客观权重")
    show_table(module("17家G05G06权重"),240)
    st.info("六家模型为E/S/G六指标探索性相对风险暴露；17家模型仅为G05/G06客户与供应商集中依赖子指数。两者均不是官方MSCI评级或全50家ESG总分。")

def page_crosscheck():
    st.title("年报与ESG报告交叉核验")
    st.subheader("六组同一事实核验")
    show_table(module("六组双报告核验"),320)
    st.caption("新泉股份、伯特利两家公司共六组事实：四组数值完全一致，两组单位换算后在报告展示精度内一致。")
    st.subheader("11家双报告样本候选筛查")
    show_table(module("11家双报告候选筛查"),260)
    st.caption("双边关键词/页码命中只表示定位候选，不等于同一事实已经一致。")
    st.subheader("四家补充企业报告发布状态与评分使用范围")
    show_table(module("四家报告状态"),380)

def page_multimodal():
    st.title("图像模态信息提取案例：无锡振华")
    st.markdown("对2025年可持续发展报告第16、23、24页进行页面渲染与视觉读取，形成12条环境和社会议题证据。")
    rows=[
      ["MM-001","一般工业固体废物","882.02吨","2024年513.57吨；同比+71.74%","第16页"],
      ["MM-002","有害废物","106.91吨","2024年165.87吨；同比-35.55%","第16页"],
      ["MM-003","废弃物总量","988.93吨","2024年679.44吨；同比+45.55%","第16页"],
      ["MM-004","废弃物排放强度","0.33吨/百万元收入","2024年0.27；同比+22.22%","第16页"],
      ["MM-005","职业健康培训时长","825.5小时","报告披露值","第23页"],
      ["MM-006","职业健康培训覆盖","411人次","人次不等于独立员工人数","第23页"],
      ["MM-007","因工死亡人数","0人","报告披露值","第23页"],
      ["MM-008","工伤人数","32人","2024年43人；同比-25.58%","第23页"],
      ["MM-009","因工伤损失工作日","591天","2024年1,169天；同比-49.44%","第23页"],
      ["MM-010","产品质量培训时长","2,961小时","报告披露值","第24页"],
      ["MM-011","产品质量培训覆盖","2,518人次","人次不等于独立员工人数","第24页"],
      ["MM-012","重大产品质量责任事故或召回","报告披露未发生","不扩大解释为零质量投诉","第24页"],
    ]
    show_table(pd.DataFrame(rows,columns=["编号","指标","2025年披露值","比较/解释","页码"]),520)
    st.caption("工伤人数缺少工时分母时不计算工伤率；培训人次不等于独立员工人数；废弃物总量需结合产量和强度解释。")

def page_pdf_audit():
    st.title("38份本地PDF原件恢复与文本提取")
    pdf=module("38份PDF复验")
    st.metric("PDF原件数量","38份")
    st.metric("累计物理页数","5,936页")
    st.caption("37份具有可提取原生文本；另有1份46页图像型PDF。低文本页不进入自动数值评分。")
    show_table(pdf,560)
    download_df(pdf,"下载38份PDF复验清单","V50.39_38份PDF复验清单.csv")

def page_quality():
    st.title("研究设计与质量控制")
    st.subheader("50家×49项披露要件候选映射")
    show_table(module("50家49要件映射"),240)
    st.caption("候选映射用于批量检索和定位，不直接计入披露充分性或风险评分；未出现候选不等于未披露。")
    st.subheader("评分数据来源复核")
    metric_row([
      ("六家基础来源","48条","原文定位与数值/计算复核完成"),
      ("17家G05/G06","34个值","年报原文逐项核对"),
      ("双报告事实核验","6组","4组精确、2组舍入一致"),
    ])
    st.subheader("研究解释边界")
    show_table(module("研究设计边界"),240)
    st.subheader("六家来源明细")
    show_table(module("六家48条来源复核"),480)

def page_downloads():
    st.title("研究数据与复现下载")
    evidence=data("evidence")
    update=update_data()
    st.download_button("下载V50.39结构化证据（CSV）",csv_bytes(evidence),file_name="V50.32_1021条基础证据库.csv",mime="text/csv")
    st.download_button("下载平台评分与核验数据（CSV）",csv_bytes(update),file_name="platform_update_v2.csv",mime="text/csv")
    st.markdown("[GitHub源代码仓库](https://github.com/BonnenuIt-qianshiguang/esg-intelligence-lab-v2)")
    st.code("pip install -r requirements.txt\npython 程序代码/ESG评分复现_最终版.py\nstreamlit run app.py",language="bash")
    st.caption("完整研究报告、Excel总表、展示PPT和原始PDF恢复清单随研究提交包提供。")

def page_legacy():
    st.title("历史三家企业案例（独立基准）")
    st.caption("历史样本保留为独立案例，不与当前核心50家样本或17家G05/G06子指数合并统计。")
    try:
        from v2_pages import render as render_legacy_2025
        render_legacy_2025()
    except Exception as e:
        st.error(f"历史案例暂时无法载入：{e}")
        st.caption("请检查data_2025目录及v2_pages.py。")

PAGES={
    "研究总览":page_overview,
    "核心企业样本":page_companies,
    "结构化证据检索":page_evidence,
    "指标体系与TNFD D/I/R/O":page_indicators,
    "已核验评分结果":page_scoring,
    "年报与ESG报告交叉核验":page_crosscheck,
    "图像视觉提取案例":page_multimodal,
    "PDF原件恢复与文本提取":page_pdf_audit,
    "研究设计与质量控制":page_quality,
    "研究数据与复现下载":page_downloads,
    "历史三家企业案例":page_legacy,
}

st.sidebar.title("ESG Intelligence Lab")
st.sidebar.caption("汽车企业2025年度ESG披露与实质风险研究")
selected=st.sidebar.radio("研究模块",list(PAGES.keys()),index=0)
st.sidebar.divider()
st.sidebar.caption("研究口径：自动候选≠已确认披露；披露充分性≠实际风险；自定义研究≠官方MSCI评级。")
PAGES[selected]()
