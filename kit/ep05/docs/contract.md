# 介面契約：畫面和伺服器怎麼說話

版本：1
做畫面的人（T4、T5）和做伺服器的人（T6）都照這份做。
要改的時候，先改這份並通知對方，兩邊同意後才改程式。
欄位的規則見 docs/spec.md，資料的形狀見 schema/report.schema.json。

## 共通約定

資料格式：JSON，文字編碼 UTF-8。
身分：每次請求帶標頭 X-Role，值是 reporter、dispatcher 或 worker。這只是練習，不是登入驗證。
伺服器決定的欄位：id、status、created_at、updated_at。畫面不可以自己填。

## 一、拿清單

GET /api/reports
GET /api/reports?status=new　只拿某一種狀態

成功：200，回傳一個清單，每筆是完整的回報。沒有資料時回傳空清單 []。

## 二、新增回報

POST /api/reports
送出：title、place、category、severity、reporter，五個都要有。

```json
{ "title": "三樓走廊燈不亮", "place": "三樓東側走廊", "category": "light", "severity": 2, "reporter": "小安" }
```

成功：201，回傳完整的一筆，狀態是 new。

```json
{
  "id": "R-0006",
  "title": "三樓走廊燈不亮",
  "place": "三樓東側走廊",
  "category": "light",
  "severity": 2,
  "status": "new",
  "reporter": "小安",
  "assignee": null,
  "evidence": [],
  "created_at": "2026-12-26T09:00:00+08:00",
  "updated_at": "2026-12-26T09:00:00+08:00"
}
```

## 三、改狀態

POST /api/reports/R-0006/move
送出：to 必填。assignee、evidence 需要時才帶。

```json
{ "to": "assigned", "assignee": "水電維修" }
```

```json
{ "to": "done", "evidence": { "type": "note", "value": "已換燈管", "at": "2026-12-26T11:00:00+08:00" } }
```

成功：200，回傳改完之後完整的一筆。

## 失敗的時候

一律回傳同一種形狀。error 是給人看的一句話，fields 是有問題的欄位名稱，沒有就給空清單。

```json
{ "error": "標題要 4 到 60 個字", "fields": ["title"] }
```

400 送來的內容不對，例如標題太短、少了欄位
403 這個角色不能做這件事，例如回報人想結案
404 找不到這個編號
409 編號對，但現在的狀態不允許，例如新回報直接結案、沒有處理人就分派、沒有證據就結案

失敗時資料完全不變。

## 還沒決定的事

伺服器怎麼知道「這是誰」，才能讓回報人只看到自己的？等第 10 集決定。
