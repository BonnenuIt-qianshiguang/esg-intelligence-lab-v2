# 原Streamlit平台 V50.32 升级与部署说明

原平台地址：
https://esg-intelligence-lab-v2-s2smn9jn9yehyjedt56bn5.streamlit.app/

目标GitHub仓库：
https://github.com/BonnenuIt-qianshiguang/esg-intelligence-lab-v2

## 升级策略

- 不新建一个与原平台无关的项目；保留原仓库和`v2_pages.py`，原三家企业研究作为历史模块。
- 新增核心50家研究模块，并在侧边栏增加企业、证据、36项指标、P1审计、风险实证、扩展样本、四家交叉验证、一键审计和下载中心。
- 不将11家扩展样本、GRI305专项样本和核心50家完成数混在一起。
- 在线仓库不放入38份原始PDF大文件；只部署代码、结构化数据、原件审计清单和报告摘要。原始PDF独立交付。

## 运行验收

```bash
python -m compileall -q .
python -m pytest -q
python audit_pipeline.py
streamlit run app.py
```

Streamlit Cloud部署后应检查：
1. 首页显示50家核心候选池、46家结构化企业、1021行证据。
2. P1页面显示235条，234条进入来源审查，EV-1018待补证。
3. PDF页面显示38份SHA与页数复验通过，20份增补包为子集。
4. 扩展样本页面显示2775条候选追溯记录及OCR例外。
5. G05/G06/G07/G14页面显示候选试算，并明确“待人工签核/不准入”。
6. 历史V2.1模块仍可打开。

## 部署限制

当前环境可生成并测试部署代码，但不能代替Streamlit Cloud控制台确认部署完成。若GitHub主分支提交成功，Streamlit Cloud通常会自动触发重新部署；最终在线状态须以原URL实际打开后的版本标题为准。