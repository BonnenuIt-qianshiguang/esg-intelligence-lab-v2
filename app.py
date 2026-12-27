from pathlib import Path
import pandas as pd
import streamlit as st

from platform_core import ROOT, DATA_DIR, DOWNLOAD_DIR, DATA_FILES, load_key, csv_bytes, filter_frame, make_runtime_audit

st.set_page_config(page_title="汽车企业 ESG 风险研究平台", page_icon="🌱", layout="wide")
st.markdown("""
<style>
.block-container {max-width: 1500px; padding-top: 1.2rem; padding-bottom: 2.5rem}
[data-testid="stMetric"] {background: #f7faf9; border: 1px solid #e3ece8; padding: 12px 14px; border-radius: 12px}
.small-note {font-size: .88rem; color: #64748b}
</style>
""", unsafe_allow_html=True)

@st.cache_data(show_spinner=False)
def data(key):
    return load_key(key)

@st.cache_data(show_spinner=False)
def csv_file(name):
    p=DATA_DIR/name
    if not p.exists() and (DATA_DIR/(name+".gz")).exists(): p=DATA_DIR/(name+".gz")
    return p.read_bytes() if p.exists() else None


def show_table(df, height=420):
    st.dataframe(df, use_container_width=True, hide_index=True, height=height)


def download_df(df, label, filename):
    st.download_button(label, csv_bytes(df), file_name=filename, mime="text/csv")


def metric_row(items):
    cols=st.columns(len(items))
    for c,(label,value,help_text) in zip(cols,items): c.metric(label,value,help=help_text)


def page_overview():
    st.title("2025年度中国汽车制造业 ESG 风险与披露研究")
    st.caption("上交所第14号指引为主框架，适配深交所第17号、北交所第11号，并映射GRI；MSCI仅作为课堂参考，不代表官方评级。")
    core=data("core"); ev=data("evidence"); p1=data("p1"); pdf=data("pdf_audit"); ext=data("extension_audit")
    metric_row([
        ("核心候选企业",f"{len(core)}家","候选池，不等于Article 3准入全部完成"),
        ("已结构化企业",f"{ev['企业'].nunique()}家","1021行历史结构化证据"),
        ("结构化证据",f"{len(ev):,}行","唯一证据ID 1021个"),
        ("P1来源审查覆盖",f"{(p1['V50.32_是否纳入来源审计'].astype(str).str.lower()=='true').sum()}/235","234条已有来源审查批次，1条待补证"),
        ("PDF原件复验",f"{(pdf['SHA256一致'].astype(str).str.lower()=='true').sum()}/{len(pdf)}","SHA256与物理页数复验"),
    ])
    st.divider()
    matrix=data("company_matrix")
    mapped=pd.to_numeric(matrix.get("已映射候选风险证据行数",pd.Series(dtype=float)),errors="coerce").fillna(0).sum()
    unmapped=pd.to_numeric(matrix.get("未映射历史证据行数",pd.Series(dtype=float)),errors="coerce").fillna(0).sum()
    metric_row([("已映射候选证据",f"{int(mapped):,}行","按36项指标库映射"),("尚未映射历史证据",f"{int(unmapped):,}行","需要补映射，不等于未披露")])
    c1,c2=st.columns([1.15,1])
    with c1:
        st.subheader("研究结构")
        st.markdown("""
        - **核心样本：**50家汽车制造业及产业链企业，46家已有结构化证据，4家待补。
        - **指标体系：**36项风险指标，E14、S8、G14；另有18项TNFD价值链D/I/R/O问题库。
        - **风险实证：**G05供应商集中度、G06客户集中度、G07原材料成本暴露、G14董事会独立性。
        - **独立扩展样本：**11家企业、17项候选指标、2,775条候选记录；与核心50家独立统计。
        """)
    with c2:
        st.subheader("严格状态提醒")
        st.warning("正式风险评分尚未准入。当前候选证据需要人工签核、组织边界核验和风险财务传导复核；平台不发布官方MSCI评级。")
        st.info("38份原始PDF已独立复验通过；20份PDF增补包是38份原件的子集，不重复计数。")
    st.subheader("最新集中核验结果")
    show_table(data("audit_summary"),380)


def page_companies():
    st.title("核心50家企业与结构化证据")
    core=data("core"); ev=data("evidence")
    q=st.text_input("搜索企业名称或证券代码",key="company_q")
    if q: core=filter_frame(core,q,["证券代码","企业","上市地","Article3整体初筛状态"])
    show_table(core,520)
    st.caption("候选池筛选状态与结构化证据覆盖是两个不同口径。")
    missing=data("company_matrix")
    st.subheader("证据覆盖矩阵")
    show_table(missing,440)
    st.subheader("当前4家待补企业")
    show_table(data("progress").query("模块 == '核心样本'"),180) if "模块" in data("progress").columns else show_table(pd.DataFrame({"待补企业": ["中通客车","襄阳轴承","和胜股份","凌云股份"]}),160)


