---
name: sre-hypotheses
description: SREで競合仮説を生成するときに使う。
---
観測を説明する最小モデルをH1、同じ観測を生む交絡・測定機序などをH2とする。独創性が必要なら他分野の保存則・遅延・フィードバック等から変数対応と類推が壊れる点を示す。新規性は先行研究確認まで候補。
各Hに成立条件、同じ操作での予測方向・時点、棄却できる観測を書く。予測が同じなら統合または「現データでは同定不能」。共存可能性を残す。差が誤差を超える安価な操作を優先。
外部有料API・上位モデルの自動起動は禁止。未実施項目は明記。

Evolutionの世代処理はsre-evolutionを優先。単独で弱い候補も交叉の履歴に残す。

## 発散の手順（Discoveryのみ）
目的現象・固定する観測条件・標準説明を先に一行ずつ。以下の9操作を一巡し、各操作から機序と判別予測を短く作る。適用不能は理由を残し、無理な類推を採用しない。仮説を禁止するのは探索中のみ。ユーザー条件・実測事実・安全上の制約は維持する。
1. 逆転思考。原因と結果を入れ替え、先行時点の違いを予測。
2. 前提破壊。無意識の必要条件を否定し、元の結論が変わる最小事例を作る。
3. 遠隔類推。離れた分野から関係式を移し、対応変数と破綻点を示す。
4. 形態分析。対象×時間特性×空間尺度など2～6軸に分ける。各軸2～8水準を先に並べ、周期的に選ぶ組合せと交差案を比較。branchesは全列挙せず各水準を1回以上含める。矛盾する組合せは除く。
5. 強制連想。問題との関連で選ばない外部の具体物を一つ取り、その機能から測れる媒介変数を導く。偶然の連想を実証根拠にしない。
6. TRIZの矛盾解消。両立しない要求を明示し、時間・空間・条件による分離または別資源で同時に満たす機序を探す。
7. 表現変更。量から配置、連続系から離散事象、時間から周波数、平均から分布などへ移す。単なる座標変更なら同系統。
8. 極限思考。理想的に一要因を除去／固定しても残る現象を考え、有限条件の予測に戻す。
9. 除外。最頻の機序と同義の数式を一時禁止し、別の因果構造を作る。通常説を対照に復帰。
案を比較する前に各案の変化点・機序・基準説が説明できない予測を固定。名称でなく因果方向・支配式・同一試験での応答を比較する。同値式は同族。異なる機序で同じ予測なら併存させ識別保留。異なる原理と予測の組を3つ確保できない場合は不足を表示。重複を件数に含めない。

## 照合入力
rowsは各案の辞書のリスト。idは固有、familyは同値性確認後の原理名、changeは発想法と既説からの差、predictionは共通条件での観測量・方向・時点を統一表記、rivalは最強の対抗機序、rejectは棄却観測、testは識別試験。checksはmodel,metric,rival,identificationを各pass/fail/unknown。originはknown（既知）、transfer（構造転用）、reframe（制約変更と独自予測）。学術的初出の認定ではない。impactはlocal/broad、costはready/later。evidenceは当該予測を支持する資料の確認段階L0～L4。反対資料しかない場合や未検証の推測は本命に入れない。判定の理由と出典はH/Eに対応付ける。IDや予測文で同値性を自動判定できないため、入力前に意味を確認する。

## Python直接実行用（必要な場合のみ）
```python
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
```
