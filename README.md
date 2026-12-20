# Workflow Coach · 工作流教练

**说出想做的事，先做一个能检查的例子，换个助手也能接着做。**

本地开发版 **0.1.0-alpha.1**。面向 Codex 的独立 Skill，包含可选的本地 Python 工具。无需作者的其他技能。仓库尚未发布。

> 用户　“想做个本地音乐播放器，先带我想清楚第一步。”
>
> 教练　“先选一首熟悉的歌，在副歌时暂停，再按播放。如果从停下来的位置接着唱，这一步就过了。你平时主要是点一首歌听，还是让整个文件夹接着放？”

用户不必先说“我是新手”。问题围绕做选择的后果。愿意了解原理时，教练可以顺带指出，**同一步操作在修改前后都能重复，才有办法看出这次改动有没有用**。用户只要结果时，教练会略过可选解释。

## 在本地试一次

在 Codex 打开本仓库，直接发送下面这段话，不用先安装。

> 阅读 skills/workflow-coach/SKILL.md 并按它带我做。我想每周整理问卷，有些人没填完。先拿三条虚构记录演示怎么判断比例算对了，今天只预览。

如果想在一个空项目中试用，可把本地技能压缩包解到项目的 `.agents/skills/` 下，检查目录为 `.agents/skills/workflow-coach/SKILL.md`，不要覆盖已有同名技能。新会话中显式使用 `$workflow-coach` 开始。自动选中取决于宿主。如果助手不支持 Skill，直接提供 [技能正文](skills/workflow-coach/SKILL.md) 和它链接的两份指南。

## 用户实际能带走什么

| 文件 | 用途 |
| --- | --- |
| `AGENTS.md` | 下次协作仍需要遵守的规则。项目已有的文件保持不变 |
| `HANDOFF.md` | 告诉下一位助手从哪里接着走 |
| `docs/workflows/first-run.md` | 目标、第一步、自己如何检查 |
| `docs/workflows/runs/0001.md` | 第一次尝试的依据、待办和可复用方法，后续依次编号 |

本仓库也使用了这套方法。可以直接看 [行动卡](docs/workflows/first-run.md)、[第一次没通过的记录](docs/workflows/runs/0001.md) 与 [评测说明](evals/README.md)。

## 可选的本地工具

需要 Python 3.10 或以上版本，无需安装依赖。**在目标项目根目录运行**。以下是从预览到写入的区别，`<coach>` 替换成包内 `scripts/coach.py` 的完整路径。工作区含中文且终端乱码时，先开启 UTF-8。

```text
python "<coach>" inspect
python "<coach>" start --goal "汇总一周问卷" --step "用三行虚构记录试算，某题一人选是、一人选否、一人漏答" --check "该题按实际作答统计，2 人有效，选择是占 50%"
python "<coach>" resume
```

上面不写入任何文件。确认要保存后，给 `start` 命令加 `--apply`。实际跑过后使用 `record` 保存通过或受阻的依据。详见 [命令示例](skills/workflow-coach/references/project.md)。若没有 Python，直接保留一份能复制的 Markdown 行动卡也可继续。

## 边界与开发

每个项目支持一张主卡，多次记录。工具保存操作者提供的结果，不能凭一条“已通过”证明软件正常。没有后台进程、云同步、用户画像或自动联网更新。把记录纳入版本管理前先检查是否含敏感信息。

```sh
python -m unittest discover -s tests -v
python tools/package.py
```

默认生成 `dist/workflow-coach-0.1.0-alpha.1.zip`，已有不同内容时用 `--out` 指定新文件。自动化测试、独立模拟和用户试用分别报告。受限环境不能使用默认临时目录时，可将 `COACH_TEST_TMP` 指向可写的测试目录。

[架构与边界](docs/architecture.md) · [开发计划](docs/roadmap.md) · [引导案例](skills/workflow-coach/references/coaching.md) · [本轮验证](evals/v0.1.md)

开源许可证尚未确定。当前仅供本地验证，公开分发前需确认许可证和发布范围。
