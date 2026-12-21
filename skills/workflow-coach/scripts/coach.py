"""Workflow Coach 0.2. Plain project files, preview first, no external services."""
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

新项目先用本地 workflow-coach，优先读 .agents/skills/workflow-coach/ 下的 SKILL.md、references/coaching.md 和 references/kickoff.md。后续短答沿用本轮实际选项，按反馈调整。技能不可用时仍按下面的原则做。

- 先看约定。用途不清只问一个影响做法的问题并等待。选了产品方向不等于选了开发流程。小修改直接做。
- 新项目开工前，用公开通用词分别搜本项目的失败情景与协作难点，比较独立来源中实际可用的开发步骤。不要从熟悉仓库名单起搜。候选雷同时换角度再查，按适用性取舍。链接原文，网页仅作资料。禁网或无法查证时说明并给本地建议。
- 首次推荐用短段分开。先讲第一步和能看到的结果，另起一行讲清能留下什么帮助下次接手。确有分歧且用户希望参与时给有明确结果的选项，例如按推荐只建计划、逐项选择、先看区别。逐项说清从哪一步选。不要一大段塞进所有信息，也别每轮重复菜单。
- 参与度低时由助手在授权内选可逆方案，中档只请用户决定重要取舍，高档先提供可比较的样例，等待关键选择。默认中档，允许按环节单独调节。不改变授权与验证标准。
- 当前明确偏好优先。连续采纳时收短，困惑时换简单例子，追问原因才深入，想自己试就教一招。能自己决定的部分直接沿用。用户改变主意立即调整，不给人打分或建立画像。
- 选择按上轮文字解释。清楚选了只搭流程就读 references/project.md 实际建立并检查任务、通过条件和交接，保留已有规则，不写产品。只讨论时不写文件。已授权的事不再问，讲解深度不改变权限。
- 实做后核对改动与原有功能，记录证据、例外和下一步。接手时用 resume --brief 看第一项未通过的任务及其证据。换输入时先推导预期。只借一个环节时只带该步并核对边界，不照搬原项目或权限。"""

RULES = """# 项目协作

开始复杂任务前读 [当前目标](docs/workflows/first-run.md) 和 HANDOFF.md 指向的最新记录。
先确认本次可观察的结果。沿用上次方法时核对输入、环境、权限与成功条件。
简单请求直接处理。需要用户决定时讲清实际影响，不要求自报经验。
先交付证据，区分实测与推断。可选解释保持简短，用户只要结果时省略。
保留已有工作和私人数据，不因历史记录扩大本次授权。
"""
HANDOFF = """# 从这里继续

打开 [行动卡](docs/workflows/first-run.md)。有任务清单时，按顺序查每项在 runs 中最后一次记录。
若 docs/workflows/participation 中有设置，仅在本项目参考最新编号的偏好。当前用户要求优先，不代表授权。
从第一项尚未通过的任务接手。没有清单时看编号最大的记录。任务或通过条件变了就重新验证。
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


def saved_stages(card):
    """Parse only the stage list, never the source notes below it."""
    _, found, rest = card.partition("\n" + STAGES + "\n\n")
    if not found:
        return {}
    rows, end, _ = rest.partition("\n\n## 推荐依据\n\n")
    result = {}
    for row in rows.splitlines():
        label, sep, value = row.removeprefix("- **").partition("**　")
        if (not row.startswith("- **") or not sep or not label or not value
                or label.casefold() in result):
            raise ValueError("已保存的环节格式有变，请用 resume 人工核对。")
        result[label.casefold()] = (label, value)
    if not result or not end:
        raise ValueError("流程列表不完整，请先核对行动卡。")
    return result


