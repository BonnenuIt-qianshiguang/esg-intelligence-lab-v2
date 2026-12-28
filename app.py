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
        ("历史/扩展PDF原件复验",f"{(pdf['SHA256一致'].astype(str).str.lower()=='true').sum()}/{len(pdf)}","38份独立归档原件；不代表核心50家均有本地原件"),
    ])
    st.caption("说明：38份本地PDF原件属于历史/独立扩展归档，其中20份增补包是38份原件的子集；不可据此推断核心50家均已取得本地原件。")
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
    core=data("core").copy(); ev=data("evidence")
    if "未映射历史证据行数" in core.columns:
        raw_unmapped=pd.to_numeric(core["未映射历史证据行数"],errors="coerce")
        core["计数核验提示"]=raw_unmapped.apply(lambda x: "待回查：映射行数超过历史证据行数" if pd.notna(x) and x<0 else "")
        core["未映射历史证据行数"]=raw_unmapped.clip(lower=0)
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
    st.title("结构化ESG证据检索")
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
    download_df(out,"下载当前筛选证据","结构化证据筛选结果.csv")


def page_indicators():
    st.title("ESG风险指标、监管要件与TNFD价值链映射")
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
    st.caption("D=依赖，I=影响，R=风险，O=机遇。36项风险指标已设置D/I/R/O映射字段，18项问题库用于定位；但企业级D/I/R/O实测评分尚未完成。自然相关实测须进一步采集敏感区域、物种/流域、基线、目标和结果数据。")


def page_p1():
    st.title("P1候选风险证据与来源审查")
    df=data("p1").copy()
    df=df.rename(columns={"V50.32_审计批次":"来源审查批次","V50.32_是否纳入来源审计":"是否纳入来源审查"})
    c1,c2,c3=st.columns(3)
    batch=c1.selectbox("审计批次",["全部"]+sorted(df["来源审查批次"].unique().tolist()))
    company=c2.selectbox("企业",["全部"]+sorted(df["企业"].unique().tolist()))
    indicator=c3.selectbox("指标代码",["全部"]+sorted(df["候选风险指标代码"].unique().tolist()))
    q=st.text_input("搜索证据ID、指标、披露值或备注")
    out=df.copy()
    if batch!="全部": out=out[out["来源审查批次"]==batch]
    if company!="全部": out=out[out["企业"]==company]
    if indicator!="全部": out=out[out["候选风险指标代码"]==indicator]
    if q: out=filter_frame(out,q)
    audited=(df["是否纳入来源审查"].astype(str).str.lower()=="true").sum()
    metric_row([("P1总数",f"{len(df)}条","去重后唯一证据ID"),("已有来源审查",f"{audited}条","含官方在线原文和第三方全文镜像两种来源等级"),("待补证",f"{len(df)-audited}条","EV-1018"),("人工最终签核","0条","所有记录仍待人工最终签核"),("正式评分准入","0条","严格准入规则")])
    show_table(out,580)
    download_df(out,"下载当前P1审查结果","P1候选证据来源审查结果.csv")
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
    st.title("独立扩展样本：2,775条候选原件追溯")
    audit=data("extension_audit"); candidates=audit.copy(); pdf=data("pdf_audit")
    exact=(audit["精确匹配"].astype(str).str.lower()=="true").sum()
    sha=(audit["SHA256一致"].astype(str).str.lower()=="true").sum()
    pages=(audit["页码有效"].astype(str).str.lower()=="true").sum()
    metric_row([("候选记录",f"{len(audit):,}条","11家扩展样本；17项候选指标"),("文件SHA匹配",f"{sha:,}/{len(audit):,}","逐行与原PDF哈希比对"),("页码有效",f"{pages:,}/{len(audit):,}","PDF物理页码范围检查"),("摘录精确匹配",f"{exact:,}/{len(audit):,}","另有1条OCR片段匹配")])
    st.subheader("PDF原件独立复验")
    show_table(pdf,360)
    st.caption("本11家扩展样本与核心50家独立统计。20份PDF增补包为38份唯一原件的子集，不重复计算。")
    st.subheader("OCR目视复核例外")
    ocr=audit[audit["OCR回退"].astype(str).str.lower()=="true"]
    show_table(ocr[["企业","PDF物理页码","机器指标","机器议题","摘录匹配状态","目视复核结论","建议修正映射"]],360)
    st.warning("原件追溯通过不等于全部候选内容已经人工核验。扫描报告中员工人数的关键词误映射已标出，需按真实主题重新分类。")
    st.subheader("候选数据查询")
    q=st.text_input("搜索扩展样本企业、指标、关键词",key="ext_q")
    out=filter_frame(candidates,q) if q else candidates
    show_table(out,460)


