"""備份和還原 station.db。

python3 backup.py make                                做一份備份，放進 backup 資料夾
python3 backup.py check  backup/station-….db         試著還原到暫存的地方，看讀不讀得回來
python3 backup.py restore backup/station-….db        真的還原。先把伺服器停掉（Ctrl+C）
"""
import sqlite3
import sys
import tempfile
from contextlib import closing
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB = HERE / "station.db"
FOLDER = HERE / "backup"
TABLES = ("reports", "evidence")     # 回報、證據。少一張，就不是完整的備份


def copy_db(source, target):
    """用 SQLite 自己的備份功能複製。伺服器正在寫資料時，也不會抄到一半的內容。"""
    if not Path(source).is_file():
        raise FileNotFoundError(f"找不到 {source}")
    with closing(sqlite3.connect(source)) as old, closing(sqlite3.connect(target)) as new:
        old.backup(new)


def count_rows(path):
    """每張表有幾筆。檔案壞掉會丟出 sqlite3.DatabaseError。"""
    with closing(sqlite3.connect(path)) as db:
        state = db.execute("PRAGMA integrity_check").fetchone()[0]
        if state != "ok":
            raise sqlite3.DatabaseError(state)
        names = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        return {n: db.execute(f'SELECT COUNT(*) FROM "{n}"').fetchone()[0] for n in names}


def make(db=DB, folder=FOLDER, stamp=None):
    stamp = stamp or datetime.now().strftime("%Y%m%d-%H%M%S")
    folder.mkdir(exist_ok=True)
    target = folder / f"station-{stamp}.db"
    copy_db(db, target)
    return target


def check(file):
    """還原到暫存資料夾，確認表都在，再數一次。回傳每張表的筆數。"""
    with tempfile.TemporaryDirectory() as temp:
        trial = Path(temp) / "trial.db"
        copy_db(file, trial)
        rows = count_rows(trial)
    lost = [name for name in TABLES if name not in rows]
    if lost:
        raise sqlite3.DatabaseError(f"裡面少了 {'、'.join(lost)} 表，不是完整的回報站備份")
    return rows


def restore(file, db=DB, folder=FOLDER, stamp=None):
    """先確認備份是好的，再把現在的資料另存一份，最後才覆蓋。"""
    check(file)
    stamp = stamp or datetime.now().strftime("%Y%m%d-%H%M%S")
    kept = None
    if db.is_file():
        folder.mkdir(exist_ok=True)
        kept = folder / f"before-restore-{stamp}.db"
        kept.write_bytes(db.read_bytes())     # 現在這份可能已經壞了，所以照原樣留下，不用 SQLite 開
    fresh = db.with_name("restoring.db")
    fresh.unlink(missing_ok=True)
    copy_db(file, fresh)
    fresh.replace(db)
    return kept


def show(rows):
    return "、".join(f"{name} {n} 筆" for name, n in rows.items())


def main(words):
    try:
        if words == ["make"]:
            file = make()
            print(f"備份好了：backup/{file.name}　{show(check(file))}")
        elif len(words) == 2 and words[0] == "check":
            print(f"讀得回來：{show(check(words[1]))}")
        elif len(words) == 2 and words[0] == "restore":
            kept = restore(words[1])
            print(f"還原好了：{show(count_rows(DB))}")
            if kept:
                print(f"還原前的資料留在 backup/{kept.name}")
        else:
            print(__doc__)
            return 1
    except (OSError, sqlite3.Error) as error:
        print(f"沒有成功，station.db 沒有改變：{error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
