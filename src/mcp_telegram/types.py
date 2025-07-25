"""Types for MCP Telegram Server"""

import typing

from datetime import datetime
from enum import Enum

from pydantic import BaseModel
from telegram import Message as TelegramMessage # Rename to avoid conflict with local Message class
from telegram import User, Chat, Document, PhotoSize, Video, Audio, Voice, VideoNote, Sticker


class DialogType(Enum):
    """The type of a dialog."""

    USER = "user"
    GROUP = "group"
    CHANNEL = "channel"
    BOT = "bot"


class Dialog(BaseModel):
    id: int
    """The ID of the dialog."""
    title: str
    """The title of the dialog."""
    username: str | None = None
    """The username of the dialog."""
    phone_number: str | None = None
    """The phone number of the dialog."""
    type: DialogType
    """The type of the dialog."""
    unread_messages_count: int
    """The number of unread messages in the dialog."""
    can_send_message: bool
    """Whether the user can send messages to the dialog."""


class Media(BaseModel):
    """A media object."""

    media_id: str # file_id is a string in Bot API
    """The ID of the media."""
    mime_type: str | None = None
    """The MIME type of the media."""
    file_name: str | None = None
    """The name of the file."""
    file_size: int | None = None
    """The size of the file."""

    @staticmethod
    def from_telegram_message(message: TelegramMessage) -> typing.Union["Media", None]:
        """Convert a `telegram.Message` object to a `Media` object."""
        file_id = None
        mime_type = None
        file_name = None
        file_size = None

        if message.document:
            file_id = message.document.file_id
            mime_type = message.document.mime_type
            file_name = message.document.file_name
            file_size = message.document.file_size
        elif message.photo:
            # Get the largest photo size
            if message.photo: # List of PhotoSize
                largest_photo = max(message.photo, key=lambda p: p.file_size or 0)
                file_id = largest_photo.file_id
                # mime_type and file_name are not directly available for photos via Bot API, usually jpg
                mime_type = "image/jpeg"
                file_size = largest_photo.file_size
        elif message.video:
            file_id = message.video.file_id
            mime_type = message.video.mime_type
            file_name = message.video.file_name
            file_size = message.video.file_size
        elif message.audio:
            file_id = message.audio.file_id
            mime_type = message.audio.mime_type
            file_name = message.audio.file_name
            file_size = message.audio.file_size
        elif message.voice:
            file_id = message.voice.file_id
            mime_type = message.voice.mime_type
            file_name = None # voice notes don't have file_name
            file_size = message.voice.file_size
        elif message.video_note:
            file_id = message.video_note.file_id
            mime_type = message.video_note.mime_type
            file_name = None # video notes don't have file_name
            file_size = message.video_note.file_size
        elif message.sticker:
            file_id = message.sticker.file_id
            mime_type = message.sticker.mime_type
            file_name = None # stickers don't have file_name
            file_size = message.sticker.file_size

        if file_id:
            return Media(
                media_id=file_id,
                mime_type=mime_type,
                file_name=file_name,
                file_size=file_size,
            )

        return None


class DownloadedMedia(BaseModel):
    """A downloaded media object."""

    path: str
    """The path to the downloaded media."""
    media: Media | None # media can be None if download fails or message has no media
    """The media object."""


class Message(BaseModel):
    """A single message from an entity."""

    message_id: int
    """The ID of the message."""
    sender_id: int | None = None
    """The ID of the user who sent the message."""
    message: str | None = None # Changed to message to avoid conflict with class name
    """The message text."""
    outgoing: bool | None = None # Bot API messages do not always have an 'outgoing' attribute directly
    """Whether the message is outgoing."""
    date: datetime | None = None
    """The date and time the message was sent."""
    media: Media | None = None
    """The media associated with the message."""
    reply_to: int | None = None
    """The message ID that this message is replying to."""

    @staticmethod
    def from_telegram_message(message: TelegramMessage) -> "Message":
        """Convert a `telegram.Message` object to a `Message` object."""

        sender_id: int | None = None
        if message.from_user:
            sender_id = message.from_user.id
        elif message.sender_chat:
            sender_id = message.sender_chat.id # For channel posts

        media = Media.from_telegram_message(message)
        message_text: str | None = message.text

        reply_to_message_id: int | None = None
        if message.reply_to_message:
            reply_to_message_id = message.reply_to_message.message_id

        return Message(
            message_id=message.message_id,
            sender_id=sender_id,
            message=message_text,
            outgoing=message.from_user.is_bot if message.from_user else None, # A bot's own messages are outgoing
            date=message.date,
            media=media,
            reply_to=reply_to_message_id,
        )


class Messages(BaseModel):
    """A list of messages from an entity and the dialog the messages belong to."""

    messages: list[Message]
    """The list of messages."""
    dialog: Dialog | None = None
    """The dialog the messages belong to."""
