"""Utility functions for the MCP Telegram module."""

import re
import uuid

from pathlib import Path
from typing import Any, Tuple

# Assuming telegram.Message is available after the refactoring of telegram.py
# from telegram import Message # This import will be added later in telegram.py for the Message type


def parse_entity(entity: str) -> int | str:
    """
    Parse a string entity identifier as an integer ID or string username.

    If the string represents a valid integer (potentially negative), it's
    returned as an `int`. Otherwise, the original string (assumed to be
    a username or phone number) is returned.

    Args:
        entity (`str`): The entity (ID, username, phone number, or "me").

    Returns:
        `int | str`: The parsed integer ID or the original string identifier.
    """
    # Telegram Bot API uses integer chat_id for most chats, and string for usernames/channels.
    # For channels with ID (like t.me/c/1234567890), it's usually -100 + channel_id.
    if entity.lstrip("-").isdigit():
        return int(entity)
    return entity


def get_unique_filename(message: Any) -> str:
    """Generate a unique filename for a message media.

    Args:
        message (`Any`): The message object (expected to be telegram.Message).

    Returns:
        `str`: The unique filename.
    """

    unique_prefix = str(uuid.uuid4())
    original_filename = None
    original_suffix = ""

    # Try to extract filename and suffix from different media types
    if message.document:
        if message.document.file_name:
            original_filename = Path(message.document.file_name).stem
            original_suffix = Path(message.document.file_name).suffix
    elif message.photo:
        # For photos, Telegram doesn't provide a filename directly.
        # We can construct one or use a generic name with its file_unique_id.
        # Get the largest photo size
        file_id = message.photo[-1].file_id
        original_filename = f"photo_{file_id}"
        original_suffix = ".jpg" # Assuming JPG, or determine from file_id/mime_type if possible
    elif message.video:
        if message.video.file_name:
            original_filename = Path(message.video.file_name).stem
            original_suffix = Path(message.video.file_name).suffix
        else:
            file_id = message.video.file_id
            original_filename = f"video_{file_id}"
            original_suffix = ".mp4"
    elif message.audio:
        if message.audio.file_name:
            original_filename = Path(message.audio.file_name).stem
            original_suffix = Path(message.audio.file_name).suffix
        else:
            file_id = message.audio.file_id
            original_filename = f"audio_{file_id}"
            original_suffix = ".mp3"
    elif message.voice:
        file_id = message.voice.file_id
        original_filename = f"voice_{file_id}"
        original_suffix = ".ogg" # Common voice note format
    elif message.video_note:
        file_id = message.video_note.file_id
        original_filename = f"video_note_{file_id}"
        original_suffix = ".mp4"
    elif message.sticker:
        file_id = message.sticker.file_id
        original_filename = f"sticker_{file_id}"
        original_suffix = ".webp" # Common sticker format

    if original_filename:
        filename = f"{original_filename}_{unique_prefix}{original_suffix}"
    else:
        # Fallback if no specific media type with name or identifiable ID
        filename = f"download_{message.message_id}_{unique_prefix}"
        # Further refine fallback by trying to get mime_type if available
        if message.effective_attachment and hasattr(message.effective_attachment, 'mime_type'):
            mime_type = message.effective_attachment.mime_type
            if mime_type and '/' in mime_type:
                ext = mime_type.split('/')[1]
                filename += f".{ext}"

    return filename


def parse_telegram_url(url: str) -> Tuple[str | int, int] | None:
    """Parse a Telegram message URL to extract the entity and message ID.

    Handles common formats like:
    - `https://t.me/username/123`
    - `t.me/username/123`
    - `https://telegram.me/username/123`
    - `telegram.me/username/123`
    - `https://t.me/c/1234567890/123`
    - `https://t.me/s/channelusername/123` (public channel message link)

    Args:
        url (`str`): The Telegram URL to parse.

    Returns:
        `tuple[str | int, int] | None`:
            A tuple containing the entity (username or channel_id) and the
            message ID, or None if the URL format is not recognized.
    """
    # Regex to capture the entity (username or channel_id) and message ID
    # Updated pattern to handle public channel links (t.me/s/channelusername/message_id)
    # and convert channel IDs (t.me/c/) to the -100 format for python-telegram-bot
    pattern = r"^(?:https?://)?t(?:elegram)?\.me/(?:(?P<username>[A-Za-z0-9_]+)/(?P<message_id>\d+)|c/(?P<chat_id>\d+)/(?P<chat_message_id>\d+)|s/(?P<channel_username>[A-Za-z0-9_]+)/(?P<channel_message_id>\d+))/?$"

    match = re.match(pattern, url)

    if match:
        captured = match.groupdict()
        entity: str | int | None = None
        message_id: int | None = None

        if captured.get("username"):
            entity = captured["username"]
            message_id = int(captured["message_id"])
        elif captured.get("chat_id"):
            # For python-telegram-bot, channel IDs usually need to be -100 + original ID
            entity = int(f"-100{captured['chat_id']}") # Correct conversion for channel ID
            message_id = int(captured["chat_message_id"])
        elif captured.get("channel_username"):
            entity = captured["channel_username"]
            message_id = int(captured["channel_message_id"])

        if entity is not None and message_id is not None:
            return entity, message_id

    return None
