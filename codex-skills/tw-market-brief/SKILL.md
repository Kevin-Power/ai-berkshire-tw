---
name: tw-market-brief
description: 產生或讀取股文觀指台股市場摘要，包含上市櫃漲跌家數、成交量、領先觀察、來源日期與 Evidence IDs。當使用者詢問今日台股盤勢、盤前摘要、市場廣度或要求可追溯的台股市場快報時使用。
---

## Codex adapter note

This skill is generated from `skills/tw-market-brief.md` so Claude Code and Codex users share one canonical workflow.

- Treat `$ARGUMENTS` as the user's request in the current Codex thread.
- When the source mentions Claude-only surfaces such as Task, Agent, WebSearch, Bash, Read, or Write, use the closest Codex capability available in this session: subagents when available, web search when needed, shell commands for local tools, and normal file edits for workspace files.
- Use shared project tools from `tools/` in this repository. Prefer running commands from the repository root with paths like `python3 tools/financial_rigor.py ...`; if the current thread starts outside the repo, locate the actual checkout path first instead of assuming a fixed home-directory path.
- Before starting research, run the `date` command to confirm today's date; treat it as the baseline for "latest" data and state the data cutoff date in the report header. Never assume the current date from training data.
- Preserve the research quality rules from `AGENTS.md`: cross-check financial data, use exact arithmetic tools for valuation/math, and clearly label uncertainty and source gaps.

# 台股市場摘要

以股文觀指 API 或本機 CLI 取得資料，不要自行編造行情。

## 執行

1. 先執行日期命令，確認今日日期與 Asia/Taipei 時區。
2. 若提供部署網址，呼叫：

   ```bash
   curl -sS -X POST "$GWI_BASE_URL/api/v1/market/brief"
   ```

3. 在 repository 本機可執行：

   ```bash
   gwi collect-market-brief
   ```

4. 如果只需讀取已排程產生的最新結果，使用：

   ```bash
   curl -sS "$GWI_BASE_URL/api/v1/market/brief/latest"
   ```

## 輸出要求

- 顯示 `market_date`、`as_of`、provider、run ID。
- 報告上市櫃涵蓋數、上漲／下跌／持平與總成交量。
- 領先觀察必須附 Evidence ID，不把單日漲幅寫成未來預測。
- 如 provider 回傳失敗或資料日落後，原樣指出，不用其他網站靜默補值。
- 結尾保留研究免責聲明。