def page_crosscheck():
    st.title("年报与ESG报告交叉核验")
    st.subheader("四家待补企业：年报11项事实核验")
    annual=data("annual_crosscheck")
    show_table(annual,420)
    st.caption("当前11项中，6项完全一致、3项四舍五入一致、1项存在差异、1项指标标签/定义不一致。此处是年报事实核验，不替代ESG报告原件。")
    st.subheader("四家企业ESG/社会责任报告原件状态")
    sources=data("esg_sources4")
    show_table(sources,320)
    st.warning("四份官方ESG报告本地PDF二进制尚未取得；没有SHA256或物理页数，不能将报告链接登记写成原件取得。")
    st.subheader("11家独立扩展样本：双报告关键词候选定位")
    pair=data("pair_matrix")
    show_table(pair,420)
    st.caption("该矩阵187行中，78行在两份报告中均有关键词候选，109行未同时命中；这只是候选定位，不代表数值/口径一致。完整同口径双报告比较分母目前为0。")
    st.subheader("106条历史二手线索复核状态")
    candidates=data("candidates106")
    q=st.text_input("搜索企业/指标/候选值",key="four_q")
    out=filter_frame(candidates,q) if q else candidates
    show_table(out,360)
    st.warning("二手报道只能作为线索；不能冒充企业报告原文，也不能因单边未检索到就判定选择性披露。")


def page_audit():
    st.title("数据结构与来源追溯检查")
    st.markdown("此页面检查当前部署包内数据表的行数、唯一ID、来源清单、PDF哈希/页数记录和候选数据口径。它不替代对所有原始报告的逐项人工语义核验，也不代表正式ESG风险评分已完成。")
    if st.button("运行数据结构与来源追溯检查",type="primary"):
        with st.spinner("正在执行数据完整性、唯一性、样本口径和指标计算检查…"):
            st.session_state["runtime_audit"] = make_runtime_audit()
    result=st.session_state.get("runtime_audit")
    if result is None:
        result=make_runtime_audit()
    show_table(result,520)
    download_df(result,"下载本次检查结果","数据结构与来源追溯检查结果.csv")
    st.info("38份PDF原件的SHA和物理页数已在独立原件复验清单中记录；这些原件来自历史/扩展归档，不代表核心50家全部拥有本地PDF。需要重新计算时，请使用程序目录中的 audit_pipeline.py，并传入原始PDF目录。")


def page_downloads():
    st.title("研究成果与程序下载")
    st.markdown("正式成果采用学术文件名称；历史版本号仅保留在内部开发记录，不作为提交文件名。原始PDF原件包独立提供，以保持在线部署稳定。")
    options=[
        ("集中式核验说明（Markdown）","V50.32_集中式全量核验与平台升级报告.md","集中式核验说明.md"),
        ("数据核验摘要（CSV）","V50.32_全量核验摘要.csv","数据核验摘要.csv"),
        ("P1候选证据来源审查（CSV）","V50.32_P1_235条全量合并审计_平台轻量版.csv","P1候选证据来源审查.csv"),
        ("历史/扩展报告原件复验清单（CSV）","V50.32_38份PDF原件独立复验.csv","报告原件复验清单.csv"),
        ("独立扩展样本页码追溯（CSV）","V50.32_2775条候选页码与摘录核验_平台轻量版.csv","扩展样本页码追溯清单.csv"),
        ("四家企业年报事实核验（CSV）","V50.32_四家年报交叉核验11项.csv","年报事实核验结果.csv"),
        ("四家企业候选线索复核状态（CSV）","V50.32_四家106条候选复核状态_平台轻量版.csv","候选线索复核状态.csv"),
        ("完整研究数据总表（Excel）","V50.32_完整研究数据与验收总表.xlsx","研究数据总表.xlsx"),
    ]
    for label,name,public_name in options:
        p=(ROOT/"research_docs"/name) if name.endswith(".xlsx") else (DATA_DIR/name)
        if not p.exists() and name.endswith(".md"): p=ROOT/"research_docs"/name
        if p.exists():
            st.download_button(f"下载：{label}",p.read_bytes(),file_name=public_name,mime="application/octet-stream")
        else:
            st.caption(f"在线部署包未托管该文件：{label}；完整版本请使用单独提交材料包。")
    st.subheader("本地复现命令")
    st.code("pip install -r requirements.txt\npython audit_pipeline.py --raw-pdf-dir ./raw_reports/raw_reports\nstreamlit run app.py",language="bash")


