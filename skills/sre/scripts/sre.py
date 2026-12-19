"""SRE 0.15.1 | Python 3.10+ | offline. Use plan(), calculate(), record(), audit(), brief().
Instant向け：このファイルを読み、GUIDEとplanの必要工程だけ適用。実行できない工程は未実施と明記。"""
import sys,json,re,uuid,hashlib,statistics as st,math,random,datetime as dt
from pathlib import Path
GUIDE="""目的と判断閾値を固定。観測・仮定・未知を分け、競合機序から異なる観測予測を一つ導く。
一次資料は原文と対象条件を確認、未確認なら保留。数値は単位、境界、別解で検査。
最も強い反例で結論が変わるかを示す。結論、根拠、残る不確かさ、次の識別試験の順に短く。
単純問は直答。外部有料API、上位モデル、別エージェントを起動しない。状態は公開可能な検証記録のみ。"""
RULES={'Deep':'深く|多段|複雑|機序|順序を逆|入れ替え|条件を変え|依存性|交絡','Critical':'反証|査読|反論|誤り|批判',
'Discovery':'新規|異分野|仮説を(作|立|構築)|着想','Quantitative':'定量|計算|数理|シミュ|不確かさ|感度分析|[0-9].*(mg|Pa|m/s|%)',
'Research':'研究計画|実験計画|試験設計|研究課題|研究デザイン',
'Decision':'意思決定|選ぶ|選択|選定|どちら|採用|比較して'}
def need(ok,msg='invalid input'):
    if not ok: raise ValueError(msg)
def label(x):
    return isinstance(x,str) and bool(x.strip())
def _legacy_plan(q,mode='Auto'):
    need(label(q) and label(mode))
    q=re.sub(r"(反証|査読|定量|計算|文献|検索)(は|が)?(不要|なし|しないで)","",q)
    modes=list(dict.fromkeys(mode.split('+')))
    if mode=='Auto':
        modes=[k for k,v in RULES.items() if re.search(k+'|'+v,q,re.I)] or ['Standard']
    need(set(modes)<=set(RULES)|{'Standard'},'unknown mode')
    source=bool(re.search('文献|論文|最新|出典|DOI|規格|法令|安全|エビデンス|新規性|実証',q,re.I))
    quant='Quantitative' in modes
    stages=['frame']
    if set(modes)&{'Discovery','Deep','Critical','Research'}: stages+=['hypotheses']
    if source: stages+=['evidence']
    if quant: stages+=['quant']
    if 'Decision' in modes: stages+=['tradeoff']
    if 'Research' in modes: stages+=['design']
    if modes!=['Standard'] or source: stages+=['review']
    stages+=['synthesis']
    action='run'
    for a,p in [('pause','中断|待って|まだ途中'),('conclude','現時点の結論|一旦まとめ|暫定結論'),('resume','再開|推論を続け')]:
        if re.search(p,q): action=a;break
    return dict(modes=modes,action=action,stages=stages,complexity=len(stages)-2,
        domains=[d for d,r in [('chem','化学|積層|膜|透過|クロマト'),('bio','RNA|老化|代謝'),('physics','煙突|拡散|流量'),('stats','統計|交絡|RNA|不確かさ')] if re.search(r,q,re.I)] or ['open'],
        check=['目的・成立条件']+(['値・単位・誤差モデル'] if quant else [])+(['一次資料・対象一致'] if source else []),
        uncertainty='未評価。欠測と反例で判定',limit=1 if len(stages)==2 else 2,
        stop='判断不変・識別情報なし・上限のいずれか')
def _plan04(q,mode='Auto'):
    p=_legacy_plan(q,mode)
    if p['action']!='run':return p
    stages=p['stages']
    if set(p['modes']) & {'Critical','Deep','Research','Discovery'}:
        if 'evidence' not in stages and re.search('実機|実際|実測|臨床|効果|仮説|妥当性|研究|検証|再現性|先行',q):
            stages.insert(stages.index('hypotheses')+1,'evidence')
        stages.insert(stages.index('review'),'counterexample')
    if re.search(r'(検索|ウェブ|Web|文献調査)(は|を)?(しないで|禁止|不要|なし)',q,re.I) and 'evidence' in stages:
        stages.remove('evidence')
    p['complexity']=len(stages)-2
    if 'evidence' in stages and '一次資料・対象一致' not in p['check']:p['check'].append('一次資料・対象一致')
    if 'evidence' not in stages:p['check']=[x for x in p['check'] if x!='一次資料・対象一致']
    return p

def _plan05(q,mode='Auto'):
    p=_plan04(q,mode)
    if p['action']!='run':return p
    m=set(p['modes']);stages=p['stages']
    cue=re.search('最適化|閾値|逆転|損益分岐|感度分析|倍増|[0-9２]+倍|トレードオフ',q)
    if re.search('とは[？?。]*$|意味を教えて|単位換算',q):cue=None
    if re.search('(最適化|モデル拡張|追加計算)(は|が|を)?(不要|しないで|なし)',q):cue=None
    if (cue or ('Quantitative' in m and m & {'Deep','Critical','Research','Decision','Discovery'})) and not re.search('(モデル拡張|追加計算)(は|が|を)?(不要|しないで|なし)',q):
        if 'quant' not in stages:
            if p['modes']==['Standard']:p['modes']=[]
            p['modes'].append('Quantitative')
            stages.insert(stages.index('frame')+1 if 'hypotheses' not in stages else stages.index('hypotheses')+1,'quant')
            p['check'].append('値・単位・誤差モデル')
        if 'evidence' not in stages and re.search('実務|実測|河川|観測|測定法|実環境|臨床|製品|実験系',q) and not re.search(r'(検索|ウェブ|Web|文献調査)(は|を)?(しないで|禁止|不要|なし)',q,re.I):
            stages.insert(stages.index('quant'),'evidence')
            p['check'].append('一次資料・対象一致')
        stages.insert(stages.index('quant')+1,'extension')
        if 'review' not in stages:stages.insert(-1,'review')
        p['check'].append('未モデル化変数・成立域・判定の逆転')
        p['complexity']=len(stages)-2
    return p

# Offline discovery checks. Text judgments come from the reviewer, not from the sorter.
def branches(axes):
    """Cyclic coverage without building the Cartesian product."""
    if not isinstance(axes,dict) or not 2<=len(axes)<=6:
        raise ValueError('2..6 axes')
    def valid(x):
        return isinstance(x,str) and x.strip()==x and 0<len(x)<=200
    for key,v in axes.items():
        if not valid(key) or not isinstance(v,list) or not 2<=len(v)<=8 or not all(map(valid,v)) or len(set(v))!=len(v):
            raise ValueError('unique axis levels')
    # Distinct cyclic offsets cover all levels, plus a crossed combination.
    size=max(map(len,axes.values()))
    result=[{k:v[i%len(v)] for k,v in axes.items()} for i in range(size)]
    cross={k:v[j%len(v)] for j,(k,v) in enumerate(axes.items())}
    if cross not in result: result.append(cross)
    return result

def duel(rows):
    """Independent maxima. Never compensate a failed check with novelty."""
    if not isinstance(rows,list) or not 1<=len(rows)<=20: raise ValueError('rows')
    fields='id family change prediction rival reject test checks evidence origin impact cost'.split()
    seen=set()
    groups={}
    status={}
    for h in rows:
        if not isinstance(h,dict) or set(h)!=set(fields): raise ValueError('fields')
        for key in fields:
            if key=='checks': continue
            v=h[key]
            if not isinstance(v,str) or not v.strip() or v!=v.strip() or len(v)>1500: raise ValueError(key)
        i=h['id']
        if i in seen: raise ValueError('duplicate id')
        seen.add(i)
        checks=h['checks']
        if not isinstance(checks,dict) or set(checks)!=set('model metric rival identification'.split()) or any(v not in ('pass','fail','unknown') for v in checks.values()):
            raise ValueError('checks')
        for key,values in dict(evidence=('L0','L1','L2','L3','L4'),origin=('known','transfer','reframe'),impact=('local','broad'),cost=('ready','later')).items():
            if h[key] not in values: raise ValueError(key)
        groups.setdefault(''.join(h['prediction'].casefold().split()),[]).append(i)
        flags=set(checks.values())
        status[i]='棄却・要改訂' if 'fail' in flags else '保留' if 'unknown' in flags else '検証候補'
    ties=[g for g in groups.values() if len(g)>1]
    tied={i for g in ties for i in g}
    for i in tied:
        if status[i]=='検証候補':status[i]='識別保留'
    def top(pool,key):
        if not pool:return []
        best=max(map(key,pool))
        return [h['id'] for h in pool if key(h)==best]
    eligible=[h for h in rows if status[h['id']]=='検証候補']
    # A reference with matching variables is necessary, not evidence of causation.
    supported=[h for h in eligible if h['evidence'] in ('L3','L4')]
    from itertools import combinations
    # Require three simultaneously different families AND predictions.
    keys=[(''.join(h['family'].casefold().split()),''.join(h['prediction'].casefold().split())) for h in rows]
    diverse=any(len({a for a,b in subset})==len({b for a,b in subset})==3 for subset in combinations(keys,3))
    explore=top([h for h in rows if h['origin']!='known'],lambda h:('known','transfer','reframe').index(h['origin']))
    lead=top(supported,lambda h:h['evidence'])
    return dict(status=status,indistinguishable=ties,diverse=diverse,
                lead=lead,explore=explore,
                challenge=[h['id'] for h in rows if h['impact']=='broad'],
                feasible=[h['id'] for h in eligible if h['cost']=='ready'],
                both=[i for i in explore if i in lead and diverse])

