# Workflow Coach · 工作流教练

让 Codex 带你选开发方式、拆任务、验证结果，并把进度留给下一次对话。适合刚开始做项目、想复用成熟做法，或经常需要换助手接手的人。

**[下载安装包 v0.1.0-alpha.7](https://github.com/QssDwAnick/workflow-coach/releases/download/v0.1.0-alpha.7/workflow-coach-0.1.0-alpha.7.zip)** · [版本说明](https://github.com/QssDwAnick/workflow-coach/releases/tag/v0.1.0-alpha.7) · [开始使用](#开始使用) · [卸载](#卸载)

这是预发布版。安装器需要 **Codex 和 Python 3.10 或更高版本**，无需安装第三方 Python 包。Windows 安装、切换和卸载已在隔离环境测试。macOS 和 Linux 提供命令行方式，尚未实机验证。

## 安装

1. 下载上面的安装包并**完整解压**，打开里面的 `workflow-coach` 文件夹。若下载的是 GitHub 源码，请打开仓库内的 `skills/workflow-coach`。
2. **Windows** 双击 `install.cmd`。**macOS / Linux** 在这个文件夹打开终端，运行 `python3 -I -B scripts/manage.py`。
3. 输入 `1` 或 `2` 并回车。输入 `0` 或直接回车会取消安装。
4. 在 Codex **新开对话**。如果技能还没出现，重启 Codex 后再试。

| 安装时选 | 适合谁 | 之后怎样用 |
| --- | --- | --- |
| **1 · 全局使用** | 希望每个项目开工时都有人带着做 | 直接描述项目。教练会在适合的任务中主动引导，普通问答和小修改直接处理 |
| **2 · 仅指定对话** | 想先试用，或只在部分对话中使用 | 在需要的对话里用技能菜单选择工作流教练，或输入 `$workflow-coach` 加上你的目标。新对话要重新点名 |

两种模式都安装在当前用户下。全局模式还会在当前 Codex 配置中加一段带标记的引导规则。仅指定对话模式关闭自动调用，不添加全局引导。已有的独立项目规则可能影响触发，详见[常见问题](#常见问题)。

## 开始使用

第一次可以直接复制这句话。全局模式可以省略开头的 `$workflow-coach`。

> $workflow-coach 我想做一个本地音乐播放器。先帮我选开发方式，今天只在对话里看方案，不改文件。

方向明确后，教练会根据项目难点查阅公开的开发实践，解释建议先试什么、为什么，以及能为下次留下什么。想离线讨论，可以加一句“这次不要联网”。

| 接下来想做什么 | 可以这样说 |
| --- | --- |
| 自己选每个环节 | 带我一步步选，先比较做界面和试播放有什么区别。 |
| 只搭建工作流 | 按推荐把计划和检查清单写进项目，先不写播放器。 |
| 学会自己检查 | 为什么要用两首歌测试？我自己怎么听出切歌是否成功？ |
| 开始开发 | 按计划做第一项，完成后告诉我实际测了什么。 |
| 换对话接着做 | $workflow-coach 读这个项目的交接记录，从第一项没验证的任务继续。 |
| 本次对话停用 | 这次不用教练，直接回答我的问题。 |

仅启用技能不会自动授权写文件。获准搭建后，教练可以保存[项目目标](examples/music-project/docs/workflows/first-run.md)、[任务及通过条件](examples/music-project/docs/workflows/tasks.md)和[交接说明](examples/music-project/HANDOFF.md)。下次可以换一个例子，检查原来的办法是否仍然适用。

## 自己决定参与多少

本节和下一节适用于本地开发版 **0.2.0-alpha.1**。上方公开安装包仍是 0.1.0-alpha.7。

> $workflow-coach 播放器整体你来定，界面我想亲自挑。先让我看参考，别急着做完。

| 参与度 | 以播放器首页为例 |
| --- | --- |
| 低 · 你决定 | 教练根据常用操作选一个容易调整的布局，在授权范围内先做一屏并自查。 |
| 中 · 关键处我选（默认） | 教练推荐一种做法，只问你更想一眼看到更多歌，还是看大封面。 |
| 高 · 带我一起选 | 教练先找合适的页面供你挑，或用同一首歌做两张可比的草图。你选好方向再展开，其余细节随时能交回去。 |

不用记命令。可以说“只这一步你定，教我怎么验”，或“界面我选，别讲原理”。参与度只影响谁做决定。调研、常规执行和测试仍由助手负责，授权范围不变。

默认只在本次对话有效。说“这个项目以后默认低参与，界面保持高参与”才会保存到项目的 `docs/workflows/participation/`，同项目接手可见。说“取消界面的单独设置”或“重置本项目参与度”能恢复默认行为，历史记录会保留。项目共享时这些文件也可能被分享。只借用工作流不会复制设置。

## 接手旧项目或只借一步

| 你可以直接说 | 教练会做什么 |
| --- | --- |
| 这个项目上次卡在哪？先告诉我，别动文件。 | 找到第一项还没通过的任务，说明当时发现了什么、下一步查哪里。 |
| 用上次的办法再试，这次午饭少花 3 元，公交贵了 2 元。 | 先算出这次应看到的结果，再区分预期和实测。 |
| 只借上个项目的检查方法。新项目要防止把两个同名的人合并。 | 在你指定的旧项目中找到对应环节，换成新例子，不搬用旧项目的其他步骤。 |

想直接查看记录时，在项目根目录运行[只读命令](skills/workflow-coach/references/project.md#先用现成的办法)。交接摘要含项目内的证据，发给项目外的人之前请先核对内容。

## 切换模式和升级

- **切换模式**　重新运行安装入口，选择另一个数字。全局切到仅指定对话时，安装器会移除自己加的全局引导段落。
- **升级**　解压新版，运行新版安装入口并选择模式。安装器可识别未修改的 Alpha 1 至 6 用户级安装，原地升级。
- **查看当前模式和位置**　在解压后的 `workflow-coach` 文件夹中运行 `python -I -B scripts/manage.py status`。macOS 和 Linux 请用 `python3`。

切换或升级后新开对话。只想临时退出时，在当前对话说“本次不用教练”即可，无需改安装设置。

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
python tools/package.py
```

默认生成 `dist/workflow-coach-0.2.0-alpha.1.zip`。已有不同内容时用 `--out` 指定新文件。若默认临时目录不可写，可将 `COACH_TEST_TMP` 指向可写的测试目录。

每个项目支持一张主行动卡和多次记录。联网调研由宿主在对话中完成，Python 工具只操作本地文件。没有后台进程或自动联网更新。提交项目记录前请检查是否包含私人信息。

仓库已公开，开源许可证尚未确定。
