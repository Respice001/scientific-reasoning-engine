<div align="center">

<img src="assets/sre.png" width="116" alt="Scientific Reasoning Engine logo" />

# Scientific Reasoning Engine

**科学的な問いを、検証可能な仮説と次の実験へ。**

*An LLM-based framework for scientific reasoning, discovery and validation.*

![Version 0.15.1](https://img.shields.io/badge/version-0.15.1-075E68?style=flat-square)
![20 skills](https://img.shields.io/badge/skills-20-112D43?style=flat-square)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-306998?style=flat-square)
![Research prototype](https://img.shields.io/badge/status-research%20prototype-64748B?style=flat-square)

日本語 · [English](README.en.md)

[概要](#overview) · [アーキテクチャ](#architecture) · [使用例](#example) · [導入](#getting-started) · [性能評価](#evaluation)

</div>

---

<a id="overview"></a>

## 概要

**Scientific Reasoning Engine（SRE）** は、大規模言語モデル（LLM）による科学的問題解決を支援する、ChatGPT向けのプラグインである。

限られた推論資源の下で、仮説生成・理論からの演繹・反証・定量検証・識別実験の設計を組み合わせる。問いの目的や複雑さに応じて必要な工程を選択し、結論の適用範囲と残された不確かさを明らかにする。

研究上の中心的な問いは、**同一のモデルと利用条件で、推論手順の設計によって回答の科学的妥当性をどこまで改善できるか**である。

### 設計思想

| 原理 | アプローチ |
| :--- | :--- |
| **創造性** | 競合仮説、異分野からの類推、前提の再構成によって探索範囲を広げる。 |
| **識別可能性** | 各仮説が異なる予測を生む条件と、仮説を区別できる観測を明示する。 |
| **科学的妥当性** | 反例、原典、単位、境界条件、交絡因子、独立検算を必要に応じて確認する。 |
| **資源効率** | 単純問は簡潔に回答し、判断を変え得る検証を優先する。 |
| **追跡可能性** | 根拠、仮定、計算結果、未解決事項を研究状態として記録する。 |

<a id="architecture"></a>

## アーキテクチャ

SREは自然言語で定義された20のスキルと、Pythonによる構造化・数値検証・評価用ユーティリティから構成される。以下は複雑な科学的問題に対する処理の概念図。各工程の実行は依頼内容と利用可能な機能に依存する。

```mermaid
flowchart TD
    A["Scientific question / Observation"] --> B{"Task selection"}
    B -->|Simple| C["Direct answer"]
    B -->|Complex| D["Frame · Objectives · Constraints"]
    D --> E["Discovery · Competing hypotheses"]
    E --> F["Evidence · Quantitative checks · Deduction"]
    F --> G{"Review · Discriminating predictions"}
    G -->|New evidence or counterexample| E
    G -->|Stop condition| H["Conditional conclusion · Next test"]
    H --> I["Research state / Handoff"]
```

計算補助はホストのPython環境を利用できる場合に実行する。同梱プログラムで処理できない場合の代替手順も備える。SRE自体はモデルの重みを変更せず、別エージェントや外部有料APIを起動しない。

### 機能マップ

| 領域 | 機能とスキル |
| :--- | :--- |
| **処理選択・問題設定** | [SRE](skills/sre/SKILL.md) · [Frame](skills/sre-frame/SKILL.md) · [Question](skills/sre-question/SKILL.md) |
| **仮説探索・発見** | [Hypotheses](skills/sre-hypotheses/SKILL.md) · [Evolution](skills/sre-evolution/SKILL.md) · [Reframe](skills/sre-reframe/SKILL.md) · [Question Evolution](skills/sre-question-evolution/SKILL.md) |
| **理論・検証** | [Deduction](skills/sre-deduction/SKILL.md) · [Cross-Examination](skills/sre-cross-examination/SKILL.md) · [Quant](skills/sre-quant/SKILL.md) · [Evidence](skills/sre-evidence/SKILL.md) |
| **原因究明・監査** | [Anomaly](skills/sre-anomaly/SKILL.md) · [Diagnosis](skills/sre-diagnosis/SKILL.md) · [Model Audit](skills/sre-model-audit/SKILL.md) · [Experimental Audit](skills/sre-experimental-audit/SKILL.md) · [Meta](skills/sre-meta/SKILL.md) · [Review](skills/sre-review/SKILL.md) |
| **統合・記録・可視化** | [Synthesis](skills/sre-synthesis/SKILL.md) · [State](skills/sre-state/SKILL.md) · [Visual](skills/sre-visual/SKILL.md) |

<a id="example"></a>

## 使用例 — 濃度と汚濁負荷

> 流量と汚濁物質濃度を測定した。平均濃度だけで負荷を評価できるか。流量と濃度の時間的な対応関係を考慮して検証してほしい。

等時間の2区間を仮定した架空のデータを用いる。

| 区間 | 流量 $Q$ (m³/s) | 濃度 $C$ (mg/L) | 負荷 $QC$ (g/s) |
| :---: | ---: | ---: | ---: |
| 1 | 1 | 8 | 8 |
| 2 | 3 | 2 | 6 |
| **平均** | **2** | **5** | **7** |

各区間の平均負荷は、時間重み付きの共分散を含む。

$$
\overline{QC}=\overline{Q}\,\overline{C}+\operatorname{Cov}(Q,C)
$$

| 算出方法 | 平均負荷 |
| :--- | ---: |
| 平均流量 × 平均濃度 | 10 g/s |
| 区間ごとの負荷の平均 | **7 g/s** |
| 共分散による補正 | −3 g/s |

対応する時刻の測定値を用いると7 g/sとなる。平均値の積では、この例の負荷を約43%過大評価する。観測の対応関係が不明な場合は追加情報が必要となる。

この例は同梱の [`load_transform`](skills/sre/scripts/sre.py) を実行して検算したもの。SREが対象とする問題の一例であり、LLMの回答性能を実証した比較試験ではない。

<details>
<summary>Pythonで計算を再現する</summary>

リポジトリのルートで以下を実行する。

```python
from skills.sre.scripts.sre import load_transform

result = load_transform(
    flow=[1, 3],
    concentration=[8, 2],
    paired=True,
)

print(result["mean_g_s"])              # 7.0
print(result["product_of_means_g_s"])  # 10.0
print(result["covariance_g_s"])       # -3.0
```

</details>

### 想定する適用領域

| 分野 | 科学的課題の例 |
| :--- | :--- |
| 分析化学・環境計測 | 異常ブランクの原因切り分け、物質収支、測定法の妥当性 |
| 生命科学・バイオインフォマティクス | オミクスデータの解釈、競合する生物学的機序、交絡の検討 |
| 物理・工学 | 数理モデルの成立条件、設計原理の探索、極限・反例の検討 |
| 研究開発 | 新規仮説の生成、識別実験の設計、研究課題の発見 |

<a id="getting-started"></a>

## 導入と使い方

### ChatGPT

1. 利用中のワークスペースでプラグイン管理画面を開く。
2. GitHubから追加する機能が利用可能であれば、このリポジトリを指定する。
3. SREを選択し、科学的な問いを入力する。

```text
https://github.com/Respice001/scientific-reasoning-engine
```

GitHubからの導入可否はホストの提供機能やワークスペースの設定・権限に依存する。ChatGPT Businessへの導入は今後の確認項目である。

**プロンプト例**

```text
SREでこの仮説を反証して。
競合する機序を示し、区別するための最小実験を提案して。
```

```text
SREでこの数理モデルを監査して。
単位、適用条件、境界・極限、結論が逆転する条件を検証して。
```

```text
SREで問いを再構成し、既存の原理から異なる仮説を探索して。
```

### Pythonユーティリティ

Python 3.10以上。以下のコマンドは標準ライブラリで動作し、外部モデルAPIを必要としない。

```bash
git clone https://github.com/Respice001/scientific-reasoning-engine.git
cd scientific-reasoning-engine

python skills/sre/scripts/sre.py guide
python skills/sre/scripts/sre.py plan "河川のCOD負荷を定量的に検証して" Quantitative
```

<details>
<summary>リポジトリ構成</summary>

```text
scientific-reasoning-engine/
├── .codex-plugin/plugin.json        # プラグイン定義
├── plugin.json                     # プラグイン定義
├── assets/sre.png                  # ロゴ
├── skills/
│   ├── sre/                        # 統括スキル
│   │   ├── SKILL.md
│   │   ├── state.schema.json       # 研究状態のデータ構造
│   │   ├── references/instant.md   # 対応比較試験の手順
│   │   └── scripts/
│   │       ├── sre.py              # 経路選択・計算・状態検証
│   │       ├── benchmark.py        # 比較試験の計画・盲検化・集計
│   │       ├── trial.py            # プロトコルと試験結果の整合性確認
│   │       └── visual.py           # SVG図解
│   └── sre-*/                      # 19の専門スキル
├── README.md
└── README.en.md
```

</details>

<a id="evaluation"></a>

## 性能評価

SREの目的は、限られた推論資源で科学的妥当性を向上させることにある。その有効性は、同一モデル・資料・ツール・利用条件での対応比較により評価する。

| 評価軸 | 指標 |
| :--- | :--- |
| 正確性 | 正答率、重大な誤断定、過剰保留 |
| 改善と悪化 | SREにより正答へ変わった割合、誤答へ変わった割合 |
| 独創性 | 事前基準による有望な独立着想の評価 |
| 実行負担 | 応答時間、ツール利用回数、回答文字数、失敗率 |

評価補助ツールは [`benchmark.py`](skills/sre/scripts/benchmark.py) と [`trial.py`](skills/sre/scripts/trial.py)。手順は [Instant 比較試験](skills/sre/references/instant.md) を参照。試験条件の固定、回答から条件名を除いた採点、対応集計を支援する。自動的にLLMを呼び出して真偽を判定する機能は含まれない。

> [!IMPORTANT]
> 現段階は研究プロトタイプであり、一般的な回答性能の改善、利用枠の削減、実務上の有効性を確立する定量的な評価結果は未掲載である。未知の機序や新規性に関する主張には、独立した文献確認・実験・査読が必要となる。

## 今後の開発

- [ ] 未使用の課題群と独立評価者による比較試験
- [ ] 推論品質・独創性・応答時間の関係の評価
- [ ] ChatGPT Businessでの動作確認と適用事例の蓄積
- [ ] 研究状態の再現性・引継ぎ・可視化の継続改善

## プロジェクト情報

個人の研究開発プロジェクトとして、科学的推論手順の設計と評価を進めている。

- 開発・管理 — [Respice001](https://github.com/Respice001)
- 実装 — Markdown skills / JSON / Python
- 収録バージョン — 0.15.1
- ライセンス — 未設定

---

<div align="center">

**Scientific Reasoning Engine · SRE Project**

*Question precisely. Explore broadly. Verify critically.*

</div>
