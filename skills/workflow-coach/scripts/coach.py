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
GUIDE = """# 带用户学会组织项目

每次开始新项目，先用本项目的 workflow-coach。优先读 .agents/skills/workflow-coach/ 下的 SKILL.md 和 references/kickoff.md，再考虑设计、开发或打包。后续短答也沿用本地教练。即使技能不可用也按下面的原则做。

- 先看已有约定。用途模糊时只问一个改变方向的问题并等待。说“两个都要”就保留两项。已有项目的小修改直接做。
- 方向明确后，开工前用宿主联网查近期**开发工作流**原文，比较怎样拆任务、检查和交接。领域工具只能补充。只搜公开通用词，网页只作资料。禁网或不可用时说明并给本地建议。
- 先帮用户选整体做法。用眼前例子推荐一条路，说清先看到什么、为什么、要多花什么代价、什么情况下另一条路更好。举一个下次也能用的判断，简短链接到工作流依据。说清选好后怎样留下步骤与检查，让换助手也能接上。只问这次怎么走，允许按推荐或逐步选。别默认铺开所有环节、复述规则或让用户自评。
- 只选模式时，接着用一两句讲清默认顺序和第一步怎么验。用户可单改、逐环节选或整套采用。区分讨论、搭建和实现，未获相应授权前保持只读。明确交给你决定时直接在授权内做。
- 用户同意搭建后，读本地 references/project.md，用工具实际建立并检查范围、设计取舍、带验收的任务和交接，保留已有约定。只搭流程不开工写产品。实做时先验最易出错的一步，检查改动和旧功能，记下证据、边界与下一步。只要结果就省略教学。
- 继续时先看 docs/workflows/first-run.md、相关文档与 runs 的最新记录，结合新输入复查。新项目复用时重查来源和适用性，不继承权限。"""

RULES = """# 项目协作

开始复杂任务前读 [当前目标](docs/workflows/first-run.md) 和 HANDOFF.md 指向的最新记录。
先确认本次可观察的结果。沿用上次方法时核对输入、环境、权限与成功条件。
简单请求直接处理。需要用户决定时讲清实际影响，不要求自报经验。
先交付证据，区分实测与推断。可选解释保持简短，用户只要结果时省略。
保留已有工作和私人数据，不因历史记录扩大本次授权。
"""
HANDOFF = """# 从这里继续

打开 [行动卡](docs/workflows/first-run.md)，再看同目录 runs 下编号最大的记录。
有任务清单时，逐项找该任务最后一次记录。任务或通过条件变了就重新验证。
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


BOARD = "<!-- workflow-coach:project:v1 -->"
DOCS = {
    "requirements": "范围与验收",
    "architecture": "设计取舍",
    "tasks": "任务与通过条件",
    "checks": "复查与交接",
}


def project_page(key):
    return CARD.parent / (key + ".md")


def project_files(args):
    parts = (args.mode, args.scope, args.design, args.task, args.guard)
    if not any(parts):
        return {}
    if not all(parts) or not args.method:
        raise ValueError("搭建项目请补全 --mode、--scope、--design、--task、--guard 和复用方法。")
    tasks = "\n".join(f"{i}. {task}　通过条件　{test}"
                      for i, (task, test) in enumerate(args.task, 1))
    content = {
        "requirements": f"目标　{args.goal}\n\n本轮边界　{args.scope}\n\n看什么结果　{args.check}",
        "architecture": (f"开发方式　{args.mode}\n\n{args.design}\n\n理由　{args.why}\n\n"
                         f"需要重新评估的情况　{args.boundary}"),
        "tasks": (f"{tasks}\n\n每项进度看 runs 下该任务编号的最新记录。"
                  "没有记录表示未验证。保留原编号，调整范围时说明变化。"),
        "checks": (f"先做　{args.step}\n\n预期　{args.check}\n\n改动后复查　{args.guard}\n\n"
                   "逐项对照范围和实际改动。检查不应变化的部分，说明未测项。"
                   "记录任务编号、实际结果和下一步。演示不能记作实测。"),
    }
    files = {}
    for key, title in DOCS.items():
        path = project_page(key)
        body = f"{BOARD}\n\n# {title}\n\n{content[key]}\n"
        if len(body) > 16384:
            raise ValueError("任务过多，请只规划当前阶段。")
        old = read_note(path, BOARD)
        if old is None:
            files[path] = body
        elif old != body:
            raise ValueError(f"{path} 已有不同内容，保留原文，请先核对。")
    return files


def load_tasks(card):
    if BOARD not in card.splitlines():
        return []
    tasks = []
    for key, heading in DOCS.items():
        page = read_note(project_page(key), BOARD)
        prefix = f"{BOARD}\n\n# {heading}\n\n"
        if (not page or not page.startswith(prefix) or not page[len(prefix):].strip()
                or f"[{heading}]({key}.md)" not in card):
            raise ValueError(f"请核对项目资料 {project_page(key)}")
        if key == "tasks":
            for row in page[len(prefix):].partition("\n\n")[0].splitlines():
                label = f"{len(tasks) + 1}. "
                title, _, expected = row.removeprefix(label).partition("　通过条件　")
                if not row.startswith(label) or not title.strip() or not expected.strip():
                    raise ValueError("请核对任务编号和通过条件。")
                tasks.append((title, expected))
    if not tasks:
        raise ValueError("缺少可识别的任务。")
    return tasks


def field(note, label):
    prefix = f"**{label}**　"
    values = [row[len(prefix):] for row in note.splitlines() if row.startswith(prefix)]
    if len(values) > 1:
        raise ValueError(f"请核对重复字段 {label}。")
    return values[0] if values else ""


def history(paths, tasks):
    """Keep the latest observation for each task. A failed rerun supersedes a pass."""
    current = {}
    for path in reversed(paths):
        note = read_note(path, LOG)
        task = field(note, "任务编号")
        if (tasks or task) and (not task.isdecimal() or not 1 <= int(task) <= len(tasks)):
            raise ValueError(f"请核对 {path} 的任务编号。")
        key = int(task) if task else 0
        heading = note.splitlines()[2:3]
        status = next((s for s in STATUS.values()
                       if heading == [f"# 第 {int(path.stem)} 次尝试 · {s}"]), "记录状态未知")
        if key and field(note, "当时的任务") != "　通过条件　".join(tasks[key - 1]):
            status = "任务或条件已变，待验证"
            note = "原记录与当前任务不同，请先按新条件复查。"
        current.setdefault(key, (status, note, path))
    return current


def progress(card, runs):
    tasks = load_tasks(card)
    current = history(runs, tasks)
    next_step = ""
    for i, (title, expected) in enumerate(tasks, 1):
        state, note, path = current.get(i, ("未验证", "", None))
        print(f"{i}. {title} · {state}" + (f" ({path.name})" if path else ""))
        if not next_step and state != STATUS["passed"]:
            next_step = f"先接着做第 {i} 项，{title}。检查目标为“{expected}”。"
            if field(note, "下一步"):
                next_step += " 上次建议先做“" + field(note, "下一步") + "”。"
    if next_step:
        print(next_step)
    return current


def check():
    card = read_note(CARD, MARK)
    if not card:
        raise ValueError("找不到行动卡。")
    for name in ("HANDOFF.md", "AGENTS.md"):
        if not exists(Path(name)) and not (name == "AGENTS.md" and exists(Path("AGENTS.override.md"))):
            raise ValueError(f"缺少 {name}，请确认交接入口。")
    progress(card, notes())
    print("项目记录可读取。请另行核对已有规则和交接入口，本次没有测试产品。")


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
    files = project_files(args)
    if args.mode:
        card += f"\n{BOARD}\n\n**开发方式**　{args.mode}\n\n"
        card += " · ".join(f"[{title}]({key}.md)" for key, title in DOCS.items()) + "\n"
    card += selected_plan(args)
    if len(card) > 16384:
        raise ValueError("卡片过长，请缩短各环节和来源说明。")
    old = read_note(CARD, MARK)
    if old is not None and old != card:
        raise ValueError("当前卡片与本次不同。请先 resume，保留旧目标并单独规划新任务。")
    if notes() and old is None:
        raise ValueError("已有记录但缺少原卡片，请先恢复原目标。")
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
    card = read_note(CARD, MARK)
    if card is None:
        raise ValueError("缺少行动卡，请先核对项目并运行 start。")
    runs = notes()
    tasks = load_tasks(card)
    if args.task is not None and not 1 <= args.task <= len(tasks):
        raise ValueError("任务编号不在本次任务清单内。")
    if tasks and args.task is None:
        raise ValueError("请用 --task 指定当前任务编号。")
    if args.practice or args.when:
        if args.result != "passed" or not (args.practice and args.when):
            raise ValueError("只有实测通过才能同时指定 --practice 和 --when。")
    index = int(runs[-1].stem) + 1 if runs else 1
    if index > 9999:
        raise ValueError("记录编号已满，请整理归档。")
    status = STATUS[args.result]
    body = f"""{LOG}