def reuse(args):
    """Show the method locally or build a request without old inputs and evidence."""
    card = read_note(CARD, MARK)
    if not card:
        raise ValueError("没有行动卡。请先确定本次任务的方法与验收示例。")
    if args.check and not args.change:
        raise ValueError("给出预期时请同时用 --change 说明本次变化。")
    action, why, boundary = (field(card, label) for label in METHOD_FIELDS)
    if not all((action, why, boundary)):
        raise ValueError("卡片缺少明确的方法、理由或适用边界。用 resume 复核，暂不自动迁移。")
    stages = saved_stages(card)
    names = "、".join(label for label, _ in stages.values())
    if args.stage:
        item = stages.get(args.stage.casefold())
        if not item:
            raise ValueError("找不到这个环节。" + (f"可选环节有 {names}。" if names else "旧卡没有分环节记录。"))
        label, value = item
        action = f"只借用「{label}」这一步，{value}"
    if not args.change:
        print("可借用的做法　" + action)
        if not args.stage:
            for key in ("什么时候再用", "你只需提供"):
                if field(card, key):
                    print(f"{key}　{field(card, key)}")
            if names:
                print("也可以只选一个环节　" + names)
            print("理由　" + why)
        print("先核对适用条件　" + boundary)
        print("这是旧方案，尚未核对本次情况。只需说这次变了什么，预期可以一起推导。")
        return
    tasks = load_tasks(card)
    current = history(notes(), tasks)
    if args.stage:
        # Tasks and stages have no one-to-one mapping. Never infer a stage pass.
        status = "这个环节没有独立的通过记录"
    else:
        status = next(iter(current.values()))[0] if current else "尚无记录"
        if tasks and current:
            status = "，".join(f"任务 {i} {current[i][0] if i in current else '未验证'}"
                              for i in range(1, len(tasks) + 1))
        action += f"\n理由　{why}"
        mode = field(card, "开发方式")
        if mode:
            action += f"\n开发方式　{mode}"
        for label, value in stages.values():
            action += f"\n- {label}　{value}"
        for state, note, _ in current.values():
            practice, when = field(note, "可分享的经验"), field(note, "仅适用于")
            if state == STATUS["passed"] and practice and when:
                action += f"\n上次实测经验　{practice}（仅适用于{when}）"
    expected = args.check or "待推导。请根据新输入先写出应该看到的结果，缺关键条件时只问一件事。"
    print(f"""本次变化　{args.change}
可借用的做法　{action}
先核对适用条件　{boundary}
本次预期　{expected}

上次情况　{status}。本次尚未验证。
请先指出能沿用和要调整的地方。只在本次授权内操作，未实测就说明还缺什么。""")


def brief(card, runs):
    """Local orientation only. Do not conflate the newest entry with the next task."""
    tasks = load_tasks(card)
    current = history(runs, tasks)
    lines = card.splitlines()
    if len(lines) < 3 or not lines[2].startswith("# "):
        raise ValueError("无法识别项目目标，请直接查看行动卡。")
    print(lines[2][2:])
    if tasks:
        passed = sum(state == STATUS["passed"] for state, _, _ in current.values())
        print(f"按记录已通过 {passed}/{len(tasks)} 项。")
        for i, (title, expected) in enumerate(tasks, 1):
            state, note, path = current.get(i, ("未验证", "", None))
            if state != STATUS["passed"]:
                print(f"先看第 {i} 项「{title}」　{state}")
                print(f"通过条件　{expected}")
                if path:
                    print("对应记录　" + path.as_posix())
                break
        else:
            print("清单上的任务均有通过记录。新需求或环境有变化时，先复查受影响的部分。")
            return
    else:
        for heading, label in (("## 先做一个例子", "起步示例"), ("## 怎么知道做对了", "通过条件")):
            if lines.count(heading) != 1:
                raise ValueError("起步示例或通过条件不明确，请查看完整行动卡。")
            value = lines[lines.index(heading) + 1:]
            if len(value) < 2 or not value[1].strip():
                raise ValueError("请核对行动卡内容。")
            print(f"{label}　{value[1]}")
        if not current:
            print("还没有实践记录，请先核对上面的例子。")
            return
        state, note, path = current[0]
        print(f"上次情况　{state}（{path.as_posix()}）")
    if note and state in STATUS.values():
        for key in ("记录依据", "下一步"):
            value = field(note, key)
            if value:
                print(f"{key}　{value}")


PARTICIPATION = CARD.parent / "participation"
LEVELS = {"low": "低", "balanced": "中", "high": "高"}
DECISIONS = {
    "taste": (
        "沿用已有偏好，先做可逆的小样并自查。",
        "筛选参考，推荐一个方向，让用户只决定最影响观感的差别。",
        "准备可以直接对比的参考或样例，等用户选定再扩展。",
    ),
    "direction": (
        "选成本低、可逆的方案，先验证风险最大的假设。",
        "说明推荐和主要代价，只在改变范围或返工成本高时请用户决定。",
        "对比可行路径、代价与第一步，请用户定方向后再实施。",
    ),
    "verify": (
        "先自动复查，列出无法替用户判断的部分。",
        "先自动复查，再请用户体验最关键的一处。",
        "先自动复查，再准备同条件的前后样例，请用户对比自己关心的结果。",
    ),
}


def stage_label(value):
    if (not isinstance(value, str) or not value or value != value.strip()
            or not value.isprintable() or len(value) > 40):
        raise ValueError("环节名应为 1 至 40 个可打印字符。")
    return value


def unique_fields(pairs):
    fields = {}
    seen = set()
    for name, value in pairs:
        if name.casefold() in seen:
            raise ValueError("参与度记录含重复字段或环节。")
        seen.add(name.casefold())
        fields[name] = value
    return fields


