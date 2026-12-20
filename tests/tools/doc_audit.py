#!/usr/bin/env python3
"""文档一致性体检：找出文档里引用但不存在的路径，以及互相矛盾的「当前状态」数字。

为什么需要：审计报告的价值全在「写了的就是真的」。数字过时、引用不存在的脚本，
单看每一行都通顺，只有和仓库实际内容对照才暴露。人工 grep 容易漏，做成脚本可重复。

不做的事（故意）：
- 不检查历史条目（CHANGELOG / TEST_REPORT 各轮记录）。它们是历史，按「只增不改」原则保留。
- 不猜「正确数字应该是多少」——项数从实际测试二进制里读，不写死。

用法：
    python tests/tools/doc_audit.py [--root .]
退出码 0 = 无问题；1 = 发现问题。
"""
import argparse
import os
import re
import subprocess
import sys

DOC_DIR = os.path.join("docs", "AI_AUDIT")
# 只有这些文件是「当前状态」，里面的项数声明必须与实测一致。
# 其余（CHANGELOG / TEST_REPORT / PERFORMANCE_OPTIMIZATION / VERIFICATION_REPORT）
# 是按轮次追加的历史记录，某轮写下「10 套 60 项」在当时是真的，不参与比对——
# 按「历史只增不改」原则保留原文。
HISTORY_FILES = {"CHANGELOG.md", "TEST_REPORT.md"}
CURRENT_STATE_FILES = {"FINAL_ACCEPTANCE.md", "TEST_PLAN.md", "RISK_REGISTER.md",
                       "BUG_AUDIT.md", "README.md"}
# 明确的历史建议：这些是被审计时提出的方案，后来以别的形式落地（旁边已有批注），
# 不算「引用了不存在的文件」。新增条目必须写明理由。
KNOWN_HISTORICAL_REFS = {
    ("ARCHITECTURE_REVIEW.md", "scripts/build.ps1"),   # 建议用 .ps1，实际以 .bat 落地
}


def iter_docs(root):
    d = os.path.join(root, DOC_DIR)
    if not os.path.isdir(d):
        return
    for name in sorted(os.listdir(d)):
        if name.endswith(".md"):
            yield name, os.path.join(d, name)
    readme = os.path.join(root, "README.md")
    if os.path.exists(readme):
        yield "README.md", readme


def check_paths(root):
    """文档里出现的 tests/tools/xxx 与 scripts/xxx，若在仓库中不存在则报告。

    历史文档（CHANGELOG / TEST_REPORT）里的引用属于当时记录，不查——
    它们可能提到后来改名或未采纳的文件，按「历史只增不改」保留原文。
    """
    import glob
    problems = []
    pat = re.compile(r"(?:tests/tools|scripts)/[A-Za-z0-9_.*-]+")
    for name, path in iter_docs(root):
        if name in HISTORY_FILES:
            continue
        with open(path, encoding="utf-8", errors="replace") as f:
            for lineno, line in enumerate(f, 1):
                for m in pat.finditer(line):
                    ref = m.group(0).rstrip(".*-")
                    if not ref or ref.endswith("/"):
                        continue
                    full = os.path.join(root, *ref.split("/"))
                    if os.path.exists(full):
                        continue
                    if "*" in ref or "?" in ref:
                        if glob.glob(full):
                            continue
                        problems.append((name, lineno, f"通配符匹配不到任何文件: {ref}"))
                        continue
                    # 允许通配写法（build-*.bat 之类被正则截断的）
                    parent = os.path.dirname(full) or root
                    stem = os.path.basename(ref)
                    if os.path.isdir(parent) and any(
                            fn.startswith(stem.rstrip("-")) for fn in os.listdir(parent)):
                        continue
                    if (name, ref) in KNOWN_HISTORICAL_REFS:
                        continue
                    problems.append((name, lineno, f"引用了不存在的路径 {ref}"))
    return problems