def _plan06(q,mode='Auto'):
    need(label(q) and label(mode))
    if mode=='Auto' and re.search('新規性とは|Discoveryとは|新規仮説とは|仮説を作らないで',q,re.I):
        mode='+'.join([m for m in _legacy_plan(q)['modes'] if m!='Discovery']) or 'Standard'
    if mode=='Auto' and re.search('新理論|独創|発想|未知の状態変数|新しい.{0,8}(理論|仮説|研究)|別の原理|常識を疑',q) and not re.search('とは[？?。]*$|発想は不要',q):
        mode='+'.join([m for m in _legacy_plan(q)['modes'] if m not in ('Discovery','Standard')]+['Discovery'])
    p=_plan05(q,mode)
    if 'Discovery' in p['modes'] and p['action']=='run':
        p['stages'].insert(p['stages'].index('review')+1,'discovery')
        p['check']+=['異なる3原理・予測差','全案に同一の反証検査・非相殺選抜']
        p['complexity']=len(p['stages'])-2
    return p

def evolve(generations, exclude=()):
    """Replay a bounded ledger; review assertions are supplied, not inferred."""
    from itertools import combinations
    def require(test, message):
        if not test: raise ValueError(message)
    def norm(x):return ''.join(x.casefold().split())
    def ok(x):return isinstance(x,str) and 0<len(x.strip())<=1500
    require(type(generations)==list and 1<=len(generations)<=4,'1..4 generations')
    require(isinstance(exclude,(list,tuple)) and all(map(ok,exclude)),'exclude families')
    old={norm(x) for x in exclude}
    archive={}; used=set(); history=[]; signatures=set(); stop=None
    for g,group in enumerate(generations):
        require(not stop,'generation after stop')
        require(type(group)==list and (3 if g==0 else 1)<=len(group)<=5,'generation size')
        current={}; gain=False
        for row in group:
            require(type(row)==dict and set(row)==set('id family op parents model prediction rival reject test proof checks evidence source'.split()),'row fields')
            for k in set(row)-{'parents','checks','proof'}: require(ok(row[k]),k)
            i=row['id']; op=row['op']; parents=row['parents']
            require(i.strip()==i and i not in archive and i not in current,'unique id')
            counts={'seed':0} if g==0 else {'mutation':1,'cross':2,'immigrant':0}
            require(op in counts and type(parents)==list and len(parents)==counts[op] and all(ok(p) and p in archive for p in parents) and len(set(parents))==len(parents),'lineage')
            if op=='cross':used.add(tuple(sorted(parents)))
            keys={'model','metric','rival','identification'}
            c=row['checks']; proof=row['proof']
            require(type(c)==type(proof)==dict and set(c)==set(proof)==keys,'four checks')
            require(all(x in ('pass','fail','unknown') for x in c.values()),'verdict')
            require(all(isinstance(v,str) and len(v)<=1500 for v in proof.values()),'proof')
            level=row['evidence']
            require(level in ['L'+str(n) for n in range(5)],'level')
            # Empty or placeholder reasons cannot support an affirmative verdict.
            def supplied(s):
                return norm(s) not in ('','-','?','未確認','未実施','不明','なし','unknown','pass','合格','n/a','未検証')
            missing=[k for k in sorted(keys) if c[k]!='unknown' and not supplied(proof[k])]
            reasons=[norm(proof[k]) for k in keys if c[k]=='pass']
            if len(set(reasons))!=len(reasons):missing.append('repeated_proof')
            if level>='L3' and not supplied(row['source']):missing.append('source')
            verdict='hold' if missing else ('reject' if 'fail' in c.values() else ('hold' if 'unknown' in c.values() else 'candidate'))
            family=norm(row['family']); pred=norm(row['prediction'])
            sig=(family,pred)
            if sig not in signatures:gain=True
            signatures.add(sig)
            current[i]=dict(family=family,prediction=pred,verdict=verdict,missing=missing,level=level)
        archive.update(current)
        history.append(list(current))
        if not gain:stop='no_new_prediction_family'
        elif g==3:stop='generation_limit'
    # Deduplicate within a mechanism. Different mechanisms with identical observed
    # predictions remain unidentified, including in the presence of a weak rival.
    by_pred={}
    for i,v in archive.items():
        if v['verdict']!='reject':by_pred.setdefault(v['prediction'],{}).setdefault(v['family'],[]).append(i)
    ties=[sum(d.values(),[]) for d in by_pred.values() if len(d)>1]
    tied={i for d in ties for i in d}
    pool=[i for i,v in archive.items() if v['verdict']=='candidate' and i not in tied and v['level']>='L3']
    lead=[i for i in pool if archive[i]['level']==max(archive[j]['level'] for j in pool)]
    base=(lead or history[0])[0]
    challenger=[i for i,v in archive.items() if v['family'] not in old|{archive[base]['family']} and
                v['prediction']!=archive[base]['prediction'] and v['verdict']!='reject']
    # All generations, including rejected parents, are available as fragments.
    pairs=[sorted((i,j)) for i,j in combinations(archive,2) if archive[i]['family']!=archive[j]['family']
           and tuple(sorted((i,j))) not in used]
    pairs.sort(key=lambda ij:(not any(i in challenger for i in ij),not any(i in history[-1] for i in ij),ij))
    avoid=sorted(old|{archive[base]['family']})
    return dict(history=history,archive=archive,lead=lead,reference=base,challengers=challenger,
                indistinguishable=ties,stop=stop,next_ops={} if stop else
                dict(cross=pairs[:2],mutate=base,immigrant_exclude=avoid))
    
def fit_terms(train, terms, tolerance=0.0, limit=4):
    """Bounded additive search. Vectors are contributions in the target unit.
    Generation 0 is zero residual. Every unseen subset is tested once."""
    from itertools import combinations
    from math import isfinite,fsum
    def vector(v):
        return type(v)==list and 1<=len(v)<=4096 and all(type(x) in (float,int) and abs(x)<=1e60 and isfinite(x) for x in v)
    if not vector(train) or type(terms)!=dict or not 1<=len(terms)<=12:raise ValueError('training data')
    if not all(type(k)==str and k.strip() and vector(v) and len(v)==len(train) for k,v in terms.items()):raise ValueError('terms')
    if type(limit)!=int or not 1<=limit<=4 or not vector([tolerance]) or tolerance<0:raise ValueError('bounds')
    log=[]; fits=[]
    for size in range(min(limit,len(terms)+1)):
        for genes in combinations(sorted(terms),size):
            err=[fsum([y]+[-terms[k][j] for k in genes]) for j,y in enumerate(train)]
            worst=max(range(len(train)),key=lambda j:abs(err[j]))
            log.append(dict(genes=list(genes),mse=fsum(e*e for e in err)/len(err),max_error=abs(err[worst]),worst_index=worst))
            if abs(err[worst])<=tolerance:fits.append(list(genes))
    return dict(audit=log,compatible=fits,status='none' if not fits else 'ambiguous' if len(fits)>1 else 'training_only')

def _plan07(q,mode='Auto'):
    need(label(q) and label(mode))
    tokens=mode.split('+')
    if mode=='Auto':
        if re.search(r'(?i)\bevolution of\b|\bevolutionary\b|進化探索とは|進化探索の意味',q) and not re.search(r'(?i)evolutionモード|エボリューションで',q):return _plan06(q,mode)
        if re.search(r'(?i)(Evolution|エボリューション|進化探索)(モード)?(を|は|で)?(オフ|使わない|使わず|使用しない|実行しない|の説明|について|って何)',q):return _plan06(q,mode)
        match=r'(?i)(?<![a-z])evolution(?![a-z])|エボリューション|進化探索|仮説を進化させ'
        if not re.search(match,q) or re.search(r'(?i)(Evolution|エボリューション|進化探索)(モード)?(は|を)?(禁止|不要|なし|使わ|使用しな|とは|の意味)|仮説を進化させない',q):
            return _plan06(q,mode)
        tokens=_plan06(q)['modes']
    elif 'Evolution' not in tokens:return _plan06(q,mode)
    use=[x for x in tokens if x not in ('Evolution','Standard','Discovery')]
    p=_plan06(q,'+'.join(['Discovery']+use))
    p['modes'].insert(0,'Evolution')
    if p['action']=='run':
        p['stages'].insert(p['stages'].index('discovery'),'evolution')
        p['check']+=['親子ID・根拠付き4検査・異質案の同等展開']
        p['complexity']=len(p['stages'])-2
    return p

# Offline checks for measurement troubleshooting. No external calls or code from input.
def _dlabel(x):
    return type(x)==str and 0<len(x)<=500 and x==x.strip()

def _dnum(x):
    return type(x) in (int,float) and abs(x)<=1e90

def anomaly(rows,unit):
    """Use prespecified limits, preserving missing observations and run order."""
    if not _dlabel(unit) or type(rows)!=list or not 1<=len(rows)<=500:raise ValueError('unit/rows')
    groups={}; status=[]; alerts=[]
    for j,r in enumerate(rows):
        if type(r)!=dict or set(r)!={'group','value','low','high','unit'} or not _dlabel(r['group']) or r['unit']!=unit:
            raise ValueError('row or unit mismatch')
        x,l,h=r['value'],r['low'],r['high']
        if any(y is not None and not _dnum(y) for y in [x,l,h]) or (l is not None and h is not None and l>h):
            raise ValueError('value/limits')
        flag=('missing' if x is None else 'no_baseline' if l is h is None else
              'low' if l is not None and x<l else 'high' if h is not None and x>h else 'within')
        status.append(flag)
        if flag in ('low','high'):alerts.append(j+1)
        if x is not None:groups.setdefault(r['group'],[]).append(j+1)
    from itertools import combinations
    blocked=[[a,b] for a,b in combinations(groups,2) if max(groups[a])<min(groups[b])]
    return dict(status=status,alerts=alerts,order_flags=blocked,unit=unit)

