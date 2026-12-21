"""Regression checks for the ESG 21-topic coverage and biodiversity evidence module."""
from __future__ import annotations
from latest_issue_data import SUMMARY, ISSUE_COVERAGE, ISSUE_COUNT_NOTE, BIODIVERSITY_PROJECT_METRIC_COUNT

def test_summary_totals():
    assert SUMMARY["quantitative_records"] == 497
    assert SUMMARY["local_records"] == 374
    assert SUMMARY["online_records"] == 123
    assert SUMMARY["qualitative_records"] == 44
    assert SUMMARY["companies"] == 13
    assert SUMMARY["topics_with_evidence"] == 21
    assert SUMMARY["biodiversity_qualitative_records"] == 18
    assert SUMMARY["biodiversity_evidence_companies"] == 10
    assert BIODIVERSITY_PROJECT_METRIC_COUNT == 31

def test_corrected_issue_counts():
    rows = {int(row["议题序号"]): row for row in ISSUE_COVERAGE}
    assert len(rows) == 21
    assert rows[2]["在线定量记录数"] == 21
    assert rows[6]["在线定量记录数"] == 19
    assert rows[7]["在线定量记录数"] == 16
    assert rows[8]["在线定量记录数"] == 1
    assert rows[4]["定性证据记录数"] == 18
    assert rows[4]["覆盖企业数"] == 10
    assert rows[12]["定性证据记录数"] == 3
    assert rows[12]["覆盖企业数"] == 2
    assert rows[17]["本地定量记录数"] == 98
    assert rows[17]["在线定量记录数"] == 51
    assert rows[20]["本地定量记录数"] == 2
    assert rows[20]["在线定量记录数"] == 3

def test_counting_caveat_present():
    assert "多议题记录可在多个议题重复计数" in ISSUE_COUNT_NOTE
    assert "样本未检出不等于企业全文无披露" in ISSUE_COUNT_NOTE
    assert "不用于直接排名" in ISSUE_COUNT_NOTE
