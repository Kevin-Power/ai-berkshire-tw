---
name: tw-stock-research
description: 使用股文觀指對台股個股執行 evidence-first 研究，整合官方日行情、注意股、處置股、當沖資格、Technical Agent、Risk Agent 與 Judge。當使用者要求研究台股代號、檢查個股風險或需要 research/watch/pass/gray_area 結論時使用。
---

# 台股個股研究

`$ARGUMENTS` 應包含四位數台股代號。若沒有代號，只詢問一次。

## 執行

1. 執行日期命令，確認資料截止日。
2. 呼叫部署 API：

   ```bash
   curl -sS -X POST "$GWI_BASE_URL/api/v1/research/$ARGUMENTS"
   ```

3. 需要單獨驗證官方風險狀態時，依市場呼叫：

   ```bash
   curl -sS "$GWI_BASE_URL/api/v1/risk/TWSE/$ARGUMENTS"
   ```

## 解讀

- `research` 只表示可進入下一層研究，不是買進訊號。
- `watch` 表示有風險或流動性警示。
- `pass` 表示處置股、零成交量等硬性否決。
- `gray_area` 表示關鍵欄位不足。
- 同時呈現 Technical 與 Risk findings、Judge rationale、Evidence IDs、rule version、confidence 與 data gaps。
- 不得移除反對證據或把單日價格方向稱為趨勢。