def page_legacy():
    st.title("历史三家企业案例（独立基准）")
    st.caption("原三家企业限定研究保留为独立历史基准；其样本、披露充分性评分与当前核心50家风险研究分开统计。")
    try:
        from v2_pages import render as render_legacy_2025
        render_legacy_2025()
    except Exception as e:
        st.error(f"历史三家企业案例暂时无法载入：{e}")
        st.caption("核心50家研究模块不受影响。请检查data_2025目录及v2_pages.py。")



def page_compliance():
    st.title("老师要求逐项对照检查")
    rows=[
        ["书面附加作业","汽车行业企业ESG报告批量抓取","基本达到","核心50家中46家形成1,021行结构化证据；11家独立扩展样本另有2,775条候选。","4家待补；候选数据仍需人工签核。"],
        ["书面附加作业","基于具体标准批量提取","部分达到","已建立17项监管议题、49项披露子要件、36项E/S/G风险指标（E14/S8/G14）和18项TNFD D/I/R/O问题库；另有1,027条结构化证据与49项子要件的自动候选映射。","V50.39回填2,450个企业×要件单元，265个单元有候选（覆盖46家/29项要件），其中82个高置信度；人工签核0、正式披露评分准入0。36项风险指标映射口径437/1,021行，不能与49项要件映射混算。"],
        ["书面附加作业","音频/视频/图像拓展","图像案例已完成","无锡振华2025报告12条图像视觉提取证据，涉及E/S议题。","仅1家图像案例；没有音频/视频实验。"],
        ["老师私聊建议","上交所14号为主，适配深交所17号、北交所11号","部分达到","已建立三所规则映射与17/49项监管披露要件。","Article 3和Article 46存在交易所差异；核心50家Article 3仅1家确认、49家未完全核实；样本无北交所企业。"],
        ["老师私聊建议","年报与ESG报告交叉验证","部分达到","六家共同样本48条来源已逐项在线定位；另有11家独立扩展样本187个双报告关键词候选单元，其中78个单元在两份报告中均有关键词候选。","48条来源人工签核0/6；187个单元仅为候选定位，不是同口径数值一致性；完整同口径比较分母仍为0；四家待补企业独立报告本地原件0/4。"],
        ["老师私聊建议","研究报告为主体，附代码、数据、在线系统","成果形式已具备","研究报告、Python程序、Excel/CSV数据和在线Streamlit平台均存在。","正式提交材料需采用规范名称并清楚说明研究局限。"],
        ["老师最新问题1","框架必须落到指标和评分步骤","部分达到","已建立36项E/S/G实质风险指标、18项TNFD D/I/R/O问题库、17项监管议题和49项披露子要件；平台已展示D/I/R/O实测字段要求。","TNFD问题库和指标字段已建立，但企业级D/I/R/O实测评分尚未完成；监管要件与风险指标并非全部完成企业级证据映射。"],
        ["老师最新问题2","抓实质信息而非关键词话语","部分达到","已提取排放强度、员工流失率、客户/供应商集中度、关联方交易依赖和材料成本暴露等实质指标，并保留数值、单位、分母、边界和来源定位。","自然风险敏感区域、物种/栖息地/流域、基线、量化目标和结果数据仍不足；关键词候选不能直接认定为实质风险证据。"],
        ["老师最新问题3","评价企业实际ESG风险，不只评价报告写得好不好","部分达到","已完成六家共同样本E/S/G六指标探索性风险评分，以及13家企业G05/G06/G07供应链与材料成本风险子评分。","六家人工最终签核0/6、13家G子评分人工签核0/13；全50家完整E/S/G正式评级0/50。披露充分性评分与实际风险评分分开。"],
        ["老师最新问题4","G至少50%，并以数据驱动赋权","六家探索性模型达到","六家共同样本指标层级模型的G权重为熵权69.68%、CRITIC54.16%，均由样本数据计算；另报告维度均衡及G=50%约束敏感性。","仅限六家共同样本探索性模型，不可外推全50家；人工签核0/6，正式总评级仍未准入。"],
        ["严格数据原则","未检索到不等于未披露或零","基本达到","评分规则区分完全、部分、确认未披露、不适用、鼓励披露和来源未知。","Article 3适用主体及报告原件范围仍需逐家核实。"],
        ["V50.39最新批量映射","50家×49项披露要件候选证据映射","已完成自动候选映射","1,027条结构化证据与49项子要件二次映射，回填2,450个企业×要件单元；265个单元存在候选，覆盖46家企业和29项要件，其中82个高置信度。","候选不等于原文人工核验；本轮人工签核0、正式披露评分准入0。无候选不等于未披露。"],
["严格数据原则","MSCI不得冒充官方评级","达到","平台明确标注为自定义研究，不代表官方MSCI评级。","正式报告继续保留此声明。"]
    ]
    df=pd.DataFrame(rows,columns=["要求来源","核验事项","当前判断","已存在证据","尚存缺口"])
    st.dataframe(df,use_container_width=True,hide_index=True,height=640)
    st.subheader("沪深北交易所适用性差异")
    st.dataframe(pd.DataFrame([
        ["上交所第14号","上证180、科创50指数样本（整个报告期持续纳入）及境内外同时上市公司应当披露；其他公司鼓励自愿披露。","第46条：应付账款（含应付票据）余额超过300亿元或占总资产比重超过50%。"],
        ["深交所第17号","深证100、创业板指数样本（整个报告期持续纳入）及境内外同时上市公司应当披露；其他公司鼓励自愿披露。","第46条：应付账款（含应付票据）余额超过300亿元或占总资产比重超过50%。"],
        ["北交所第11号（2025-04-25现行文本）","北交所上市公司可以自愿披露；当前核心50家没有北交所样本。","第46条：现行文本按应付账款占总资产比重超过50%触发；不含沪深文本中的300亿元单独门槛。"]
    ],columns=["规则","第3条适用范围","第46条条件差异"]),use_container_width=True,hide_index=True)
    st.caption("核心50家为30家上交所、20家深交所企业；目前仅1家已确认属于应当披露主体，其余49家仍有指数持续纳入或境外上市路径待核。")
    st.warning("当前结论：研究基础和成果形式已具备，但不能宣称已完成全样本正式ESG风险评级。正式评分准入仍为0。")
    st.subheader("当前关键数量口径")
    metric_row([("核心候选企业","50家","46家有1,021行结构化证据；4家待补"),
                ("49项映射候选","265/2,450","覆盖46家企业、29项要件"),
                ("高置信度候选","82个","仍需原文、边界、单位和适用性核验"),
                ("人工签核","0","正式评分准入0")])
    st.caption("核心50家、11家独立扩展样本、17家GRI 305专项样本分别统计；不得合并增加完成数。")


