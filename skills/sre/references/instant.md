# Instant 比較試験
通常回答には適用しない。測るのは同じ表示モデル・同じ条件での回答差。内部計算量や利用枠消費は不明。開発課題・模擬入力と独立保留課題は別に集計する。旧版再生は実物を使い、版名の指示だけで再現済みとしない。

Python 3.10以上で scripts/trial.py を使う。UTF-8の rubric.tsv は qid, group, prompt, required のタブ区切り。protocol.json は base, candidate（異なる条件名）、model, materials, tools, budget, grading, failures, context, split を空でない文字列、repeats を1〜100の整数で指定。実行例は以下。PIN と SEAL は各段階で標準出力された値を別途保管する。
```
python scripts/trial.py setup protocol.json rubric.tsv pilot
python scripts/trial.py blind pilot PIN rubric.tsv ballots.json
python scripts/trial.py score pilot PIN rubric.tsv SEAL ballots.json report.json
```
setup 後、pilot/runs.json の順に新規会話で prompt のみを提示。問題ごとに実際の条件名 actual_arm、表示 model、条件一致確認 conditions_match（真偽）、status（ok/error/timeout）、answer、seconds、tools（回数）を記録。時間・回数の欠測は null。失敗は除外しない。条件不一致・不明は集計停止し別計画で再試験。試験票は開発用で、実行元を自動認証しない。ハッシュは偶発的変更の検出用。
blind 後、採点者には ballots.json と採点基準だけを渡す。版名や特徴的な文体、失敗の状態による盲検の限界を記録。verdict は correct/incorrect/overhold、重大誤断定 major は真偽、独創性 originality は任意で0〜3か null。失敗は incorrect（採点後に管理者が反映）。自己査読は独立検証に含めない。
score は対応比較。正答・救済・正答破壊・重大誤断定・過剰保留・独創性・時間・ツール数・文字数を別々に報告。反復は独立課題に数えない。未実施・不明・条件逸脱を明記する。実行環境がなければ設計に留める。
