from __future__ import annotations
import argparse, hashlib, json, re, unicodedata, zipfile, tempfile
from pathlib import Path
import pandas as pd
import fitz
from platform_core import DATA_DIR, load_key, make_runtime_audit


def norm(s):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(s))).lower()


def audit_pdf_dir(pdf_dir: Path, manifest: pd.DataFrame) -> pd.DataFrame:
    rows=[]
    for _,r in manifest.iterrows():
        name=str(r["文件名"]); p=pdf_dir/name
        if not p.exists():
            rows.append({"文件名":name,"文件存在":False,"SHA256一致":False,"物理页数一致":False,"复验状态":"缺失"}); continue
        digest=hashlib.sha256(p.read_bytes()).hexdigest()
        with fitz.open(p) as doc:
            pages=len(doc); chars=sum(len(pg.get_text("text") or "") for pg in doc)
        exp_sha=r.get("预期SHA256", r.get("本轮SHA256", r.get("SHA256", "")))
        exp_pages=int(float(r.get("预期物理页数", r.get("本轮物理页数", r.get("物理页数", 0)))))
        sha_ok=digest==exp_sha; page_ok=pages==exp_pages
        rows.append({"文件名":name,"文件存在":True,"文件字节数":p.stat().st_size,"SHA256":digest,
                     "预期SHA256":exp_sha,"SHA256一致":sha_ok,"实际物理页数":pages,
                     "预期物理页数":exp_pages,"物理页数一致":page_ok,"原生文本字符数":chars,
                     "是否需要OCR":chars==0,"复验状态":"通过" if sha_ok and page_ok else "异常"})
    return pd.DataFrame(rows)


def run_full_audit(raw_pdf_dir: str | None = None, output_dir: str | None = None) -> dict:
    output=Path(output_dir) if output_dir else Path(__file__).resolve().parent/"audit_output"
    output.mkdir(parents=True,exist_ok=True)
    checks=make_runtime_audit()
    checks.to_csv(output/"runtime_data_audit.csv",index=False,encoding="utf-8-sig")
    result={"checks":checks.to_dict(orient="records"),"pdf_recheck":"使用已打包的V50.32独立复验清单"}
    if raw_pdf_dir:
        manifest=load_key("pdf_audit")
        pdf_result=audit_pdf_dir(Path(raw_pdf_dir),manifest)
        pdf_result.to_csv(output/"pdf_binary_recheck.csv",index=False,encoding="utf-8-sig")
        result["pdf_recheck"]={"files":len(pdf_result),"sha_pass":int(pdf_result["SHA256一致"].fillna(False).astype(bool).sum()),
                               "pages_pass":int(pdf_result["物理页数一致"].fillna(False).astype(bool).sum())}
    (output/"runtime_audit_summary.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    return result


if __name__ == "__main__":
    ap=argparse.ArgumentParser(description="汽车企业ESG研究一键批量审计")
    ap.add_argument("--raw-pdf-dir",default=None,help="可选：38份PDF解压后的目录；提供后会重新计算二进制SHA256与页数")
    ap.add_argument("--output-dir",default=None,help="审计输出目录")
    args=ap.parse_args()
    result=run_full_audit(args.raw_pdf_dir,args.output_dir)
    print(json.dumps(result,ensure_ascii=False,indent=2))