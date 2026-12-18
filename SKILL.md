---
name: bootstrap-project-os
description: 冷启动或初始化独立新项目，建立本地 Git、忽略规则与精简的 AGENTS.md。也用于明确要求的项目协作审计、目录规范化、旧项目迁移与交接修复。已有项目开新会话、讨论或日常改稿直接沿用现有入口。
---

# Project OS 冷启动与维护

按用户要求选范围。新会话不等于新项目。先看目标目录适用的指令、已有入口和实际任务，不因目录陌生就重建结构。

## 新项目

按[冷启动说明](references/onboarding-protocol.md)确认项目根。用户指定的新目录尚不存在时按需创建。从本 Skill 所在目录运行以下命令。

```sh
python -X utf8 -B scripts/bootstrap_git.py --root "<项目根目录>" --init-project
```

独立新项目默认建立本地 Git、忽略规则和缺失的 [AGENTS.md](assets/templates/AGENTS.md.template)。脚本只做基础设置。将用户已确认的项目用途、真实入口和特殊交付约束写进指南。探索方向保持开放，资料不足时不编造。已有仓库、父仓子目录和工作树沿用原布局。用户明确不要 Git 时跳过脚本。

让全局指令负责个人习惯，项目指南只留项目特例和其他协作者必须知道的边界。通用研究方法交给 `research` 等适用 Skill，无需复制全文或安装新技能。按需创建背景和索引，优先复用 README 等已有入口。不预建空目录、`current_work.md` 或同类进度总表。

## 已有项目

- 只审计时只读，沿真实任务检查现稿、引用、权限和交接。需要目录概览时用 `python -X utf8 -B scripts/inspect_project.py --root "<项目根目录>"`。
- 明确要求修复时，按[迁移说明](references/migration.md)处理唯一信息、引用和使用方。依据[资料归属](references/governance-model.md)修复冲突，沿用已有职责和工具依赖。
- [临时目录与资产](references/asset-placement.md)适用于迁移和收尾。不要将旧工作区、独立仓库、未验收草稿或唯一备份当作可丢弃缓存。
- [协作与交付](references/collaboration.md)适用于并行修改、Git 基线和外部交付。分工不扩大授权，初始化不包含暂存、提交、配置远端或推送。

## 验收

新建独立仓库运行 `python -X utf8 -B scripts/validate_project_os.py --root "<项目根目录>" --new-project`。已有项目或不使用 Git 时去掉 `--new-project`，按需用 `--route` 检查被修改的入口。用[真实任务试走](references/validation-rubric.md#try-the-work)一次讨论和一次交接。确认可从项目资料找到现稿和验收依据，临时目录移除后仍可接续。报告实际改动、Git 状态和未核实的部分。