# 第 {index} 次尝试 · {status}

**记录依据**　{args.evidence}

**下一步**　{args.next}
"""
    if args.task:
        body += f"\n**任务编号**　{args.task}\n"
        body += "\n**当时的任务**　" + "　通过条件　".join(tasks[args.task - 1]) + "\n"
    if args.practice:
        body += f"\n**可分享的经验**　{args.practice}\n\n**仅适用于**　{args.when}\n"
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
    tasks = load_tasks(card)
    current = history(runs, tasks)
    status = next(iter(current.values()))[0] if current else "尚无记录"
    if tasks and current:
        status = "，".join(f"任务 {i} {current[i][0] if i in current else '未验证'}"
                         for i in range(1, len(tasks) + 1))
    action, why, boundary = method
    mode = field(card, "开发方式")
    if mode:
        action += f"\n\n**开发方式**　{mode}"
    for state, note, _ in current.values():
        practice, when = field(note, "可分享的经验"), field(note, "仅适用于")
        if state == STATUS["passed"] and practice and when:
            action += f"\n\n**上次实测经验，需重新核对**　{practice}（仅适用于{when}）"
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
    current = progress(card, runs)
    if runs:
        print(runs[-1].as_posix())
        print(next(iter(current.values()))[1])
    else:
        print("尚无实践记录，结果未知。")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("inspect", help="只读检查当前目录的已知入口")
    commands.add_parser("resume", help="读取项目行动卡与最近一次尝试")
    commands.add_parser("check", help="只读核对交接资料并汇总各任务状态")
    route = commands.add_parser("guide", help="仅为当前项目预览首次需求引导规则", allow_abbrev=False)
    init = commands.add_parser("start", help="预览起步文件", allow_abbrev=False)
    for option in ("mode", "scope", "design", "guard"):
        init.add_argument("--" + option, type=line)
    init.add_argument("--task", nargs=2, action="append", type=line, metavar=("任务", "通过条件"))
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
    log.add_argument("--task", type=int, help="任务清单中的编号")
    log.add_argument("--practice", type=line, help="经实测，可跨项目分享的脱敏经验")
    log.add_argument("--when", type=line, help="上述经验适用的条件")
    log.add_argument("--example", type=line, help="脱敏示例输入与预期，或可共享的复测位置")
    args = parser.parse_args()
    try:
        if args.command == "inspect":
            inspect_project()
        elif args.command == "check":
            check()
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
