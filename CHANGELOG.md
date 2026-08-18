# Changelog

本文件只记录 `chat_memory_ui` 各公开版本相对上一基线最终保留下来的变化。

格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/)。

## [1.1.0] - 2026-08-18

### 新增

- 支持 ChatMemory 1.2.2（schema v4）工具调用记录：新增"工具调用"查询页（工具名 / UMO /
  CID / turn_id / 时间筛选，参数与返回文本展示）与只读 API `POST /chat_memory_ui/tools`；
  数据概览增加工具调用指标与工具名分布，旧版数据库自动降级为空。
- 更新插件 logo。

## [1.0.0] - 2026-08-13

### 新增

- 创建 ChatMemory 专用 AstrBot Plugin Page，提供数据概览、近 30 天活动、Role/LLM 状态
  构成、数据库状态、记录查询、分页和单条记录详情。
- 创建只读 SQLite 查询层和 Web API，支持 ChatMemory schema v3、参数化查询、数据库结构
  校验、WAL 感知读取以及 WAL/SHM 不一致时的主库快照回退与页面警告。
- 增加正文、关系数据、昵称、用户 ID、消息 ID 与 `turn_id` 检索，以及 UMO、CID、用户、
  Persona、Role、LLM 状态、内容类型、平台、消息类型、时间范围和完整配对轮次筛选。
- 增加九个数据筛选下拉框的双向联动和数量统计；用户昵称取当前筛选范围内最后一次出现的
  非空值，时间相同时以记录 ID 较大的记录为准。
- 增加数据源 UI，可修改并校验服务器数据库绝对路径、恢复默认路径和设置主库快照回退；
  设置持久化到 AstrBot 插件 KV，不提供独立 `_conf_schema.json` 配置页。
- 增加 AstrBot 4.26.x Plugin Page Bridge 与直接 Fetch 两种响应处理、过期请求隔离、查询条件
  复制、浅色/深色主题、浅色侧边栏和响应式布局。