def page_evidence():
    st.title("1021条结构化证据检索")
    df=data("evidence")
    c1,c2,c3=st.columns(3)
    companies=["全部"]+sorted(df["企业"].unique().tolist())
    company=c1.selectbox("企业",companies)
    indicators=["全部"]+sorted(df["候选风险指标代码"].dropna().unique().tolist())
    indicator=c2.selectbox("风险指标",indicators)
    tier_options=["全部"]+sorted(df["证据来源级别_规范"].dropna().unique().tolist())
    tier=c3.selectbox("来源等级",tier_options)
    q=st.text_input("关键词（证据内容、报告定位、组织边界等）")
    out=df.copy()
    if company!="全部": out=out[out["企业"]==company]
    if indicator!="全部": out=out[out["候选风险指标代码"]==indicator]
    if tier!="全部": out=out[out["证据来源级别_规范"]==tier]
    if q: out=filter_frame(out,q)
    st.write(f"筛选结果：{len(out):,} / {len(df):,} 条")
    show_table(out,560)
    download_df(out,"下载当前筛选证据","V50.32_证据筛选.csv")


def page_indicators():
    st.title("36项ESG风险指标与TNFD价值链映射")
    indicators=data("indicator")
    c1,c2,c3=st.columns(3)
    dim=c1.selectbox("维度",["全部","E","S","G"])
    q=c2.text_input("搜索指标代码/名称/风险主题")
    chain=c3.selectbox("价值链环节",["全部"]+sorted(indicators["价值链位置"].dropna().unique().tolist()))
    out=indicators.copy()
    if dim!="全部": out=out[out["维度"]==dim]
    if chain!="全部": out=out[out["价值链位置"].str.contains(chain,regex=False,na=False)]
    if q: out=filter_frame(out,q)
    show_table(out,520)
    st.subheader("36项指标候选覆盖情况")
    coverage=data("coverage").copy()
    if "候选证据行数" in coverage.columns:
        coverage["候选证据行数"]=pd.to_numeric(coverage["候选证据行数"],errors="coerce").fillna(0)
        st.bar_chart(coverage.set_index("指标代码")["候选证据行数"] if "指标代码" in coverage.columns else coverage.set_index(coverage.columns[0])["候选证据行数"])
    show_table(coverage,360)
    st.caption("当前36项映射候选覆盖表合计437行；1021条历史结构化证据中仍有未映射记录，不能将未映射解释为未披露。")
    st.subheader("TNFD D/I/R/O汽车价值链问题库")
    diro=data("diro")
    d=st.selectbox("TNFD要素",["全部"]+sorted(diro["D/I/R/O"].unique().tolist()))
    if d!="全部": diro=diro[diro["D/I/R/O"]==d]
    show_table(diro,440)
    st.caption("D=依赖，I=影响，R=风险，O=机遇。指标库强调风险敏感区域、价值链位置、实质数据和财务传导，不以关键词词频代替实质信息。")


def page_p1():
    st.title("P1风险暴露与事件：235条全量合并审计")
    df=data("p1")
    c1,c2,c3=st.columns(3)
    batch=c1.selectbox("审计批次",["全部"]+sorted(df["V50.32_审计批次"].unique().tolist()))
    company=c2.selectbox("企业",["全部"]+sorted(df["企业"].unique().tolist()))
    indicator=c3.selectbox("指标代码",["全部"]+sorted(df["候选风险指标代码"].unique().tolist()))
    q=st.text_input("搜索证据ID、指标、披露值或备注")
    out=df.copy()
    if batch!="全部": out=out[out["V50.32_审计批次"]==batch]
    if company!="全部": out=out[out["企业"]==company]
    if indicator!="全部": out=out[out["候选风险指标代码"]==indicator]
    if q: out=filter_frame(out,q)
    audited=(df["V50.32_是否纳入来源审计"].astype(str).str.lower()=="true").sum()
    metric_row([("P1总数",f"{len(df)}条","去重后唯一证据ID"),("已有来源审查",f"{audited}条","含官方在线原文和第三方全文镜像两种来源等级"),("待补证",f"{len(df)-audited}条","EV-1018"),("人工最终签核","0条","所有记录仍待人工最终签核"),("正式评分准入","0条","严格准入规则")])
    show_table(out,580)
    download_df(out,"下载当前P1审计结果","V50.32_P1筛选结果.csv")
    st.warning("第三方全文镜像不能冒充官方原件；官方在线全文定位也不等于本地PDF字节验真。")


