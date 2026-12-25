# 詞彙圖：現場回報站

寫規格、寫程式、跟 AI 說話，都用這份文件裡的詞。一件事只有一個名字。

## 物件（系統裡有什麼）

回報 report：某個人在某個地方看到的一個問題。不是聊天訊息。
回報人 reporter：提出回報的人，只記暱稱，不收電話與地址。
處理人 assignee：目前負責這筆回報的人，同一時間只有一位。
分派人 dispatcher：決定誰去處理、或決定不受理的人。
證據 evidence：照片 photo 或文字紀錄 note，附上時間。不是「我修好了」這句話。

## 關係（彼此怎麼連）

一筆回報，由 1 位回報人提出。
一筆回報，有 0 或 1 位處理人。已分派、處理中、已結案時，一定要有。
一筆回報，有 0 到多筆證據。已結案時，至少要有 1 筆。

## 固定選項

類別 category：light 照明、leak 漏水、device 設備、environment 環境、other 其他
緊急程度 severity：1 可以等、2 當天要處理、3 有立即危險

## 狀態 status

new 新回報、assigned 已分派、doing 處理中、done 已結案、rejected 不受理

只允許這 7 種改變，其他一律拒絕：

1. new → assigned　分派人，指定了處理人
2. new → rejected　分派人，不屬於這裡管的事
3. assigned → doing　處理人，開始動手
4. assigned → new　分派人，退回重新決定
5. doing → done　處理人，附上至少一筆證據
6. doing → assigned　處理人，換人做
7. done → doing　分派人，發現沒修好，重開

## 還沒決定的事

同一個問題被兩個人回報，要合併嗎？這一版先不處理。
