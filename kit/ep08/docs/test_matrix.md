# 測試矩陣

每一條驗收條件，靠什麼證明？一條寫一段。寫「還沒有」也可以，那就是現在的缺口。

## 已經有測試

AC-01 標題太短要擋下
證據：test_text_length_boundaries（3、4、60、61 個字各試一次）
還沒證明：畫面有沒有指出是哪一欄（第 10 集）

AC-04 沒有處理人不能分派
證據：test_no_assignee_no_dispatch

AC-05 沒有證據不能結案，並說明原因
證據：test_no_evidence_no_closing

AC-06 7 條以外一律拒絕，資料不變
證據：test_7_allowed_moves_pass、test_13_other_moves_are_refused、test_original_is_never_touched

AC-07 緊急程度 3 超過 4 小時算逾時
證據：test_boundary_of_each_severity（剛好 4 小時、多 1 秒各試一次）
還沒證明：畫面有沒有標示出來（第 10 集）

## 還沒有測試

AC-02 送出後出現在清單最上面：第 4 集只有人工看過一次（acceptance_v0.2.md）；要有畫面和伺服器才能寫測試（第 10 集）
AC-03 重新整理資料還在：第 4 集只有人工看過一次；要有資料庫才能寫測試（第 10 集）
AC-08 看不到別人的回報：第 4 集驗收不通過；rules.py 不處理權限（第 10 集）

## 測試強度

量測日期：
行覆蓋率：
變異體總數：
變異分數：
存活者與處理方式：
