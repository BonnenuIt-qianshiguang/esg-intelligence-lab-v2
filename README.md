# 汽车企业 ESG 风险研究平台 V50.32

这是原 ESG Intelligence Lab Streamlit 平台的升级版，保留原三家企业 V2.1 研究模块，新增中国汽车制造业2025年度核心50家、36项风险指标、P1全量审计、扩展样本PDF追溯和G05/G06/G07/G14实证模块。

## 研究边界

- 上交所第14号指引为主要框架，适配深交所第17号和北交所第11号，结合GRI映射。
- MSCI仅作为课堂研究参考，不代表官方MSCI评级。
- 50家是核心候选池；46家已有1021行结构化证据，4家待补。候选池筛选不等于Article 3准入已完成。
- 11家扩展样本独立统计，不混入核心50家。
- 36项指标为E14/S8/G14；TNFD D/I/R/O另设18项价值链问题库。
- 234条P1记录有来源审查批次，另1条EV-1018待补证；全部仍待人工最终签核，正式评分准入为0。
- 38份原始PDF SHA256和物理页数已复验通过；20份PDF包为38份原件子集。
- 2775条扩展候选完成程序级文件/页码追溯，但不等于2775条全部完成人工内容核验。
- G05/G06/G07/G14均为候选风险暴露或结构指标，未完成签核前不发布正式排名。

## 本地运行

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 一键数据审计

```bash
python audit_pipeline.py
```

如果已经解压38份PDF原件，可重新计算原件SHA256与物理页数：

```bash
python audit_pipeline.py --raw-pdf-dir ./raw_reports/raw_reports
```

## Streamlit Cloud 部署

1. 将本目录内容提交到原GitHub仓库主分支。
2. Streamlit Cloud 选择原仓库、`main`分支、入口文件`app.py`。
3. 保留`requirements.txt`和`.streamlit/config.toml`。
4. 部署完成后访问原平台URL，首页应显示“汽车企业 ESG 风险研究平台”。

## 文件说明

- `data_bundle.b64`：压缩数据包；首次启动时自动解压到`data/`。
- `data/`：本地完整结构化数据、指标库、审计清单与候选数据；线上版使用平台轻量字段集。
- `research_docs/`：研究报告、完整Excel总表与展示材料（如在交付包中）。
- `audit_pipeline.py`：一键批量核验脚本。
- `platform_core.py`：数据加载与运行时审计逻辑。
- `tests/`：关键数据完整性测试。

平台在线部署不包含数百MB原始PDF二进制文件；原件另以独立压缩包交付。在线页面展示原件SHA与页数复验结果，可在本地使用脚本重跑原件校验。