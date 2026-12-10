"""Run: python -m src.main --output demo"""
import argparse, json
from pathlib import Path
from .pipeline import generate, ingest, summarize, write_json
from .model import evaluate

ROOT=Path(__file__).resolve().parents[1]

def run(output: Path, n: int=1200, seed: int=42) -> dict:
    output.mkdir(parents=True,exist_ok=True)
    raw=output/'synthetic_surveys.csv'; db=output/'warehouse.sqlite'
    generate(raw,n,seed); quality=ingest(raw,db)
    payload={'synthetic':True,'quality':quality,'groups':summarize(db),'model':evaluate(db)}
    write_json(output/'report.json',payload)
    template=(ROOT/'src'/'dashboard.html').read_text(encoding='utf-8')
    # Payload is generated from controlled synthetic categorical/numeric data.
    (output/'dashboard.html').write_text(template.replace('/*__PAYLOAD__*/null',json.dumps(payload).replace('<','\\u003c')),encoding='utf-8')
    return payload

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'demo'); parser.add_argument('--rows',type=int,default=1200); parser.add_argument('--seed',type=int,default=42)
    args=parser.parse_args(); result=run(args.output,args.rows,args.seed)
    print(json.dumps({'quality':result['quality'],'model':result['model']},indent=2))
