# Workflow Coach · 工作流教练

把一句项目想法变成一套可以执行、验证和复用的工作流。你说想做什么，Codex 帮你找到合适的做法，指出下一步，记录哪些已经验证，方便下次接着做。

**[下载预发布版 v0.1.0-alpha.7](https://github.com/QssDwAnick/workflow-coach/releases/download/v0.1.0-alpha.7/workflow-coach-0.1.0-alpha.7.zip)** · [安装](#安装) · [开始使用](#开始使用) · [试用侧栏](#试用侧栏) · [卸载](#卸载)

| 你想做什么 | 从哪里开始 |
| --- | --- |
| 第一次试用，自己决定在哪个对话启用 | 下载[预发布版](https://github.com/QssDwAnick/workflow-coach/releases/tag/v0.1.0-alpha.7)，安装时选 **2 · 仅指定对话** |
| 换个项目只借用一个环节，或指定哪些决定自己做 | 使用仓库里的 [Skill 0.2.0-alpha.1](skills/workflow-coach/)，查看[复用示例](#接手和复用) |
| 在对话右侧切换由谁安排工作步骤 | 打开本仓库，单独[试用侧栏](#试用侧栏)。无需安装，两个版本的安装包都不含侧栏 |

## 开始使用

安装后，在 Codex 中打开你的项目，新建对话，发出下面这句话。全局模式可以省略开头的 `$workflow-coach`。

> $workflow-coach 我想做一个本地音乐播放器。先帮我选开发流程，只看方案，不改文件。

教练可能建议先用两首歌试播放和切换，确认切歌后只有一首在响，再做完整歌单。这样你很快就能判断播放功能是否可靠。想先看界面，也可以直接改顺序。

| 到了哪一步 | 可以接着说 |
| --- | --- |
| 比较做法 | 先试播放和先做界面有什么取舍？其余环节按你推荐的走。 |
| 留下计划 | 把选好的流程和检查清单写进项目，先不写播放器。 |
| 动手验证 | 做第一项，告诉我实际测了什么，还有什么需要我试听。 |
| 换对话继续 | $workflow-coach 读交接记录，从第一项还没验证的任务继续。 |
| 暂停引导 | 这次不用教练，直接回答我的问题。 |

获准保存后，项目里会留下[目标与做法](examples/music-project/docs/workflows/first-run.md)、[任务和通过条件](examples/music-project/docs/workflows/tasks.md)、[交接说明](examples/music-project/HANDOFF.md)。换个助手也能读这些文件。分享前请检查其中是否有私人信息。

开工调研由对话中的助手按项目需要查阅公开资料。可以说“这次不要联网”。Skill 不会在后台搜集资料或自动更新。

## 安装

需要 **Codex 和 Python 3.10 或更高版本**，无需第三方 Python 包。Windows 安装、切换和卸载已在隔离环境测试。macOS 和 Linux 提供命令行方式，尚未实机验证。

1. 完整解压[安装包](https://github.com/QssDwAnick/workflow-coach/releases/download/v0.1.0-alpha.7/workflow-coach-0.1.0-alpha.7.zip)，打开其中的 `workflow-coach` 文件夹。使用仓库源码时请打开 `skills/workflow-coach`。
2. **Windows** 双击 `install.cmd`。**macOS / Linux** 在上述文件夹运行 `python3 -I -B scripts/manage.py`。
3. 输入下面的数字并回车。输入 `0` 或直接回车可取消。
4. 在 Codex 新开对话。若技能尚未出现，重启 Codex 后再试。

| 选择 | 生效范围 | 怎么用 |
| --- | --- | --- |
| **1 · 全局使用** | 在当前用户的 Codex 规则中追加带标记的引导段落 | 直接描述项目，适合的任务会主动引导。普通问答和小改动直接处理 |
| **2 · 仅指定对话** | 技能安装在当前用户下，关闭自动调用 | 在技能菜单选择工作流教练，或输入 `$workflow-coach` 加上目标。换对话后重新点名 |

**切换或升级**　重新运行目标版本的安装入口，选好模式，再开新对话。从全局切到仅指定对话时，安装器会撤掉自己添加的全局规则。需要核对位置和模式时，在同一目录运行 `python -I -B scripts/manage.py status`，macOS 和 Linux 请用 `python3`。

## 试用侧栏

<img src="prototypes/participation/preview.png" width="352" alt="助手参与度侧栏，当前选中高档，助手安排流程，告诉你下一步做什么。">

侧栏原型只管当前对话里**谁安排下一步**。以“给活动做报名页”为例，任务直接在对话里说。

| 助手参与度 | 你会看到什么 |
| --- | --- |
| **低** | 你说“只画报名表”，助手就只画报名表。 |
| **中** | 你定方向。助手提醒你先确定哪些信息必填，再安排页面。 |
| **高** | 助手带你走完整流程。比如先给几份页面参考，让你挑一个方向，再整理设计约定、做原型、验证报名。每次只告诉你眼下需要配合的事。 |

在 Codex 桌面端打开**本仓库根目录**，把这段话发给助手即可试用。

```text
请读 prototypes/participation/README.md，启动助手参与度侧栏，在本对话右侧打开。
在下一步开始前读取我的档位。用活动报名页演示，只在对话里给方案，不改项目文件。
```

切换后可以说“继续”，助手下次读取时采用新档位。已开始的操作会继续，授权范围保持不变。点右上角电源图标并确认即可结束。原型使用本机临时网页，不改个人配置。详见[运行条件、关闭方式和隐私说明](prototypes/participation/README.md)。

## 接手和复用

以下示例适用于仓库源码中的 **0.2.0-alpha.1**。公开下载包仍为 **0.1.0-alpha.7**。

| 你可以直接说 | 教练会做什么 |
| --- | --- |
| 这个项目上次卡在哪？先告诉我，别动文件。 | 读交接记录，找出第一项未通过的任务和上次的证据。 |
| 用上次的办法再试，这次午饭少花 3 元，公交贵了 2 元。 | 先算出总额应少 1 元，再分别核对总额和分类。参见[复测示例](examples/feature-check/复用请求.md)。 |
| 从我指定的记账项目里只借防重复的检查方法，用来测报名页。 | 换成两组新例子。一个人重复提交只占一个名额，两个同名的人要能分别报名。 |

要查看接手摘要或按环节借用，参考[项目命令](skills/workflow-coach/references/project.md#先用现成的办法)。借用流程时不会复制旧项目的参与偏好。

### 指定哪些决定自己做

> $workflow-coach 整体你来定，界面我想亲自挑。先让我看参考，别急着做完。

这个版本的 Skill 用**用户参与度**表示你想亲自做多少决定。低档由助手处理可调整的选择，中档默认在关键处请你决定，高档会带你比较备选方案。它和侧栏里的**助手参与度**各自独立，档位不会互相转换。

默认只管当前对话。明确说“这个项目以后默认低参与，界面保持高参与”才会保存到 `docs/workflows/participation/`。说“取消界面的单独设置”或“重置本项目参与度”可恢复默认行为。历史记录仍会保留，分享项目时请留意这些文件。

## 卸载

**Windows 双击 `uninstall.cmd`**。可以从解压目录或已安装的技能目录运行。macOS / Linux 在同一目录运行 `python3 -I -B scripts/manage.py uninstall`。

卸载会移除用户级技能及安装器添加的全局引导。**项目计划、检查记录、交接文件、其他用户规则和独立项目安装都会保留。** 卸载后新开对话，必要时重启 Codex。下载的压缩包和解压目录可自行保留或删除。

## 常见问题

**解压目录删了，去哪里找卸载入口？**

新安装默认在 `~/.agents/skills/workflow-coach`。Windows 可将 `%USERPROFILE%\.agents\skills\workflow-coach` 粘贴到文件资源管理器地址栏。旧版原地升级后也可能在 `~/.codex/skills/workflow-coach` 或自定义 `CODEX_HOME` 下的 `skills/workflow-coach`。也可以重新解压本页安装包，直接运行卸载入口。

**为什么选了仅指定对话或已卸载，某个项目仍会主动引导？**

检查那个项目自己的 `.agents/skills/workflow-coach` 和 `AGENTS.md`。它们可以独立启用教练。先在没有这些规则的目录新开对话对照。若要停用旧项目入口，将该项目的技能副本移出技能目录，只撤掉项目规则中的教练部分，保留其他约定。用户级卸载器不会扫描或删除项目文件。

**安装器提示文件变动或同名冲突怎么办？**

先备份提示路径下的自建内容。若有多个同名副本，将多余副本移到技能目录之外。若改过安装文件或全局引导段落，先核对差异并恢复安装器管理的部分，再重试。全局规则位于 `CODEX_HOME`（默认 `~/.codex`）下生效的 `AGENTS.md` 或 `AGENTS.override.md`。不要直接删除整个规则文件。

<details>
<summary>命令行安装、切换和卸载</summary>

在安装包内的 `workflow-coach` 文件夹或源码的 `skills/workflow-coach` 目录执行，按需选一条。Windows 可将 `python3` 换成 `python`。

```sh
python3 -I -B scripts/manage.py           # 打开选择菜单
python3 -I -B scripts/manage.py global    # 全局使用
python3 -I -B scripts/manage.py chat      # 仅指定对话
python3 -I -B scripts/manage.py status    # 当前模式和位置
python3 -I -B scripts/manage.py uninstall # 卸载用户级技能
```

</details>

<details>
<summary>只想在单个项目中试用</summary>

在 Codex 中打开本仓库，直接发送“阅读 skills/workflow-coach/SKILL.md，帮我用三条虚构答卷演示如何统计漏答，今天只预览”。这样不需要安装。

也可以把解压出来的 `workflow-coach` 文件夹放进指定项目的 `.agents/skills/` 下，在新对话里点名使用。不要覆盖同名技能。如果还想让这个项目主动引导，请参考[项目规则与本地操作](skills/workflow-coach/references/project.md)。项目级入口独立于用户级安装和卸载。

</details>

## 更多示例和开发资料

- [记账功能怎么换一组输入复测](examples/feature-check/复用请求.md) · [开发方式与参考依据](examples/kickoff/docs/workflows/first-run.md)
- [调研与选择规则](skills/workflow-coach/references/kickoff.md) · [如何根据反馈调整讲解](skills/workflow-coach/references/coaching.md)
- [项目架构](docs/architecture.md) · [开发计划](docs/roadmap.md) · [评测场景](evals/README.md) · [V0.1 验证](evals/v0.1.md) · [V0.2 验证](evals/v0.2.md)

在仓库根目录运行测试和打包命令。

```sh
python -m unittest discover -s tests -v
python -B prototypes/participation/test_panel.py -v
python tools/package.py
```

默认生成 `dist/workflow-coach-0.2.0-alpha.1.zip`。已有不同内容时用 `--out` 指定新文件。若默认临时目录不可写，可将 `COACH_TEST_TMP` 指向可写的测试目录。

每个项目支持一张主行动卡和多次记录。侧栏测试需要本机回环连接。打包脚本仅包含 Skill，侧栏需从源码单独运行。

仓库已公开，开源许可证尚未确定。
