"""13家企业披露评价、双报告核验、规则映射和批量PDF候选提取。"""
from io import BytesIO
import pandas as pd
import streamlit as st
from latest_data import load_latest, validate_latest, evidence_display_frame
from latest_issue_data import SUMMARY as ISSUE_SUMMARY, ISSUE_COVERAGE, ISSUE_COUNT_NOTE
from pdf_extract_backend import process_files, excel_bytes

def _filter(df, company=True, dimension=None, query=None):
    out=df.copy()
    if company and '企业' in out.columns:
        opts=sorted(out['企业'].dropna().astype(str).unique().tolist())
        selected=st.multiselect('企业筛选', opts, key='latest_company_'+str(len(df))+str(df.columns[0]))
        if selected: out=out[out['企业'].astype(str).isin(selected)]
    if dimension and dimension in out.columns:
        opts=sorted(out[dimension].dropna().astype(str).unique().tolist())
        selected=st.multiselect('分类筛选', opts, key='latest_dimension_'+dimension)
        if selected: out=out[out[dimension].astype(str).isin(selected)]
    if query:
        q=st.text_input(query, key='latest_query_'+str(len(df)))
        if q.strip():
            mask=out.astype(str).apply(lambda c:c.str.contains(q.strip(),case=False,regex=False,na=False)).any(axis=1)
            out=out[mask]
    return out

