# 股文觀指 AI 投資研究系統 — Claude Code Master Build Brief

> 狀態：可執行規格（canonical build brief）
> 建立日期：2026-07-13（Asia/Taipei）
> 基底：`xbtlin/ai-berkshire` upstream commit `459c0c244b1c4030a6d2616176fd2e0ca198ac4d`
> 本文件優先於口頭擴充想法；若與 `AGENTS.md` 或安全規則衝突，以較嚴格者為準。

## 1. 任務

把 AI Berkshire 擴充成「股文觀指」台股 AI 投資研究系統。保留既有價值投資 workflow，不重寫既有報告；新增台股盤前、盤中、盤後與長期追蹤能力，讓每項結論都能追溯到資料來源、時間、計算版本與規則版本。

系統定位是「研究、執行紀律與風險框架」，不是保證獲利的預測模型。所有輸出必須區分事實、計算、規則判定與 AI 意見。

## 2. 不可違反的邊界

1. 預設只讀、研究用途；不得送出真實委託、取消委託或修改券商帳戶。
2. Shioaji／永豐介接在未來階段也只能先做行情與模擬環境；真實交易需另一份明確核准規格。
3. 不得把 API token、憑證、帳號、cookie 或個資寫入 Git、log、fixture、報告或錯誤訊息。
4. 不得把 LLM 自己的推測寫成市場事實。資料缺失時輸出 `unknown`、來源缺口與信心等級。
5. 禁止未來資料洩漏：任何回測特徵、注意／處置狀態、法人資料、月營收與新聞，只能在當時實際可得時間之後使用。
6. 不得以不透明的單一總分直接產生 Buy／Pass。Judge 必須保留各 Agent 證據、反對意見、否決條件與規則版本。
7. 不得修改 `reports/`、`research/`、`實盤記錄/`、`篩選公司/` 內既有內容，除非後續任務明確指定。
8. 不得在測試中呼叫真實付費 API、券商 API 或 LLM API。

## 3. 上游現況與沿用策略

目前上游具備：

- `skills/*.md`：19 個 Claude Code workflow 的 canonical source。
- `codex-skills/*/SKILL.md`：由同步腳本產生的 Codex skills。
- `codex-prompts/*.md`：Codex slash prompt 相容層。
- `tools/*.py`：財務嚴謹性、報告稽核、A 股資料與既有回測工具。
- `scripts/sync-codex-skills.py` 與 `scripts/sync-codex-prompts.py`：雙入口同步工具。
- `AGENTS.md`／`CLAUDE.md`：Codex 與 Claude Code 的專案規則。

沿用原則：

- 保留既有價值投資能力與 19 個 workflow。
- 新台股 workflow 仍以 `skills/*.md` 為 canonical source，再由既有同步工具產生 Codex artifacts。
- `tools/financial_rigor.py` 與 `tools/report_audit.py` 能沿用的精確計算及稽核邏輯要包裝重用，不複製貼上。
- 新應用程式碼採 package 化；既有工具先保持 CLI 相容，避免一次性大重構。
- 不把研究報告當作測試 fixture，也不讓測試改寫報告。

## 4. 產品分層

### 4.1 每日盤前（目標排程 08:00 Asia/Taipei）

- 台股交易日／休市判定。
- 前一交易日收盤、成交量值、漲跌家數、強勢族群、漲停／跌停。
- 三大法人、融資融券、借券、台指期與重要國際市場摘要。
- 注意股、處置股、停止交易與當沖資格清單。
- 今日觀察名單與每檔入選／排除原因。
- 輸出：Markdown、JSON，以及供 LINE 文字／圖卡 renderer 使用的結構化 payload。

### 4.2 盤中掃描（預設 10:00，可設定）

- 江波圖特徵、N 字型、生命線、攻擊線、爆量、價量背離。
- 5MA 與 60MA 是否同時上揚；必須明確定義資料頻率、斜率視窗與邊界條件。
- 當沖資格、注意／處置、流動性、漲跌停距離與資料延遲檢查。
- 候選排名須輸出每個因子、權重、否決原因與資料時間，不得只輸出總分。
- 所有盤中資料都要顯示 `as_of`、延遲狀態與 provider。

### 4.3 盤後檢討