def page_scoring_method():
    st.title("披露充分性与实际风险：两套评价，不混为一谈")
    st.subheader("一、披露充分性评价")
    st.markdown("""
    - 完全披露：适用要件有直接、可追溯原文支持，建议1分。
    - 部分披露：有相关信息但缺少必要要素/口径/数值，暂按0.5分并做敏感性分析。
    - 未披露（经确认）：原件完整可读、适用性成立、全文检索和OCR完成后仍未找到，才可记0分。
    - 有依据的不适用/例外：单列，不作为普通缺失。
    - 鼓励披露未披露：单列，不混入强制披露分母。
    - 来源未取得或文本不可读：未知，不得记0分。
    """)
    st.subheader("二、实际ESG风险评价")
    st.markdown("""
    **S（严重度）**：结合影响规模、范围、不可补救性；自然风险还要看敏感区域、物种/栖息地和流域。

    **L（发生可能性）**：结合历史事件、暴露、趋势、控制措施和外部事实。

    **F（财务影响）**：分析对收入、成本、资产、负债、现金流和融资成本的影响；定量估算必须披露假设和时间范围。

    研究阶段分别呈现S、L、F三轴，不在缺乏经验证据和客观权重时强行合成为单一分数。后续如需综合指数，必须使用经人工签核的可比数据进行客观赋权，并报告敏感性。
    """)
    st.subheader("三、TNFD D/I/R/O进入指标和评分字段")
    st.dataframe(pd.DataFrame([
        ["D 依赖","水、能源、原材料、生态系统服务依赖程度；地点、供应链节点和替代性。","必须有企业/地点/数值或明确证据。"],
        ["I 影响","实际或潜在影响；规模、范围、不可补救性；受影响物种、栖息地、社区。","自然相关项目优先补敏感区域、物种/流域、基线、目标和结果。"],
        ["R 风险","将D/I证据连接到物理、转型、合规和供应链风险；记录可能性、时间范围和财务传导。","进入S/L/F风险筛查。"],
        ["O 机遇","资源效率、循环材料、低碳产品等机会的规模、投入、实现进度和财务效果。","单独计量，不自动抵消负面风险。"]
    ],columns=["要素","评分/实测字段","准入要求"]),use_container_width=True,hide_index=True)
    st.subheader("四、权重约束")
    st.markdown("""
    - G维度整体权重不得低于50%。
    - E与S分享剩余权重；各维度内部指标权重使用经人工签核、同口径数据的熵权法和CRITIC计算，并报告敏感性。
    - 每项进入正式客观赋权的指标须达到项目设定的可比样本门槛；缺失值不能按0处理。
    """)
    st.error("当前正式评分准入为0。上述内容是透明、可复现的研究方法框架，不代表已完成50家企业的正式风险评分。")