def diagnosis(hypotheses,tests,budget=None):
    """Deterministic possibility sets. Unknown = null, compatible with every outcome."""
    from itertools import combinations
    if type(hypotheses)!=list or not 2<=len(hypotheses)<=24 or not all(map(_dlabel,hypotheses)) or len(set(hypotheses))!=len(hypotheses):raise ValueError('hypotheses')
    if type(tests)!=list or len(tests)>64 or (budget is not None and (not _dnum(budget) or budget<0)):raise ValueError('tests/budget')
    live=hypotheses[:];seen=set();pending=[];removed={}
    for t in tests:
        if type(t)!=dict or set(t)!={'id','cost','outcomes','possible','observed'}:raise ValueError('test fields')
        i,c,o,p,v=[t[k] for k in ('id','cost','outcomes','possible','observed')]
        if not _dlabel(i) or i in seen or not _dnum(c) or c<0:raise ValueError('id/cost')
        seen.add(i)
        if type(o)!=list or not 2<=len(o)<=32 or not all(map(_dlabel,o)) or len(o)!=len(set(o)) or (v is not None and v not in o):raise ValueError('outcomes')
        if type(p)!=dict or set(p)!=set(hypotheses):raise ValueError('prediction coverage')
        if any(z is not None and (type(z)!=list or not 1<=len(z)<=len(o) or not all(y in o for y in z)) for z in p.values()):raise ValueError('prediction')
        possible={h:set(p[h] or o) for h in hypotheses}
        if v is None:
            pending.append((i,c,o,possible))
        else:
            for h in live[:]:
                if v not in possible[h]:live.remove(h);removed[h]=i
    ranked=[];pairs=list(combinations(live,2));unresolved=set(pairs)
    for i,c,o,p in pending:
        if budget is not None and c>budget:continue
        by={y:[h for h in live if y in p[h]] for y in o}
        split=[pair for pair in pairs if p[pair[0]].isdisjoint(p[pair[1]])]
        unresolved.difference_update(split)
        ranked.append(dict(id=i,cost=c,worst=max(map(len,by.values())),pairs=len(split),branches=by))
    ranked.sort(key=lambda r:(r['worst'],-r['pairs'],r['cost'],r['id']))
    best=ranked[0] if ranked else None
    reason=('revise' if not live else 'confirm' if len(live)==1 else
            'no_split' if not best or best['worst']==len(live) else 'test')
    return dict(remaining=live,excluded_by=removed,unresolved=sorted(map(list,unresolved)),action=reason,
                next_test=best['id'] if reason=='test' else None,ranking=ranked)

def bayes(prior,likelihood,observed=None):
    """One categorical test. Require explicit priors and conditional probabilities."""
    from math import log2,fsum
    def valid(d):
        return (type(d)==dict and 2<=len(d)<=32 and all(map(_dlabel,d))
                and all(_dnum(x) and 0<=x<=1 for x in d.values()) and abs(fsum(d.values())-1)<1e-10)
    if not valid(prior) or type(likelihood)!=dict or set(prior)!=set(likelihood) or not all(map(valid,likelihood.values())):raise ValueError('probability table')
    outcomes=next(iter(likelihood.values()))
    if any(set(r)!=set(outcomes) for r in likelihood.values()) or (observed is not None and observed not in outcomes):raise ValueError('outcomes')
    joint={o:{h:prior[h]*r[o] for h,r in likelihood.items()} for o in outcomes}
    prob={o:fsum(d.values()) for o,d in joint.items()}
    info=fsum(x*(log2(likelihood[h][o])-log2(prob[o])) for o,d in joint.items() for h,x in d.items() if x)
    if observed is not None and not prob[observed]:raise ValueError('impossible observation')
    return dict(bits=max(0.,info),probability=prob,posterior=None if observed is None else
                {h:x/prob[observed] for h,x in joint[observed].items()})

def meta(checks):
    """Missing evidence blocks a positive self-assessment."""
    names=['baseline','order','identity','alternatives','confirmation','method']
    if type(checks)!=dict or not set(checks)<=set(names):raise ValueError('check names')
    gaps=[]
    for k in names:
        item=checks.get(k,{'status':'unknown','basis':''})
        if type(item)!=dict or set(item)!={'status','basis'} or item['status'] not in ('pass','fail','unknown','na') or type(item['basis'])!=str:raise ValueError('check')
        if item['status'] in ('unknown','fail') or not _dlabel(item['basis']) or item['basis'].lower() in ('合格','未確認','なし','-','不明','unknown','pass','n/a'):gaps.append(k)
    return dict(gaps=gaps,review='hold' if gaps else 'documented')

def _plan08(q,mode='Auto'):
    need(label(q) and label(mode))
    extras=['Anomaly','Diagnosis','Meta']
    if mode=='Auto':
        p=_plan07(q)
        if p['action']!='run':return p
        a=bool(re.search(r'異常|違和感|おかしい|想定外|不自然|いつもと違|普段と違|ブランク.{0,22}(出|高|検出)|外れ値|(?<![a-z])Anomaly(?![a-z])',q,re.I))
        d=bool(re.search(r'異常ブランク|汚染かな|原因(究明|分析|推定|特定|候補|調査)|原因.{0,10}(何|なに|だろ|絞|調べ|考え|探|突き止め|特定)|切り分け|トラブルシュート|故障診断|(?<![a-z])Diagnosis(?![a-z])',q,re.I))
        m=bool(re.search(r'推論.{0,5}(監査|点検)|見落とし|思い込み|メタ認知|(?<![a-z])Meta(?![a-z])(?![- ]analysis)',q,re.I))
        if re.search('とは[？?。]*$|の意味|定義だけ',q) or re.search('診断不要|原因究明は不要|Diagnosisを使わ',q,re.I):return p
        if a and re.search('ブランク|測定|水質|装置|なぜ|原因|故障|汚染',q):d=True
    else:
        tokens=mode.split('+')
        if not set(tokens)&set(extras):return _plan07(q,mode)
        a,d,m=[x in tokens for x in extras]
        p=_plan07(q,'+'.join(x for x in tokens if x not in extras) or 'Standard')
        if p['action']!='run':return p
    if not (a or d or m):return p
    no_search=re.search(r'(検索|ウェブ|Web|文献調査)(は|を)?(しない|禁止|不要|なし|使わ)',q,re.I)
    if no_search and 'evidence' in p['stages']:
        p['stages'].remove('evidence')
        p['check']=[k for k in p['check'] if k!='一次資料・対象一致']
    active=(['Anomaly'] if a or d else [])+(['Diagnosis'] if d else [])+['Meta']
    p['modes']=[x for x in p['modes'] if x!='Standard']+active
    steps=p['stages']
    if d or a:steps.insert(1,'anomaly')
    if d:
        if 'hypotheses' not in steps:steps.insert(2,'hypotheses')
        if re.search('告示|公定法|規格|法令|悪臭防止法',q) and 'evidence' not in steps and not no_search:
            steps.insert(steps.index('hypotheses')+1,'evidence')
        steps.insert(steps.index('review') if 'review' in steps else steps.index('synthesis'),'diagnosis')
    steps.insert(steps.index('synthesis'),'meta')
    p['check']+=['基準・順序・同定・代替説明・確認・方法の監査']
    p['complexity']=len(steps)-2
    p['limit']=2
    return p


# Audit submitted evidence. Text labels are not interpreted as proof.
def question(rows):
    """Select a discriminating question without inventing outcome probabilities."""
    need(type(rows)==list and 1<=len(rows)<=16)
    seen=set();usable=[];gaps=[]
    for row in rows:
        need(type(row)==dict and set(row)=={'ask','observe','if_yes','if_no','burden'})
        need(all(_dlabel(row[k]) for k in row if k!='burden'))
        need(_dnum(row['burden']) and row['burden']>=0)
        key=row['ask'].casefold()
        need(key not in seen,'duplicate question')
        seen.add(key)
        if row['if_yes'].casefold()==row['if_no'].casefold():
            gaps.append(row['ask'])
        else:usable.append(row)
    return dict(next=min(usable,key=lambda x:x['burden'],default=None),unchanged=gaps)

def model_audit(target,unit,domain,interval,checks,points=None):
    """Closed intervals in one declared coordinate. Explicit regimes only."""
    need(_dlabel(target) and _dlabel(unit))
    for r in (domain,interval):
        need(type(r)==list and len(r)==2 and all(map(_dnum,r)) and r[0]<=r[1])
    keys=('source','regime','units','limit','coupling','objective','independent')
    need(type(checks)==dict and set(checks)<=set(keys))
    gaps=[];failed=[]
    for key in keys:
        if key not in checks:
            gaps.append(key);continue
        item=checks[key]
        need(type(item)==list and len(item)==2 and item[0] in ('pass','fail','unknown') and _dlabel(item[1]))
        if item[0]=='unknown':gaps.append(key)
        if item[0]=='fail':failed.append(key)
    if interval[0]<domain[0] or interval[1]>domain[1]:failed.append('domain')
    if points is not None:
        need(type(points)==list and 1<=len(points)<=100000 and all(map(_dnum,points)))
        if min(points)<domain[0] or max(points)>domain[1]:failed.append('points_outside')
        if min(points)>interval[0] or max(points)<interval[1]:gaps.append('coverage')
    return dict(status='revise' if failed else 'hold' if gaps else 'reviewed',failed=failed,gaps=gaps)