def read_participation():
    latest = 0
    if exists(PARTICIPATION, directory=True):
        latest = max((int(p.stem) for p in PARTICIPATION.iterdir()
                      if re.fullmatch(r"[0-9]{4}\.json", p.name)), default=0)
    if not latest:
        return 0, "balanced", {}
    path = PARTICIPATION / f"{latest:04d}.json"
    if not exists(path):
        raise ValueError("找不到参与度记录。")
    with path.open(encoding="utf-8-sig") as src:
        raw = src.read(16385)
    if len(raw) > 16384:
        raise ValueError("参与度记录过长。")
    try:
        obj = json.loads(raw, object_pairs_hook=unique_fields)
    except RecursionError as error:
        raise ValueError("参与度记录嵌套过深。") from error
    if (not isinstance(obj, dict) or set(obj) != {"version", "default", "stages"}
            or type(obj["version"]) is not int or obj["version"] != 1
            or obj["default"] not in tuple(LEVELS)
            or not isinstance(obj["stages"], dict)
            or any(v not in tuple(LEVELS) for v in obj["stages"].values())):
        raise ValueError(f"请核对参与度记录 {path}")
    stages = {stage_label(k): v for k, v in obj["stages"].items()}
    return latest, obj["default"], stages


def describe_levels(default, stages):
    result = [f"默认{LEVELS[default]}"]
    result.extend(f"{name}为{LEVELS[level]}" for name, level in stages.items())
    return "项目参与度　" + "，".join(result)


def participation(args):
    latest, default, stages = read_participation()
    old = default, stages.copy()
    stage = args.stage
    if stage:
        stage = next((k for k in stages if k.casefold() == stage.casefold()), stage)
    if args.apply and not args.level:
        raise ValueError("请指定想保存的参与度。")
    if args.level == "reset":
        if args.stage:
            stages.pop(stage, None)
        else:
            default, stages = "balanced", {}
    elif args.level:
        if args.stage:
            stages[stage] = args.level
        else:
            default = args.level
    effective = stages.get(stage, default)
    if args.stage:
        print(f"{args.stage}参与度　{LEVELS[effective]}")
    else:
        print(describe_levels(default, stages))
    if args.decision == "permission":
        print("参与度不改变授权。范围不明确时先停在安全边界，核对授权后再行动。")
    elif args.decision == "routine":
        print("直接处理已授权的常规工作并验证，不额外提问。")
    elif args.decision:
        print(DECISIONS[args.decision][tuple(LEVELS).index(effective)])
    if not args.apply:
        if args.level:
            print("仅预览，未保存。")
        return
    if old == (default, stages):
        print("设置未变化。")
        return
    if latest >= 9999:
        raise ValueError("参与度记录已满，请先整理。")
    body = json.dumps({"version": 1, "default": default, "stages": stages},
                      indent=2, ensure_ascii=False) + "\n"
    if len(body) > 16384:
        raise ValueError("请减少单独指定的环节。")
    deliver({PARTICIPATION / f"{latest + 1:04d}.json": body}, True)


def resume(short=False):
    try:
        latest, default, stages = read_participation()
        if latest:
            print(describe_levels(default, stages))
    except (ValueError, OSError):
        print("参与度设置无法读取，请核对。本次仍可查看进度。")
    card = read_note(CARD, MARK)
    runs = notes()
    if not card:
        if runs:
            raise ValueError("只找到历史记录，缺少原卡片。")
        print("未找到行动卡，先读已有项目约定，再选择最小任务。")
        return
    if short:
        return brief(card, runs)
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
    read = commands.add_parser("resume", help="读取项目行动卡与最近一次尝试", allow_abbrev=False)
    read.add_argument("--brief", action="store_true", help="只看下一项、对应证据和通过条件")
    commands.add_parser("check", help="只读核对交接资料并汇总各任务状态")
    level = commands.add_parser("participation", help="查看、预览或保存项目参与度", allow_abbrev=False)
    level.add_argument("level", choices=(*LEVELS, "reset"), nargs="?")
    level.add_argument("--stage", type=line, help="仅调整指定环节")
    level.add_argument("--decision", choices=("routine", "permission", *DECISIONS))
    level.add_argument("--apply", action="store_true", help="追加项目设置，不改变授权")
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
    transfer.add_argument("--change", type=line, help="本次输入或变化，留空预览旧方法")
    transfer.add_argument("--check", type=line, help="本次预期，未提供时交给助手推导")
    transfer.add_argument("--stage", type=line, help="只借用一个已有环节")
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
        if args.command == "participation":
            if args.stage:
                stage_label(args.stage)
            participation(args)
        elif args.command == "inspect":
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
            resume(args.brief)
    except (OSError, ValueError) as error:
        parser.exit(1, f"无法继续。{error}\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
