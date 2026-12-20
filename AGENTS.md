# Workflow Coach 开发约定

本仓库也用自己的教练流程。先看 [开发计划](docs/roadmap.md)、当前的 HANDOFF.md（如有）及对应任务记录。涉及引导体验时直接读 [本地技能](skills/workflow-coach/SKILL.md)，从用户能观察的结果倒推一个最短验证。新会话可先运行 `python skills/workflow-coach/scripts/coach.py resume`。

- 只做本地开发。未经明确要求不推送、不发布、不修改用户级配置、不采集聊天历史。本地试验使用临时项目，真实项目只在明确范围内修改。
- 对话默认与用户同语言。不要让用户给自己的知识水平打分。讨论团队取舍时可解释一个可迁移的判断方法，尊重“直接做”“不要讲解”等明确偏好。
- 可安装内容全部放在 `skills/workflow-coach/`，标准库 Python 3.10+。文档用相对路径，不依赖开发者的个人技能、特定盘符或第三方服务。命令从仓库根运行。
- 为行为改动先加能暴露缺口的例子或测试。运行 `python -m unittest discover -s tests -v`，交付包用 `python tools/package.py`。引导行为用 [评测场景](evals/README.md) 独立检查，区分工具通过和用户真的学会。
- 用当前实现记录实质进展和可验证证据，保留失败记录。更新开发计划和交接时只写必要差异。勿把单个用户的例外固化为所有人的规则。
