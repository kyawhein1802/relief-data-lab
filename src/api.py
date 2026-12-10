"""Optional local REST API for aggregate data; no individual records exposed."""
import json, os
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query

app=FastAPI(title='Relief Data Lab',version='1.0',description='Synthetic data only; aggregate results')

def report():
    path=Path(os.environ.get('RELIEF_REPORT','demo/report.json'))
    if not path.is_file(): raise HTTPException(503,'Generate the report with python -m src.main first')
    return json.loads(path.read_text(encoding='utf-8'))

@app.get('/health')
def health(): return {'status':'ok','synthetic':True}

@app.get('/v1/quality')
def quality(): return report()['quality']

@app.get('/v1/indicators')
def indicators(area: str | None=None, round: int | None=Query(default=None,ge=1,le=3)):
    return {'synthetic':True,'groups':[g for g in report()['groups'] if (area is None or area==g['area']) and (round is None or round==g['round'])]}

@app.get('/v1/model-card')
def model_card(): return report()['model']