def experimental_audit(levels,sequence,carry=True,blocks=None):
    """Count within-run transitions. Blocks are nuisance labels, not resets."""
    need(type(levels)==list and 2<=len(levels)<=12 and all(map(_dlabel,levels)) and len(set(levels))==len(levels))
    need(type(sequence)==list and 1<=len(sequence)<=10000 and all(x in levels for x in sequence))
    need(type(carry)==bool)
    counts={a:{b:0 for b in levels} for a in levels}
    for a,b in zip(sequence,sequence[1:]):counts[a][b]+=1
    missing=[[a,b] for a in levels for b in levels if not counts[a][b]] if carry else []
    gaps=[x for x in levels if x not in sequence]
    overlap=None
    if blocks is not None:
        need(type(blocks)==list and len(blocks)==len(sequence) and all(map(_dlabel,blocks)))
        by={k:set() for k in levels}
        for a,b in zip(sequence,blocks):by[a].add(b)
        overlap=sorted(set.intersection(*by.values()))
    return dict(transitions=counts,missing_pairs=missing,missing_levels=gaps,shared_blocks=overlap,
                status='review_design' if gaps or missing or overlap==[] else 'coverage_only')

_EXTRA={'Question':'question','ModelAudit':'model_audit','ExperimentalAudit':'experimental_audit'}
def _plan09(q,mode='Auto'):
    need(label(q) and label(mode))
    tokens=[x.replace(' ','') for x in mode.split('+')]
    base='+'.join(x for x in tokens if x not in _EXTRA) or 'Standard'
    p=_plan08(q,base)
    if p['action']!='run':return p
    steps=p['stages']
    if mode=='Auto':
        if re.search('とは[？?。]*$|の意味|定義だけ',q):return p
        ask=bool(re.search(r'問題発見|問いを(立|探|作|見つけ)|見落としている(問い|問題)|研究課題を(探|見つけ)|未解決問題|\bQuestion\b',q,re.I))
        model=bool(re.search('数理モデル|モデル監査|モデルの適用|経験式|最大着地|有効煙突高|シミュレーション|外挿|Model ?Audit',q,re.I)) or ('quant' in steps and bool(re.search('最適|最大|最小|予測|推定|モデル|拡散|透過',q)))
        exp='diagnosis' in steps or 'design' in steps or bool(re.search('実験設計|試験計画|測定順|実験監査|Experimental ?Audit',q,re.I))
        if re.search('監査(は|を)?(不要|しない|なし)',q):model=exp=False
        if re.search('問題発見(は|を)?(不要|しない|なし)',q):ask=False
    else:ask,model,exp=[x in tokens for x in _EXTRA]
    if not any((ask,model,exp)):return p
    def before(stage,targets):
        steps.insert(next(i for i,x in enumerate(steps) if x in targets),stage)
    if ask:before('question',set(steps)-{'frame','anomaly'})
    if model:before('model_audit',{'quant','review','meta','synthesis'})
    if exp:before('experimental_audit',{'meta','synthesis'})
    p['modes']=[x for x in p['modes'] if x not in ('Standard','Meta')]+[k for k,v in _EXTRA.items() if v in steps]+(['Meta'] if 'meta' in steps else [])
    p['check']+=[x for x,on in zip(('判断を変える問い','式の適用域と目的量','対照と順序の識別性'),(ask,model,exp)) if on]
    p['complexity']=len(steps)-2
    return p

# Finite consequences only: a counterexample is conditional on the supplied model.
def deduction(cases,unit,tol,expected):
    need(_dlabel(unit) and _dnum(tol) and tol>=0)
    need(type(cases)==list and 2<=len(cases)<=32)
    need(expected in ('up','down','same','open'))
    rows=[];seen=set()
    for r in cases:
        need(type(r)==dict and set(r)=={'id','values','weights'})
        i=r['id']
        need(_dlabel(i) and i not in seen)
        seen.add(i)
        x,w=r['values'],r['weights']
        need(type(x)==type(w)==list and 0<len(x)==len(w)<=10000)
        need(all(map(_dnum,x)) and all(_dnum(v) and v>=0 for v in w))
        need(max(w)>0,'undefined weighted mean')
        # Normalize before multiplication, so tiny common weights are harmless.
        z=[v/max(w) for v in w]
        mean=math.fsum(x)/len(x)
        weighted=math.fsum(a*b for a,b in zip(x,z))/math.fsum(z)
        rows.append(dict(id=i,mean=mean,weighted=weighted,shift=weighted-mean))
    def sign(d):return 'same' if abs(d)<=tol else 'up' if d>0 else 'down'
    changes=[]
    for r in rows[1:]:
        ds=[r[k]-rows[0][k] for k in ('mean','weighted')]
        a,b=map(sign,ds)
        changes.append(dict(id=r['id'],delta=ds,mean=a,weighted=b,
            metric_sensitive=a!=b,contradicts=expected!='open' and b!=expected))
    return dict(unit=unit,reference=rows[0]['id'],rows=rows,changes=changes,scope='supplied cases only')

def synthesis(parents,bridge,tests,unit,margin):
    """Find experiments separating the joint prediction from every parent."""
    need(type(parents)==list and 2<=len(parents)<=8 and all(map(_dlabel,parents)))
    need(len(set(parents))==len(parents) and 'joint' not in parents)
    need(_dlabel(bridge) and _dlabel(unit) and _dnum(margin) and margin>=0)
    need(type(tests)==list and 1<=len(tests)<=32)
    scores=[];seen=set()
    for t in tests:
        need(type(t)==dict and set(t)=={'id','predictions'} and _dlabel(t['id']) and t['id'] not in seen)
        seen.add(t['id'])
        p=t['predictions']
        need(type(p)==dict and set(p)==set(parents)|{'joint'})
        for pair in p.values():
            need(type(pair)==list and len(pair)==2 and all(map(_dnum,pair)) and pair[0]<=pair[1])
        lo,hi=p['joint']
        gaps={k:max(lo-p[k][1],p[k][0]-hi,0) for k in parents}
        scores.append(dict(id=t['id'],gaps=gaps,weakest=min(gaps.values()),
                           unresolved=[k for k in parents if gaps[k]<=margin]))
    eligible=[r for r in scores if not r['unresolved']]
    return dict(unit=unit,tests=scores,next=max(eligible,key=lambda v:v['weakest'])['id'] if eligible else None,
                status='testable' if eligible else 'hold')

_THEORY={'Deduction':'deduction','Synthesis':'integration'}
def _plan10(q,mode='Auto'):
    need(label(q) and label(mode))
    tokens=mode.split('+')
    p=_plan09(q,'+'.join(t for t in tokens if t not in _THEORY) or 'Standard')
    if p['action']!='run':return p
    if mode=='Auto':
        if re.search('とは[？?。]*$|の意味|定義だけ',q):return p
        join=bool(re.search(r'仮説.{0,10}(統合|組み合わ)|理論統合|統合理論|^Synthesis(?:$|で|モード)|Synthesisモード',q,re.I))
        derive=bool(re.search(r'理論的?帰結|予想外の帰結|演繹|\bDeduction\b|モデル.{0,10}(導く|予測|帰結)|研究課題.{0,10}(発見|探)',q,re.I))
        if re.search(r'(統合|Synthesis)(は|を)?(不要|なし|しない)',q,re.I):join=False
        if re.search(r'(演繹|Deduction)(は|を)?(不要|なし|しない)',q,re.I):derive=False
    else:derive,join=[k in tokens for k in _THEORY]
    if not (join or derive):return p
    stages=p['stages']
    if mode=='Auto' and 'question' not in stages and re.search('研究課題.{0,10}発見',q) and not re.search('問題発見(は|を)?(不要|しない|なし)',q):
        stages.insert(2 if 'anomaly' in stages else 1,'question')
        p['modes'].append('Question')
        p['check'].append('判断を変える問い')
    pos=next(i for i,v in enumerate(stages) if v in ('review','tradeoff','design','experimental_audit','meta','synthesis'))
    if 'model_audit' in stages and stages.index('model_audit')>=pos:
        stages.remove('model_audit')
        stages.insert(pos,'model_audit')
        pos+=1
    extra=[k for k,on in zip(_THEORY,(derive,join)) if on]
    stages[pos:pos]=[_THEORY[k] for k in extra]
    p['modes']=[k for k in p['modes'] if k not in ('Standard','Meta')]+extra+(['Meta'] if 'meta' in stages else [])
    p['complexity']=len(stages)-2
    p['check']+=[{'Deduction':'期待と帰結・反例','Synthesis':'橋渡し仮定と固有予測'}[k] for k in extra]
    return p

