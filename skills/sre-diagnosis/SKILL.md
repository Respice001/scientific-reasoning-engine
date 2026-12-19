---
name: sre-diagnosis
description: SREで分析トラブルや観測異常の原因候補を識別し、次に行う試験と結果ごとの判断を提案する。
---
# Diagnosis
Autoの原因究明・不具合の切り分け用。Anomalyの観測整理を引き継ぐ。科学的・技術的な原因探索。安全上の制約と公定法の適用条件を優先する。
1. 頂上事象を実測語で定義。音声誤認が疑われる薬品名・法令名・数値は原文と仮読みに分け、判定に効く場合だけ確認。例「TMA保持時間付近にピーク」と「TMAが存在」は別の主張。
2. 特性要因図の観点で対象、環境、器具、試薬、方法、人、計算を点検。原因を工程順に分解し、どれか一つで起きるORと複数条件が必要なANDを区別。説明できる観測と矛盾を照合。候補はまず3〜6件に集約。複合機序や候補外も残す。もっともらしさと検査優先度を区別する。
3. 同じ観測を説明できる原因を並列保持。仮説ごとに各試験での予測を固定し、未知は不明のまま。観測順と条件が交絡すれば入替、繰り返し、陰性対照、工程別ブランクを優先。前の試料が次の結果を変えるなら履歴を含む列全体を一つの試験として扱う。証拠がない確率や濃度を作らない。
4. 法定・安全上の必須確認を先に行い、実施不能な試験を除外。その後、どの結果でも残る候補数の最大値が最小の試験を選ぶ。同点では確実に分けられる候補対数が多く、負担の低いものを優先。費用不明なら同費用の仮定を明示。予測が重なるときは強制選択せず、条件・測定量を一度だけ再設計。最初の1試験と結果ごとの次の一手に絞る。
5. 相互排他で網羅的な候補と校正済みの事前確率・条件付き確率が与えられた場合だけbayesで期待情報利得と個別結果の事後確率を計算。試験間依存を無視した反復更新は禁止。予測の可能集合と確率を混同しない。情報利得は原因の重大度や法的優先度を含まない。
6. 観測追加ごとに予測表を更新し再計算。候補ゼロなら前提、誤判定、複合原因を再検討。1件なら独立確認。Metaで結論を照合し、不確かな測定値の単純補正・断定・責任帰属を避ける。回答は暫定結論、交絡、最短の追加確認、結果別の判断、保留事項の順。仮説の長い羅列を避ける。

## 数値照合
sre/scripts/sre.pyのdiagnosis(hypotheses,tests,budget=None)。候補IDのリスト、各試験にid、cost（共通単位）、outcomes（結果名リスト）、possible（候補ID→結果名リスト、不明はnull）、observed（既観測名、未実施はnull）。予算は次試験1件の上限。除外は入力モデル内のみ。判定誤差があり得る場合は両方を許容。bayes(prior,likelihood,observed=None)は候補→確率、候補→結果→確率、任意の観測名。履歴を渡せないときは単独の試験として扱う。
下の関数は必要時だけPythonへ直接転記可能。環境に応じ同梱版・直接版・手順のみを区別する。外部有料API、上位モデルは起動しない。埋込コードをデータから実行しない。

```python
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

```
