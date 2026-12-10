import csv, sqlite3
from pathlib import Path
import pytest
from src.pipeline import generate, ingest, validate, summarize, FIELDS
from src.main import run
from src.api import app
from fastapi.testclient import TestClient

def test_validation():
    row=dict(zip(FIELDS, ('SYN-1','North','1','3','0','4','20','1','0')))
    seen=set(); assert validate(row,seen)[1] is None
    assert validate(row,seen)[1]=='duplicate_id'
    assert validate({**row,'record_id':'X','household_size':'-2'},seen)[1]=='out_of_range_household_size'
    assert validate({**row,'record_id':'X','food_gap_days':''},seen)[1]=='missing_food_gap_days'
    assert validate({**row,'record_id':'X','area':'unknown'},seen)[1]=='invalid_area'

def test_ingest_idempotent(tmp_path):
    raw=tmp_path/'raw.csv'; db=tmp_path/'db.sqlite'; generate(raw,200)
    a=ingest(raw,db); b=ingest(raw,db)
    assert a==b and a['accepted']==200 and a['received']==a['accepted']+a['rejected']
    assert sum(r['households'] for r in summarize(db))==200
    with sqlite3.connect(db) as c: assert c.execute('SELECT COUNT(*) FROM surveys').fetchone()[0]==200

def test_bad_schema_preserves_db(tmp_path):
    raw=tmp_path/'raw.csv'; db=tmp_path/'db.sqlite'; generate(raw,100); ingest(raw,db)
    raw.write_text('bad\n123\n')
    with pytest.raises(ValueError): ingest(raw,db)
    assert sum(r['households'] for r in summarize(db))==100

def test_full_run_and_api(tmp_path,monkeypatch):
    result=run(tmp_path,400); assert result['synthetic'] and result['model']['test_rows']==100
    assert 0<=result['model']['roc_auc']<=1
    assert '/*__PAYLOAD__*/null' not in (tmp_path/'dashboard.html').read_text()
    monkeypatch.setenv('RELIEF_REPORT',str(tmp_path/'report.json'))
    client=TestClient(app); assert client.get('/health').status_code==200
    response=client.get('/v1/indicators?area=North&round=2'); assert response.status_code==200
    assert all(g['area']=='North' and g['round']==2 for g in response.json()['groups'])
    assert client.get('/v1/indicators?round=8').status_code==422
    assert client.get('/v1/quality').json()['accepted']==400
    assert 'record_id' not in response.text