def page_multimodal():
    st.title("图像视觉提取案例：无锡振华2025年可持续发展报告")
    st.markdown("本案例将PDF页面渲染为图像，再进行视觉读取，并与原生文本层交叉核对。它是图像模态拓展，不代表已完成音频或视频分析。")
    st.markdown("[打开企业原始报告PDF（第16页）](https://static.cninfo.com.cn/finalpage/2026-04-25/1225180148.PDF#page=16) · [第23页](https://static.cninfo.com.cn/finalpage/2026-04-25/1225180148.PDF#page=23) · [第24页](https://static.cninfo.com.cn/finalpage/2026-04-25/1225180148.PDF#page=24)")
    st.caption("原件：605319_ESG_1225180148.pdf；34个物理页；SHA-256：f0c8a5d328cf6da0af22fcb38a5a016403b90dd513660fe73877c6fb846cadab。")
    rows=[
        ["MM-001","E","无害废弃物排放总量","882.02吨","2024：513.57吨","+71.74%","PDF第16页","文本层一致"],
        ["MM-002","E","有害废弃物排放总量","106.91吨","2024：165.87吨","-35.55%","PDF第16页","文本层一致"],
        ["MM-003","E","废弃物排放总量","988.93吨","2024：679.44吨","+45.55%","PDF第16页","文本层一致"],
        ["MM-004","E","废弃物排放密度","0.33吨/百万收入","2024：0.27吨/百万收入","+22.22%","PDF第16页","文本层一致"],
        ["MM-005","S","职业健康培训累计时长","825.5小时","无同比值","—","PDF第23页","文本层数字编码异常，图像复核"],
        ["MM-006","S","职业健康培训覆盖","411人次","无同比值","—","PDF第23页","文本层数字编码异常，图像复核"],
        ["MM-007","S","因工死亡人数","0人","2024：0人","—","PDF第23页","文本层数字编码异常，图像复核"],
        ["MM-008","S","工伤人数","32人","2024：43人","-25.58%","PDF第23页","缺员工总数/工时分母，不能计算工伤率"],
        ["MM-009","S","因工伤损失工作日数","591天","2024：1,169天","-49.44%","PDF第23页","文本层数字编码异常，图像复核"],
        ["MM-010","S","产品质量相关培训时长","2,961小时","无同比值","—","PDF第24页","文本层数字编码异常，图像复核"],
        ["MM-011","S","产品质量培训覆盖","2,518人次","无同比值","—","PDF第24页","人次不等于不同员工人数"],
        ["MM-012","S","重大产品质量责任事故或召回","未发生（报告披露）","无同比值","—","PDF第24页","不得扩大解释为零质量投诉"]
    ]
    st.dataframe(pd.DataFrame(rows,columns=["证据编号","维度","指标","2025年披露值","对比值","变化","原文页码","核验限制"]),use_container_width=True,hide_index=True,height=520)
    st.warning("绝对废弃物总量增加不自动等于绩效恶化；需结合产量、业务边界和单位强度。工伤人数缺少工时分母，不能计算事故率。培训人次不等于独立员工人数。")


