---
name: tw-thesis-track
description: 管理股文觀指台股投資論點與 Thesis Drift，建立論點、讀取追蹤紀錄、加入有來源與時間的事件，並將重大改變標記為 changed 或 invalidated。當使用者要求追蹤長期投資邏輯、月營收或財報事件是否改變原論點時使用。
---

## Codex adapter note

This skill is generated from `skills/tw-thesis-track.md` so Claude Code and Codex users share one canonical workflow.

- Treat `$ARGUMENTS` as the user's request in the current Codex thread.
- When the source mentions Claude-only surfaces such as Task, Agent, WebSearch, Bash, Read, or Write, use the closest Codex capability available in this session: subagents when available, web search when needed, shell commands for local tools, and normal file edits for workspace files.
- Use shared project tools from `tools/` in this repository. Prefer running commands from the repository root with paths like `python3 tools/financial_rigor.py ...`; if the current thread starts outside the repo, locate the actual checkout path first instead of assuming a fixed home-directory path.
- Before starting research, run the `date` command to confirm today's date; treat it as the baseline for "latest" data and state the data cutoff date in the report header. Never assume the current date from training data.
- Preserve the research quality rules from `AGENTS.md`: cross-check financial data, use exact arithmetic tools for valuation/math, and clearly label uncertainty and source gaps.

# 台股 Thesis Tracker

讀取操作不需要管理密鑰；建立論點或新增事件需要使用者已配置的 `GWI_ADMIN_API_KEY`。不得要求使用者把密鑰貼進報告或 commit。

## 讀取

```bash
curl -sS "$GWI_BASE_URL/api/v1/theses"
curl -sS "$GWI_BASE_URL/api/v1/theses/{thesis_id}"
```

## 建立與更新

經使用者明確要求寫入後，使用 `X-Admin-Key` header：

```bash
curl -sS -X POST "$GWI_BASE_URL/api/v1/theses" \
  -H "Content-Type: application/json" \
  -H "X-Admin-Key: $GWI_ADMIN_API_KEY" \
  --data-binary @thesis.json
```

事件 payload 必須包含：`event_type`、`summary`、`source_url`、timezone-aware `observed_at` 與 `material`。

## 判定規則

- 一般事件保留 active 狀態。
- `material=true` 的事件更新為 changed。
- `event_type=invalidation` 且 `material=true` 更新為 invalidated。
- 不用新聞措辭變化冒充事實變化；必須保留來源與 Evidence ID。