def count_unit_tests(root):
    """从 build-tests 里实际跑一遍，得到真实项数；拿不到就返回 None（不做猜测）。"""
    base = os.path.join(root, "build-tests")
    if not os.path.isdir(base):
        return None
    newest = {}
    for d in sorted(os.listdir(base)):
        rel = os.path.join(base, d, "release")
        if not os.path.isdir(rel):
            continue
        for f in sorted(os.listdir(rel)):
            if f.endswith(".exe"):
                p = os.path.join(rel, f)
                if f not in newest or os.path.getmtime(p) > os.path.getmtime(newest[f]):
                    newest[f] = p
    if not newest:
        return None
    total = suites = 0
    env = os.environ.copy()
    env["QT_QPA_PLATFORM"] = "offscreen"
    for f, p in sorted(newest.items()):
        out = os.path.join(os.path.dirname(p), "doc-audit-out.txt")
        try:
            subprocess.run([p, "-o", out, "-txt"], capture_output=True, env=env,
                           cwd=os.path.dirname(p), timeout=1200)
            with open(out, encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if line.startswith("Totals:"):
                        suites += 1
                        total += int(line.replace(",", "").split()[1])
                        break
        except Exception:
            continue
        finally:
            try:
                os.remove(out)
            except OSError:
                pass
    return (suites, total) if suites else None


# 也要认「第 23–24 轮」这种区间写法（实测漏判导致误报）。
ROUND_MARK = re.compile(r"第\s*\d+(?:\s*[–\-~,、]\s*\d+)*\s*轮")


def check_counts(root, actual):
    """「当前状态」文件里声明的单元测试项数必须与实测一致。

    难点：同一些文件里既有「当前状态」，也有按轮次追加的历史小节
    （例：FINAL_ACCEPTANCE 的每个子系统都记着当时的项数）。
    判定规则：**所在小节标题带「第 N 轮」的，整节视为历史**，不参与比对；
    小节标题不带轮次的，才当作当前状态来查。
    """
    if not actual:
        return []
    suites, total = actual
    problems = []
    pat = re.compile(r"(\d+)\s*套\s*(\d+)\s*项")
    for name, path in iter_docs(root):
        if name not in CURRENT_STATE_FILES:
            continue
        section_is_history = False
        with open(path, encoding="utf-8", errors="replace") as f:
            for lineno, line in enumerate(f, 1):
                if line.startswith("#"):
                    section_is_history = bool(ROUND_MARK.search(line))
                    continue
                if section_is_history:
                    continue
                # 行内自带轮次标记的，是在描述「当时那一轮」的结果，同样属历史。
                if ROUND_MARK.search(line):
                    continue
                for m in pat.finditer(line):
                    s, t = int(m.group(1)), int(m.group(2))
                    if (s, t) != (suites, total):
                        problems.append((name, lineno,
                                         f"写着 {s} 套 {t} 项，实测 {suites} 套 {total} 项"))
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--actual", default=None,
                    help="外部已测得的「套:项」如 13:92；给了就不再自己跑单测（供 run_all 复用）")
    args = ap.parse_args()
    root = os.path.abspath(args.root)

    if args.actual:
        try:
            a_s, a_t = args.actual.split(":")
            actual = (int(a_s), int(a_t))
            print(f"[调用方提供] 实测单元测试: {actual[0]} 套 {actual[1]} 项")
        except ValueError:
            actual = None
    else:
        actual = count_unit_tests(root)
        if actual:
            print(f"实测单元测试: {actual[0]} 套 {actual[1]} 项")
        else:
            print("实测单元测试: 不可用（无 build-tests/），跳过项数比对")

    problems = check_paths(root) + check_counts(root, actual)
    if not problems:
        print("DOC_AUDIT: 未发现问题")
        return 0
    for name, lineno, msg in problems:
        print(f"FAIL {name}:{lineno}: {msg}")
    print(f"DOC_AUDIT: {len(problems)} 处问题")
    return 1


if __name__ == "__main__":
    sys.exit(main())
