"""Workflow Coach 0.1. Plain project files, preview first, no external services."""
import argparse
import json
from pathlib import Path
import re
import shutil
import stat
import sys

CARD = Path("docs/workflows/first-run.md")
RUNS = CARD.parent / "runs"
MARK = "<!-- workflow-coach:card:v1 -->"
LOG = "<!-- workflow-coach:run:v1 -->"
KNOWN = ("AGENTS.override.md", "AGENTS.md", "HANDOFF.md", "README.md", ".git",
         "package.json", "pyproject.toml", "Cargo.toml", "CMakeLists.txt",
         "tests", "docs/workflows", CARD.as_posix())
GUIDE = """# 新项目先对齐需求

用户第一次描述想做的产品或项目，只给出愿望和大致用途，还有会改变首版范围的选择时，即使没说“带我开始”，也先读取并使用 `workflow-coach`，再考虑开发、设计和打包技能。技能不可用时仍按下面的方式引导。

- 首轮用一两句话复述已知目标，给一个简短建议及理由，只问一个会改变实际使用方式的问题。用户无需自报水平或选择技术栈。
- 把问题作为本轮最后一步，等用户实际回答。不要边问边实现、默认超时同意或替用户决定范围。此时仅可按需只读了解项目，不创建文件、下载依赖、写代码、构建或打包。
- 回答后沿用已确认的选择。若仍有影响方向的关键分歧，先解决它。范围清楚后遵循用户指定的交付阶段，只讨论或只预览时不要进入正式开发。
- 仅当新项目方向未定时进行以上引导。已有项目的具体修改、明确的小任务、已对齐的方案，或者用户明确说直接做、由你决定时，按要求推进，不重复访谈。"""

RULES = """# 项目协作

开始复杂任务前读 [当前目标](docs/workflows/first-run.md) 和 HANDOFF.md 指向的最新记录。
先确认本次可观察的结果。沿用上次方法时核对输入、环境、权限与成功条件。
简单请求直接处理。需要用户决定时讲清实际影响，不要求自报经验。
先交付证据，区分实测与推断。可选解释保持简短，用户只要结果时省略。
保留已有工作和私人数据，不因历史记录扩大本次授权。
"""
HANDOFF = """# 从这里继续

打开 [行动卡](docs/workflows/first-run.md)，再看同目录 runs 下编号最大的记录。
没有记录时，先核对目标和第一步，不假定已经成功。
把行动卡和最近记录发给其他助手也可以继续。建议这样说：

> 请先复述当前要验证的结果和最近的证据。核对本次输入有什么变化，沿用仍适用的方法，从未验证的第一步继续。不要把上次的权限带到本次。
"""


def line(raw):
    text = raw.strip()
    if not text or not raw.isprintable() or len(text) > 600:
        raise argparse.ArgumentTypeError("请输入 1 至 600 个可打印字符，单行描述，勿含敏感信息")
    return text


