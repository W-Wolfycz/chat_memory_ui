"""Authenticated Plugin Page API for ChatMemory UI."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Awaitable, Callable

from astrbot.api import logger
from quart import request

from .repository import ChatMemoryRepository, DatabaseUnavailableError


PLUGIN_NAME = "chat_memory_ui"
RepositoryUpdater = Callable[
    [str, bool], Awaitable[tuple[ChatMemoryRepository, dict[str, Any]]]
]


class ChatMemoryUiWebApi:
    def __init__(
        self,
        context,
        repository: ChatMemoryRepository,
        *,
        default_database_path: str | Path | None = None,
        repository_updater: RepositoryUpdater | None = None,
    ) -> None:
        self.context = context
        self.repository = repository
        self.default_database_path = Path(
            default_database_path or repository.db_path
        ).resolve(strict=False)
        self.repository_updater = repository_updater

    async def about(self):
        return _ok(
            {
                "name": PLUGIN_NAME,
                "display_name": "ChatMemory 查询台",
                "version": "1.1.0",
                "read_only": True,
                "default_page_size": self.repository.default_page_size,
                "max_page_size": self.repository.max_page_size,
                "timezone": str(self.repository.timezone),
            }
        )

    async def settings(self):
        return _ok(self._settings_payload())

    async def update_settings(self):
        payload = await _json_body()
        if payload is None:
            return _error("请求体必须是 JSON 对象", 400)
        if self.repository_updater is None:
            return _error("当前插件实例不支持保存 UI 设置", 503)

        database_path = str(payload.get("database_path", "") or "").strip()
        if len(database_path) > 4096:
            return _error("数据库路径过长", 400)
        immutable_fallback = payload.get("immutable_fallback", True)
        if not isinstance(immutable_fallback, bool):
            return _error("主库快照回退选项必须是布尔值", 400)
        return await self._call(
            self._apply_settings, database_path, immutable_fallback
        )

    async def health(self):
        return await self._call(self.repository.health)

    async def overview(self):
        return await self._call(self.repository.overview)

    async def facets(self):
        filters = {
            key: request.args.get(key, None)
            for key in (
                "umo",
                "conversation_id",
                "user_id",
                "persona_id",
                "role",
                "llm_status",
                "content_kind",
                "platform_name",
                "message_type",
            )
        }
        return await self._call(self.repository.facets, filters)

    async def query_records(self):
        payload = await _json_body()
        if payload is None:
            return _error("请求体必须是 JSON 对象", 400)
        return await self._call(self.repository.query, payload)

    async def query_tools(self):
        payload = await _json_body()
        if payload is None:
            return _error("请求体必须是 JSON 对象", 400)
        return await self._call(self.repository.tool_records, payload)

    async def record_detail(self):
        raw_id = request.args.get("id", "")
        return await self._call(self.repository.record, raw_id)

    async def _apply_settings(
        self, database_path: str, immutable_fallback: bool
    ) -> dict[str, Any]:
        assert self.repository_updater is not None
        repository, health = await self.repository_updater(
            database_path, immutable_fallback
        )
        self.repository = repository
        return {
            **self._settings_payload(),
            "database": health.get("database", {}),
        }

    def _settings_payload(self) -> dict[str, Any]:
        current = self.repository.db_path.resolve(strict=False)
        return {
            "database_path": str(current),
            "default_database_path": str(self.default_database_path),
            "using_default_path": current == self.default_database_path,
            "immutable_fallback": self.repository.allow_immutable_fallback,
        }

    async def _call(self, operation, *args):
        try:
            return _ok(await operation(*args))
        except ValueError as exc:
            return _error(str(exc), 400)
        except DatabaseUnavailableError as exc:
            logger.warning("[ChatMemoryUI] %s", exc)
            return _error(str(exc), 503)
        except Exception as exc:
            logger.exception("[ChatMemoryUI] 查询 API 异常")
            return _error(f"查询失败：{exc}", 500)

    def register(self) -> None:
        endpoints = (
            ("about", self.about, ["GET"], "ChatMemory UI plugin info"),
            ("settings", self.settings, ["GET"], "ChatMemory UI settings"),
            (
                "settings",
                self.update_settings,
                ["POST"],
                "Update ChatMemory UI settings",
            ),
            ("health", self.health, ["GET"], "ChatMemory database health"),
            ("overview", self.overview, ["GET"], "ChatMemory overview"),
            ("facets", self.facets, ["GET"], "ChatMemory query facets"),
            ("query", self.query_records, ["POST"], "Query ChatMemory records"),
            ("record", self.record_detail, ["GET"], "ChatMemory record detail"),
            ("tools", self.query_tools, ["POST"], "Query ChatMemory tool calls"),
        )
        for path, handler, methods, description in endpoints:
            self.context.register_web_api(
                f"/{PLUGIN_NAME}/{path}", handler, methods, description
            )
        logger.info("[ChatMemoryUI] 已注册 %d 个只读 Web API", len(endpoints))


async def _json_body() -> dict[str, Any] | None:
    try:
        payload = await request.get_json()
    except Exception:
        return None
    return payload if isinstance(payload, dict) else None


def _ok(data: Any) -> dict[str, Any]:
    return {"success": True, "data": data}


def _error(message: str, status: int):
    return {"success": False, "error": str(message)}, status
