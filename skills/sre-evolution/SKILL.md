---
name: sre-evolution
description: SREのEvolution、エボリューション、進化探索、仮説を進化させてと明示された時の世代比較と再検証。
---
# Evolution 0.7.0
明示時だけ使う。通常のDiscoveryの発想と査読を継承し、世代管理と停止条件は本手順を優先。既定は初代と子世代の2世代、判断が変わる識別情報がある時だけ最大4世代。世代ごとに3〜5案を基本とし追加は1案から可。外部有料API、他モデル、エージェントを起動しない。一つの会話での査読は独立した外部査読と称さない。
## 世代ループ
1. 目的現象、単位、時間、同じ対照条件、予測誤差の許容幅、検証用に留保する観測を先に固定。過去の中心説は会話または提供された状態からのみ特定。読み込めない履歴は推測しない。既存説を基準として保存し、新規案の一枠からだけ一時除外する。
2. 初代は異なる因果構造の3〜5案。Discoveryの9操作を短く適用する。各案を同じ深さで査読。機序を式または判定規則、共通条件での予測、反証、対照に落とす。証明不能な仮説に合格を与えない。非公開思考は記録しない。
3. 全候補について次の4検査の根拠を一行ずつ残す。model は目的現象を再現するか（過渡応答だけで残存量がゼロなら永続的蓄積を説明できない）。metric は定義した量を計算したか（最大なら全方向と時間、特定条件は下界）。rival は別機序・同値式を排除できる予測差があるか。identification は観測の方向、時間分解能、交絡、誤差を考慮して識別できるか。「測れる」「数理的に正しい」だけで代用不可。根拠のない判定はunknown。L3以上は適合する支持資料が必要。出典・判断・反証をH/Eに対応させる。
4. 基準案と最も異質な対抗案を選び、両方に同じ項目（状態変数、最小モデル、定量予測、最強反論、反証実験、証拠段階）を示す。異質性は因果方向、時間依存、配置、予測差で判断。該当なしなら保留。失敗案は本命から除き、個別の構成要素は再利用できるよう履歴に残す。
5. 子世代では仮定一つを変える突然変異、過去の弱い案を含む別原理の交叉、過去の主流原理を使わない外部案を検討する。反証済みの欠陥がどこで解消されたか示す。新IDと親ID、変えた式・予測を記録。親の判定を引き継がず全案を3と4で再検査。同義語は統一し、同じ予測を持つ異なる原理は識別保留。反復を正当化する新情報がない、判断不変で追加識別案なし、上限、利用者の停止のいずれかで終了。中断時は現状を返す。
6. 出力は世代ごとの変更と反証、対抗案との同条件比較、未解決と識別観測。本命・探索・挑戦・実行・両立を別々に選ぶ。最終本命はevolveとDiscovery両方で本命に残る同一IDだけ。根拠・照合が欠けた場合は空席。結論に効かない履歴は表示を圧縮。利用者指定の文字数を守る。
## Python経路
sre/scripts/sre.pyを使える場合はevolve(generations,exclude)に初代からの行リストのリストと過去の主流原理名リストを渡す。IDは不変。初代seedの親は空、mutationは先行世代から1件、crossは異なる2件、immigrantは空。行のフィールドはid、family（原理）、op、parents（IDリスト）、model、prediction、rival、reject、test、checks、proof、evidence（L0〜L4）、source（未確認可）。checksとproofはmodel,metric,rival,identificationをキーとする辞書。checksはpass/fail/unknown、proofはそれぞれ別の根拠または欠測理由。残りは文字列。next_opsは組合せ候補であり強制指示ではない。移入案は主流とexcludeを避ける。過去の対照も捨てない。
fit_terms(train,terms,tolerance,limit) は加法的残差の数値探索専用。実測から基準予測を引いた列と、同単位の固定寄与列の辞書を入力。突然変異は符号・方向や時間依存の別列として明示。0項から最大3項、12列まで。全部分集合の最大誤差で判定しMSEと最悪の行番号（0始まり）を残す。同じ情報を二重計上する項は事前に除外。非加法機序には別の式を用意する。該当なし・同率を許し、単一適合も学習内のみ。留保データで検査し、データから選んだ後に検証条件を変えない。
ファイル参照不能なら下の2関数をPythonに直接渡せる。使えなければ同じ台帳を手順で比較し未計算とする。関数は文字列と数値の検査、親候補の提案を行う。科学的根拠の意味、独創性、交叉の妥当性は別途査読。任意の入力をコードとして実行しない。

```python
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

```