def page_g10():
    st.title("10家企业G维度风险暴露与实质风险核验")
    st.caption("新增四家待补企业的2025年年报在线数据，与原六家共同样本形成10家G05/G06/G15/G16共同样本。")
    update = data("platform_update")
    def module(name):
        frame = update[update["模块"] == name].drop(columns=["模块"]).reset_index(drop=True)
        if frame.empty:
            st.info("当前模块暂无数据。")
        else:
            show_table(frame, 520)
    st.warning("本页G维度子指数仅反映供应商/客户集中依赖和关联方交易依赖暴露，不是完整E/S/G评级。四家独立ESG报告本地原件仍0/4；年报在线提取不等于本地PDF哈希验真。")
    st.subheader("10家企业CRITIC主模型排名")
    score_frame = update[update["模块"] == "10家G评分"].copy()
    score_frame["风险暴露分"] = pd.to_numeric(score_frame["数值或状态"], errors="coerce")
    if not score_frame.empty:
        st.bar_chart(score_frame.set_index("项目")["风险暴露分"])
        show_table(score_frame, 420)
    else:
        st.info("10家G维度评分结果暂不可用。")
    st.subheader("客观权重与熵权敏感性")
    module("10家G权重")
    st.subheader("四家新增年报治理指标")
    module("四家年报G指标")
    st.subheader("四家企业实质风险与财务传导")
    module("四家实质风险")
    st.subheader("四家独立报告原件状态")
    module("四家报告状态")
    st.subheader("50家×49项披露要件映射审计")
    module("49要件映射")
    st.subheader("S05员工流失率来源口径与可比性")
    module("S05来源审计")
    module("S05敏感性")
    st.subheader("上传资料包完整性与四家原始PDF检索")
    module("上传资料审计")


PAGES={
    "研究总览":page_overview,
    "核心企业样本":page_companies,
    "结构化证据检索":page_evidence,
    "指标体系与TNFD D/I/R/O":page_indicators,
    "P1候选证据来源审查":page_p1,
    "治理与财务风险实证":page_risk,
    "图像视觉提取案例":page_multimodal,
    "独立扩展样本与原件追溯":page_extension,
    "年报与ESG报告交叉核验":page_crosscheck,
    "披露充分性与风险评价方法":page_scoring_method,
    "老师要求对照检查":page_compliance,
    "数据结构与来源追溯检查":page_audit,
    "研究成果下载与复现":page_downloads,
    "10家企业G维度风险暴露与实质风险":page_g10,
    "历史三家企业案例":page_legacy,
}

st.sidebar.title("ESG Intelligence Lab")
st.sidebar.caption("汽车企业2025 ESG披露与风险研究")
selected=st.sidebar.radio("研究模块",list(PAGES.keys()),index=0)
st.sidebar.divider()
st.sidebar.caption("研究口径：候选数据 ≠ 人工核验；披露质量 ≠ 实际风险；自定义研究 ≠ 官方MSCI评级。")
PAGES[selected]()