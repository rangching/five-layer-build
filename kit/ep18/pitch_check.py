"""提案檢查：數字有沒有證據、腳本唸不唸得完、權重有沒有抄錯。

python3 pitch_check.py                               檢查提案、腳本、評分表
python3 pitch_check.py --submit                      真的要交件之前（多 2 項）
python3 pitch_check.py docs/video_script_bad.md      只檢查一份腳本

它不會告訴你提案好不好，也不能預測名次。
"""
import csv
import io
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIMIT = 180                 # 影片最長 180 秒
SPEED = 4.5                 # 每秒最多唸幾個字。這是本課的假設，請用碼錶量自己的速度
SEGMENT = re.compile(r"^\[(\d+):(\d\d)-(\d+):(\d\d)\]\s*(.+)$")
FULL = {"hsil_2027": 20}    # 其他賽事的滿分是 100
BLANK = "（待填）"
STAND_IN = ("替身", "FakeModel")                        # 固定規則的替身，不是真的 AI
MODEL_RUNS = ("run_eval.py", "guard.py", "assistant.py")   # 這些指令的成績，要看是誰在回答


def read(root, name):
    path = Path(root) / name
    return path.read_text(encoding="utf-8-sig") if path.is_file() else ""


def words(text):
    """大約要唸幾個字：中文字和數字各算 1，英文單字算 2，標點不算。"""
    return len(re.findall(r"[\u4e00-\u9fff]|\d", text)) + 2 * len(re.findall(r"[A-Za-z]+", text))


def check_script(text):
    """回傳 (錯誤清單, 總秒數, 總字數)。"""
    errors, last, total = [], 0, 0
    parts = [m for m in map(SEGMENT.match, text.splitlines()) if m]
    if not parts:
        return ["沒有找到像 [0:00-0:15] 的時間"], 0, 0
    for m in parts:
        start, end = int(m[1]) * 60 + int(m[2]), int(m[3]) * 60 + int(m[4])
        label, count = m[0][1:m[0].index("]")], words(m[5])
        total += count
        if start != last:
            errors.append(f"{label} 和前一段沒有接上")
        if end <= start:
            errors.append(f"{label} 結束時間不對")
        elif count / (end - start) > SPEED:
            errors.append(f"{label} 要唸 {count} 字，{end - start} 秒最多 {int(SPEED * (end - start))} 字")
        last = end
    if last > LIMIT:
        errors.append(f"總長 {last} 秒，超過 {LIMIT} 秒")
    return errors, last, total


def evidence_ids(root):
    return set(re.findall(r"^## (E-\d\d)", read(root, "docs/evidence.md"), re.M))


def check_numbers(root):
    """提案裡寫了比例或「幾題對幾題」的每一行，都要有證據編號，而且查得到。"""
    known, errors = evidence_ids(root), []
    for number, line in enumerate(read(root, "docs/proposal.md").splitlines(), 1):
        used = set(re.findall(r"E-\d\d", line))
        if re.search(r"\d\s*[％%]|\d+\s*(題|則|格).*\d+\s*(題|則|格)", line) and not used:
            errors.append(f"第 {number} 行有數字，沒有證據編號")
        errors += [f"第 {number} 行的 {e} 不在 evidence.md" for e in sorted(used - known)]
    return errors


def check_card(root):
    errors, total, known = [], {}, evidence_ids(root)
    for row in csv.DictReader(io.StringIO(read(root, "docs/scorecard.csv"))):
        key = (row["comp"], row["stage"])
        total[key] = total.get(key, 0) + float(row["weight"])
        missing = set(re.findall(r"E-\d\d", row["evidence"])) - known
        errors += [f"{row['criterion']} 的 {e} 不在 evidence.md" for e in sorted(missing)]
    errors += [f"{comp} {stage}的權重加起來是 {n:g}" for (comp, stage), n in total.items() if n != FULL.get(comp, 100)]
    return errors if total else ["docs/scorecard.csv 是空的"]


def check_ai_note(root):
    text = read(root, "docs/proposal.md")
    part = text.split("## AI 使用註明", 1)[1].split("\n## ", 1)[0] if "## AI 使用註明" in text else ""
    return [f"少了「{w}」" for w in ("用了什麼軟體", "用在哪裡", "人做了什麼") if w not in part]


def check_blank(root):
    return [f"{n} 還有 {read(root, n).count(BLANK)} 個{BLANK}" for n in ("docs/proposal.md", "docs/evidence.md") if BLANK in read(root, n)]


def check_real(root):
    """虛構的訪談、替身的成績，都不能當成可靠度的證據交出去。"""
    blocks = re.split(r"^## ", read(root, "docs/evidence.md"), flags=re.M)[1:]
    errors = [f"{b[:4]} 是虛構的練習資料，要換成真的" for b in blocks if "虛構" in b]
    for b in blocks:
        if any(w in b for w in STAND_IN):
            errors.append(f"{b[:4]} 是替身跑出來的，接上真的模型要重考")
        elif any(w in b for w in MODEL_RUNS) and not re.search(r"^模型：\S+", b, re.M):
            errors.append(f"{b[:4]} 沒寫是哪個模型回答的")      # 只刪掉「替身」兩個字，過不了關
    for name in ("docs/proposal.md", "docs/video_script.md", "docs/slides.md"):
        if any(w in read(root, name) for w in STAND_IN):
            errors.append(f"{name} 還提到替身，改成重考後的成績或拿掉那段")
    return errors


def show(name, errors, good):
    print(f"{'FAIL' if errors else 'PASS'}　{name}　{'；'.join(errors) if errors else good}")
    return bool(errors)


def main(argv, root=HERE):
    files = [a for a in argv if not a.startswith("--")]
    script = files[0] if files else "docs/video_script.md"
    errors, seconds, count = check_script(read(root, script))
    failed = show("腳本", errors, f"{seconds} 秒、{count} 字，平均每秒 {count / seconds:.1f} 字" if seconds else "")
    if not files:
        failed += show("數字", check_numbers(root), "提案裡的比例都有證據編號")
        failed += show("權重", check_card(root), "每一場的權重加起來都對")
        failed += show("AI 註明", check_ai_note(root), "軟體、範圍、人的工作都寫了")
        if "--submit" in argv:
            failed += show("空白", check_blank(root), "沒有（待填）")
            failed += show("真實", check_real(root), "沒有虛構的資料，也沒有替身的成績")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