def page_risk():
    st.title("治理与财务风险实证")
    tab1,tab2,tab3=st.tabs(["G05/G06客户与供应商集中度","G07原材料价格风险","G14董事会独立性"])
    with tab1:
        df=data("g05g06"); w=data("g_weights"); constraints=data("g_dimension_weights")
        st.write("24家核心企业候选。熵权试算只在G05与G06两个集中度指标之间分配，不是完整G维度权重。")
        show_table(w,220); show_table(df,460)
        st.subheader("课程权重约束")
        show_table(constraints,220)
        st.warning("整体G维度权重约束为不低于50%；G05/G06子指数不等于完整G评分。24家候选均待人工签核。")
    with tab2:
        df=data("g07").copy()
        for c in ["2025年材料成本占比_pct","2024年材料成本占比_pct"]: df[c]=pd.to_numeric(df[c],errors="coerce")
        mean=df["2025年材料成本占比_pct"].mean(); med=df["2025年材料成本占比_pct"].median()
        metric_row([("候选企业",f"{len(df)}家","核心50家中的候选"),("平均材料成本占比",f"{mean:.2f}%","按20家候选计算"),("中位数",f"{med:.2f}%","按20家候选计算"),("直接披露",f"{(df['是否为直接披露比例'].astype(str).str.lower()=='true').sum()}家","其余为复算")])
        st.bar_chart(df.sort_values("2025年材料成本占比_pct").set_index("企业")["2025年材料成本占比_pct"])
        show_table(df,520)
        st.subheader("5%与10%材料价格冲击情景")
        show_table(data("g07_scenarios"),360)
        st.caption("情景是假设材料价格统一上涨、暂不考虑客户转嫁、长期合同、库存缓冲与替代材料的静态压力测试，不是实际损失或利润预测。")
    with tab3:
        df=data("g14").copy()
        df["按人数复算比例_pct"]=pd.to_numeric(df["按人数复算比例_pct"],errors="coerce")
        valid=df["按人数复算比例_pct"].dropna()
        metric_row([("候选企业",f"{len(df)}家","核心50家候选"),("比例可复算",f"{len(valid)}家","1家数据不完整"),("均值",f"{valid.mean():.2f}%","19家有效记录"),("中位数",f"{valid.median():.2f}%","19家有效记录")])
        st.bar_chart(df.dropna(subset=["按人数复算比例_pct"]).sort_values("按人数复算比例_pct").set_index("企业")["按人数复算比例_pct"])
        show_table(df,520)
        st.caption("独立董事比例是董事会结构指标，不直接证明监督质量、独立性或治理风险大小。20家均未完成人工签核。")


def page_extension():
    st.title("11家独立扩展样本：2,775条候选原件追溯")
    audit=data("extension_audit"); candidates=audit.copy(); pdf=data("pdf_audit")
    exact=(audit["精确匹配"].astype(str).str.lower()=="true").sum()
    sha=(audit["SHA256一致"].astype(str).str.lower()=="true").sum()
    pages=(audit["页码有效"].astype(str).str.lower()=="true").sum()
    metric_row([("候选记录",f"{len(audit):,}条","11家扩展样本；17项候选指标"),("文件SHA匹配",f"{sha:,}/{len(audit):,}","逐行与原PDF哈希比对"),("页码有效",f"{pages:,}/{len(audit):,}","PDF物理页码范围检查"),("摘录精确匹配",f"{exact:,}/{len(audit):,}","另有1条OCR片段匹配")])
    st.subheader("PDF原件独立复验")
    show_table(pdf,360)
    st.caption("20份PDF增补包为38份唯一原件的子集，不重复计算。")
    st.subheader("OCR目视复核例外")
    ocr=audit[audit["OCR回退"].astype(str).str.lower()=="true"]
    show_table(ocr[["企业","PDF物理页码","机器指标","机器议题","摘录匹配状态","目视复核结论","建议修正映射"]],360)
    st.warning("原件追溯通过不等于全部候选内容已经人工核验。扫描报告中员工人数的关键词误映射已标出，需按真实主题重新分类。")
    st.subheader("候选数据查询")
    q=st.text_input("搜索扩展样本企业、指标、关键词",key="ext_q")
    out=filter_frame(candidates,q) if q else candidates
    show_table(out,460)


