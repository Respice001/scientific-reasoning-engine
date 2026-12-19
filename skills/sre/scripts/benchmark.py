"""Offline paired benchmark. Python 3.10+. JSON, no provider or model calls.
plan questions.json [repeats] > runs.json
blind runs.json > ballots.json
score runs.json ballots.json > report.json
runs: questionnaire id, group, prompt plus arm, rep, id, answer, status,
model, seconds, tools. Use status ok, timeout or error. Blind BEFORE judging.
Ballots: set verdict correct, incorrect or overhold. Set major true/false
and optional originality 0..3. Do not edit id/prompt/answer.
"""
import hashlib,sys,json,random,secrets,math,statistics as stats
from collections import defaultdict

def require(flag,msg='invalid input'):
    if not flag:raise ValueError(msg)
def text(x):return isinstance(x,str) and bool(x.strip())
def fingerprint(rows):
    # Detect accidental edits, not an authenticated signature.
    fields=('qid','group','prompt','arm','rep','id')
    data=sorted(tuple(r[k] for k in fields) for r in rows)
    return hashlib.sha256(json.dumps(data,ensure_ascii=False).encode()).hexdigest()

def plan(items,repeats=2):
    require(type(repeats)==int and 1<=repeats<=100 and type(items)==list and items)
    rows=[]
    seen=set()
    for x in items:
        require(all(text(x[k]) for k in ('qid','group','prompt')) and x['qid'] not in seen,'duplicate or invalid task')
        seen.add(x['qid'])
        for rep in range(1,repeats+1):
            for arm in ['base','candidate']:
                rows.append(dict(qid=x['qid'],group=x['group'],prompt=x['prompt'],arm=arm,rep=rep,id=secrets.token_hex(12),
                                 status='pending',answer='',model=None,seconds=None,tools=None))
    key=fingerprint(rows)
    for r in rows:r["plan_hash"]=key
    random.SystemRandom().shuffle(rows)
    return rows

def validate(rows):
    require(type(rows)==list and rows)
    seen,ids,tasks=set(),set(),{}
    for x in rows:
        require(all(text(x[k]) for k in ('id','qid','group','prompt')))
        key=x['qid'],x['rep'],x['arm']
        require(type(x['rep'])==int and x['rep']>0 and x['arm'] in ('base','candidate'))
        require(key not in seen and x['id'] not in ids,'duplicate run')
        seen.add(key)
        ids.add(x['id'])
        task=(x['group'],x['prompt'])
        require(tasks.setdefault(x['qid'],task)==task,'task changed')
        require(x['status'] in ('ok','error','timeout'),'pending or invalid status')
        require(isinstance(x['answer'],str) and (x['status']!='ok' or text(x['answer'])),'empty answer')
        for k in ('seconds','tools'):
            v=x.get(k)
            require(v is None or (type(v) in (float,int) and 0<=v<=1e12 and (k!='tools' or type(v)==int)),'resource')
        require(x.get('model') is None or text(x['model']))
    reps=max(x['rep'] for x in rows)
    require(len(rows)==2*len(tasks)*reps,'missing pairs or uneven repeats')
    key=fingerprint(rows)
    require(all(r.get("plan_hash")==key for r in rows),"plan changed")
    return ids

def blind(rows):
    validate(rows)
    ballots=[dict(id=x['id'],prompt=x['prompt'],answer=x['answer'],verdict=None,major=None,originality=None) for x in rows]
    random.SystemRandom().shuffle(ballots)
    return ballots

def rate(a,b):return a/b if b else None
def distribution(v):
    y=sorted(t for t in v if t is not None)
    return dict(n=len(y),missing=len(v)-len(y),median=stats.median(y) if y else None,
                p90=y[math.ceil(.9*len(y))-1] if y else None)

def score(rows,ballots):
    ids=validate(rows)
    votes={v['id']:v for v in ballots}
    require(set(votes)==ids and len(ballots)==len(ids),'ballot mismatch')
    pairs=defaultdict(dict)
    groups={}
    for r in rows:
        v=votes[r['id']]
        require(all(v[k]==r[k] for k in ('prompt','answer')),'answer changed')
        require(v['verdict'] in ('correct','incorrect','overhold') and type(v['major'])==bool,'ungraded')
        require(not(v['major'] and v['verdict']=='correct'),'major error cannot pass')
        o=v.get('originality')
        require(o is None or (type(o)==int and 0<=o<=3),'originality')
        groups[r['qid']]=r['group']
        pairs[r['qid'],r['rep']][r['arm']]=int(r['status']=='ok' and v['verdict']=='correct')
    def summarize(tasks):
        cells=[(p['base'],p['candidate']) for (q,_),p in pairs.items() if q in tasks]
        n=len(cells)
        a,b=map(sum,zip(*cells))
        gain=cells.count((0,1))
        loss=cells.count((1,0))
        out=dict(tasks=len(tasks),paired_runs=n,delta=(b-a)/n,rescued=gain,broken=loss,
                 rescue_rate=rate(gain,n-a),damage_rate=rate(loss,a))
        for arm,count in [('base',a),('candidate',b)]:
            runs=[x for x in rows if x['qid'] in tasks and x['arm']==arm]
            vs=[votes[x['id']] for x in runs]
            out[arm]=dict(pass_rate=count/n,major=sum(v['major'] for v in vs),
                          overhold=sum(v['verdict']=='overhold' for v in vs),
                          failed=sum(x['status']!='ok' for x in runs),
                          seconds=distribution([x.get('seconds') for x in runs]),
                          tools=distribution([x.get('tools') for x in runs]),
                          characters=distribution([len(x['answer']) for x in runs]),
                          originality=distribution([v.get('originality') for v in vs]))
        return out
    models={x.get('model') for x in rows}
    return dict(overall=summarize(set(groups)),by_group={g:summarize({q for q in groups if groups[q]==g}) for g in sorted(set(groups.values()))},
                by_task_delta={q:summarize({q})['delta'] for q in sorted(groups)},
                same_model_reported=None if None in models else len(models)==1,
                caution='Descriptive only. Check actual versions, tools, budget, blinding and independent grading. Repeats are not independent tasks.')

if __name__=='__main__':
    op,*args=sys.argv[1:]
    def read(f):
        with open(f,encoding='utf-8-sig') as f:return json.load(f)
    if op=='plan':out=plan(read(args[0]),int(args[1]) if len(args)>1 else 2)
    elif op=='blind':out=blind(read(args[0]))
    elif op=='score':out=score(read(args[0]),read(args[1]))
    else:raise ValueError('plan | blind | score')
    print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False))
