---
name: sre-quant
description: SREで数理検証と不確かさ評価を行うときに使う。
---
保存則等から式と適用域を示し、単位換算後に値を代入。sre の scripts/sre.py が使えれば calculate({"op":"product","terms":[[2,0.1,"L",1],[2,0,"min",-1]],"out":"m^3 s^-1","n":2000,"seed":42}) の形。項は値、標準不確かさ、空白区切りの単位、整数指数。独立入力限定。u²=Σ(∂f/∂x_i)²u_i²、乱数は正規仮定の中央95%。出力単位基準のreferenceで残差。統計はcalculate({"op":"stats","data":[1,2,3]})。標準誤差は独立同分布前提。
相関、非正規、検出限界、特異点、非乗積は専用式と検証済みPythonが必要。共分散は勾配とΣから gᵀΣg。別の単位系・極限・実測の少なくとも一つで検算し、外挿と有効数字を点検。
外部有料API・上位モデルの自動起動は禁止。未実施項目は明記。

## 直接実行版
SRE動作確認の指定時に限り次のコードをそのままPythonツールに渡す。出力は経路、版、実測stdoutのみ。テスト用入力は実案件に流用しない。計算の成否とモデル設定は別問題。
```python
import math, random, sys
V,uV,t,ut=3.7,0.12,83,0.4
assert all(map(math.isfinite,(V,uV,t,ut))) and V>0 and uV>=0 and ut>=0 and t>6*ut
q=V*1e-3/t
u=math.hypot(1e-3*uV/t, q*ut/t)
assert math.isclose(q*1000*t,V,rel_tol=1e-12)
assert math.isclose(u,q*math.hypot(uV/V,ut/t),rel_tol=1e-12)
rng=random.Random(731)
a=[]
for _ in range(4096):
    x=rng.gauss(V,uV)
    y=rng.gauss(t,ut)
    assert y>0
    a.append(1e-3*x*y**-1)
a.sort()
print(sys.version, q, u, a[102], a[3993], 'm^3/s', sep=' | ')
```
通常の定量依頼では入力の量・単位・標準不確かさ・依存性を先に整理する。上記はLと秒の比、独立正規、微小な時間誤差専用。95%範囲は下側floor(0.025n)、上側ceil(0.975n)−1のゼロ始まり順位。一般課題では式に応じてコードを生成し、簡約例または独立計算でチェック。合わない数値を確定値として出さない。乱数は分布・seed・回数を残す。
拡散等の離散化は対象指標、特に初期応答で空間刻みと時間刻みを別々に半減し変化を確認。可能なら解析解や別方式と比較。ゼロ近傍は絶対誤差を併記。未検証なら精度未確認とする。

反例検証では f(対象,条件) を先に定義し、観測量と単位を固定。二対象の差を比較するときは基準・変更後の両方で差を計算する。結論を変える最小条件を示す。直接実行時は必要に応じて下記を使う。a,bは同じ単位の数値、tolは事前許容差、boundは差の絶対誤差上限。上限不明ならNone。標準不確かさや刻み変更の差を保証上限として扱わない。符号はa−b。ゼロ付近は比を避ける。
```python
def classify(a,b,tol,bound=None):
    import math
    def valid(x):
        return type(x) in (float,int) and math.isfinite(x)
    if not all(map(valid,(a,b,tol))) or tol<0 or not valid(a-b):
        raise ValueError('inputs')
    if bound is None:return 'unchecked'
    if not valid(bound) or bound<0:raise ValueError('bound')
    lo,hi=a-b-bound,a-b+bound
    if not valid(lo) or not valid(hi):raise ValueError('range')
    if lo>tol:return 'above'
    if hi < -tol:return 'below'
    return 'within' if lo>=-tol and hi<=tol else 'uncertain'
```
許容域内、上方、下方、境界重複、精度未確認を区別。数値例での一致を全条件の証明としない。時系列は定常値だけでなく判定に用いる時点で検算。収束未確認なら桁を抑えて結果の強さを限定する。

## 一因子の追加と逆転判定
候補ごとに他要因を固定し、妥当な下限・上限（非単調なら内点も）で同じ指標を試算。基準からの最大絶対変化を比較。範囲の根拠と反転可能性を優先する。独立に動かせない要因、未観測の相互作用、外挿を明示。影響度を発生確率と混同しない。基準項を二重計上しない。
直接実行では必要なときだけ次の関数を利用。rowsは昇順の実行可能な [操作量x, M0の予測, M1の予測]。閾値targetに対してM1を評価。二案の優劣を比べる場合は予測欄をそれぞれ案間の差としtarget=0。差の最小化と目的量の最小化は別の計算。目標値が不要なら最適点だけ参照する。
```python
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

```
bracketsは隣接点で符号が逆の区間。equalは標本点の数値的一致。接触と逆転を区別し、許容差・誤差幅を併記する。連続性と実行可能性が確認できた区間だけ解析解または二分法で絞り、端点・近傍・残差を確認。離散量では整数のまま評価。探索点に符号変化がなくても区間内に解がないとは言えない。bestは探索した実行可能点に限る。範囲端の解と内点解を区別。格子の細分化や解析微分で安定性を検査し、極値を一意と主張する前に同点・制約・感度を点検。
