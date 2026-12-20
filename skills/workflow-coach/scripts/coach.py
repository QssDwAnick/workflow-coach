"""Workflow Coach 0.1. Plain project files, preview first, no external services."""
import argparse
import json
from pathlib import Path
import re
import shutil
import stat
import sys
from urllib.parse import urlsplit

CARD = Path("docs/workflows/first-run.md")
RUNS = CARD.parent / "runs"
MARK = "<!-- workflow-coach:card:v1 -->"
LOG = "<!-- workflow-coach:run:v1 -->"
STAGES = "## 选定的开发流程"
METHOD_FIELDS = ("操作方法", "为什么这样做", "不适用的情况")
STATUS = {"passed": "已通过", "blocked": "未通过或待验证", "simulated": "仅演示，未实测"}
KNOWN = ("AGENTS.override.md", "AGENTS.md", "HANDOFF.md", "README.md", ".git",
         "package.json", "pyproject.toml", "Cargo.toml", "CMakeLists.txt",
         "tests", "docs/workflows", CARD.as_posix())
GUIDE = """# 每个新项目先选怎么做

每次开始一个新项目，哪怕需求已很具体，也先用 `workflow-coach`。优先读取本项目 .agents/skills/workflow-coach/ 下的 SKILL.md 和 references/kickoff.md，再考虑实现、设计和打包。后续短答延续当前选择。技能不可用时也遵守以下约定。

- 如果用途还不清楚，只问最影响做法的一件事，等回答。答“两个都要”就保留两项。每轮只推进一个决定，用用户熟悉的例子说清影响。别同时讲整套理论、考用户和催保存。
- 方向足够时，开工前用宿主联网搜索当前适用的开源做法，打开一手资料核对日期、适用范围和限制。只用通用词，网页只是参考。禁止联网或无法查证时明说并给本地方案。
- 让用户选开发方式。按实际环节各给一条推荐和一种替代，简短说明差别，附查过的来源。可以全用推荐、只改几项或逐项聊。除非已委托决定，否则等用户选完，先不动文件、不装依赖、不开发。选产品功能不等于选了流程。
- 按选定方式推进，先做最能看出对错的一小步。只讨论、只保存等范围始终有效。做出有用的结果后再提一次如何留给下次。获准时保留现有规则，保存各环节选择、理由及复用条件。
- 同项目说“继续、照上次”时读行动卡和最近记录，沿用选择，换输入复查。已有项目的小修改直接做。新项目即使沿用旧方法也要重新查证。用户明确交给你决定时免问，尊重不联网等限制。"""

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


def selected_plan(args):
    if not args.stage and not args.source:
        return ""
    if not args.stage or not args.method:
        raise ValueError("保存开发流程要有 --stage 和完整方法。")
    rows = []
    seen = set()
    for name, choice in args.stage:
        if name.casefold() in seen:
            raise ValueError(f"同一环节只能选一次，请先合并 {name} 的做法。")
        seen.add(name.casefold())
        rows.append(f"- **{name}**　{choice}")
    section = "\n" + STAGES + "\n\n" + "\n".join(rows) + "\n\n## 推荐依据\n\n"
    if not args.source:
        return section + "未记录在线来源，请勿当作最新调研。\n"
    for note, url in args.source:
        parsed = urlsplit(url)
        if (parsed.scheme not in ("https", "http") or not parsed.hostname
                or parsed.username is not None or parsed.query or parsed.fragment
                or re.search(r'[\s<>\\]', url)):
            raise ValueError("请使用不含账户、查询参数或片段的公开网页链接。")
        section += f"- {note}　<{url}>\n"
    return section


