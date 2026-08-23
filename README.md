# chat_memory_ui

`chat_memory` 的专用只读 AstrBot Plugin Page。

## 功能

- 记录数、UMO、会话、用户、状态和内容类型统计
- 正文、At/Reply 关系、昵称、用户 ID、消息 ID、`turn_id` 全文查询
- UMO / CID / 用户 / Persona / role / `llm_status` / `content_kind` / 平台 / 时间范围筛选
- 九个下拉筛选器双向联动；用户昵称取当前筛选范围内最后一次出现的非空值
- 工具调用查询（ChatMemory 1.2.2+ schema v4）：工具名、UMO / CID / turn_id、时间范围筛选，
  参数与返回文本展示；旧版数据库自动降级
- 历史媒体回看（ChatMemory 1.3.0+ schema v5）：详情页媒体画廊展示图片缩略图（双击看原图）、
  语音/视频内嵌播放、全部媒体一键下载；未归档显示占位
- 数据概览内修改数据库路径与主库快照回退策略，设置保存在 AstrBot 插件存储中
- 仅看完整配对轮次、分页、单条完整字段与关系数据查看
- WAL 感知的只读访问；迁移数据的 WAL/SHM 与主库不一致时，可回退主库快照并显示警告

插件不会注册聊天命令，不会修改、清理、迁移或修复 `chat_memory.db`。

## 安装

将 `chat_memory_ui` 目录放入 AstrBot 的 `data/plugins/`，同时安装并启用 `chat_memory`。
重启后在插件卡片中打开 `explorer` 页面。

默认读取 `data/plugin_data/chat_memory/chat_memory.db`。如果数据库位于自定义位置，
在“数据概览 → 数据源设置”中填写 AstrBot 服务器上的绝对路径。插件不使用
AstrBot 的独立配置页面；每页数量直接在查询页选择。

## 数据迁移注意

ChatMemory 使用 WAL。运行中不要只复制主库，也不要分别复制不同时间点的
`.db` / `.db-wal` / `.db-shm`。推荐停止 AstrBot 后复制，或在源环境使用 SQLite
`backup()` API 生成一致快照。
