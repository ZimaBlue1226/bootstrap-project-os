# bootstrap-project-os

[中文](README.zh.md) | [English](README.md)

用于建立或重构项目协作机制的 Codex 技能，让不同 agent、设备和会话能接续工作，同时减少重复维护。

从协作者真正要做的事出发。观察他们会从哪里开始、哪些资料决定判断，以及哪里容易丢失交接或重复维护。已有入口足以完成任务时，沿用现状。

## 工作方式

小项目可以只用一个入口和几条链接。已有 README、共享状态表、来源索引或外部执行系统的团队可以继续使用它们。不同专题也可以各自在草稿旁交接。已有共识和理由放在负责它的正文里。需求、设计、实现和实际表现各有相应的依据。

## 使用

```text
使用 $bootstrap-project-os，根据当前项目已有来源建立可持续的协作机制。
```

```text
使用 $bootstrap-project-os 审计当前项目，只报告影响实际协作的问题，不修改文件。
```

```text
使用 $bootstrap-project-os 重构这个旧项目的协作机制。保留有用事实和理由，移除重复维护，并验证冷启动和后续更新是否可用。
```

建立入口时，按需要补齐影响工作的背景。审计只报告问题。修复会在授权范围内修改受影响的资料。

迁移旧项目时先读现行来源，按责任整理成完整的当前正文，再核对引用、工具依赖、独有信息和历史恢复能力，最后退役冗余材料。不会因为文件叫 changelog 就机械删除，也不会把参考项目的业务规则、本机路径或发布约定搬过来。

## 安装与升级

本仓库需要对应 GitHub 访问权限。仓库根目录就是技能包，现有个人技能目录可使用：

```bash
git clone https://github.com/ZimaBlue1226/bootstrap-project-os.git ~/.codex/skills/bootstrap-project-os
```

已经安装时，先核对远端、分支、本地提交和未提交内容。干净且没有本地提交的检出可以 fetch 后快进到指定远端分支；存在本地改进时先保留、核对并整合。

更新技能不等于另一个项目已完成迁移。取得新版技能后，在目标项目执行 Repair。[迁移指南](references/migration.md)负责旧日志和文档的保留、合并与退役方法。

## 检查与验证

脚本使用 Python 3.12 及以上版本和标准库。

```bash
python scripts/inspect_project.py --root <项目根目录>
python scripts/validate_project_os.py --root <项目根目录> --json
python -B -m unittest discover -s scripts/tests -v
```

检查器只读目录元数据，跳过敏感、大资产区域、链接和独立仓库；项目自身有更严格限制时优先遵守。

校验器依次查找 `AGENTS.md`、`README.md`、`CLAUDE.md`，选用第一个现有入口。用 `--route 来源` 可指定其他文档或章节，用 `--route 入口 索引 目标` 检查一条实际路径。已有角色映射仍可使用。填写本包模板后，可以用 `--rendered 文件` 检查遗漏的模板字段。项目按需选择共享交接、背景文档或索引。[校验示例与范围](references/validation-rubric.md)

JSON 保留 `status`、`structure_status`、`semantic_status: not_checked`。退出码 0 表示所查范围通过，1 表示有结构问题，2 表示输入无效。校验器不访问外部来源。

受限环境运行测试时，将进程的标准 `TMP`、`TEMP` 指向可写临时目录。测试会在其中创建并清理隔离的合成项目。

## 维护技能

`SKILL.md` 是 agent 入口；references 保存按场景读取的方法；模板供需要相应文档的项目选用；scripts 负责确定性的检查。这两份 README 面向使用者。

脚本改动要验证对应行为。指令会改变协作方式时，选有代表性的任务做隔离试用，检查实际决策和产物。涉及旧用法时，加入采用旧结构的项目。

分别核对源仓库、已安装副本和远端版本。按授权发布，确认远端实际提交，并说明哪些副本已经更新。
