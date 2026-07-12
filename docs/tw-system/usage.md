# 股文觀指使用方式

## 本機啟動

```powershell
python -m pip install -e ".[dev]"
$env:GWI_DATABASE_URL = "sqlite:///./local/guwenguanzhi.db"
$env:GWI_DATA_PROVIDER = "demo"
gwi init-db
uvicorn guwenguanzhi.api.app:app --reload
```

開啟 `http://127.0.0.1:8000/`。將 provider 改為 `official` 才會查詢 TWSE 與 TPEx；
測試與畫面展示預設使用固定 demo 資料。

## 主要 API

| 功能 | Method | Endpoint |
|---|---|---|
| 健康檢查 | GET | `/health` |
| 資料庫 readiness | GET | `/ready` |
| 產生市場摘要 | POST | `/api/v1/market/brief` |
| 最新市場摘要 | GET | `/api/v1/market/brief/latest` |
| 個股研究 | POST | `/api/v1/research/{symbol}` |
| 官方風險狀態 | GET | `/api/v1/risk/{market}/{symbol}` |
| 盤後交易檢討 | POST | `/api/v1/reviews/trade` |
| Thesis 清單 | GET | `/api/v1/theses` |
| 建立 Thesis | POST | `/api/v1/theses` |
| 新增 Thesis 事件 | POST | `/api/v1/theses/{thesis_id}/events` |

Thesis 寫入操作使用 `X-Admin-Key`，值來自 `GWI_ADMIN_API_KEY`。不要把密鑰放在 URL、
瀏覽器前端、研究報告或 Git。

## 決策語義

- `research`：通過目前資料檢查，可進入下一層研究；不是買進訊號。
- `watch`：有注意股或流動性風險，只列觀察。
- `pass`：處置股、零成交量等硬性否決。
- `gray_area`：關鍵欄位不足，不能判斷。

每個結果都包含資料日期、來源、Evidence IDs、規則版本、信心與資料缺口。
