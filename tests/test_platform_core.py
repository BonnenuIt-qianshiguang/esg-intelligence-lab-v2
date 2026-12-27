from platform_core import load_key, make_runtime_audit

def test_required_datasets():
    assert len(load_key('core')) == 50
    assert len(load_key('evidence')) == 1021
    assert len(load_key('indicator')) == 36
    assert len(load_key('p1')) == 235
    assert len(load_key('pdf_audit')) == 38
    assert len(load_key('extension_audit')) == 2775

def test_runtime_audit_rows():
    df=make_runtime_audit()
    assert len(df) >= 10
    assert (df['状态']=='通过').sum() >= 8