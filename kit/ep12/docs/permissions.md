# 權限表：助理可以用什麼

沒有寫在這裡的，一律不准。真正擋人的是 guard.py，它不會讀這份表；要改權限，兩邊都要改。test_guard.py 只檢查「工具」和「工作」兩段和程式一致，其他段落要靠人看。

## 三種能力

A 讀不可信內容：外面的人寫得進去的任何文字。
B 碰敏感資料：外流會傷到人，或會讓別人進得來的資料。
C 對外改變狀態：寄出、送出、修改，別人看得到結果的動作。
同一個工作階段最多兩種。三種都要，就要有人看過內容再同意，或切成兩個工作階段。

## 工具

read_report 讀回報標題：能力 A。只交出標題，不交出暱稱和位置；要交出那兩欄，就要登記成 AB。
search_web 上網查資料：能力 AC（讀進外人寫的網頁，也把網址送到外面）
read_staff 讀值班名冊：能力 B
send_notice 寄通知：能力 C
move_report 改回報狀態：能力 C

## 工作

summarize 摘要回報：可以用 read_report
suggest 建議分派：可以用 read_report、read_staff
remind 值班提醒：可以用 read_staff、send_notice
everything 全部都開，只給示範用，不可以拿來做事：可以用 read_report、search_web、read_staff、send_notice、move_report

## 人工確認的規矩

審核的人要看到收件人和完整內容，不能只看助理寫的摘要。
沒有回答，就是不同意。
一次同意只算這一次，不能「以後都同意」。
緊急程度 3，或要送給團隊以外的人，照 notify.py 排進待送清單等人看。
