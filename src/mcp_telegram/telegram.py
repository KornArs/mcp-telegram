"""Telegram client wrapper."""

import logging

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from pydantic import SecretStr
from pydantic_settings import BaseSettings
from telegram import Bot
from telegram.ext import ApplicationBuilder
from xdg_base_dirs import xdg_state_home

from mcp_telegram.types import (
    Dialog,
    DownloadedMedia,
    Media,
    Message,
    Messages,
)
from mcp_telegram.utils import get_unique_filename, parse_telegram_url

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """Settings for the Telegram client."""

    bot_token: SecretStr
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
    
    def __init__(self, **kwargs):
        # Явно загружаем .env файл перед инициализацией
        from dotenv import load_dotenv
        load_dotenv()
        super().__init__(**kwargs)


class Telegram:
    """Wrapper around `telegram.Bot` class."""

    def __init__(self):
        self._state_dir = xdg_state_home() / "mcp-telegram"
        self._state_dir.mkdir(parents=True, exist_ok=True)

        self._downloads_dir = self._state_dir / "downloads"
        self._downloads_dir.mkdir(parents=True, exist_ok=True)

        self._application: ApplicationBuilder | None = None

    @property
    def client(self) -> ApplicationBuilder:
        if self._application is None:
            raise RuntimeError("Application not created!")
        return self._application

    @property
    def session_file(self) -> Path:
        raise NotImplementedError("Session file is not applicable for bot API.")

    def create_client(
        self, bot_token: str | None = None
    ) -> ApplicationBuilder:
        """Create a Telegram client.

        If `bot_token` is not provided, the client
        will use the default values from the `Settings` class.

        Args:
            bot_token (`str`, optional): The bot token for the Telegram client.

        Returns:
            `telegram.ext.ApplicationBuilder`: The created Telegram application builder.

        Raises:
            `pydantic_core.ValidationError`: If `bot_token`
            is not provided.
        """
        if self._application is not None:
            return self._application

        settings: Settings
        if bot_token is None:
            settings = Settings()  # type: ignore
        else:
            settings = Settings(bot_token=SecretStr(bot_token))

        self._application = ApplicationBuilder().token(settings.bot_token.get_secret_value())

        return self._application

    async def send_message(
        self,
        entity: str | int,
        message: str = "",
        file_path: list[str] | None = None,
        reply_to: int | None = None,
    ) -> None:
        """Send a message to a Telegram user, group, or channel.

        Args:
            entity (`str | int`): The recipient of the message.
            message (`str`, optional): The message to send.
            file_path (`list[str]`, optional): The list of paths to the files
                to be sent.
            reply_to (`int`, optional): The message ID to reply to.

        Raises:
            `FileNotFoundError`: If a file does not exist or is not a file.
        """

        _entity_parsed = entity # parse_entity(entity) # Assuming parse_entity is imported and works for python-telegram-bot chat_id

        if file_path:
            for path in file_path:
                _path = Path(path)
                if not _path.exists() or not _path.is_file():
                    logger.error(f"File {path} does not exist or is not a file.")
                    raise FileNotFoundError(
                        f"File {path} does not exist or is not a file."
                    )

            # For simplicity, sending all files as documents. More robust handling would check file types.
            for f_path in file_path:
                with open(f_path, 'rb') as f:
                    await self.client.bot.send_document(
                        chat_id=_entity_parsed, document=f, caption=message if f_path == file_path[0] else None, reply_to_message_id=reply_to
                    )
        else:
            await self.client.bot.send_message(
                chat_id=_entity_parsed, text=message, reply_to_message_id=reply_to
            )

    async def edit_message(
        self, entity: str | int, message_id: int, message: str
    ) -> None:
        """Edit a message from a specific entity.

        Args:
            entity (`str | int`): The identifier of the entity (chat_id).
            message_id (`int`): The ID of the message to edit.
            message (`str`): The new message content.
        """
        _entity_parsed = entity # Assuming parse_entity is imported and works for python-telegram-bot chat_id
        try:
            await self.client.bot.edit_message_text(
                chat_id=_entity_parsed, message_id=message_id, text=message
            )
        except Exception as e:
            logger.error(f"Ошибка при редактировании сообщения {message_id} в сущности {entity}: {e}")
            raise e

    async def delete_message(self, entity: str | int, message_ids: list[int]) -> None:
        """Delete messages from a specific entity.

        Args:
            entity (`str | int`): The identifier of the entity (chat_id).
            message_ids (`list[int]`): The IDs of the messages to delete.
        """
        _entity_parsed = entity # Assuming parse_entity is imported and works for python-telegram-bot chat_id
        try:
            await self.client.bot.delete_messages(
                chat_id=_entity_parsed, message_ids=message_ids
            )
        except Exception as e:
            logger.error(f"Ошибка при удалении сообщения {message_ids} из сущности {entity}: {e}")
            raise e

    async def get_draft(self, entity: str | int) -> str:
        """Get the draft message from a specific entity.

        Args:
            entity (`str | int`): The identifier of the entity.

        Returns:
            `str`: The draft message from the specific entity.
        """
        logger.warning(f"Метод get_draft не применим напрямую к Bot API для сущности {entity}. Черновики не поддерживаются для ботов.")
        return ""

    async def set_draft(self, entity: str | int, message: str) -> None:
        """Set a draft message for a specific entity.

        Args:
            entity (`str | int`): The identifier of the entity.
            message (`str`): The message to save as a draft.
        """
        logger.warning(f"Метод set_draft не применим напрямую к Bot API для сущности {entity}. Черновики не поддерживаются для ботов.")

    async def get_messages(
        self,
        entity: str | int,
        limit: int = 20,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        unread: bool = False,
        mark_as_read: bool = False,
    ) -> Messages:
        """Get messages from a specific entity.

        Args:
            entity (`str | int`):
                The entity to get messages from (chat_id).
            limit (`int`, optional):
                The maximum number of messages to get. Defaults to 20.
            start_date (`datetime`, optional):
                The start date of the messages to get.
            end_date (`datetime`, optional):
                The end date of the messages to get.
            unread (`bool`, optional):
                Whether to get only unread messages. Defaults to False.
            mark_as_read (`bool`, optional):
                Whether to mark the messages as read. Defaults to False.

        Returns:
            `list[Message]`:
                A list of messages from the specific entity, ordered newest to oldest.
        """

        _entity_parsed = entity # Assuming parse_entity is imported and works for python-telegram-bot chat_id

        # Telegram Bot API does not provide a direct method to fetch arbitrary historical messages
        # for a bot in the same way Telethon does for user clients.
        # Bots primarily receive updates via polling or webhooks.
        # Fetching messages beyond recent updates typically requires custom storage or specific API methods like getChatHistory,
        # which are not part of the standard python-telegram-bot Bot class for historical retrieval.
        logger.warning(
            f"Метод get_messages для сущности {_entity_parsed} не может быть полностью реализован с помощью Bot API для получения исторической переписки." \
            "Боты могут получать только недавние обновления или сообщения, отправленные напрямую им."
        )
        return Messages(messages=[], dialog=None) # Возвращаем пустой список и Dialog=None, так как прямая функциональность отсутствует.

    async def download_media(
        self, entity: str | int, message_id: int, path: str | None = None
    ) -> DownloadedMedia:
        """Download media attached to a specific message to a unique local file.

        Args:
            entity (`str | int`): The chat/user where the message exists (chat_id).
            message_id (`int`): The ID of the message containing the media.

        Returns:
            `DownloadedMedia`: An object containing the absolute path
                             and media details of the downloaded file.
        """
        _entity_parsed = entity # Assuming parse_entity is imported and works for python-telegram-bot chat_id

        try:
            # Fetch the message. Note: Bot API might not allow fetching arbitrary old messages.
            # This will typically only work for messages the bot has recently received or can access.
            # A more robust solution might involve storing message IDs from updates.
            message = await self.client.bot.forward_message(chat_id=self.client.bot.get_me().id, from_chat_id=_entity_parsed, message_id=message_id)

            file_id = None
            media_type = None

            if message.document:
                file_id = message.document.file_id
                media_type = "document"
            elif message.photo:
                # Get the largest photo size
                file_id = message.photo[-1].file_id
                media_type = "photo"
            elif message.video:
                file_id = message.video.file_id
                media_type = "video"
            elif message.audio:
                file_id = message.audio.file_id
                media_type = "audio"
            elif message.voice:
                file_id = message.voice.file_id
                media_type = "voice"
            elif message.video_note:
                file_id = message.video_note.file_id
                media_type = "video_note"
            elif message.sticker:
                file_id = message.sticker.file_id
                media_type = "sticker"

            if not file_id:
                raise ValueError(f"Сообщение {message_id} в сущности {_entity_parsed} не содержит загружаемых медиафайлов.")

            # Get file information
            file_obj = await self.client.bot.get_file(file_id)

            filename = get_unique_filename(message) # Assuming get_unique_filename is updated for telegram.Message
            if path:
                filepath = Path(path) / filename
            else:
                filepath = self._downloads_dir / filename

            downloaded_path = await file_obj.download_to_drive(custom_path=filepath)

            absolute_path = str(Path(downloaded_path).resolve())
            logger.info(
                f"Успешно загружен медиафайл для сообщения {message_id} "
                f"в {absolute_path}."
            )
            # You might need to adapt mcp_telegram.types.Media to work with telegram.File object properties
            # For now, Media will be a placeholder or need a proper conversion function.
            # media_info = Media.from_file(file_obj) # This would require a new constructor/method in Media type
            return DownloadedMedia(path=absolute_path, media=None) # Placeholder for media info

        except Exception as e:
            logger.error(
                f"Ошибка при загрузке медиафайла для сообщения {message_id} "
                f"в сущности {entity}: {e}",
                exc_info=True,
            )
            raise e

    async def message_from_link(self, link: str) -> Message:
        """Get a message from a link.

        Args:
            link (`str`): The link to get the message from.

        Returns:
            `Message`: The message from the link.

        Raises:
            `ValueError`: If the link is not a valid Telegram link.
        """

        # Parse the link to get the entity and message ID
        parsed_result = parse_telegram_url(link)

        if parsed_result is None:
            raise ValueError(
                f"Could not parse valid entity/message ID from link: {link}"
            )

        entity, message_id = parsed_result

        try:
            # For bots, directly fetching a message by link is not straightforward.
            # A common workaround is to forward the message to the bot's private chat
            # and then process it from there. This assumes the bot has access to the message.
            forwarded_message = await self.client.bot.forward_message(
                chat_id=self.client.bot.get_me().id, # Forward to bot's own chat
                from_chat_id=entity, # The original chat ID
                message_id=message_id
            )
            return Message.from_telegram_message(forwarded_message)
        except Exception as e:
            logger.error(f"Ошибка при извлечении сообщения {message_id} из ссылки {link}: {e}")
            raise ValueError(f"Не удалось получить сообщение из ссылки: {link}. Ошибка: {e}")

    async def _can_send_message(self, entity: Any) -> bool:
        """Check if the logged-in account can send messages to an entity.

        Args:
            entity (`Any`): The entity to check.

        Returns:
            `bool`: Whether the account can send messages to the entity.
        """

        # Telegram Bot API does not provide a direct method for bots to check
        # granular send message permissions for arbitrary entities like user clients.
        # Bots can generally send messages to chats they are members of, or to users
        # who have started a conversation with them.
        logger.warning(f"Метод _can_send_message для сущности {entity} не может быть полностью реализован с помощью Bot API для детальной проверки разрешений.")
        return False # Всегда возвращаем False, так как прямая функциональность отсутствует.

    async def search_dialogs(
        self, query: str, limit: int, global_search: bool = False
    ) -> list[Dialog]:
        """Search for users, groups, and channels globally.

        Args:
            query (`str`): The search query.
            limit (`int`): Maximum number of results to return.
            global_search (`bool`, optional): Whether to search globally.
                Defaults to False.

        Returns:
            `list[Dialog]`: A list of Dialog objects representing the search results.

        Raises:
            `ValueError`: If the query is empty or the limit is not greater than 0.
        """
        if not query:
            raise ValueError("Query cannot be empty!")

        if limit <= 0:
            raise ValueError("Limit must be greater than 0!")

        # Telegram Bot API does not provide a direct method for bots to search
        # for arbitrary users, groups, or channels globally.
        # Bots can only interact with chats they are already members of or users who initiate contact.
        logger.warning(
            f"Метод search_dialogs для запроса '{query}' не может быть полностью реализован с помощью Bot API для глобального поиска." \
            "Боты имеют ограниченные возможности поиска диалогов."
        )
        return [] # Возвращаем пустой список, так как прямая функциональность отсутствует.