def reframe(original,goal,facts,constraints,assumptions,branches):
    """Check explicit commitments and predictions; no semantic inference."""
    import unicodedata
    def norm(s):
        return ''.join(unicodedata.normalize('NFKC',s).casefold().split())
    def labels(xs):
        need(type(xs)==list and len(xs)<=32 and all(map(_dlabel,xs)))
        need(len(set(map(norm,xs)))==len(xs),'duplicate labels')
        return set(map(norm,xs))
    need(label(original) and _dlabel(goal))
    fixed=labels(facts)|labels(constraints)
    free=labels(assumptions)
    need(not (fixed|{norm(goal)})&free,'fixed premise marked optional')
    need(type(branches)==list and len(branches)<=7)
    seen=set();pred=set();out=[];valid=[]
    for r in branches:
        need(type(r)==dict and set(r)=={'id','method','drop','ask','keep','return_goal','test','baseline','alternative','reject'})
        need(all(_dlabel(v) for k,v in r.items() if k!='keep'))
        need(r['method'] in ('principle','observation','purpose','definition','history','abstraction','reset'))
        need(norm(r['id']) not in seen,'duplicate id')
        seen.add(norm(r['id']))
        gaps=[]
        if norm(r['drop']) not in free:gaps.append('protected_or_unknown')
        if norm(r['return_goal'])!=norm(goal):gaps.append('goal_changed')
        if not fixed<=labels(r['keep']):gaps.append('missing_commitment')
        if norm(r['ask'])==norm(original):gaps.append('unchanged_question')
        key=tuple(norm(r[k]) for k in ('test','baseline','alternative'))
        if key[1]==key[2]:gaps.append('same_prediction')
        if key in pred:gaps.append('duplicate_prediction')
        if not gaps:
            pred.add(key);valid.append(r['id'])
        out.append(dict(id=r['id'],gaps=gaps))
    return dict(candidates=valid,checks=out,status='review_meaning' if valid else 'hold')

def _plan11(q,mode='Auto'):
    need(label(q) and label(mode))
    tokens=mode.split('+')
    p=_plan10(q,'+'.join(t for t in tokens if t!='Reframe') or 'Standard')
    if p['action']!='run':return p
    if mode=='Auto':
        cue=r'リフレーム|\bReframe\b|第一原理から|立ち返って|立ち返ろう|原点に戻|前提(から|を)(疑|見直|問い直)|白紙から|問い(自体|そのもの)?を(変え|組み直|再構成|立て直)|問題(設定)?を(再構成|捉え直)|同じ仮説ばかり|既存の発想から離れ'
        if re.search(r'(立ち返|白紙から|原点に戻|前提から|前提を|第一原理から).{0,5}(ずに|らず|不要|ないで|しない)',q):return p
        if not re.search(cue,q,re.I) or re.search(r'とは[？?。]*$|の意味|定義だけ|(?:Reframe|リフレーム|再構成)(?:は|を)?(?:不要|なし|禁止|使わ|しない)',q,re.I):return p
    elif 'Reframe' not in tokens:return p
    stages=p['stages']
    pos=1
    while pos<len(stages) and stages[pos] in ('anomaly','question'):pos+=1
    stages.insert(pos,'reframe')
    p['modes']=[v for v in p['modes'] if v!='Standard']
    p['modes'].insert(sum(v in ('Anomaly','Question') for v in p['modes']),'Reframe')
    p['check'].append('目的・事実・制約の保持と予測差')
    p['complexity']=len(stages)-2
    return p

# Normalize claims into the same scope BEFORE comparing their predictions.
def cross_exam(claims,links=None):
    """Compare closed intervals or explicit Boolean claims, never guess units."""
    from itertools import combinations
    axes=('target','metric','unit','time','regime','conditions')
    need(type(claims)==list and 2<=len(claims)<=12,'2..12 claims')
    by={}
    for c in claims:
        need(type(c)==dict and set(c)=={'id','topic','source','kind','value',*axes})
        need(all(_dlabel(c[k]) for k in ('id','topic','source','kind')) and c['id'] not in by)
        need(all(c[k] is None or _dlabel(c[k]) for k in axes))
        v=c['value']
        need(c['kind'] in ('bound','estimate','bool'))
        if v is not None:
            if c['kind']=='bool':need(type(v)==bool)
            else:need(type(v)==list and len(v)==2 and all(map(_dnum,v)) and v[0]<=v[1])
        by[c['id']]=c
    if links is None:
        links=[[a,b] for a,b in combinations(by,2) if by[a]['topic']==by[b]['topic']]
    need(type(links)==list and len(links)<=66)
    seen=set();rows=[]
    for pair in links:
        need(type(pair)==list and len(pair)==2 and all(_dlabel(k) and k in by for k in pair))
        key=tuple(sorted(pair))
        need(key[0]!=key[1] and key not in seen,'duplicate or self comparison')
        seen.add(key)
        a,b=[by[k] for k in key]
        missing=[k for k in (*axes,'value') if a[k] is None or b[k] is None]
        diff=[k for k in axes if k not in missing and a[k]!=b[k]]
        if (a['kind']=='bool')!=(b['kind']=='bool'):diff.append('kind')
        x,y=a['value'],b['value']
        detail={}
        if missing:status='unknown'
        elif diff:status='align'
        elif a['kind']=='bool':status='conflict' if x!=y else 'compatible'
        else:
            lo,hi=max(x[0],y[0]),min(x[1],y[1])
            if lo>hi:
                status='tension' if 'estimate' in (a['kind'],b['kind']) else 'conflict'
                detail['gap']=lo-hi
            else:
                status='overlap' if 'estimate' in (a['kind'],b['kind']) else 'compatible'
                detail['intersection']=[lo,hi]
        rows.append(dict(ids=list(key),status=status,missing=missing,different=diff,
                         same_source=a['source']==b['source'],**detail))
    order=['conflict','tension','unknown','align','compatible','overlap']
    rows.sort(key=lambda r:(order.index(r['status']),r['ids']))
    return dict(compared=len(rows),not_compared=len(by)*(len(by)-1)//2-len(rows),
                pairs=rows,review=[r['ids'] for r in rows if r['status'] in order[:4]][:3])

def _plan12(q,mode='Auto'):
    need(label(q) and label(mode))
    tokens=mode.split('+')
    def cross(t):return t.casefold().replace(' ','').replace('-','')=='crossexamination'
    p=_plan11(q,'+'.join(t for t in tokens if not cross(t)) or 'Standard')
    if p['action']!='run':return p
    if mode=='Auto':
        cue=r'Cross[ -]?Examination|クロスチェック|相互検証|突き合わせ|突き合わす|整合性を検|両立するか|矛盾を探|矛盾してい|知見を比較'
        if re.search(r'とは[？?。]*$|定義だけ|の意味|(?:'+cue+r')(?:は|を)?(?:不要|なし|禁止|使わ|しない)',q,re.I):return p
        if not re.search(cue,q,re.I) and 'integration' not in p['stages']:return p
        if re.search(r'相互検証.{0,4}(省略|やめ|しなくて|避け)',q):return p
    elif not any(map(cross,tokens)):return p
    stages=p['stages']
    pos=next(i for i,k in enumerate(stages) if k in ('integration','meta','synthesis'))
    stages.insert(pos,'cross_exam')
    p['modes']=[x for x in p['modes'] if x!='Standard']
    i=next((i for i,k in enumerate(p['modes']) if k in ('Synthesis','Meta')),len(p['modes']))
    p['modes'].insert(i,'Cross-Examination')
    p['complexity']=len(stages)-2
    p['check'].append('前提差・予測の共通域・橋渡しの検査')
    return p


def _qe_token(t):
    return re.sub(r'[ _-]','',t.casefold())=='questionevolution'

def _plan13(q,mode='Auto'):
    need(label(q) and label(mode))
    tokens=mode.split('+')
    p=_plan12(q,'+'.join(t for t in tokens if not _qe_token(t)) or 'Standard')
    if p['action']!='run':return p
    if mode=='Auto':
        cue=r'Question[ _-]?Evolution|問いの進化|問い(?:自体|そのもの)?を進化|(?:結果|答え|結論)から次の問い'
        if not re.search(cue,q,re.I) or re.search(r'とは[？?。]*$|定義だけ|の意味|(?:'+cue+r').{0,5}(不要|なし|禁止|しない|しなくて|省略|やめ|使わ|させない|させず|させなく)',q,re.I):return p
    elif not any(map(_qe_token,tokens)):return p
    st=p['stages']
    st.insert(next(i for i,k in enumerate(st) if k in ('meta','synthesis')),'question_evolution')
    p['modes']=[x for x in p['modes'] if x!='Standard']
    p['modes'].insert(p['modes'].index('Meta') if 'Meta' in p['modes'] else len(p['modes']),'Question Evolution')
    p['check'].append('前の結果から次の問いへの接続・判断差・目的保持・停止条件')
    p['complexity']=len(st)-2
    return p

# 0.14: preserve historical plans for replay. Do not strip explicit requests.
def _plan14(q,mode='Auto'):
    need(label(q) and label(mode))
    if mode!='Auto':return _plan13(q,mode)
    if re.fullmatch(r'\s*(?:SREの)?(?:「?問いの進化」?|Question[ _-]?Evolution|相互検証|Cross[ -]?Examination|Reframe)(?:について|の意味を|を)(?:簡単に|詳しく)?(?:教えて|説明して)(?:ください)?[。？?！!\s]*',q,re.I):
        return _plan13(q,'Standard')
    clean=re.sub(r'矛盾して(?:いない|いません|おらず|ない)(?=$|[。、「」\s])','整合済',q)
    return _plan13(clean,mode)