- 比較盤前／盤中訊號與實際後續表現。
- 將 prior-close→open、open→close、signal-time→exit 分開評估。
- 報酬必須同時顯示 gross、手續費、交易稅、滑價與 net。
- 標示成功、失敗、未觸發、資料不足；不得事後改寫訊號。
- 產生策略版本的日誌、混淆矩陣與可回放輸入。

### 4.4 長期研究與 Thesis Tracker

- 月營收、財報、EPS、ROE、ROIC、自由現金流、法說會、重大訊息、新聞與法人趨勢。
- 合理價使用情境與假設區間，不輸出虛假的單一精確值。
- Thesis Drift 區分：新事實、估值變化、價格變化、風險變化、措辭變化。
- 只有 thesis 的關鍵假設或否決條件改變時才發高優先通知。

## 5. Agent 架構

未來目標 Agent：

1. `market-agent`：大盤、期貨、族群與市場廣度。
2. `technical-agent`：技術指標、型態與可重現的訊號計算。
3. `chip-agent`：法人、融資融券、借券、分點等籌碼資料。
4. `financial-agent`：營收、財報、品質與估值。
5. `news-agent`：重大訊息、法說、新聞事件與來源時間。
6. `risk-agent`：流動性、注意／處置、波動、資料品質與否決條件。
7. `judge-agent`：整合結論、衝突、信心、適用期間與行動建議。

Judge 輸出最低要求：

- `decision`: `watch`／`research`／`pass`／`gray_area`；研究系統預設不使用 `buy`。
- `time_horizon`: 當沖／隔日／波段／長期，不得混用。
- `supporting_evidence_ids` 與 `contradicting_evidence_ids`。
- `hard_blocks`、`data_gaps`、`confidence`、`rule_version`、`generated_at`。
- 人類可讀的結論與機器可讀 JSON 必須由同一份 decision model 產生。

多 Agent 可平行收集與分析，但共用同一個 immutable run context；不可讓 Agent 各自偷偷使用不同交易日、時區或股票代碼映射。

## 6. 建議技術架構

建立 Python package，避免繼續把所有邏輯堆在 `tools/`：

```text
src/guwenguanzhi/
  api/                 # FastAPI routes；僅薄介面
  cli/                 # CLI commands；僅薄介面
  config/              # typed settings、env loading
  domain/              # immutable models、enums、business rules
  providers/           # provider protocols 與 adapters
    twse/
    tpex/
    finmind/
    shioaji/
    demo/
  evidence/            # Evidence ID、provenance、hash、run manifest
  features/            # 技術、籌碼、基本面特徵
  agents/              # agent input/output contracts
  judge/               # 決策聚合與否決規則
  backtest/            # point-in-time replay、cost model
  renderers/           # Markdown、JSON、LINE payload
  storage/             # repository interfaces 與 SQLite 實作
tests/
  unit/
  contract/
  integration/
  fixtures/
```

規則：

- Python `>=3.11`；核心邏輯須可在 Windows 與 Linux 執行。
- 金額、價格、比率與成本使用 `Decimal`；禁止核心財務計算用 binary float。
- 時間一律 timezone-aware；市場預設 `Asia/Taipei`，儲存可使用 UTC 加原始市場時間。
- Domain 不 import FastAPI、資料庫 driver、Shioaji 或 provider SDK。
- Provider adapter 回傳 canonical model，不讓外部欄位名稱滲透到 domain。
- 每個 provider 要有 timeout、有限重試、rate-limit/backoff、schema validation 與清楚錯誤類型。
- 先用 SQLite 做本機可重現底座；schema 設計不得阻礙日後切換 PostgreSQL。
- FastAPI、CLI 與排程共用 service layer，不複製規則。

## 7. 資料來源優先順序

1. 官方：TWSE OpenAPI、TPEx OpenAPI、公開資訊觀測站與官方公告。
2. FinMind：作為整合與歷史資料 adapter；必須保留其原始來源與 API 資料時間。
3. Shioaji：盤中行情／snapshot adapter；Phase 1 不登入、不取真實帳戶、不下單。
4. 其他來源：只有在授權、可用性與欄位定義記錄完整後才能加入。

同一結論需要交叉驗證時，兩個轉載同一官方資料的網站不自動視為兩個獨立來源。Provider 無法取得資料時，不得靜默改用不同語義的欄位。