def _excel_download(label, df, filename):
    buf=BytesIO()
    with pd.ExcelWriter(buf,engine='openpyxl') as writer:
        df.to_excel(writer,sheet_name='查询结果',index=False)
    st.download_button(label,buf.getvalue(),file_name=filename,mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

def render_latest():
    issues=validate_latest()
    if issues:
        st.error('最新研究数据完整性检查未通过，暂不展示评价结果。')
        st.write(issues)
        return
    companies=load_latest('companies')
    evidence=load_latest('evidence')
    cross=load_latest('cross')
    supplement=load_latest('supplement_cross')
    gaps=load_latest('gaps')
    inventory=load_latest('inventory')
    st.subheader('13家汽车企业ESG披露充分性与一致性评价')
    st.caption('基于上交所第14号指引，并对照深交所第17号、北交所第11号；评分是本研究自定义的披露证据评价，不是官方ESG评级或企业整体绩效评分。')
    m=st.columns(4)
    m[0].metric('评价企业', '13家')
    m[1].metric('研究位置', '130项')
    m[2].metric('已核定数值', '89项')
    m[3].metric('原件清单', f'{len(inventory)}份')
    st.info('未核定不等于未披露；未知要件不直接记零分。证据下界与理论上界并列展示，不计算无充分分母的企业严格一致性总分。')
    tabs=st.tabs(['企业评价','逐项证据','双报告核验','缺口复查','规则与词库','原件清单','批量PDF提取','21项议题覆盖'])
    with tabs[0]:
        st.markdown('**企业层面的研究指标披露证据覆盖**')
        display=['证券代码','企业','目标细项','数值核定','证据覆盖率','研究权重下界','理论上界','完整细项数','成对数值','数值相符','定义差异解释','差异待解释','缺成对数值','评价边界']
        st.dataframe(companies[display],hide_index=True,use_container_width=True)
        co=st.selectbox('查看单家企业',companies['企业'].tolist(),key='latest_company_detail')
        row=companies[companies['企业']==co].iloc[0]
        c=st.columns(4)
        c[0].metric('目标位置',int(row['目标细项']))
        c[1].metric('已核定',int(row['数值核定']))
        c[2].metric('证据覆盖率',f"{float(row['证据覆盖率']):.1%}")
        c[3].metric('披露证据分数区间',f"{float(row['研究权重下界']):.0f}–{float(row['理论上界']):.0f}")
        st.caption('分数区间仅反映已核定证据与未知要件的范围，不用于企业排名。')
        st.caption('特别说明：万向钱潮当前0/10表示本轮没有数值完成核定，不代表企业未披露、ESG表现为零或评级为零。')
        _excel_download('下载企业评价表',companies,'13家企业披露评价.xlsx')
    with tabs[1]:
        st.markdown('**130个研究位置的原页证据**')
        st.caption('字段说明：原始数据中的“报告年度”“数值单位”“统计边界”“核算方法”目前只存有1/空值标记，不是具体年度、单位、边界或核算方法文本。为避免误读，本页暂不展示这四列；实际单位以“单位”列为准。报告年度、统计边界和核算方法仍需依据原报告逐项结构化回填。')
        filtered=_filter(evidence,company=True,dimension='维度',query='搜索指标、原文或页码')
        display=evidence_display_frame(filtered)
        st.dataframe(display,hide_index=True,use_container_width=True,height=520)
        _excel_download('下载当前筛选证据',display,'ESG逐项证据.xlsx')
    with tabs[2]:
        st.markdown('**原双报告对照记录（26项）**')
        filtered=_filter(cross,company=True,dimension='数值核验状态',query='搜索指标、页码或核验说明')
        cols=[c for c in ['证券代码','企业','指标','年报值','ESG值','统一单位','ESG减年报','年报PDF页','ESG_PDF页','数值核验状态','严格同口径','核验说明','年报链接','ESG链接'] if c in filtered.columns]
        st.dataframe(filtered[cols],hide_index=True,use_container_width=True,height=420)
        st.markdown('**补充一致性核验（单独列示，不混入原26项）**')
        st.dataframe(supplement,hide_index=True,use_container_width=True)
        _excel_download('下载双报告对照',filtered,'双报告对照.xlsx')
    with tabs[3]:
        st.markdown('**42条待复核记录**')
        st.caption('这42条记录不等于42个未核定研究位置：其中41条对应尚未完成数值核定的位置；另1条是江铃汽车“因工死亡人数”项目的补充口径复核。该项目前列示0人，是根据报告中的“零死亡”陈述及“工伤死亡事故0起”推得，仍保留复核记录。')
        filtered=_filter(gaps,company=True,dimension='复核分类',query='搜索指标、报告文件或解释')
        st.dataframe(filtered,hide_index=True,use_container_width=True,height=520)
        _excel_download('下载缺口复查结果',filtered,'ESG披露缺口复查.xlsx')
    with tabs[4]:
        topics=load_latest('topics'); custom=load_latest('custom'); subs=load_latest('subrequirements'); duties=load_latest('duties')
        st.markdown('**三所21项议题映射**')
        st.dataframe(topics,hide_index=True,use_container_width=True,height=340)
        st.markdown('**原17项自定义指标**')
        st.dataframe(custom,hide_index=True,use_container_width=True,height=340)
        st.markdown('**扩展子要件与关键词库**')
        filtered=_filter(subs,company=False,dimension='披露义务分类',query='搜索指标、关键词或同义词')
        st.dataframe(filtered,hide_index=True,use_container_width=True,height=420)
        st.markdown('**披露义务分类**')
        st.dataframe(duties,hide_index=True,use_container_width=True)
        _excel_download('下载三所规则与关键词库',subs,'三所规则与关键词库.xlsx')
    with tabs[5]:
        st.markdown('**43份本地原件核验清单**')
        st.caption('清单包含40份既有核验原件及3份补充核心原件。网页展示文件指纹和页数，不代表原始PDF已上传到公网。')
        filtered=_filter(inventory,company=False,dimension='报告类型',query='搜索企业、文件名或SHA256')
        st.dataframe(filtered,hide_index=True,use_container_width=True,height=520)
        _excel_download('下载原件核验清单',filtered,'43份原件核验清单.xlsx')
    with tabs[6]:
        st.markdown('**批量PDF文字层检索与候选提取**')
        st.warning('上传的中国企业PDF会生成关键词候选，需人工回看原页、核对年度、单位和组织边界后，才能进入评分；候选命中不等于已确认披露。')
        uploaded=st.file_uploader('上传一份或多份PDF',type=['pdf'],accept_multiple_files=True,key='latest_pdf_upload')
        if uploaded and st.button('开始提取候选',type='primary',key='latest_pdf_extract'):
            with st.spinner('正在读取PDF并生成候选证据…'):
                batch=process_files([(f.name,f.getvalue()) for f in uploaded])
                st.session_state['latest_pdf_batch']=batch
                st.session_state['latest_pdf_excel']=excel_bytes(batch)
        batch=st.session_state.get('latest_pdf_batch')
        if batch is not None:
            st.write(f'已核定专用样本记录：{len(batch.records)}条；待人工复核候选：{len(batch.candidates)}条；文件处理状态：{len(batch.files)}份。')
            if batch.files: st.dataframe(pd.DataFrame(batch.files),hide_index=True,use_container_width=True)
            if batch.candidates: st.dataframe(pd.DataFrame(batch.candidates),hide_index=True,use_container_width=True,height=420)
            st.download_button('下载本次提取Excel',st.session_state['latest_pdf_excel'],file_name='PDF提取候选结果.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    with tabs[7]:
        st.markdown('**上交所第14号21项议题覆盖矩阵**')
        c=st.columns(4)
        c[0].metric('议题线索覆盖',f"{ISSUE_SUMMARY['topics_with_evidence']}/21")
        c[1].metric('量化记录',f"{ISSUE_SUMMARY['quantitative_records']}条")
        c[2].metric('定性证据',f"{ISSUE_SUMMARY['qualitative_records']}条")
        c[3].metric('报告来源企业',f"{ISSUE_SUMMARY['companies']}家")
        st.info('21/21表示至少在一份样本报告中找到相关证据线索，不表示13家企业均完整披露或均适用。不同议题覆盖企业数差异较大。')
        st.caption('量化记录：389条本地原件数据 + 123条官方在线补充；其中包含无锡振华本轮新增15条本地原页图像核验记录。定性证据另表保存。在线补充尚未完成本地字节和SHA256核验。')
        issue_df=pd.DataFrame(ISSUE_COVERAGE)
        st.caption(ISSUE_COUNT_NOTE)
        st.dataframe(issue_df,hide_index=True,use_container_width=True,height=560)
        mapping_df=pd.DataFrame([{'映射质量':k,'记录数':v} for k,v in ISSUE_SUMMARY['mapping_quality'].items()])
        st.markdown('**GRI/上交所/MSCI主题映射质量**')
        st.dataframe(mapping_df,hide_index=True,use_container_width=True)
        st.warning('2条排放指标原文标签含义不清，暂保留为待人工映射；不强行归类。未披露不等于实际绩效差。')
        buf=BytesIO()
        with pd.ExcelWriter(buf,engine='openpyxl') as writer:
            issue_df.to_excel(writer,sheet_name='21项议题覆盖',index=False)
            mapping_df.to_excel(writer,sheet_name='映射质量',index=False)
        st.download_button('下载21项议题覆盖矩阵',buf.getvalue(),file_name='上交所21项议题覆盖矩阵.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