def _plan15(q,mode='Auto'):
    """Pair complementary hypotheses in Auto. Keep explicit modes authoritative."""
    need(label(q) and label(mode))
    if mode!='Auto' or not re.search(r'(?:仮説|着想|アイデア|機序).{0,14}組み?合わ[せさす]|組み?合わ[せさす].{0,8}仮説',q):
        return _plan14(q,mode)
    if re.search(r'組み?合わ(?:せ|さ)(?:なくて|ないで|ず|ない|なく|ぬ|ないで|るな|ません|せない|(?:て|は|を|が)?(?:不要|禁止|なし|しない))|(?:統合|Synthesis)(?:は|を)?(?:不要|禁止|なし|しない)',q,re.I):
        return _plan14(re.sub(r'組み?合わ[せさす]|統合|Synthesis','併記',q,flags=re.I),mode)
    if re.search(r'とは[？?。]*$|の意味|定義だけ|組み?合わせ(?:方|る方法|の意味|の定義|の説明|を説明|について説明)|(?:列挙|一覧|説明|組み?合わせ)だけ|列挙のみ',q):
        return _plan14(re.sub(r'組み?合わ[せさす]','併記',q),mode)
    if _plan14(q,mode)['action']!='run':
        return _plan14(q,mode)
    if re.search(r'(?:推論|処理|探索)(?:を|は)?停止',q):
        return _plan14(q,'Standard')
    cues=' Synthesisモード'
    if not re.search(r'(?:演繹|Deduction|帰結|導出)(?:は|を)?(?:不要|禁止|なし|しない)',q,re.I):
        cues+=' 演繹'
    else:
        cues+=' 演繹不要'
    return _plan14(q+cues,mode)

def plan(q,mode='Auto'):
    """A second inference is conditional within deduction, never a second stage."""
    need(label(q) and label(mode))
    if mode=='Auto' and '再演繹' in q:
        # A veto of the optional follow-up must not cancel the primary deduction.
        q=re.sub(r'再演繹(?:は|を|が)?\s*(?:不要|禁止|なし|無し|しない|せず|省略|しなくてよい|しなくていい)', '追加検討を省略', q)
        q=re.sub(r'再演繹(?=(?:の意味|の定義|とは|について説明|を説明))','追加検討',q)
    return _plan15(q,mode)

def route_diff(q,mode='Auto'):
    a,b=_plan15(q,mode),plan(q,mode)
    return dict(before=a,after=b,changed=a!=b,added=[x for x in b['stages'] if x not in a['stages']],
                removed=[x for x in a['stages'] if x not in b['stages']])

def load_transform(flow,concentration,paired,duration=None):
    """Piecewise constant Q (m3/s), C (mg/L), dt(s). No imputation."""
    need(type(paired)==bool and type(flow)==type(concentration)==list and len(flow)==len(concentration)>0)
    need(all(_dnum(x) and x>=0 for x in flow+concentration),'nonnegative finite inputs')
    n=len(flow)
    if not paired:
        need(duration is None,'unpaired bounds require equal times')
        a,b=sorted(flow),sorted(concentration)
        lo,hi=[math.fsum(x*y for x,y in zip(a,c))/n for c in (b[::-1],b)]
        return dict(status='identified' if len(set(a))==1 or len(set(b))==1 else 'not_identified',
                    equal_time_bounds_g_s=[lo,hi],assumption='same periods, unknown permutation')
    dt=[1]*n if duration is None else duration
    need(type(dt)==list and len(dt)==n and all(_dnum(t) and t>0 for t in dt),'positive seconds')
    mean=lambda v:math.fsum(x*t for x,t in zip(v,dt))/math.fsum(dt)
    loads=[q*c for q,c in zip(flow,concentration)]
    mq,mc=mean(flow),mean(concentration)
    cov=mean([(x-mq)*(y-mc) for x,y in zip(flow,concentration)])
    z=mean(loads)
    need(math.isclose(z,mq*mc+cov,rel_tol=1e-10,abs_tol=1e-14),'loss of numerical accuracy')
    inv=[l/q if q else None for l,q in zip(loads,flow)]
    need(all(v is None or math.isclose(v,c,rel_tol=1e-10) for v,c in zip(inv,concentration)),'inverse error')
    return dict(status='paired',load_g_s=loads,mean_g_s=z,product_of_means_g_s=mq*mc,covariance_g_s=cov,
                mass_g=math.fsum(l*t for l,t in zip(loads,dt)) if duration is not None else None,
                inverse_mg_L=inv,assumption='aligned piecewise constant intervals')

def question_evolution(original,goal,keep,rounds):
    """Replay a bounded question lineage. Scientific interpretation requires review."""
    import unicodedata
    def norm(x):
        return re.sub(r'[\s。?？!！]+','',unicodedata.normalize('NFKC',x).casefold())
    def ok(x):return _dlabel(x) and bool(norm(x))
    def items(v):return type(v)==list and 0<len(v)<=20 and all(ok(x) for x in v)
    need(label(original) and norm(original) and ok(goal) and items(keep),'commitments')
    need(type(rounds)==list and 1<=len(rounds)<=3,'round limit')
    seen={norm(original)}
    path=[]
    ask=original
    for i,r in enumerate(rounds):
        need(type(r)==dict and set(r)=={'answer','basis','status','options'},'round fields')
        need(ok(r['answer']) and ok(r['basis']) and r['status'] in ('model','observed','source','unknown'),'answer')
        opts=r['options']
        need(type(opts)==list and len(opts)<=3,'options')
        eligible=[];checks=[]
        for j,o in enumerate(opts):
            need(type(o)==dict and set(o)==set('axis gap ask goal keep test yes no ready burden'.split()),'option fields')
            need(all(ok(o[k]) for k in ('gap','ask','goal','test','yes','no')) and items(o['keep']),'text')
            need(o['axis'] in ('metric','assumption','cause','scale','boundary','observation','purpose'),'axis')
            need(type(o['ready'])==bool and _dnum(o['burden']) and o['burden']>=0,'feasibility')
            flags=[]
            if norm(goal)!=norm(o['goal']) or not set(map(norm,keep))<=set(map(norm,o['keep'])):flags.append('drift')
            key=norm(o['ask'])
            if key in seen:flags.append('repeat')
            if norm(o['yes'])==norm(o['no']):flags.append('same_decision')
            if not flags:
                seen.add(key)
                eligible.append((not o['ready'],o['burden'],j))
            checks.append(flags)
        pos=min(eligible)[2] if eligible else None
        nextq=opts[pos]['ask'] if eligible else None
        state='stop' if not eligible else 'wait' if not opts[pos]['ready'] else 'limit' if i==2 else 'test'
        path.append(dict(question=ask,answer=r['answer'],basis=r['basis'],status=r['status'],checks=checks,selected=pos,next=nextq,action=state))
        if i+1<len(rounds):need(state=='test','no further test')
        ask=nextq
        seen={norm(x['question']) for x in path}|({norm(ask)} if ask else set())
    return dict(path=path,action=state,next=ask,review='確認事項と予測差の意味は要査読')

_CASE={'question_evolution':question_evolution,'cross_exam':cross_exam,'reframe':reframe,'deduction':deduction,'integration':synthesis,'question':question,'model_audit':model_audit,'experimental_audit':experimental_audit,'anomaly':anomaly,'diagnosis':diagnosis,'meta':meta,'bayes':bayes}
def _case(s):
    reports={};flags=[]
    times={e['kind']:i for i,e in enumerate(s['events'])}
    for k in _CASE:
        e=latest(s,k).get(k)
        if e:reports[k]=e['output']
        elif k in s['plan']['stages']:flags.append('未記録 '+k)
    if reports.get('anomaly',{}).get('order_flags'):flags.append('順序と群の分離あり・交絡確認')
    if 'diagnosis' in reports:
        if times.get('anomaly',-1)>times['diagnosis']:flags.append('観測更新後の再診断が必要')
        if reports['diagnosis']['action']!='confirm':flags.append('原因未確定')
        else:flags.append('単独候補・独立確認が必要')
    if 'meta' in reports:
        if reports['meta']['gaps']:flags.append('監査保留 '+','.join(reports['meta']['gaps']))
        if any(t>times['meta'] for k,t in times.items() if k not in ('result','control','note')):flags.append('再監査が必要')
    if times.get('result',10**10)<max([times.get(k,-1) for k in _CASE]):flags.append('結論未更新')
    if 'question' in reports and not reports['question']['next']:flags.append('判断を変える問いなし')
    for k in ('model_audit','experimental_audit'):
        if k in reports and reports[k]['status'] in ('hold','revise','review_design'):flags.append(k+' 要再検討')
    for k,deps in [('model_audit',('calc','evidence','extension')),('experimental_audit',('design','diagnosis','anomaly'))]:
        if k in times and any(times.get(a,-1)>times[k] for a in deps):flags.append(k+' 再確認')
    for k,deps in [('deduction',('calc','hypothesis','model_audit','evidence')),('integration',('deduction','hypothesis','evidence','calc','model_audit'))]:
        if k in times and any(times.get(a,-1)>times[k] for a in deps):flags.append(k+' 再確認')
    if 'deduction' in reports:
        for row in reports['deduction']['changes']:
            if row['contradicts']:flags.append('予想と不一致 '+row['id'])
            if row['metric_sensitive']:flags.append('評価量で判定変化 '+row['id'])
    if 'integration' in reports and not reports['integration']['next']:flags.append('統合案の識別保留')
    if 'reframe' in reports:
        if not reports['reframe']['candidates']:flags.append('再構成保留')
        if any(times.get(k,-1)>times['reframe'] for k in ('frame','question','anomaly','evidence')):flags.append('reframe 再確認')
        for k in ('deduction','integration'):
            if k in times and times[k]<times['reframe']:flags.append(k+' 再確認')
    if 'cross_exam' in reports:
        cross=reports['cross_exam']
        if not cross['compared']:flags.append('比較対象なし')
        if any(r['same_source'] for r in cross['pairs']):flags.append('同じ出所を含む・独立性未確認')
        if 'integration' in reports and any(r['status']=='conflict' for r in cross['pairs']):flags.append('矛盾未解決・関連統合保留')
        for status in ('conflict','tension','unknown','align'):
            count=sum(r['status']==status for r in cross['pairs'])
            if count:flags.append('cross_exam '+status+' '+str(count))
        if any(times.get(k,-1)>times['cross_exam'] for k in ('evidence','frame','calc','hypothesis','deduction','reframe','anomaly','model_audit','evolution','counterexample')):
            flags.append('cross_exam 再確認')
        if times.get('integration',10**10)<times['cross_exam']:flags.append('integration 再確認')
    if 'question_evolution' in reports:
        qe=reports['question_evolution']
        if qe['action']=='wait':flags.append('問いの進化・追加情報待ち')
        if qe['action']=='test':flags.append('次の問いは未検証')
        if qe['action']=='limit':flags.append('問いの進化・世代上限')
        if any(t>times['question_evolution'] for k,t in times.items() if k not in ('note','result','meta','control')):flags.append('question_evolution 再確認')
    return reports,flags