## 8. 核心資料契約

Phase 1 至少建立並測試：

- `SecurityId`: market、symbol、ISIN（可空）、display name（可空）。
- `MarketSession`: trading date、open/close、status、timezone、source。
- `PriceBar`: symbol、interval、timestamp、OHLCV、adjustment、source。
- `Evidence`: stable ID、kind、subject、observed_at、available_at、source URL/provider、raw hash、payload/schema version、confidence。
- `RunContext`: run ID、requested_at、as_of、market date、strategy version、provider versions、mode。
- `AgentFinding`: agent、claim、evidence IDs、contradictions、confidence、status。
- `Decision`: 第 5 節列出的 Judge 欄位。

Evidence ID 必須 deterministic：相同 canonical payload、subject、observed_at 與 provider 產生相同 ID；內容改變則 ID 改變。保存 raw hash，不必在資料庫重複存放敏感 raw response。

## 9. Skill 設計

不要在 Phase 1 建立只有標題的空 skill。功能與 deterministic tool 準備好後，依序加入：

- `/tw-market-brief`
- `/tw-intraday-scan`
- `/tw-stock-research`
- `/tw-postmarket-review`
- `/tw-thesis-track`
- `/tw-research-team`（最後才建立 orchestrator）

要求：

- 名稱只用 lowercase、digits、hyphen。
- `skills/*.md` 是 canonical workflow；修改後執行既有同步腳本。
- Codex `SKILL.md` 的 frontmatter 只保留 `name` 與可精確觸發的 `description`。
- skill 本體保持精簡，把資料字典、規則定義與範例放在直接引用的 references。
- 重複且易錯的計算寫成 deterministic script／package API，不交給 prompt 心算。
- 每個 skill 要用至少一個 demo fixture 做 forward test，並驗證輸出包含來源、時間、Evidence ID、資料缺口與免責聲明。

## 10. API、CLI、Dashboard 與通知

- Phase 1 只做 CLI 最小入口與 FastAPI `/health`／`/ready`；不做 Dashboard。
- 後續 API 使用版本路徑（例如 `/api/v1/...`），輸出有 schema version。
- LINE renderer 只產生 payload；真正送訊息屬外部副作用，預設關閉並需要明確確認。
- Dashboard 在資料契約穩定後才做；不得讓 UI 自己重算交易規則。
- 所有排程顯式指定 `Asia/Taipei`，且休市日安全跳過並留 audit event。

## 11. 回測與成本模型

- 使用 point-in-time dataset 與 `available_at` 做資料可見性防線。
- 固定 entry、exit、holding period、universe、價格欄位與缺值處理。
- 台股成本以設定檔及生效日期版本化；不得把費率硬寫死在 prompt。
- 輸出 gross return、commission、tax、slippage、borrow cost（若適用）與 net return。
- 訊號形成與成交模擬分離；不可假設在形成訊號的同一價格無摩擦成交。
- 測試要包含 look-ahead leak、survivorship bias、休市日、停牌、漲跌停與除權息案例。

## 12. 安全、法遵與可觀測性

- `.env.example` 只放變數名稱與假值；`.env*`、憑證與本機資料庫不得提交。
- log 使用結構化欄位，至少包含 run ID、provider、as_of、duration、result；不得含 secrets。
- 外部資料錯誤分成 timeout、rate limit、auth、schema drift、not available、invalid data。
- 研究輸出加入：「僅供研究與教育，不構成投資建議；資料可能延遲或不完整。」
- 關鍵規則與 decision 留下版本與 input evidence，支援重放。

## 13. 分階段交付

### Phase 0 — Repository Audit（本輪）

只盤點、不改既有投資邏輯：

1. 建立 `docs/tw-system/repository-audit.md`。
2. 記錄現有架構、可沿用元件、缺口、相容性風險、資料／授權風險。
3. 建立 `docs/tw-system/architecture.md`，含元件邊界與資料流。
4. 建立 `docs/tw-system/adr/0001-foundation.md`，記錄 package、Decimal、timezone、provider abstraction、SQLite、只讀模式等決策。
5. 列出 Phase 1 實際要修改的檔案；不得把後續願望偽裝成本輪完成項。

### Phase 1 — Testable Foundation（本輪）

