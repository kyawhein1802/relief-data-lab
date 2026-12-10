"""Synthetic survey ingestion, validation, warehouse and aggregate reporting."""
from __future__ import annotations
import csv, json, random, sqlite3
from collections import Counter
from pathlib import Path

FIELDS = ('record_id','area','round','household_size','displaced','food_gap_days','water_minutes','income_loss','needs_followup')
AREAS = ('North','East','South','West','Central')
RANGES = {'household_size':(1,15),'displaced':(0,1),'food_gap_days':(0,7),'water_minutes':(0,180),'income_loss':(0,1),'needs_followup':(0,1),'round':(1,3)}

def generate(path: Path, n: int = 1200, seed: int = 42) -> None:
    if n < 100: raise ValueError('Use at least 100 simulated records')
    rng = random.Random(seed)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader()
        for i in range(n):
            area = rng.choice(AREAS); rnd = rng.randint(1,3)
            hh = rng.randint(1,9); displaced = int(rng.random()<0.37)
            food = rng.randint(0,7); water = rng.randint(0,95); loss = int(rng.random()<0.48)
            # Simulated outcome, not observed needs or evidence about real populations.
            p = min(.95, .05 + .055*food + .002*water + .15*displaced + .17*loss + .015*hh)
            row = dict(zip(FIELDS, (f'SYN-{i:05}',area,rnd,hh,displaced,food,water,loss,int(rng.random()<p))))
            w.writerow(row)
            if i % 97 == 0: w.writerow(row)  # duplicate
            if i % 83 == 0: w.writerow({**row,'record_id':f'BAD-{i:05}','household_size':-2})
            if i % 113 == 0: w.writerow({**row,'record_id':f'MISS-{i:05}','food_gap_days':''})

def validate(row: dict, seen: set[str]) -> tuple[dict | None, str | None]:
    rid = (row.get('record_id') or '').strip()
    if not rid: return None,'missing_id'
    if rid in seen: return None,'duplicate_id'
    area = (row.get('area') or '').strip()
    if area not in AREAS: return None,'invalid_area'
    clean = {'record_id':rid, 'area':area}
    for field,(lo,hi) in RANGES.items():
        raw = row.get(field)
        if raw is None or not raw.strip(): return None,f'missing_{field}'
        try: value = int(raw)
        except ValueError: return None,f'invalid_{field}'
        if not lo <= value <= hi: return None,f'out_of_range_{field}'
        clean[field] = value
    seen.add(rid)
    return clean,None

def ingest(csv_path: Path, db_path: Path) -> dict:
    """Full refresh, atomic transaction; only accepted IDs are marked as seen."""
    seen=set(); rejects=[]; records=[]; total=0
    with csv_path.open(encoding='utf-8',newline='') as f:
        reader=csv.DictReader(f)
        if not set(FIELDS).issubset(reader.fieldnames or []): raise ValueError('Missing required CSV columns')
        for line,row in enumerate(reader,start=2):
            total+=1; clean,reason=validate(row,seen)
            if reason: rejects.append((line,reason))
            else: records.append(tuple(clean[k] for k in FIELDS))
    if not records: raise ValueError('No valid records; existing warehouse left unchanged')
    db_path.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(db_path) as db:
        db.execute('BEGIN')
        db.execute('DROP TABLE IF EXISTS surveys'); db.execute('DROP TABLE IF EXISTS rejects')
        db.execute('''CREATE TABLE surveys(record_id TEXT PRIMARY KEY, area TEXT NOT NULL, round INTEGER CHECK(round BETWEEN 1 AND 3), household_size INTEGER CHECK(household_size BETWEEN 1 AND 15), displaced INTEGER CHECK(displaced IN (0,1)), food_gap_days INTEGER CHECK(food_gap_days BETWEEN 0 AND 7), water_minutes INTEGER CHECK(water_minutes BETWEEN 0 AND 180), income_loss INTEGER CHECK(income_loss IN (0,1)), needs_followup INTEGER CHECK(needs_followup IN (0,1)))''')
        db.execute('CREATE TABLE rejects(source_line INTEGER, reason TEXT NOT NULL)')
        db.executemany('INSERT INTO surveys VALUES (?,?,?,?,?,?,?,?,?)',records)
        db.executemany('INSERT INTO rejects VALUES (?,?)',rejects)
        db.execute('CREATE INDEX idx_area_round ON surveys(area,round)')
    return {'received':total,'accepted':len(records),'rejected':len(rejects),'reasons':dict(Counter(reason for _,reason in rejects))}

def summarize(db_path: Path) -> list[dict]:
    with sqlite3.connect(db_path) as db:
        db.row_factory=sqlite3.Row
        return [dict(r) for r in db.execute('''SELECT area, round, COUNT(*) AS households, SUM(displaced) AS displaced, SUM(income_loss) AS income_loss, SUM(food_gap_days) AS food_days, SUM(water_minutes) AS water_minutes, SUM(needs_followup) AS simulated_followup FROM surveys GROUP BY area,round ORDER BY area,round''')]

def write_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(obj,indent=2),encoding='utf-8')