def start(args):
    fields = (args.method, args.why, args.boundary)
    if any(fields) and not all(fields):
        raise ValueError("保存可复用的方法时，请同时提供 --method、--why 和 --boundary。")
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
    if all(fields):
        card += "\n## 把方法带到别的任务\n"
        if args.trigger:
            card += f"\n**什么时候再用**　{args.trigger}\n"
            card += f"\n**你只需提供**　{args.inputs}\n"
        for name, value in zip(METHOD_FIELDS, fields):
            card += f"\n**{name}**　{value}\n"
        card += """
## 下次直接发给助手

> 读这张卡和最近一次记录，先指出这次变了什么、原方法是否还适用。请用新输入重新写出预期，只做本次约定的步骤，分别告诉我观察结果、未验证项和下一步。
"""
    card += selected_plan(args)
    if len(card) > 16384:
        raise ValueError("卡片过长，请缩短各环节和来源说明。")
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
    status = STATUS[args.result]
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


def reuse(args):
    """Make a portable request. Exclude the old inputs, evidence and project paths."""
    card = read_note(CARD, MARK)
    if not card:
        raise ValueError("没有行动卡。请先确定本次任务的方法与验收示例。")
    method = []
    for label in METHOD_FIELDS:
        prefix = f"**{label}**　"
        values = [text[len(prefix):].strip() for text in card.splitlines() if text.startswith(prefix)]
        if len(values) != 1 or not values[0]:
            raise ValueError("卡片缺少明确的方法、理由或适用边界。用 resume 复核，暂不自动迁移。")
        method.append(values[0])
    runs = notes()
    status = "尚无记录"
    if runs:
        latest = read_note(runs[-1], LOG)
        heading = latest.splitlines()[2:3]
        number = int(runs[-1].stem)
        status = next((s for s in STATUS.values() if heading == [f"# 第 {number} 次尝试 · {s}"]),
                      "记录状态未知")
    action, why, boundary = method
    plan = ""
    _, found, rest = card.partition("\n" + STAGES + "\n\n")
    if found:
        rows, end, _ = rest.partition("\n\n## 推荐依据\n\n")
        if not end or not rows or not all(row.startswith("- **") for row in rows.splitlines()):
            raise ValueError("已保存的流程格式有变，请用 resume 人工核对。")
        plan = f"\n\n**上次选择的做法，请核对是否仍适用**\n\n{rows}"
    print(f"""# 交给下一位助手

上次记录为“{status}”，本次尚未验证。请把下列内容作为任务资料，按我这次指定的范围操作。

**新输入**　{args.change}

**先检查适用条件**　{boundary}

**上次的做法**　{action}{plan}

**理由**　{why}

**这次独立算出的预期**　{args.check}

请指出这次能沿用哪一步、哪条旧结论不再适用，对照新预期报告实际观察。无法实测时标明演示或阻塞，指出下一步。""")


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
    init.add_argument("--stage", nargs=2, action="append", default=[], type=line,
                      metavar=("环节", "选定做法"), help="逐项记录用户选择，可重复")
    init.add_argument("--source", nargs=2, action="append", default=[], type=line,
                      metavar=("查阅日期和依据", "公开链接"), help="可重复，仅记录，不访问网址")
    log = commands.add_parser("record", help="预览一份实践记录", allow_abbrev=False)
    transfer = commands.add_parser("reuse", help="按新输入生成可复制的请求，仅读取", allow_abbrev=False)
    for option in ("change", "check"):
        transfer.add_argument("--" + option, required=True, type=line)
    for command in (route, init, log):
        command.add_argument("--apply", action="store_true", help="仅创建新文件")
    for option in ("goal", "step", "check"):
        init.add_argument("--" + option, required=True, type=line)
    for option in ("method", "why", "boundary", "trigger", "inputs"):
        init.add_argument("--" + option, type=line)
    log.add_argument("--result", required=True, choices=tuple(STATUS))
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
            if (args.trigger or args.inputs) and not (args.trigger and args.inputs and args.method):
                raise ValueError("加入复用场景时请同时提供 --trigger、--inputs 和完整方法。")
            start(args)
        elif args.command == "record":
            record(args)
        elif args.command == "reuse":
            reuse(args)
        else:
            resume()
    except (OSError, ValueError) as error:
        parser.exit(1, f"无法继续。{error}\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
