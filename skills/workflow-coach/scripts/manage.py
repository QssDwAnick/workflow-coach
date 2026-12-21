"""Local Workflow Coach installer. Run from either the archive or installed copy."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tempfile

NAME = "workflow-coach"
VERSION = "0.2.0-alpha.1"
SOURCE = Path(__file__).resolve().parents[1]
FILES = ("SKILL.md", "agents/openai.yaml", "references/coaching.md",
         "references/project.md", "references/kickoff.md", "scripts/coach.py",
         "scripts/manage.py", "install.cmd", "uninstall.cmd")
STATE = ".workflow-coach-install.json"
LABEL = {"global": "全局使用", "chat": "仅指定对话"}
MARK = b"<!-- workflow-coach:managed:"
BLOCK = """

<!-- workflow-coach:managed:start -->
新项目开工、长期任务规划或交接时，优先使用 $workflow-coach，先帮用户选合适的做法。明确的小修改、普通问答直接处理。用户说本次不用教练时，在此对话内停用，直到用户再次明确开启。不要仅因启用了教练就开始写文件。
<!-- workflow-coach:managed:end -->
""".encode("utf-8")

# Exact, newline-normalized file inventories of the original alpha archives.
LEGACY = {
    "7a03848570d5d222fa5ce824849607c70b56e9008df395a6194fdad51959b441",
    "54833290a1426811b1850719d0eee55b722c0ee3784775738f16102102e8ee02",
    "559303de0c191dd31d3fe1676ffb81542f4e1f55cf1c1bf6ec80b9e5676ee24a",
    "8d401bfdf52cf551063f78711d8fdca1123a0542d804dcff313f636cfacd20bc",
    "3c67c1f5ec8ac5f4b510c5f642cfc6b94f0c8c89d70b39f48efe59c0f61e7999",
    "e360fe393d899cfc7420ed331d1a71783132e1e0ce0f1d47e043a9fd8929dee4",
    "7cc039d71227de597452d5e16ecc0304cc7a0a4b712f172e255c33876f54a92e",
    "2b502ee689364f3e0a86e7bafa5c75be507dd12c6c87e31a563c3030d7e53fcf",
}


def check_path(path, directory=False):
    """Reject symlinks, Windows junctions and special files, including parents."""
    for part in (*reversed(path.parents), path):
        try:
            info = part.lstat()
        except FileNotFoundError:
            return False
        kind = stat.S_ISDIR if part != path or directory else stat.S_ISREG
        if (not kind(info.st_mode) or stat.S_ISLNK(info.st_mode)
                or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError(f"路径类型异常或含链接，保留原文件。请核对 {part}")
    return True


def locations():
    home = Path.home()
    profile = Path(os.environ.get("CODEX_HOME") or home / ".codex").expanduser()
    if not profile.is_absolute() or ".." in profile.parts:
        raise ValueError("CODEX_HOME 需要绝对路径。")
    target = home / ".agents" / "skills" / NAME
    candidates = dict.fromkeys([target, profile / "skills" / NAME, home / ".codex" / "skills" / NAME])
    found = [path for path in candidates if check_path(path, True)]
    if len(found) > 1:
        raise ValueError("检测到多个同名副本，请先将多余副本移出技能目录。\n" + "\n".join(map(str, found)))
    return (found[0] if found else target), profile


def fingerprint(files):
    result = hashlib.sha256()
    for name, data in sorted(files.items()):
        result.update(name.encode() + b"\0" + data.replace(b"\r\n", b"\n") + b"\0")
    return result.hexdigest()


def payload(mode):
    files = {}
    for name in FILES:
        path = SOURCE / name
        if not check_path(path):
            raise ValueError(f"安装包不完整，缺少 {name}")
        files[name] = path.read_bytes()
    policy = b"allow_implicit_invocation: "
    yaml = files["agents/openai.yaml"]
    if sum(yaml.count(policy + flag) for flag in (b"true", b"false")) != 1:
        raise ValueError("无法识别技能调用设置，请重新解压安装包。")
    old = b"false" if policy + b"false" in yaml else b"true"
    flag = b"true" if mode == "global" else b"false"
    files["agents/openai.yaml"] = yaml.replace(policy + old, policy + flag)
    return files


def inventory(target):
    if not check_path(target, True):
        return {}, {}
    files = {}
    for parent in (target, target / "agents", target / "scripts", target / "references"):
        if not check_path(parent, True):
            continue
        for path in parent.iterdir():
            name = path.relative_to(target).as_posix()
            if name in ("agents", "scripts", "references"):
                check_path(path, True)
            elif name in (*FILES, STATE) and check_path(path):
                files[name] = path.read_bytes()
            else:
                raise ValueError(f"发现额外内容，未操作。请先备份并移出 {path}")
    data = files.pop(STATE, None)
    if data is None:
        if fingerprint(files) in LEGACY or (set(files) == set(FILES) and
                                            fingerprint(files) == fingerprint(payload("chat"))):
            return files, {"mode": "legacy"}
        raise ValueError(f"无法确认同名目录归属，请先把它备份到技能目录之外。\n{target}")
    state = json.loads(data)
    if (not isinstance(state, dict) or state.get("mode") not in ("chat", "global")
            or state.get("signature") != fingerprint(files) or set(files) != set(FILES)):
        raise ValueError(f"技能文件已变动，未操作。请先备份并核对 {target}")
    files[STATE] = data
    return files, state


def rules_change(profile, old, mode, new):
    """Only the exact managed block can be removed. Keep surrounding bytes intact."""
    if old.get("mode") != "global" and mode != "global":
        return None
    if old.get("mode") == "global" and old.get("profile") != str(profile):
        raise ValueError("请先切回安装时的 CODEX_HOME，再切换模式或卸载。")
    override = profile / "AGENTS.override.md"
    active = override if check_path(override) and override.read_bytes().strip() else profile / "AGENTS.md"
    if old.get("mode") == "global":
        name = old.get("rule")
        if name not in ("AGENTS.md", "AGENTS.override.md"):
            raise ValueError("安装记录异常，无法确认规则文件。")
        path = profile / name
        if mode == "global" and active != path:
            raise ValueError("有效规则文件已变。请先卸载，再按当前配置安装。")
    else:
        path = active
    before = path.read_bytes() if check_path(path) else None
    body = before or b""
    body.decode("utf-8-sig")
    created = before is None
    block = BLOCK.replace(b"\n", b"\r\n") if b"\r\n" in body else BLOCK
    if old.get("mode") == "global":
        if BLOCK in body:
            block = BLOCK
        if body.count(block) != 1 or body.count(MARK) != 2:
            raise ValueError(f"全局引导段落已变，请先核对 {path}。未改动文件。")
        body = body.replace(block, b"", 1)
        created = old.get("created") is True
    elif MARK in body:
        raise ValueError(f"已有未登记的教练规则，请核对 {path}")
    if mode == "global":
        new.update(profile=str(profile), rule=path.name, created=created)
        after = before if old.get("mode") == "global" else body + block
    else:
        after = None if not body and created else body
    return path, before, after


def apply_rule(change):
    if not change:
        return
    path, before, after = change
    if before == after:
        return
    if (path.read_bytes() if check_path(path) else None) != before:
        raise ValueError(f"规则刚刚被其他程序修改，请重试。{path}")
    if after is None:
        path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".coach-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(after)
        if before is not None:
            os.chmod(temp, stat.S_IMODE(path.stat().st_mode))
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)


def clear_stage(folder):
    """Remove only the fixed package filenames, never arbitrary user paths."""
    if not check_path(folder, True):
        return
    for name in (*FILES, STATE):
        item = folder / name
        if check_path(item):
            item.unlink()
    for name in ("agents", "scripts", "references"):
        if check_path(folder / name, True):
            (folder / name).rmdir()
    folder.rmdir()


def replace_install(target, previous, updated, change):
    if previous == updated and (not change or change[1] == change[2]):
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=".workflow-coach-", dir=target.parent))
    staged, backup = work / "new", work / "old"
    try:
        for name, data in updated.items():
            file = staged / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(data)
        if inventory(target)[0] != previous:
            raise ValueError("安装目录已发生变化，请重新检查。")
        if previous:
            target.rename(backup)
        try:
            if updated:
                staged.rename(target)
            apply_rule(change)
        except BaseException:
            if updated and not staged.exists():
                target.rename(staged)
            if previous:
                backup.rename(target)
            raise
        clear_stage(backup)
    finally:
        clear_stage(staged)
        if not backup.exists():
            work.rmdir()


def main():
    parser = argparse.ArgumentParser(description="Workflow Coach 安装、切换与卸载")
    parser.add_argument("action", nargs="?", choices=(*LABEL, "status", "uninstall"))
    action = parser.parse_args().action
    target, profile = locations()
    previous, old = inventory(target)
    current = old.get("mode")
    title = LABEL.get(current, "旧版手动安装" if current else "未安装")
    print(f"Workflow Coach   {title}   {old.get('version', '')}\n{target}")
    if not action:
        print("\n1  全局使用。各项目开启新对话时，相关任务自动引导，写入用户级教练规则。"
              "\n2  仅指定对话。只在想使用的对话里输入 $workflow-coach，不添加全局引导。"
              "\n两种模式均可切换。新项目会查公开资料，可要求不联网。"
              "\n运行 uninstall.cmd 可卸载，已保存的项目资料保留。\n0  退出，不改动")
        try:
            choice = input("请选择 1 / 2 / 0 > ").strip()
        except EOFError:
            choice = ""
        if choice not in ("1", "2"):
            print("已取消，未改动。")
            return
        action = "global" if choice == "1" else "chat"
    if action == "status":
        if current == "chat":
            print("在需要的对话中使用 $workflow-coach。")
        if current == "global":
            print(Path(old["profile"]) / old["rule"])
        return
    new = {}
    updated = {}
    if action != "uninstall":
        updated = payload(action)
        new.update(mode=action, version=VERSION, signature=fingerprint(updated))
    change = rules_change(profile, old, action, new)
    if updated:
        updated[STATE] = json.dumps(new, ensure_ascii=False, indent=2).encode("utf-8")
    replace_install(target, previous, updated, change)
    if action == "uninstall":
        print("已卸载，项目资料保留。" if current else "未检测到用户级安装，无需卸载。")
    else:
        print(f"已设为{LABEL[action]}。")
        if action == "chat":
            print("在需要的对话中输入 $workflow-coach，换对话后重新点名。")
        else:
            print(f"全局规则位于 {change[0]}。可说“本次不用教练”。")
        print(f"切换请运行 {target / 'install.cmd'}，卸载请运行 {target / 'uninstall.cmd'}。" if os.name == "nt"
              else f'卸载命令  python3 -I -B "{target / "scripts/manage.py"}" uninstall')
    print("请新开对话。未刷新时重启 Codex。单独安装的项目副本和项目规则不受影响。")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        sys.exit(f"无法完成。{exc}")
