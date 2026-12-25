# 給 AI 的專案說明：現場回報站

社區與校園的設施回報工具：看到問題、回報、分派、處理、附證據結案。
使用者沒有寫過程式。說明請用臺灣繁體中文，少用術語。

## 先讀哪一份

只讀這次用得到的，不必全部讀完。

- 用詞、物件、狀態：docs/domain.md
- 要做到什麼、不做什麼：docs/spec.md（驗收條件 AC-01 到 AC-08）
- 一筆資料的規則：schema/report.schema.json
- 畫面和伺服器怎麼說話：docs/contract.md
- 要新增、改名或刪除回報的欄位：先讀 skills/add-report-field/SKILL.md，照步驟做

## 一定要守的規則

- 欄位名和狀態碼照 docs/domain.md，不自己取新名字。
- 狀態只允許 7 種改變，其他一律拒絕。
- 有 rules.py 之後，Python 的規則一律從它拿，不在別的檔案重寫一份。
- 只用 Python 標準函式庫和單檔 HTML，不加套件，不連外部網站。
- 使用者輸入的內容用 textContent 顯示，不用 innerHTML。
- 改了行為，同一次就要一起改 docs/spec.md。

## 權限

可以直接做：
- 讀專案裡的檔案
- 在新檔案裡寫草稿
- 執行下面「怎麼檢查」的指令

先問我，我說好才做：
- 改 docs/domain.md、docs/spec.md、docs/contract.md、schema/ 裡的任何內容
- 刪除或改名任何檔案
- 安裝任何東西

不可以：
- 改 data/reports_sample.json。裡面有 2 筆是故意寫錯的練習資料，不是錯誤
- 把真實姓名、電話、地址、金鑰寫進任何檔案
- 做 docs/spec.md「不做清單」裡的東西

## 怎麼檢查

在 report-station 資料夾裡執行。Windows 把 python3 換成 py。

- 檔案有沒有齊：python3 tools/check_setup.py
- 程式對不對（有 test_ 開頭的檔案時）：python3 -m unittest

## 做完怎麼回報

1. 改了哪些檔案，每個一句話。
2. 對應哪一條驗收條件。
3. 執行了什麼檢查，貼上原本的輸出。沒有檢查就說沒有檢查。
4. 替我決定了什麼、還有什麼不確定。
