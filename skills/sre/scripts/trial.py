"""Offline paired trial. Run beside benchmark.py with Python 3.10+."""
import csv, hashlib, json, sys
from pathlib import Path
import benchmark as b

def digest(obj):
    data = json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False)
    return hashlib.sha256(data.encode()).hexdigest()

def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def save(path, obj):
    with open(path, 'x', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, allow_nan=False)

def rules(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f, delimiter='\t'))
    b.require(all(b.text(r['required']) for r in rows), 'missing rubric')
    return rows

def setup(protocol, rubric, out):
    p = load(protocol)
    for key in 'base candidate model materials tools budget grading failures context split'.split():
        b.require(b.text(p.get(key)), key)
    b.require(p['base'] != p['candidate'], 'same arms')
    items = rules(rubric)
    runs = b.plan(items, p['repeats'])
    for r in runs:
        r.update(actual_arm=None, conditions_match=None)
    lock = dict(protocol=p, rubric=digest(items), template=digest(runs))
    target = Path(out)
    target.mkdir()
    save(target/'lock.json', lock)
    save(target/'runs.json', runs)
    return digest(lock)

def check(folder, pin, rubric):
    lock = load(Path(folder)/'lock.json')
    b.require(digest(lock) == pin, 'protocol changed')
    b.require(digest(rules(rubric)) == lock['rubric'], 'rubric changed')
    p = lock['protocol']
    runs = load(Path(folder)/'runs.json')
    b.validate(runs)
    template = []
    for r in runs:
        b.require(r['model'] == p['model'], 'wrong or unknown model')
        b.require(r['actual_arm'] == p[r['arm']], 'wrong or unknown arm')
        b.require(r['conditions_match'] is True, 'conditions not confirmed')
        template.append(dict(r, model=None, actual_arm=None, conditions_match=None,
                             answer='', status='pending', seconds=None, tools=None))
    b.require(digest(template) == lock['template'], 'plan/order changed')
    return runs

def blind(folder, pin, rubric, output):
    runs = check(folder, pin, rubric)
    save(output, b.blind(runs))
    return digest([pin, runs])

def score(folder, pin, rubric, sealed, ballots, output):
    runs = check(folder, pin, rubric)
    b.require(digest([pin, runs]) == sealed, 'results changed after blinding')
    votes = load(ballots)
    failed = {r['id'] for r in runs if r['status'] != 'ok'}
    b.require(all(v['verdict']=='incorrect' for v in votes if v['id'] in failed),
              'failed run must be incorrect')
    report = b.score(runs, votes)
    report.update(protocol_pin=pin, results_pin=sealed, ballots_hash=digest(votes),
                  protocol=load(Path(folder)/'lock.json')['protocol'])
    save(output, report)
    return 'descriptive report saved'

if __name__ == '__main__':
    print({'setup':setup,'blind':blind,'score':score}[sys.argv[1]](*sys.argv[2:]))