def _ledger(s):
    return [e['data']['rows'] for e in s['events'] if e['kind']=='evolution']

def rank_effects(reference,probes):
    """Screen one-factor perturbations on one common decision scale."""
    num(reference)
    need(type(probes)==dict and probes)
    scores=[]
    for k,ys in probes.items():
        need(label(k) and type(ys)==list and len(ys)>=2)
        scores.append((k,max(abs(num(num(y)-reference)) for y in ys)))
    return sorted(scores,key=lambda z:(-z[1],z[0]))

def scan(rows,target,goal='min'):
    """Rows: ordered feasible x, baseline, extended. No interpolation across gaps."""
    import math
    def ok(x):
        return type(x) in (float,int) and math.isfinite(x)
    if not isinstance(rows,(list,tuple)) or not rows or not ok(target) or goal not in ('min','max'):raise ValueError('input')
    brackets=[];equal=[];prev=None
    for x,b,y in rows:
        if not all(map(ok,(x,b,y))) or (prev and x<=prev[0]):raise ValueError('grid')
        if y==target:equal.append(x)
        if prev and (prev[1]<target<y or y<target<prev[1]):brackets.append([prev[0],x])
        prev=(x,y)
    def best(i):
        v=(min if goal=='min' else max)(row[i] for row in rows)
        return [row[0] for row in rows if row[i]==v]
    return dict(brackets=brackets,equal=equal,best_base=best(1),best_extended=best(2))

def contrast(a,b,tol,bound=None):
    """Compare a-b to an absolute tolerance with an absolute error bound on the difference."""
    need(num(tol)>=0)
    diff=num(num(a)-num(b))
    if bound is None:return {'delta':diff,'class':'unchecked'}
    need(num(bound)>=0)
    lo,hi=num(diff-bound),num(diff+bound)
    outcome=('above' if lo>tol else 'below' if hi < -tol else
             'within' if lo>=-tol and hi<=tol else 'uncertain')
    return {'delta':diff,'interval':[lo,hi],'class':outcome}

# kg, m, s, K, mol. Inputs use positive scale factors, no offset units.
U={'1':(1,0,0,0,0,0),'kg':(1,1,0,0,0,0),'g':(.001,1,0,0,0,0),'mg':(1e-6,1,0,0,0,0),
'm':(1,0,1,0,0,0),'mm':(.001,0,1,0,0,0),'s':(1,0,0,1,0,0),'min':(60,0,0,1,0,0),
'h':(3600,0,0,1,0,0),'K':(1,0,0,0,1,0),'mol':(1,0,0,0,0,1),'Pa':(1,1,-1,-2,0,0),
'L':(.001,0,3,0,0,0),'mL':(1e-6,0,3,0,0,0),'%':(.01,0,0,0,0,0)}
def unit(s):
    need(label(s))
    f,d=1.,[0]*5
    for token in s.split():
        name,_,power=token.partition('^')
        p=int(power or '1')
        need(name in U and abs(p)<=8 and not token.endswith('^'),'unit')
        a,*b=U[name]; f*=a**p;d=[x+p*y for x,y in zip(d,b)]
    need(math.isfinite(f) and f>0)
    return f,d
def num(x):
    need(type(x) in (float,int) and math.isfinite(x),'finite number required')
    return x
def calculate(job):
    """stats: sample SD. product: k * prod(x**p), independent normal standard uncertainties."""
    op=job['op']
    if op=='scan':
        need(set(job)<={'op','rows','target','goal'})
        return scan(job['rows'],job['target'],job.get('goal','min'))
    need(set(job)<=({'op','data'} if op=='stats' else {'op','terms','out','k','n','seed','reference'}),'unsupported field or dependence')
    if op=='stats':
        v=[num(x) for x in job['data']];need(len(v)>=2)
        return dict(mean=st.mean(v),sd=st.stdev(v),n=len(v),se=st.stdev(v)/math.sqrt(len(v)))
    need(op=='product' and job['terms'])
    f,d=unit(job['out']);k=num(job.get('k',1))/f
    terms=[]
    for x,u,s,p in job['terms']:
        a,b=unit(s);need(type(p)==int and 0<abs(p)<=8 and num(u)>=0)
        need(num(x)!=0 or p>0,'zero denominator')
        need(p>0 or abs(x)>6*u,'denominator near zero: change distribution')
        d=[i-p*j for i,j in zip(d,b)];k*=a**p
        terms.append((x,u,p))
    need(not any(d),'dimension mismatch')
    def value(xs):
        return num(k*math.prod(x**t[2] for x,t in zip(xs,terms)))
    xs=[t[0] for t in terms];y=value(xs)
    # Analytic derivatives at zero included.
    c=[num(k*p*math.prod(z**(b-int(i==j)) for j,(z,_,b) in enumerate(terms))) for i,(_,u,p) in enumerate(terms)]
    r=dict(value=y,unit=job['out'],gradient=c,u=num(math.hypot(*(a*t[1] for a,t in zip(c,terms)))))
    n=job.get('n',0);seed=job.get('seed',42)
    need(type(n)==type(seed)==int and (n==0 or 100<=n<=100000))
    if n:
        rng=random.Random(seed)
        v=sorted(value([rng.gauss(x,u) for x,u,p in terms]) for _ in range(n))
        r.update(seed=seed,n=n,interval95=[v[int(.025*n)],v[math.ceil(.975*n)-1]])
    if 'reference' in job: r['delta']=num(y-num(job['reference']))
    return r
FIELDS={'extension':'variable range reason base extended threshold optimum check','counterexample':'assumption change baseline alternative check verdict','frame':'goal metric constraints variables assumptions unknown causal','hypothesis':'id mechanism condition prediction falsifier','evidence':'id claim origin source design limit status','review':'objection impact test','result':'claim basis uncertainty next','design':'endpoint control replication exclusion threshold','tradeoff':'options constraints values reversal','note':'text','control':'action'}
def new(q,mode='Auto'):
    return dict(version=1,id=uuid.uuid4().hex,question=q,mode=mode,plan=plan(q,mode),events=[])
def digest(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False).encode()).hexdigest()
def record(s,kind,data):
    if kind in _CASE:
        need(type(data)==dict and (kind in s['plan']['stages'] or (kind=='bayes' and 'diagnosis' in s['plan']['stages'])),'case mode')
        last=next((e['data'].get('action','conclude') for e in reversed(s['events']) if e['kind'] in ('control','result')),'run')
        need(last not in ('pause','conclude'),'stopped')
        if kind=='question_evolution':
            need(data.get('original')==s['question'],'different question')
            prev=latest(s,kind).get(kind)
            if prev:
                prev=prev['input']
                need(all(data.get(k)==prev[k] for k in ('goal','keep')),'changed commitments')
                need(type(data.get('rounds'))==list and data['rounds'][:len(prev['rounds'])]==prev['rounds'],'changed history')
        if kind=='reframe':
            need(data.get('original')==s['question'],'different question')
            prior=latest(s,'reframe').get('reframe')
            if prior:need(all(data.get(k)==prior['input'][k] for k in ('goal','facts','constraints')),'changed commitments: start new case')
        data=dict(input=data,output=_CASE[kind](**data))
        if latest(s,kind).get(kind)==data and (kind not in (*_EXTRA.values(),*_THEORY.values(),'reframe','cross_exam','question_evolution') or s['events'][-1]['kind']==kind):return False
    elif kind=='evolution':
        need('Evolution' in s['plan']['modes'] and type(data)==dict and set(data)=={'rows'},'evolution mode')
        last=next((e['data'].get('action','conclude') for e in reversed(s['events']) if e['kind'] in ('control','result')),'run')
        need(last not in ('pause','conclude'),'stopped')
        evolve(_ledger(s)+[data['rows']])
    elif kind=='discovery':
        need(type(data)==dict and set(data)=={'rows'})
        duel(data['rows'])
    elif kind=='calc':
        key=digest(data)
        if any(e['kind']=='calc' and e['data']['key']==key for e in s['events']):return False
        data=dict(key=key,input=data,output=calculate(data))
    else:
        need(kind in FIELDS and type(data)==dict and set(data)==set(FIELDS[kind].split()) and all(map(label,data.values())),kind)
        if kind=='counterexample':need(data['verdict'] in ('維持','限定','撤回','保留'))
        if kind=='control':need(data['action'] in ('pause','resume','conclude'))
        if kind=='evidence':
            need(data['origin'] in ('user','external','model','derived') and data['status'] in ('checked','pending','rejected'))
            if data['status']=='checked':
                need(data['origin'] in ('user','external'))
                if data['origin']=='external':need(re.match(r'https://[^/ ]+/.+|10\.\d{4,9}/\S+',data['source']),'locator')
        if s['events'] and s['events'][-1]['kind']==kind and s['events'][-1]['data']==data:return False
    if kind=='review':need(not brief(s)['stop'],'review stopped')
    s['events'].append(dict(kind=kind,data=json.loads(json.dumps(data)),time=dt.datetime.now(dt.timezone.utc).isoformat()))
    return True