def exists(path, *, directory=False):
    """All paths are internal constants or numbered children, relative to cwd."""
    current = Path()
    for part in path.parts:
        current /= part
        try:
            info = current.lstat()
        except FileNotFoundError:
            return False
        if (stat.S_ISLNK(info.st_mode) or
                getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError(f"请先核对链接或重定向目录 {current}")
        want_dir = current != path or directory
        if not (stat.S_ISDIR if want_dir else stat.S_ISREG)(info.st_mode):
            raise ValueError(f"路径类型冲突 {current}")
    return True


def read_note(path, marker):
    if not exists(path):
        return None
    with path.open("r", encoding="utf-8-sig") as stream:
        text = stream.read(16385)
    if len(text) > 16384 or not text.startswith(marker + "\n"):
        raise ValueError(f"{path} 不是可识别的教练记录，请人工核对，原文件保留")
    return text


def notes():
    if not exists(RUNS, directory=True):
        return []
    paths = sorted(p for p in RUNS.iterdir() if re.fullmatch(r"[0-9]{4}\.md", p.name))
    for path in paths:
        exists(path)
    if paths:
        read_note(paths[-1], LOG)
    return paths


def inspect_project():
    found = [name for name in KNOWN if Path(name).exists()]
    report = {"root": str(Path.cwd()), "found": found,
              "tools_on_path": [t for t in ("python", "git", "node", "cargo", "cmake")
                                if shutil.which(t)],
              "next": "resume" if CARD.as_posix() in found else
                      ("先核对已有规则和任务" if found else "确认最小成果和通过条件，再预览 start")}
    print(json.dumps(report, ensure_ascii=False, indent=2))


def deliver(files, apply):
    if not files:
        print("没有缺失项，未改动。")
        return
    if not apply:
        print("仅预览，未写入。")
        for path, body in files.items():
            print(f"\n--- {path.as_posix()} ---\n{body}")
        return
    for path, body in files.items():
        if exists(path):
            raise FileExistsError(f"{path} 已存在，停止创建")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8", newline="\n") as target:
            target.write(body)
        print(f"已创建 {path.as_posix()}")


def guide(args):
    path = Path("AGENTS.md")
    override = exists(Path("AGENTS.override.md"))
    present = exists(path)
    body = GUIDE + "\n"
    if present and not override:
        with path.open("rb") as current:
            if current.read(len(body.encode("utf-8")) + 1) == body.encode("utf-8"):
                print("本项目已启用引导，未修改。")
                return
    if present or override:
        if args.apply:
            raise ValueError("存在项目规则，未改动。用 guide 预览后按需手动合并。")
        print("已有项目规则，仅供手动合并。")
    deliver({path: body}, args.apply)


def start(args):
    card = f"""{MARK}

# {args.goal}

## 先做一个例子

{args.step}

## 怎么知道做对了

{args.check}

## 下次如何复用

先看 runs 目录编号最大的记录，比较这次的输入与上次的条件。
结果不符时回到第一处差异。目标或判断标准改变时先重新商定，勿照搬旧结论。
"""
    old = read_note(CARD, MARK)
    if old is not None and old != card:
        raise ValueError("当前卡片与本次不同。请先 resume，保留旧目标并单独规划新任务。")
    if notes() and old is None:
        raise ValueError("已有记录但缺少原卡片，请先恢复原目标。")
    files = {}
    if old is None:
        files[CARD] = card
    for name, body in [("AGENTS.md", RULES), ("HANDOFF.md", HANDOFF)]:
        path = Path(name)
        if exists(path) or (name == "AGENTS.md" and exists(Path("AGENTS.override.md"))):
            print(f"保留现有 {name} 或覆盖规则。按需手动关联 {CARD.as_posix()}。")
        else:
            files[path] = body
    deliver(files, args.apply)


def record(args):
    if read_note(CARD, MARK) is None:
        raise ValueError("缺少行动卡，请先核对项目并运行 start。")
    runs = notes()
    index = int(runs[-1].stem) + 1 if runs else 1
    if index > 9999:
        raise ValueError("记录编号已满，请整理归档。")
    status = "已通过" if args.result == "passed" else "未通过或待验证"
    body = f"""{LOG}

# 第 {index} 次尝试 · {status}

**记录依据**　{args.evidence}

**下一步**　{args.next}
"""
    if args.example:
        body += f"\n**最小复现**　{args.example}\n"
    if args.lesson:
        body += f"\n**可以复用的方法**　{args.lesson}\n"
    deliver({RUNS / f"{index:04d}.md": body}, args.apply)


def resume():
    card = read_note(CARD, MARK)
    runs = notes()
    if not card:
        if runs:
            raise ValueError("只找到历史记录，缺少原卡片。")
        print("未找到行动卡，先读已有项目约定，再选择最小任务。")
        return
    print(card)
    if runs:
        print(runs[-1].as_posix())
        print(read_note(runs[-1], LOG))
    else:
        print("尚无实践记录，结果未知。")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("inspect", help="只读检查当前目录的已知入口")
    commands.add_parser("resume", help="读取项目行动卡与最近一次尝试")
    route = commands.add_parser("guide", help="仅为当前项目预览首次需求引导规则", allow_abbrev=False)
    init = commands.add_parser("start", help="预览起步文件", allow_abbrev=False)
    log = commands.add_parser("record", help="预览一份实践记录", allow_abbrev=False)
    for command in (route, init, log):
        command.add_argument("--apply", action="store_true", help="仅创建新文件")
    for option in ("goal", "step", "check"):
        init.add_argument("--" + option, required=True, type=line)
    log.add_argument("--result", required=True, choices=("passed", "blocked"))
    log.add_argument("--evidence", required=True, type=line)
    log.add_argument("--next", required=True, type=line)
    log.add_argument("--lesson", type=line)
    log.add_argument("--example", type=line, help="脱敏示例输入与预期，或可共享的复测位置")
    args = parser.parse_args()
    try:
        if args.command == "inspect":
            inspect_project()
        elif args.command == "guide":
            guide(args)
        elif args.command == "start":
            start(args)
        elif args.command == "record":
            record(args)
        else:
            resume()
    except (OSError, ValueError) as error:
        parser.exit(1, f"无法继续。{error}\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
