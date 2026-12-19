---
name: sre-state
description: SREで状態を保存・再開・引き継ぐときに使う。
---
sre の scripts/sre.py をPythonで読み、new(question,mode) → record(s,kind,data) → validate(s) → brief(s)。データの必須キーは同モジュールFIELDS、全て空でない文字列。calcのみcalculateの入力を渡す。H/Eは同じidに新しい版を追記し旧版維持。reviewは反論・影響・試験。resultは根拠ID、適用条件、不確かさ、次工程を含める。controlはpause/resume/conclude。停止後の追加研究は新IDに親IDと必要事実を記録。
更新時は別名の完全JSONをユーザーが利用できる場所に保存し読み戻して確認。不可ならJSONを画面へ。briefは索引であり復元用の原本は完全JSON。未解決点と該当するH/Eだけを会話に戻し、ログ全体の再掲を避ける。
外部有料API・上位モデルの自動起動は禁止。未実施項目は明記。

反例検証の記録は種類counterexample、全項目文字列。assumption=前提、change=唯一の変更、baseline=基準結果、alternative=変更後、check=検算または未検証理由、verdict=維持/限定/撤回/保留。未検証は保留。旧版データはvalidateの戻り値を使う。旧工程表の更新で追加された未記録項目は過去の実施と見なさない。

状態のextensionは variable=追加変数、range=範囲と根拠、reason=選択理由、base=M0、extended=M1、threshold=逆転条件、optimum=制約と最適点、check=独立検算。各値は非空文字列。該当しない項目は理由を書く。calcにはop=scanの入力を保存可能。判定変更後はresultを更新する。

Discoveryの照合はrecord(s,'discovery',{'rows':rows})。形式はsre-hypotheses末尾。H/Eと同じIDで対応を残す。再査読は全案の最新版を新イベントとして追記し、棄却履歴を保存。briefのdiscoveryは索引、flagsに再照合が出れば古い選抜を根拠にしない。専用ファイルを利用できない場合は同じJSONを検証用データとして渡す。

Evolutionでは世代ごとにrecord(s,'evolution',{'rows':group})。形式はsre-evolution参照。原本は全世代。briefのevolutionは照合用索引。再開時は同じ原本から過去案を再利用。controlのpause後はresumeで再開。最後に同一IDでdiscoveryを記録、照合不整合なら採択保留。世代終了ごとにreviewイベントを消費せず共通の査読結果を各行のproofに記録し、総括時だけreviewを記録する。

Anomaly、Diagnosis、Metaではrecordの種別anomaly/diagnosis/bayes/metaに各関数のキーワード引数辞書を渡す。例 record(s,'diagnosis',{'hypotheses':ids,'tests':tests})。入出力を記録し、validateで再計算。更新時は観測を含む完全な入力を再送し、古い結論を再監査する。briefのcaseは最新照合結果。flagsに再診断や再監査が出たら保留。推定の証拠は別のevidenceイベントに残す。
