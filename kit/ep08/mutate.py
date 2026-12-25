"""變異測試：故意把 rules.py 改壞，看測試抓不抓得到。

用法： python3 mutate.py weak_tests      （不要加 .py）
       python3 mutate.py test_rules
改壞的版本只存在記憶體裡，不會寫進 rules.py。每一份只改一個地方。
"""
import ast
import copy
import io
import sys
import types
import unittest
from pathlib import Path

SOURCE = Path(__file__).parent / "rules.py"
SWAP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq,
        ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is, ast.And: ast.Or, ast.Or: ast.And}
WORD = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!=", ast.In: "in",
        ast.NotIn: "not in", ast.Is: "is", ast.IsNot: "is not", ast.And: "and", ast.Or: "or"}


def ways_to_break(node):
    """這個節點可以怎麼改壞。每一種傳回 (說明, 動手改的函式)。"""
    if isinstance(node, ast.Compare):                       # 比較符號：< 改成 <=
        for i, op in enumerate(node.ops):
            new = SWAP[type(op)]
            which = f"第 {i + 1} 個 " if len(node.ops) > 1 else ""
            yield f"{ast.unparse(node)}：{which}{WORD[type(op)]} 改成 {WORD[new]}", lambda n, i=i, new=new: n.ops.__setitem__(i, new())
    elif isinstance(node, ast.BoolOp):                      # and 和 or 對調
        new = SWAP[type(node.op)]
        yield f"{WORD[type(node.op)]} 改成 {WORD[new]}", lambda n: setattr(n, "op", new())
    elif isinstance(node, ast.Constant) and type(node.value) is bool:
        yield f"{node.value} 改成 {not node.value}", lambda n: setattr(n, "value", not n.value)
    elif isinstance(node, ast.Constant) and type(node.value) is int:
        yield f"{node.value} 改成 {node.value + 1}", lambda n: setattr(n, "value", n.value + 1)
    elif isinstance(node, ast.Set):                         # 清單少一項
        for i, item in enumerate(node.elts):
            yield f"清單少了 {ast.unparse(item)}", lambda n, i=i: n.elts.pop(i)
    elif isinstance(node, ast.If):                          # 整個判斷失效
        yield f"「if {ast.unparse(node.test)}」永遠不成立", lambda n: setattr(n, "test", ast.Constant(False))
    elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Subscript):
        yield f"刪掉「{ast.unparse(node)}」", lambda n: setattr(n, "targets", [ast.Name("_", ast.Store())])
    elif isinstance(node, ast.Call) and ast.unparse(node.func) == "copy.deepcopy":
        yield "不複製，直接改原本那筆", lambda n: setattr(n, "func", ast.parse("lambda x: x", mode="eval").body)


def make_mutants(source):
    """一次產生一份改壞的程式，傳回 (行號, 說明, 語法樹)。"""
    tree = ast.parse(source)
    for index, node in enumerate(ast.walk(tree)):
        for what, change in ways_to_break(node):
            broken = copy.deepcopy(tree)
            change(list(ast.walk(broken))[index])
            yield node.lineno, what, ast.fix_missing_locations(broken)


def run_tests(rules_code, test_name):
    """把 rules 換成指定的版本，重新載入測試再跑。回傳是否全部通過。"""
    rules = types.ModuleType("rules")
    rules.__file__ = str(SOURCE)
    try:
        exec(rules_code, rules.__dict__)
        sys.modules["rules"] = rules
        sys.modules.pop(test_name, None)
        suite = unittest.defaultTestLoader.loadTestsFromName(test_name)
        return unittest.TextTestRunner(stream=io.StringIO(), failfast=True).run(suite).wasSuccessful()
    finally:
        sys.modules.pop("rules", None)


def line_coverage(source, test_name):
    """行覆蓋率：可執行的行裡，測試跑過百分之幾。"""
    code = compile(source, str(SOURCE), "exec")
    todo, wanted, seen = [code], set(), set()
    while todo:
        c = todo.pop()
        wanted |= {line for _, _, line in c.co_lines() if line}
        todo += [x for x in c.co_consts if isinstance(x, types.CodeType)]

    def watch(frame, event, _):
        if frame.f_code.co_filename != str(SOURCE):
            return None
        seen.add(frame.f_lineno)
        return watch

    sys.settrace(watch)
    try:
        run_tests(code, test_name)
    finally:
        sys.settrace(None)
    return len(seen & wanted) / len(wanted)


def score(source, test_name):
    """回傳 (變異體總數, 存活者清單)。"""
    total, alive = 0, []
    for line, what, tree in make_mutants(source):
        total += 1
        if run_tests(compile(tree, str(SOURCE), "exec"), test_name):
            alive.append((line, what))
    return total, sorted(alive)


def main(test_name):
    source = SOURCE.read_text(encoding="utf-8")
    if not run_tests(compile(source, str(SOURCE), "exec"), test_name):
        print("rules.py 沒改壞之前，測試就沒通過。先修好測試，再來量它。")
        return 1
    print(f"行覆蓋率：{line_coverage(source, test_name):.0%}")
    total, alive = score(source, test_name)
    killed = total - len(alive)
    print(f"變異體 {total} 個：抓到 {killed} 個，存活 {len(alive)} 個")
    print(f"變異分數：{killed / total:.1%}")
    if alive:
        print("存活者（改壞了，測試卻沒發現）：")
        for line, what in alive:
            print(f"  第 {line} 行　{what}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    sys.exit(main(sys.argv[1].removesuffix(".py")))
