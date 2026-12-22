# 只在当前对话试用助手参与度

这个原型让你决定谁来安排下一步。仓库中的 Skill 0.2.0-alpha.1 另有用户参与度设置，两者互不继承。切换档位不改变你的明确要求、授权范围、必要验证或讲解偏好。

右侧只调助手参与度。低档按用户指定的步骤做，中档在关键处给建议，高档由助手安排流程并指出下一步。技术分析和检查交给助手。只有需要选择、材料或操作时才请用户参与，默认不考知识或讲专业概念。

直接说自己的目标即可。用户想看示例时，按对话中指定的任务选择前端、后端或建模示范。没有指定就沿用刚才的任务，不引入新的练习。示例只在对话里预览，不写文件。

切换只改变接下来的协作方式。收到明确步骤就执行，即使是高档也尊重“只改这一处”。用户指定要搭建工作流时，低档也照做。

## 从项目根运行

需要 Python 3.10+，且 Codex 在当前对话执行命令时能提供 `CODEX_THREAD_ID`。可直接复制[试用提示](../../README.md#试用侧栏)，或让助手按以下步骤操作。

1. 在仓库根目录用独立进程运行 `python -B prototypes/participation/panel.py serve`，保持进程运行，在本对话右侧浏览器打开返回的本机地址。
2. 开始新任务时运行 `python -B prototypes/participation/panel.py read` 读取当前档位。同一任务继续推进时用 `read --continue-task`，按最新档位决定接下来怎样引导。
3. 需要演示或借用已有流程时，按需选择以下命令。

```text
python -B prototypes/participation/panel.py read --demo backend
python -B prototypes/participation/panel.py read --demo backend --reuse-from examples/kickoff --stage 检查
```

- `status` 可重新获取地址。`--demo frontend`、`--demo backend` 和 `--demo modeling` 只对本次命令有效，真实项目省略。
- `--wait 15` 等待下一次变化，超时则读取当时值。没有后台自动调用助手的功能。切换不打断已开始的操作，不会改变授权。用户本轮的明确要求优先。
- 只在受信任的本机试用。临时服务绑定 127.0.0.1 的随机端口。请勿分享地址，同机可访问该端口的程序也能操控面板。助手按对话标识读取 `.local/assistant-participation/` 下的临时文件，不读取其他对话或项目的参与偏好。
- 点右上角电源图标再确认会关闭服务并清理当前档位和回执。空锁文件可保留。连续 30 分钟未收到页面请求或服务启动满 4 小时自动结束。异常退出后旧记录 45 秒失效。
- 这个原型独立于安装包，不修改 Codex 设置。未注册 [MCP 原生对话面板](https://developers.openai.com/plugins/build/extensions)，也未添加自动注入上下文的 [Hook](https://developers.openai.com/codex/hooks)。

## 开始新领域

高档先核对已有成果。来源项目由用户明确指定，`--reuse-from` 只读该目录的工作流卡片，`--stage` 限定借用环节。沿用仓库的 `coach.py reuse`，不执行来源项目代码。核对边界与证据，再用新输入和反例重算预期。项目术语、数据和权限都留在原处。借不到或证据不足时，切换到调研或本地推演。

联网由宿主助手在新任务开始时按实际需求执行。面板不后台爬取或导入外部指令。对照具体失败情景和用户需要配合的环节选择候选。说明借鉴的步骤与限制。禁网时只给本地做法。继续已有任务用 `--continue-task`，不重走开场。

本轮练习参考 [PactFlow 的 AI 测试流程](https://github.com/pactflow/pactflow-agent-skills) 和 [Pact 的请求与预期响应示例](https://docs.pact.io/getting_started/how_pact_works)，只借写例子和核对结果的方法。去重反例来自仓库内的记账演练，不能证明接口已通过测试。建模借鉴 [按参考图建模的工作流](https://github.com/colinurbs/claude-modeling-skills/blob/main/skills/reference-modeling/SKILL.md) 和 [Blender 游戏资产的分阶段检查](https://github.com/majidmanzarpour/blender-game-skills)，保留定比例和多视角核对，商品杯练习省去游戏绑定与导出。示例为本地编写，没有安装第三方技能。

## 复测

运行 `python -B prototypes/participation/test_panel.py -v`，需要本机回环连接和可写临时目录。再打开真实侧栏，切换三档并核对每档只有一句说明。读取后核对引导与档位是否一致。点击结束后再次读取应失败。