建立可測試底座，不串真實 API：

1. 新增 `pyproject.toml`，配置 package、pytest、Ruff、mypy 與 coverage。
2. 建立 `src/guwenguanzhi/` 最小 package 與 typed config。
3. 建立第 8 節核心 models 與 provider protocols。
4. 建立 demo provider 與固定 fixtures，可離線重現成功、缺值與 schema error。
5. 建立 deterministic Evidence ID 與 run manifest。
6. 建立最小 service，能用 demo provider 產生 JSON research envelope；不得輸出買賣建議。
7. 建立 CLI，例如 `gwi demo-brief --as-of 2026-07-08`。
8. 建立 FastAPI `/health` 與 `/ready`；`ready` 要驗證設定與 demo storage，不打外網。
9. 建立 SQLite repository interface／實作或同等輕量 persistence，含 migration strategy 說明。
10. 建立單元、contract 與最小 integration tests。
11. 建立 GitHub Actions，在 Windows 與 Ubuntu 跑 lint、type-check、tests。
12. 更新 `.gitignore`、`.env.example` 與最小開發說明；不重寫上游主 README。

Phase 1 明確不做：真實 TWSE／TPEx／FinMind／Shioaji request、排程、盤中 websocket、Agent LLM 呼叫、LINE 發送、Dashboard、回測、真實交易。

### Phase 2 — Official EOD Data

TWSE／TPEx 交易日、日行情、注意／處置／停止交易、當沖資格 adapters；contract tests 使用錄製且去識別的 fixtures，另設 opt-in live smoke。

### Phase 3 — Daily Brief and Research

盤前市場速報、technical/chip/financial/news/risk findings、Judge v1、Markdown/JSON/LINE payload，新增對應 skills。

### Phase 4 — Intraday Read-only Scan

Shioaji simulation/read-only market data、盤中特徵、延遲與流動性 guard、10:00 scan；仍無下單能力。

### Phase 5 — Post-market Review and Backtest

策略回放、成本模型、防 look-ahead、每日績效歸因與版本比較。

### Phase 6 — Thesis Tracker and Dashboard

長期事件追蹤、Thesis Drift、通知 outbox、Dashboard 與權限。

## 14. Phase 0／1 驗收標準

必須全部成立：

- 既有 reports 與既有 19 個 skills 未被非必要修改。
- 全部測試離線可跑、結果 deterministic。
- `pytest` 通過。
- `ruff check .` 通過。
- `mypy src` 通過。
- 核心 domain/evidence/provider contract 測試覆蓋率至少 90%；整體覆蓋率門檻可較低但需記錄理由。
- `python scripts/sync-codex-skills.py --check` 通過。
- `python scripts/sync-codex-prompts.py --check` 通過。
- CLI demo 可執行，輸出有 schema version、as_of、run ID、Evidence IDs、來源與免責聲明。
- `/health` 與 `/ready` 測試通過。
- `git diff --check` 通過。
- 沒有 secrets、真實帳號資料、真實委託或網路依賴。

若工具名稱因環境不同，可使用等價命令，但必須在完成報告列出實際命令、exit code 與結果。任何一項未通過，不得宣告完成。

## 15. Claude Code 工作方式

1. 先執行 `date`／PowerShell 等價命令並記錄基準日期。
2. 完整閱讀本文件、`AGENTS.md`、`CLAUDE.md`、同步腳本、既有工具入口與 `.gitignore`。
3. 先完成 Phase 0 文件，再依文件落實 Phase 1。
4. 變更要小而可審查；不要格式化或改寫無關報告。
5. 先寫失敗測試，再實作核心資料契約與 Evidence ID。
6. 遇到上游不一致時保留相容性，使用 adapter 或 wrapper。
7. 跑完整驗收命令並修正所有本輪造成的錯誤。
8. 最後輸出：架構摘要、修改檔案、測試證據、已知限制、Phase 2 建議。
9. 只有驗收全綠後才建立 Conventional Commit；建議訊息：
   `feat(tw-market): establish research foundation`

## 16. 完成定義

本輪的「完成」不是功能看起來很多，而是已有一個能在無憑證、無網路、無真實交易的環境下重現、測試、稽核與擴充的台股研究底座。Phase 0／1 以外的項目只能列 backlog，不得宣稱已實作。
