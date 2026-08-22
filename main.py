"""AstrBot entry point for the ChatMemory read-only explorer."""

from __future__ import annotations

import asyncio
from datetime import timedelta, timezone as fixed_timezone, tzinfo
from pathlib import Path
from zoneinfo import ZoneInfo

from astrbot.api import logger
from astrbot.api.star import Context, Star, StarTools

from .repository import ChatMemoryRepository
from .web_api import ChatMemoryUiWebApi


PLUGIN_NAME = "chat_memory_ui"
TARGET_PLUGIN_NAME = "chat_memory"


class ChatMemoryUiPlugin(Star):
    """Expose an authenticated Plugin Page for querying ChatMemory records."""

    def __init__(self, context: Context):
        super().__init__(context)
        self.context = context
        self.web_api: ChatMemoryUiWebApi | None = None
        self.default_database_path = self._resolve_default_database_path()
        self.timezone = self._resolve_timezone()
        self._settings_lock = asyncio.Lock()
        self.repository = self._make_repository(self.default_database_path, True)

    async def initialize(self) -> None:
        if not hasattr(self.context, "register_web_api"):
            raise RuntimeError(
                "当前 AstrBot 不支持 Plugin Page Web API，请升级到 4.24.2 或更高版本"
            )
        settings = await self._load_ui_settings()
        try:
            database_path = self._normalize_database_path(
                settings.get("database_path", "")
            )
        except ValueError as exc:
            logger.warning(
                "[ChatMemoryUI] 已保存的数据库路径无效，将使用默认路径：%s", exc
            )
            database_path = self.default_database_path
        immutable_fallback = settings.get("immutable_fallback", True)
        if not isinstance(immutable_fallback, bool):
            immutable_fallback = True
        self.repository = self._make_repository(
            database_path, immutable_fallback
        )
        self.web_api = ChatMemoryUiWebApi(
            self.context,
            self.repository,
            default_database_path=self.default_database_path,
            repository_updater=self._update_repository,
            media_root=self._media_root(),
        )
        self.web_api.register()
        logger.info(
            "[ChatMemoryUI] 只读查询页面已启用，数据库：%s",
            self.repository.db_path,
        )

    def _resolve_default_database_path(self) -> Path:
        registered = self._resolve_registered_chat_memory()
        if registered is not None:
            db_manager = getattr(registered, "db", None)
            runtime_path = getattr(db_manager, "db_path", None)
            if runtime_path:
                return Path(str(runtime_path)).expanduser().resolve(strict=False)

        return (StarTools.get_data_dir(TARGET_PLUGIN_NAME) / "chat_memory.db").resolve(
            strict=False
        )

    def _media_root(self) -> Path:
        """ChatMemory 媒体归档目录（media/<YYYYMM>/<media_id>.<ext>）。"""
        registered = self._resolve_registered_chat_memory()
        if registered is not None:
            archiver = getattr(registered, "media_archiver", None)
            media_dir = getattr(archiver, "media_dir", None)
            if media_dir:
                return Path(str(media_dir)).expanduser().resolve(strict=False)
        return (StarTools.get_data_dir(TARGET_PLUGIN_NAME) / "media").resolve(
            strict=False
        )

    def _normalize_database_path(self, value) -> Path:
        raw = str(value or "").strip()
        if not raw:
            return self.default_database_path
        path = Path(raw).expanduser()
        if not path.is_absolute():
            raise ValueError("数据库路径必须是 AstrBot 服务器上的绝对路径")
        return path.resolve(strict=False)

    def _make_repository(
        self, database_path: str | Path, immutable_fallback: bool
    ) -> ChatMemoryRepository:
        return ChatMemoryRepository(
            database_path,
            timezone=self.timezone,
            default_page_size=50,
            max_page_size=200,
            allow_immutable_fallback=immutable_fallback,
        )

    async def _load_ui_settings(self) -> dict:
        try:
            settings = await self.get_kv_data("ui_settings", {})
        except Exception as exc:
            logger.warning("[ChatMemoryUI] 无法读取 UI 设置，将使用默认值：%s", exc)
            return {}
        return settings if isinstance(settings, dict) else {}

    async def _update_repository(
        self, database_path: str, immutable_fallback: bool
    ) -> tuple[ChatMemoryRepository, dict]:
        async with self._settings_lock:
            normalized_path = self._normalize_database_path(database_path)
            candidate = self._make_repository(
                normalized_path, immutable_fallback
            )
            health = await candidate.health()
            stored_path = (
                ""
                if normalized_path == self.default_database_path
                else str(normalized_path)
            )
            await self.put_kv_data(
                "ui_settings",
                {
                    "database_path": stored_path,
                    "immutable_fallback": immutable_fallback,
                },
            )
            self.repository = candidate
            logger.info(
                "[ChatMemoryUI] UI 已切换只读数据库：%s",
                candidate.db_path,
            )
            return candidate, health

    def _resolve_registered_chat_memory(self):
        try:
            metadata = self.context.get_registered_star(TARGET_PLUGIN_NAME)
        except Exception:
            return None
        for candidate in (
            metadata,
            getattr(metadata, "star", None),
            getattr(metadata, "star_cls", None),
        ):
            if candidate is not None and getattr(candidate, "db", None) is not None:
                return candidate
        return None

    def _resolve_timezone(self) -> tzinfo:
        try:
            timezone_name = str(
                self.context.get_config().get("timezone", "Asia/Shanghai")
            )
            return ZoneInfo(timezone_name)
        except Exception:
            try:
                return ZoneInfo("Asia/Shanghai")
            except Exception:
                return fixed_timezone(timedelta(hours=8), name="Asia/Shanghai")