def page_crosscheck():
    st.title("四家待补企业：官方年报交叉验证与ESG报告原件状态")
    st.subheader("官方年报11项交叉核验")
    annual=data("annual_crosscheck")
    show_table(annual,420)
    st.subheader("四家官方ESG/社会责任报告来源")
    sources=data("esg_sources4")
    show_table(sources,380)
    st.subheader("106条历史二手候选")
    candidates=data("candidates106")
    q=st.text_input("搜索企业/指标/候选值",key="four_q")
    out=filter_frame(candidates,q) if q else candidates
    show_table(out,420)
    st.warning("11项年报交叉核验只验证年报中的同口径事实，不替代ESG/可持续发展/社会责任报告原文。四份官方ESG报告的直链已登记，但本地PDF二进制未取得，因此没有SHA256或物理页数。")


def page_audit():
    st.title("一键全量数据审计")
    st.markdown("此页面将一次性检查当前平台包内的全部核心数据表、P1队列、PDF复验清单、扩展样本页码追溯及G05/G06/G07/G14候选数据。")
    if st.button("运行一键全量审计",type="primary"):
        with st.spinner("正在执行数据完整性、唯一性、样本口径和指标计算检查…"):
            st.session_state["runtime_audit"] = make_runtime_audit()
    result=st.session_state.get("runtime_audit")
    if result is None:
        result=make_runtime_audit()
    show_table(result,520)
    download_df(result,"下载本次运行审计结果","V50.32_运行时审计结果.csv")
    st.info("PDF二进制SHA和物理页数已在V50.32构建阶段对38份原件独立复验。若要在自己的电脑重新计算，请使用部署包中的 audit_pipeline.py，并传入解压后的PDF目录。")


def page_downloads():
    st.title("研究成果与程序下载")
    st.markdown("完整原始PDF原件包独立提供；平台仓库不内置数百MB原件，以保持在线部署稳定。")
    options=[
        ("集中式全量核验报告（Markdown）","V50.32_集中式全量核验与平台升级报告.md"),
        ("全量核验摘要（CSV）","V50.32_全量核验摘要.csv"),
        ("P1 235条合并审计（平台轻量CSV）","V50.32_P1_235条全量合并审计_平台轻量版.csv"),
        ("38份PDF原件复验清单（CSV）","V50.32_38份PDF原件独立复验.csv"),
        ("2775条候选页码核验（平台轻量CSV）","V50.32_2775条候选页码与摘录核验_平台轻量版.csv"),
        ("四家年报交叉核验11项（CSV）","V50.32_四家年报交叉核验11项.csv"),
        ("四家106条候选状态（平台轻量CSV）","V50.32_四家106条候选复核状态_平台轻量版.csv"),
        ("完整研究数据总表（Excel）","V50.32_完整研究数据与验收总表.xlsx"),
    ]
    for label,name in options:
        p=(ROOT/"research_docs"/name) if name.endswith(".xlsx") else (DATA_DIR/name)
        if not p.exists() and name.endswith(".md"): p=ROOT/"research_docs"/name
        if p.exists(): st.download_button(f"下载：{label}",p.read_bytes(),file_name=name,mime="application/octet-stream")
        else: st.caption(f"当前在线仓库未托管二进制文件：{label}；完整版本见V50.32交付包。")
    st.subheader("本地复现命令")
    st.code("pip install -r requirements.txt\npython audit_pipeline.py --raw-pdf-dir ./raw_reports/raw_reports\nstreamlit run app.py",language="bash")


def page_legacy():
    st.title("历史平台模块（保留原V2.1研究）")
    st.caption("原三家企业V2.1研究模块保留；其历史样本与当前核心50家研究分开统计。")
    try:
        from v2_pages import render as render_legacy_2025
        render_legacy_2025()
    except Exception as e:
        st.error(f"历史V2.1模块暂时无法载入：{e}")
        st.caption("核心50家研究模块不受影响。请检查data_2025目录及v2_pages.py。")


PAGES={
    "研究总览":page_overview,
    "核心50家企业":page_companies,
    "结构化证据检索":page_evidence,
    "36项指标与TNFD DIRO":page_indicators,
    "P1全量审计":page_p1,
    "风险实证 G05/G06/G07/G14":page_risk,
    "扩展样本与PDF追溯":page_extension,
    "四家企业年报交叉验证":page_crosscheck,
    "一键全量审计":page_audit,
    "成果下载与复现":page_downloads,
    "历史V2.1研究":page_legacy,
}

st.sidebar.title("ESG Intelligence Lab")
st.sidebar.caption("汽车企业2025 ESG披露与风险研究")
selected=st.sidebar.radio("研究模块",list(PAGES.keys()),index=0)
st.sidebar.divider()
st.sidebar.caption("研究口径：候选数据 ≠ 人工核验；披露质量 ≠ 实际风险；自定义研究 ≠ 官方MSCI评级。")
PAGES[selected]()