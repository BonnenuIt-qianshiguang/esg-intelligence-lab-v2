"""读取压缩保存的13家企业评价、双报告核验和三所规则数据。"""
from pathlib import Path
from functools import lru_cache
import gzip, json
import pandas as pd

ROOT = Path(__file__).resolve().parent
BUNDLE = ROOT / 'esg_web_data_bundle.json.gz'

# 这些列在当前数据包中只保存 1/空值标记，不是实际年度、单位、统计边界或核算方法文本。
# 前台使用白名单展示，避免把标记值误读为具体ESG信息。
EVIDENCE_DISPLAY_COLUMNS = [
    '证券代码', '企业', '维度', '指标', '数值', '单位', 'PDF页', '原文证据',
    '统计口径', '来源链接', '适用性',
]
RAW_METADATA_FLAG_COLUMNS = ['报告年度', '数值单位', '统计边界', '核算方法']


@lru_cache(maxsize=1)
def _frames():
    if not BUNDLE.is_file():
        raise FileNotFoundError(f'最新研究数据包缺失：{BUNDLE.name}')
    with gzip.open(BUNDLE, 'rt', encoding='utf-8') as f:
        payload = json.load(f)
    frames = {k: pd.DataFrame(v['rows'], columns=v['columns']) for k, v in payload.items()}

    # 补齐3条原件清单空链接。只补来源定位，不改本地文件哈希/页数，
    # 且明确记录本轮未重新下载远端PDF进行字节级比对。
    inventory = frames['inventory'].copy()
    if '来源链接补录说明' not in inventory.columns:
        inventory['来源链接补录说明'] = None
    source_fixes = {
        ('601238', '年报', 'GAC_2025_annual.pdf'): (
            'https://static.cninfo.com.cn/finalpage/2026-03-28/1225047542.PDF',
            '依据巨潮资讯官方报告标题检索结果补录；本轮未重新下载并与本地SHA-256比对。',
        ),
        ('601633', 'ESG', 'GWM_2025_ESG.pdf'): (
            'https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0327/2026032702258_c.pdf',
            '与该企业10条已核定证据引用的香港联交所PDF链接一致；本轮未重新下载并与本地SHA-256比对。',
        ),
        ('600104', '年报', 'SAIC_2025_annual.pdf'): (
            'https://static.cninfo.com.cn/finalpage/2026-04-02/1225071780.PDF',
            '依据巨潮资讯官方报告标题检索结果补录；本轮未重新下载并与本地SHA-256比对。',
        ),
    }
    for (code, report_type, filename), (url, note) in source_fixes.items():
        mask = (
            inventory['证券代码'].astype(str).eq(code)
            & inventory['报告类型'].astype(str).eq(report_type)
            & inventory['文件名'].astype(str).eq(filename)
        )
        if int(mask.sum()) == 1:
            inventory.loc[mask, '来源链接'] = url
            inventory.loc[mask, '来源链接补录说明'] = note
    frames['inventory'] = inventory
    return frames


def load_latest(key: str) -> pd.DataFrame:
    frames = _frames()
    if key not in frames:
        raise KeyError(f'不支持的数据表：{key}')
    return frames[key].copy()


def evidence_display_frame(df: pd.DataFrame | None = None) -> pd.DataFrame:
    """返回可安全展示/导出的证据列，并将数值核定标记转换为明确状态。"""
    frame = load_latest('evidence') if df is None else df.copy()
    missing = [c for c in EVIDENCE_DISPLAY_COLUMNS + ['数值已核定'] if c not in frame.columns]
    if missing:
        raise ValueError('证据展示字段缺失：' + '、'.join(missing))
    out = frame[EVIDENCE_DISPLAY_COLUMNS].copy()
    verified = pd.to_numeric(frame['数值已核定'], errors='coerce').eq(1)
    out['数值核定状态'] = verified.map({True: '已核定', False: '待复核'})
    # 把状态列放在数值列之后，方便读者区分数值和核定状态。
    order = ['证券代码', '企业', '维度', '指标', '数值', '单位', '数值核定状态',
             'PDF页', '原文证据', '统计口径', '来源链接', '适用性']
    return out[order]


def validate_latest() -> list[str]:
    issues = []
    expected = {'companies': 13, 'evidence': 130, 'gaps': 42, 'supplement_cross': 1, 'cross': 26,
                'topics': 21, 'custom': 17, 'subrequirements': 107, 'duties': 20, 'inventory': 43}
    frames = {}
    for key, n in expected.items():
        try:
            frames[key] = load_latest(key)
        except Exception as e:
            issues.append(f'{key}: {type(e).__name__}: {e}')
            continue
        if len(frames[key]) != n:
            issues.append(f'{key}: 实际{len(frames[key])}行，预期{n}行')
    if issues:
        return issues

    companies = frames['companies']
    evidence = frames['evidence']
    inv = frames['inventory']
    if companies['企业'].nunique() != 13:
        issues.append('企业评价企业数不是13家')
    if int(pd.to_numeric(companies['数值核定'], errors='coerce').fillna(0).sum()) != 89:
        issues.append('企业评价汇总核定数量与89项不一致')

    verified = evidence[pd.to_numeric(evidence['数值已核定'], errors='coerce').fillna(0).astype(int).eq(1)]
    if len(verified) != 89:
        issues.append(f'已核定证据行数为{len(verified)}，预期89')
    if len(evidence) - len(verified) != 41:
        issues.append(f'未核定证据行数为{len(evidence) - len(verified)}，预期41')
    for col in ('数值', '单位', 'PDF页', '原文证据', '来源链接'):
        if verified[col].isna().any() or verified[col].astype(str).str.strip().eq('').any():
            issues.append(f'已核定证据存在缺失字段：{col}')

    if inv['实际SHA256'].astype(str).str.len().ne(64).any():
        issues.append('原件清单存在无效SHA256')
    if inv['实际页数'].astype(str).str.len().eq(0).any():
        issues.append('原件清单存在缺失页数')
    if inv['实际SHA256'].duplicated().any():
        issues.append('原件清单存在重复SHA256')
    if inv['来源链接'].isna().any() or inv['来源链接'].astype(str).str.strip().eq('').any():
        issues.append('原件清单存在缺失来源链接')

    # 已核定证据的来源链接必须能在同一证券代码的ESG原件清单中找到。
    esg_inventory = inv[inv['报告类型'].astype(str).eq('ESG')]
    for code, group in verified.groupby('证券代码'):
        inventory_links = set(esg_inventory.loc[esg_inventory['证券代码'].astype(str).eq(str(code)), '来源链接'].dropna().astype(str))
        evidence_links = set(group['来源链接'].dropna().astype(str))
        if not evidence_links.issubset(inventory_links):
            issues.append(f'{code}已核定证据来源链接与ESG原件清单不匹配')

    # 以下字段当前只出现1/空值标记，不得当作文本型年度/单位/边界/方法字段展示。
    for col in RAW_METADATA_FLAG_COLUMNS:
        if col not in evidence.columns:
            issues.append(f'原始元数据标记字段缺失：{col}')
            continue
        numeric = pd.to_numeric(evidence[col], errors='coerce')
        invalid = evidence[col].notna() & ~numeric.eq(1)
        if invalid.any():
            issues.append(f'{col}包含非预期标记值；需重新检查字段语义')

    return issues