def validate(s):
    t=new(s['question'],s['mode'])
    if s['plan']!=t['plan'] and s['plan'] in (_plan15(s['question'],s['mode']),_plan14(s['question'],s['mode']),_plan13(s['question'],s['mode'])):
        # Keep prior event permissions and explicitly replay the historical plan.
        t['plan']=s['plan']
    if s['plan']!=t['plan'] and not any(map(_qe_token,s['mode'].split('+'))) and s['plan']==_plan12(s['question'],s['mode']):
        s=dict(s,plan=t['plan'])
    if s['plan']!=t['plan'] and 'crossexamination' not in s['mode'].casefold().replace(' ','').replace('-','').split('+') and s['plan']==_plan11(s['question'],s['mode']):
        s=dict(s,plan=t['plan'])
    if s['plan']!=t['plan'] and 'Reframe' not in s['mode'].split('+') and s['plan']==_plan10(s['question'],s['mode']):
        s=dict(s,plan=t['plan'])
    if s['plan']!=t['plan'] and not set(s['mode'].split('+'))&set(_THEORY) and s['plan']==_plan09(s['question'],s['mode']):
        s=dict(s,plan=t['plan'])
    if s['plan']!=t['plan'] and not set(s['mode'].replace(' ','').split('+'))&set(_EXTRA) and s['plan']==_plan08(s['question'],s['mode']):
        s=dict(s,plan=t['plan'])
    # Rebuild the derived plan only for a matching v0.2/0.3 plan. Preserve original object.
    if s['plan']!=t['plan'] and not set(s['mode'].split('+'))&{'Diagnosis','Anomaly','Meta'} and (s['plan']==_plan07(s['question'],s['mode']) or ('Evolution' not in s['mode'] and s['plan'] in (_plan06(s['question'],s['mode']),_plan05(s['question'],s['mode']),_legacy_plan(s['question'],s['mode']),_plan04(s['question'],s['mode'])))):
        s=dict(s,plan=t['plan'])
    need(set(s)==set(t) and s['version']==1 and re.fullmatch('[a-f0-9]{32}',s['id']) and s['plan']==t['plan'])
    for e in s['events']:
        dt.datetime.fromisoformat(e['time'])
        d=e['data'];kind=e['kind']
        need(record(t,kind,d['input'] if kind=='calc' or kind in _CASE else d) and t['events'][-1]['data']==d,'duplicate or changed computation')
    return s
def latest(s,k):
    return {e['data'].get('id',k):e['data'] for e in s['events'] if e['kind']==k}
def audit(s):
    flags=[];seen={};sources=set()
    for i,h in latest(s,'hypothesis').items():
        key=h['condition'].strip()
        if (key,h['prediction']) in seen:flags.append('同一予測 '+i)
        if key in seen and seen[key]!=h['prediction']:flags.append('予測差を照合 '+i)
        seen[key]=h['prediction'];seen[key,h['prediction']]=1
    refs=latest(s,'evidence')
    for i,e in refs.items():
        if e['status']!='checked':flags.append(e['status']+' '+i)
        if e['source'] in sources:flags.append('同一出典 '+i)
        sources.add(e['source'])
    if 'evidence' in s['plan']['stages'] and not any(e['origin']=='external' and e['status']=='checked' for e in refs.values()):flags.append('外部確認なし')
    for stage,k in [('extension','extension'),('counterexample','counterexample'),('quant','calc'),('review','review'),('synthesis','result')]:
        if stage in s['plan']['stages'] and not latest(s,k):flags.append('未記録 '+k)
    if latest(s,'extension') and latest(s,'result') and next(e['kind'] for e in reversed(s['events']) if e['kind'] in ('extension','result'))=='extension':
        flags.append('モデル変更後の結論未更新')
    ce=latest(s,'counterexample').get('counterexample')
    if ce:
        if ce['verdict']=='保留':flags.append('反例判定保留')
        if ce['verdict']!='保留' and re.search('未検証|未実施|未計算',ce['check']):flags.append('反例の検証不足')
        if latest(s,'result') and next(e['kind'] for e in reversed(s['events']) if e['kind'] in ('counterexample','result'))=='counterexample':flags.append('反例追加後の結論未更新')
    result=latest(s,'result').get('result',{})
    for i in sorted(set(re.findall(r'(?<![A-Za-z0-9])E[0-9]+(?![A-Za-z0-9])',result.get('basis','')))):
        if refs.get(i,{}).get('status')!='checked':flags.append('根拠ID未確認 '+i)
    if 'discovery' in s['plan']['stages']:
        d=latest(s,'discovery').get('discovery')
        if not d:flags.append('探索と査読の照合未実施')
        else:
            out=duel(d['rows'])
            if not out['diverse']:flags.append('原理または予測の多様性不足')
            if not out['both']:flags.append('両条件を満たす候補なし')
            if out['indistinguishable']:flags.append('同一予測あり')
            idx=max(j for j,e in enumerate(s['events']) if e['kind']=='discovery')
            if any(e['kind'] in ('evidence','hypothesis','review','calc','counterexample','extension') for e in s['events'][idx+1:]):flags.append('探索の再照合が必要')
    if 'evolution' in s['plan']['stages']:
        ledger=_ledger(s)
        if not ledger:flags.append('進化探索未記録')
        else:
            evo=evolve(ledger)
            if not evo['lead']:flags.append('進化探索の本命なし')
            if not evo['challengers']:flags.append('異質案未確保')
            for i,v in evo['archive'].items():
                if v['missing']:flags.append('根拠不足 '+i)
            d=latest(s,'discovery').get('discovery')
            if d:
                raw={row['id']:row for group in ledger for row in group}
                shared=('family','prediction','reject','test','checks','evidence','rival')
                if any(row['id'] not in raw or any(row[k]!=raw[row['id']][k] for k in shared) for row in d['rows']) or not set(duel(d['rows'])['lead'])<=set(evo['lead']):
                    flags.append('本命の不整合・採択保留')
            last=max(j for j,e in enumerate(s['events']) if e['kind']=='evolution')
            if not any(e['kind']=='discovery' for e in s['events'][last+1:]):flags.append('最終世代の照合未完了')
    return flags+_case(s)[1]
def _summary_evo(s):
    evo=evolve(_ledger(s))
    rows=latest(s,'discovery').get('discovery',{}).get('rows')
    flags=audit(s)
    allowed=duel(rows)['lead'] if rows and not any('照合' in f or '不整合' in f for f in flags) else []
    evo['final_lead']=[i for i in evo['lead'] if i in allowed]
    return evo
def brief(s):
    last=next((e['data']['action'] if e['kind']=='control' else 'conclude' for e in reversed(s['events']) if e['kind'] in ('control','result')),'run')
    counts=sum(e['kind']=='review' for e in s['events'])
    done={e['kind'] for e in s['events']}
    mapped={'hypotheses':'hypothesis','quant':'calc','synthesis':'result'}
    pending=[x for x in s['plan']['stages'] if mapped.get(x,x) not in done]
    return dict(pending=pending,id=s['id'],question=s['question'],modes=s['plan']['modes'],status=last,
        stop=last in ('pause','conclude') or counts>=s['plan']['limit'],flags=audit(s),
        **({'evolution':_summary_evo(s)} if _ledger(s) else {}),
        **({'discovery':duel(latest(s,'discovery')['discovery']['rows'])} if latest(s,'discovery') and not _ledger(s) else {}),
        **({'case':_case(s)[0]} if set(_CASE).intersection(s['plan']['stages']) else {}),
        current={k:latest(s,k) for k in ('frame','hypothesis','evidence','extension','counterexample','review','design','tradeoff','result','note') if latest(s,k)},
        calculations=[(e['data']['key'][:12],e['data']['output']) for e in s['events'] if e['kind']=='calc'])
def main(a):
    cmd,*args=a
    if cmd in ('branches','duel'):return (branches if cmd=='branches' else duel)(json.loads(Path(args[0]).read_text(encoding='utf8')))
    if cmd in ('evolve','fit_terms'):
        job=json.loads(Path(args[0]).read_text(encoding='utf8'))
        return (evolve if cmd=='evolve' else fit_terms)(**job)
    if cmd in _CASE:return _CASE[cmd](**json.loads(Path(args[0]).read_text(encoding='utf8')))
    if cmd=='route_diff':return route_diff(*args)
    if cmd=='load_transform':return load_transform(**json.loads(Path(args[0]).read_text(encoding='utf8')))
    if cmd=='guide':return GUIDE
    if cmd=='plan':return plan(*args)
    if cmd=='contrast':return contrast(**json.loads(args[0]))
    if cmd=='calc':return calculate(json.loads(args[0]))
    if cmd=='new':s=new(*args)
    else:
        s=validate(json.loads(Path(args[0]).read_text(encoding='utf8')))
        if cmd=='brief':return brief(s)
        if cmd=='blind':return dict(question=s['question'],observations=[e['claim'] for e in latest(s,'evidence').values() if e['origin']=='user' and e['status']=='checked'])
        need(cmd=='add');record(s,args[1],json.loads(args[2]))
    return s
if __name__=='__main__':
    try:print(json.dumps(main(sys.argv[1:]),ensure_ascii=False,allow_nan=False,indent=2))
    except (ValueError,ArithmeticError,TypeError,LookupError,OSError,AttributeError,RecursionError) as e:sys.exit('SRE error: '+str(e))
