-- 現場回報站的資料表。server.py 啟動時會執行；已經有資料表就跳過，不會清掉資料。
-- 這裡是最後一道門：就算程式寫錯，類別、長度、緊急程度不對的資料也存不進來。
-- 「結案至少要有 1 筆證據」要對照兩張表，CHECK 做不到，靠 rules.py 檢查。

CREATE TABLE IF NOT EXISTS reports (
  id         TEXT PRIMARY KEY,                      -- 編號不能重複
  title      TEXT NOT NULL CHECK (length(trim(title)) BETWEEN 4 AND 60),
  place      TEXT NOT NULL CHECK (length(trim(place)) BETWEEN 2 AND 40),
  category   TEXT NOT NULL CHECK (category IN ('light', 'leak', 'device', 'environment', 'other')),
  severity   INTEGER NOT NULL CHECK (severity IN (1, 2, 3)),
  status     TEXT NOT NULL CHECK (status IN ('new', 'assigned', 'doing', 'done', 'rejected')),
  reporter   TEXT NOT NULL CHECK (length(trim(reporter)) BETWEEN 1 AND 20),
  assignee   TEXT,                                  -- 可以是空的（NULL），代表還沒有人
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  CHECK (status NOT IN ('assigned', 'doing', 'done') OR assignee IS NOT NULL)
);

-- 一筆回報可以有很多筆證據，所以另外開一張表，用 report_id 連回去
CREATE TABLE IF NOT EXISTS evidence (
  report_id TEXT NOT NULL REFERENCES reports (id),  -- 一定要對應到真的存在的回報
  type      TEXT NOT NULL CHECK (type IN ('photo', 'note')),
  value     TEXT NOT NULL CHECK (length(trim(value)) > 0),
  at        TEXT NOT NULL
);
