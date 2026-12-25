# 介面契約：畫面和伺服器怎麼說話

版本：2（第 10 集改：決定用 X-User 說明「這是誰」）
做畫面的人（T4、T5）和做伺服器的人（T6）都照這份做。
要改的時候，先改這份並通知對方，兩邊同意後才改程式。
欄位的規則見 docs/spec.md，資料的形狀見 schema/report.schema.json。

## 共通約定

資料格式：JSON，文字編碼 UTF-8。
身分：每次請求帶標頭 X-Role，值是 reporter、dispatcher 或 worker。這只是練習，不是登入驗證。
暱稱：回報人另外帶標頭 X-User，值是暱稱。中文要先用網址編碼（encodeURIComponent）。
伺服器決定的欄位：id、status、created_at、updated_at。畫面不可以自己填。
大小：一次最多 1 MB。

## 一、拿清單

GET /api/reports
GET /api/reports?status=new　只拿某一種狀態

成功：200，回傳一個清單，新的在前面，每筆是完整的回報。沒有資料時回傳空清單 []。
回報人只會拿到自己的（reporter 和 X-User 相同）。
每筆多附兩個算出來的欄位，不存進資料庫：overdue 有沒有逾時；next 這個角色現在可以改成哪些狀態。

## 二、新增回報

POST /api/reports
只有回報人可以新增。
送出：title、place、category、severity，四個都要有。evidence 可以不帶，帶的話是一份清單。
回報人是誰，看 X-User。內文裡就算有 reporter 也不採用，身分只從一個地方來。X-User 一樣可以自己填，擋不住冒名，要換成真的登入。

```json
{ "title": "三樓走廊燈不亮", "place": "三樓東側走廊", "category": "light", "severity": 2 }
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
送出：to 必填。改成 assigned 要帶 assignee，改成 done 要帶 evidence。證據的時間由伺服器填。

```json
{ "to": "assigned", "assignee": "水電維修" }
```

```json
{ "to": "done", "evidence": { "type": "note", "value": "已換燈管" } }
```

成功：200，回傳改完之後完整的一筆。

## 失敗的時候

一律回傳同一種形狀。error 是給人看的一句話，fields 是有問題的欄位名稱，沒有就給空清單。

```json
{ "error": "標題要 4 到 60 個字", "fields": ["title"] }
```

400 送來的內容不對，例如標題太短、少了欄位
403 這個角色不能做這件事，例如回報人想結案，或沒有說明角色、暱稱
404 找不到這個編號
409 編號對，但現在的狀態不允許，例如新回報直接結案、沒有處理人就分派、沒有證據就結案
500 伺服器自己出錯，error 裡有追蹤編號，可以拿去查紀錄

失敗時資料完全不變。

## 還沒決定的事

正式使用要用哪一種登入？決定之前，只能在自己的電腦上練習。
