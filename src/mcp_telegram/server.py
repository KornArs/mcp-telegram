#!/usr/bin/env python3
"""MCP Telegram Server."""

import sys
import os
import asyncio
from contextlib import asynccontextmanager
from dotenv import load_dotenv

# Загружаем переменные из .env файла ПЕРЕД установкой других переменных
load_dotenv()

# Устанавливаем переменные окружения для кодировки
os.environ["PYTHONIOENCODING"] = "utf-8"
os.environ["PYTHONUTF8"] = "1"

from mcp.server.fastmcp import FastMCP
from mcp.server.models import InitializationOptions
from mcp.types import Tool

from mcp_telegram.telegram import Telegram
import re

# Создаем экземпляр Telegram
telegram = Telegram()

def convert_to_html(text: str) -> str:
    """
    Конвертирует Markdown-подобный синтаксис в HTML для Telegram.
    
    Поддерживаемые форматы:
    - **текст** → <b>текст</b> (жирный)
    - *текст* → <i>текст</i> (курсив)  
    - `код` → <code>код</code> (код)
    - [текст](ссылка) → <a href="ссылка">текст</a> (ссылка)
    
    РЕКОМЕНДАЦИЯ: Лучше сразу писать в HTML формате!
    """
    # Заменяем Markdown на HTML теги
    # Сначала обрабатываем жирный текст
    text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
    
    # Затем курсив (но не внутри жирного)
    text = re.sub(r'(?<!<b>)\*([^*]+?)\*(?!</b>)', r'<i>\1</i>', text)
    
    # Код в обратных кавычках
    text = re.sub(r'`([^`]+)`', r'<code>\1</code>', text)
    
    # Обрабатываем ссылки [текст](ссылка)
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', text)
    
    return text

# Проверяем токен из .env файла
bot_token = os.getenv('BOT_TOKEN')
if bot_token:
    print(f"✅ Токен бота загружен (длина: {len(bot_token)})")
else:
    print("❌ Токен бота не найден в .env файле")

@asynccontextmanager
async def app_lifespan(app):
    """Управление жизненным циклом приложения."""
    print("Начинаем app_lifespan...")
    print("MCP Telegram сервер запускается...")
    
    yield
    
    print("MCP Telegram сервер завершается...")

# Создаем FastMCP сервер
mcp = FastMCP("mcp-telegram", lifespan=app_lifespan)

@mcp.tool()
async def send_message(chat_id: str, text: str) -> str:
    """Send a message to a Telegram user, group, or channel.
    
    It allows sending text messages to any Telegram entity (user, group, or channel)
    that the bot has access to.
    """
    try:
        # Создаем бота напрямую без Application
        from telegram import Bot
        from dotenv import load_dotenv
        
        # Загружаем .env файл
        load_dotenv()
        bot_token = os.getenv('BOT_TOKEN')
        
        # Отладочная информация
        if not bot_token:
            # Проверяем все переменные окружения
            env_vars = {k: v for k, v in os.environ.items() if 'BOT' in k or 'TOKEN' in k}
            return f"Error: BOT_TOKEN not found. Available env vars: {env_vars}"
        
        bot = Bot(token=bot_token)
        
        # Конвертируем в HTML
        html_text = convert_to_html(text)
        await bot.send_message(chat_id=chat_id, text=html_text, parse_mode='HTML')
        
        return f"Message sent successfully to {chat_id}"
    except Exception as e:
        return f"Error sending message: {str(e)}"

@mcp.tool()
async def edit_message(chat_id: str, message_id: str, text: str) -> str:
    """Edit a message from a specific entity.
    
    Edits a message from a specific entity (user, group, or channel).
    """
    try:
        application_builder = telegram.create_client()
        application = application_builder.build()
        
        # Конвертируем в HTML
        html_text = convert_to_html(text)
        result = await application.bot.edit_message_text(
            chat_id=chat_id, 
            message_id=int(message_id), 
            text=html_text,
            parse_mode='HTML'
        )
        
        return f"Message {message_id} edited successfully"
    except Exception as e:
        return f"Error editing message: {str(e)}"

@mcp.tool()
async def delete_message(chat_id: str, message_id: str) -> str:
    """Delete messages from a specific entity.
    
    Deletes messages from a specific entity (user, group, or channel).
    """
    try:
        application_builder = telegram.create_client()
        application = application_builder.build()
        
        result = await application.bot.delete_message(
            chat_id=chat_id, 
            message_id=int(message_id)
        )
        
        return f"Message {message_id} deleted successfully"
    except Exception as e:
        return f"Error deleting message: {str(e)}"

@mcp.tool()
async def search_dialogs(query: str, limit: int = 10) -> str:
    """Get recent chat information from updates.
    
    Note: Telegram Bot API doesn't support direct dialog search.
    This tool returns information about recent chats from updates.
    """
    try:
        from telegram import Bot
        from dotenv import load_dotenv
        
        load_dotenv()
        bot_token = os.getenv('BOT_TOKEN')
        if not bot_token:
            return "Error: BOT_TOKEN not found"
        
        bot = Bot(token=bot_token)
        
        # Получаем обновления
        updates = await bot.get_updates()
        
        if not updates:
            return "No recent updates found"
        
        # Собираем информацию о чатах из обновлений
        chats = {}
        for update in updates:
            if update.message and update.message.chat:
                chat = update.message.chat
                chat_id = chat.id
                
                if chat_id not in chats:
                    chat_info = {
                        "id": chat_id,
                        "type": chat.type,
                        "title": chat.title or chat.first_name or "Unknown",
                        "username": chat.username or "No username"
                    }
                    chats[chat_id] = chat_info
        
        # Фильтруем по запросу если указан
        if query.strip():
            filtered_chats = []
            query_lower = query.lower()
            for chat in chats.values():
                if (query_lower in chat["title"].lower() or 
                    query_lower in chat["username"].lower()):
                    filtered_chats.append(chat)
            chats = {chat["id"]: chat for chat in filtered_chats}
        
        if not chats:
            return f"No chats found matching '{query}'"
        
        # Возвращаем результат
        chat_list = list(chats.values())[:limit]
        return f"Found {len(chat_list)} chats: {chat_list}"
        
    except Exception as e:
        return f"Error searching dialogs: {str(e)}"

@mcp.tool()
async def get_draft(entity: str) -> str:
    """Get the draft message for a specific entity.
    
    Finds the draft message for an entity (user, group, or channel).
    """
    try:
        result = await telegram.get_draft(entity)
        return f"Draft for {entity}: {result}"
    except Exception as e:
        return f"Error getting draft: {str(e)}"

@mcp.tool()
async def set_draft(entity: str, text: str) -> str:
    """Set a draft message for a specific entity.
    
    Sets a draft message for an entity (user, group, or channel).
    """
    try:
        result = await telegram.set_draft(entity, text)
        return f"Draft set for {entity}"
    except Exception as e:
        return f"Error setting draft: {str(e)}"

@mcp.tool()
async def get_messages(entity: str, limit: int = 10) -> str:
    """Get recent updates/messages from Telegram.
    
    Note: Telegram Bot API only provides recent updates, not message history.
    """
    try:
        from telegram import Bot
        from dotenv import load_dotenv
        
        load_dotenv()
        bot_token = os.getenv('BOT_TOKEN')
        if not bot_token:
            return "Error: BOT_TOKEN not found"
        
        bot = Bot(token=bot_token)
        
        # Получаем обновления (новые сообщения)
        updates = await bot.get_updates()
        
        if not updates:
            return f"No recent updates found for {entity}"
        
        # Фильтруем обновления по entity если указан
        filtered_updates = []
        for update in updates:
            if update.message and update.message.chat:
                if entity == "all" or str(update.message.chat.id) == entity:
                    filtered_updates.append(update)
        
        if not filtered_updates:
            return f"No updates found for entity {entity}"
        
        # Формируем результат
        result = []
        for update in filtered_updates[:limit]:
            if update.message:
                msg_info = {
                    "id": update.update_id,
                    "from": update.message.from_user.first_name if update.message.from_user else "Unknown",
                    "chat_id": update.message.chat.id,
                    "text": update.message.text or "[Media/Other content]",
                    "date": update.message.date.isoformat() if update.message.date else "Unknown"
                }
                result.append(msg_info)
        
        return f"Found {len(result)} recent updates for {entity}: {result}"
        
    except Exception as e:
        return f"Error getting messages: {str(e)}"

@mcp.tool()
async def media_download(chat_id: str, message_id: str, file_path: str = None) -> str:
    """Download media from a specific message to a unique local file.
    
    Retrieves media from a message and saves it to a local file.
    """
    try:
        # Создаем бота напрямую без Application
        from telegram import Bot
        from dotenv import load_dotenv
        
        # Загружаем .env файл
        load_dotenv()
        bot_token = os.getenv('BOT_TOKEN')
        
        if not bot_token:
            return "Error: BOT_TOKEN not found"
        
        bot = Bot(token=bot_token)
        
        # Преобразуем message_id в int
        message_id_int = int(message_id)
        
        # Получаем сообщение
        message = await bot.forward_message(
            chat_id=await bot.get_me().id,
            from_chat_id=chat_id,
            message_id=message_id_int
        )
        
        # Проверяем наличие медиафайла
        file_id = None
        if message.document:
            file_id = message.document.file_id
        elif message.photo:
            file_id = message.photo[-1].file_id
        elif message.video:
            file_id = message.video.file_id
        elif message.audio:
            file_id = message.audio.file_id
        elif message.voice:
            file_id = message.voice.file_id
        elif message.video_note:
            file_id = message.video_note.file_id
        elif message.sticker:
            file_id = message.sticker.file_id
        
        if not file_id:
            return f"Error: Message {message_id} does not contain downloadable media"
        
        # Получаем файл
        file_obj = await bot.get_file(file_id)
        
        # Создаем путь для сохранения
        from pathlib import Path
        if file_path:
            download_path = Path(file_path)
        else:
            download_path = Path("downloads") / f"media_{message_id_int}.file"
        
        download_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Скачиваем файл
        downloaded_path = await file_obj.download_to_drive(custom_path=str(download_path))
        
        return f"Media downloaded to {downloaded_path}"
    except Exception as e:
        return f"Error downloading media: {str(e)}"

@mcp.tool()
async def message_from_link(link: str) -> str:
    """Get a message from a link.
    
    Retrieves a message from a link.
    !IMPORTANT: This tool requires the user to have access to the message.
    """
    try:
        result = await telegram.message_from_link(link)
        return f"Message retrieved from link: {result}"
    except Exception as e:
        return f"Error getting message from link: {str(e)}"

@mcp.tool()
async def send_photo_with_caption(chat_id: str, photo_url: str, caption: str) -> str:
    """Send a photo with caption to a Telegram chat.
    
    Downloads the photo from URL and sends it with caption to the specified chat.
    """
    try:
        import requests
        from pathlib import Path
        
        # Скачиваем фото
        response = requests.get(photo_url)
        if response.status_code != 200:
            return f"Error downloading photo: HTTP {response.status_code}"
        
        # Сохраняем фото временно
        photo_path = Path("temp_photo.jpg")
        with open(photo_path, "wb") as f:
            f.write(response.content)
        
        # Отправляем фото с подписью
        from telegram import Bot
        from dotenv import load_dotenv
        
        load_dotenv()
        bot_token = os.getenv('BOT_TOKEN')
        if not bot_token:
            return "Error: BOT_TOKEN not found"
        
        bot = Bot(token=bot_token)
        
        with open(photo_path, "rb") as photo:
            # Конвертируем подпись в HTML
            html_caption = convert_to_html(caption)
            await bot.send_photo(
                chat_id=chat_id,
                photo=photo,
                caption=html_caption,
                parse_mode='HTML'
            )
        
        # Удаляем временный файл
        photo_path.unlink()
        
        return f"Photo with caption sent successfully to {chat_id}"
    except Exception as e:
        return f"Error sending photo: {str(e)}"

@mcp.tool()
async def get_bot_groups() -> str:
    """Get information about groups where the bot is added.
    
    Returns information about all chats/groups where the bot has access.
    """
    try:
        from telegram import Bot
        from dotenv import load_dotenv
        
        load_dotenv()
        bot_token = os.getenv('BOT_TOKEN')
        if not bot_token:
            return "Error: BOT_TOKEN not found"
        
        bot = Bot(token=bot_token)
        
        # Получаем информацию о боте
        bot_info = await bot.get_me()
        
        # Получаем обновления для анализа чатов
        updates = await bot.get_updates()
        
        # Собираем информацию о чатах
        chats = {}
        for update in updates:
            if update.message and update.message.chat:
                chat = update.message.chat
                chat_id = chat.id
                
                if chat_id not in chats:
                    chat_info = {
                        "id": chat_id,
                        "type": chat.type,
                        "title": chat.title or chat.first_name or "Unknown",
                        "username": chat.username or "No username",
                        "is_group": chat.type in ["group", "supergroup"],
                        "is_channel": chat.type == "channel",
                        "is_private": chat.type == "private"
                    }
                    chats[chat_id] = chat_info
        
        # Группируем по типам
        groups = [chat for chat in chats.values() if chat["is_group"]]
        channels = [chat for chat in chats.values() if chat["is_channel"]]
        private_chats = [chat for chat in chats.values() if chat["is_private"]]
        
        result = {
            "bot_info": {
                "username": bot_info.username,
                "first_name": bot_info.first_name,
                "id": bot_info.id
            },
            "total_chats": len(chats),
            "groups": groups,
            "channels": channels,
            "private_chats": private_chats
        }
        
        return f"Bot groups info: {result}"
        
    except Exception as e:
        return f"Error getting bot groups: {str(e)}"

@mcp.tool()
async def send_audio(chat_id: str, audio_url: str, caption: str = "", title: str = "", performer: str = "") -> str:
    """Send an audio file to a Telegram chat.
    
    Downloads the audio from URL and sends it to the specified chat.
    """
    try:
        import requests
        from pathlib import Path
        
        # Скачиваем аудио
        response = requests.get(audio_url)
        if response.status_code != 200:
            return f"Error downloading audio: HTTP {response.status_code}"
        
        # Сохраняем аудио временно
        audio_path = Path("temp_audio.mp3")
        with open(audio_path, "wb") as f:
            f.write(response.content)
        
        # Отправляем аудио
        from telegram import Bot
        from dotenv import load_dotenv
        
        load_dotenv()
        bot_token = os.getenv('BOT_TOKEN')
        if not bot_token:
            return "Error: BOT_TOKEN not found"
        
        bot = Bot(token=bot_token)
        
        with open(audio_path, "rb") as audio:
            await bot.send_audio(
                chat_id=chat_id,
                audio=audio,
                caption=caption,
                title=title,
                performer=performer
            )
        
        # Удаляем временный файл
        audio_path.unlink()
        
        return f"Audio sent successfully to {chat_id}"
    except Exception as e:
        return f"Error sending audio: {str(e)}"

@mcp.tool()
async def send_video(chat_id: str, video_url: str, caption: str = "") -> str:
    """Send a video file to a Telegram chat.
    
    Downloads the video from URL and sends it to the specified chat.
    """
    try:
        import requests
        from pathlib import Path
        
        # Скачиваем видео
        response = requests.get(video_url)
        if response.status_code != 200:
            return f"Error downloading video: HTTP {response.status_code}"
        
        # Сохраняем видео временно
        video_path = Path("temp_video.mp4")
        with open(video_path, "wb") as f:
            f.write(response.content)
        
        # Отправляем видео
        from telegram import Bot
        from dotenv import load_dotenv
        
        load_dotenv()
        bot_token = os.getenv('BOT_TOKEN')
        if not bot_token:
            return "Error: BOT_TOKEN not found"
        
        bot = Bot(token=bot_token)
        
        with open(video_path, "rb") as video:
            await bot.send_video(
                chat_id=chat_id,
                video=video,
                caption=caption
            )
        
        # Удаляем временный файл
        video_path.unlink()
        
        return f"Video sent successfully to {chat_id}"
    except Exception as e:
        return f"Error sending video: {str(e)}"

@mcp.tool()
async def send_document(chat_id: str, document_url: str, caption: str = "") -> str:
    """Send a document file to a Telegram chat.
    
    Downloads the document from URL and sends it to the specified chat.
    """
    try:
        import requests
        from pathlib import Path
        
        # Скачиваем документ
        response = requests.get(document_url)
        if response.status_code != 200:
            return f"Error downloading document: HTTP {response.status_code}"
        
        # Сохраняем документ временно
        document_path = Path("temp_document.pdf")
        with open(document_path, "wb") as f:
            f.write(response.content)
        
        # Отправляем документ
        from telegram import Bot
        from dotenv import load_dotenv
        
        load_dotenv()
        bot_token = os.getenv('BOT_TOKEN')
        if not bot_token:
            return "Error: BOT_TOKEN not found"
        
        bot = Bot(token=bot_token)
        
        with open(document_path, "rb") as document:
            await bot.send_document(
                chat_id=chat_id,
                document=document,
                caption=caption
            )
        
        # Удаляем временный файл
        document_path.unlink()
        
        return f"Document sent successfully to {chat_id}"
    except Exception as e:
        return f"Error sending document: {str(e)}"

@mcp.tool()
async def send_poll(chat_id: str, question: str, options: str, is_anonymous: bool = True, allows_multiple_answers: bool = False) -> str:
    """Send a poll to a Telegram chat.
    
    Creates and sends a poll with the specified question and options.
    Options should be comma-separated.
    """
    try:
        from telegram import Bot
        from dotenv import load_dotenv
        
        load_dotenv()
        bot_token = os.getenv('BOT_TOKEN')
        if not bot_token:
            return "Error: BOT_TOKEN not found"
        
        bot = Bot(token=bot_token)
        
        # Разбираем опции
        poll_options = [option.strip() for option in options.split(',')]
        if len(poll_options) < 2:
            return "Error: At least 2 options required"
        if len(poll_options) > 10:
            return "Error: Maximum 10 options allowed"
        
        await bot.send_poll(
            chat_id=chat_id,
            question=question,
            options=poll_options,
            is_anonymous=is_anonymous,
            allows_multiple_answers=allows_multiple_answers
        )
        
        return f"Poll sent successfully to {chat_id}"
    except Exception as e:
        return f"Error sending poll: {str(e)}"

@mcp.tool()
async def get_chat_info(chat_id: str) -> str:
    """Get detailed information about a chat.
    
    Returns information about the chat including type, title, member count, etc.
    """
    try:
        from telegram import Bot
        from dotenv import load_dotenv
        
        load_dotenv()
        bot_token = os.getenv('BOT_TOKEN')
        if not bot_token:
            return "Error: BOT_TOKEN not found"
        
        bot = Bot(token=bot_token)
        
        chat = await bot.get_chat(chat_id)
        
        chat_info = {
            "id": chat.id,
            "type": chat.type,
            "title": chat.title or chat.first_name or "Unknown",
            "username": chat.username or "No username",
            "description": chat.description or "No description",
            "member_count": getattr(chat, 'member_count', 'Unknown'),
            "is_forum": getattr(chat, 'is_forum', False),
            "slow_mode_delay": getattr(chat, 'slow_mode_delay', None),
            "message_auto_delete_time": getattr(chat, 'message_auto_delete_time', None),
            "has_private_forwards": getattr(chat, 'has_private_forwards', False),
            "has_protected_content": getattr(chat, 'has_protected_content', False),
            "has_hidden_members": getattr(chat, 'has_hidden_members', False),
            "has_aggressive_anti_spam_enabled": getattr(chat, 'has_aggressive_anti_spam_enabled', False)
        }
        
        return f"Chat info: {chat_info}"
    except Exception as e:
        return f"Error getting chat info: {str(e)}"

@mcp.tool()
async def get_chat_administrators(chat_id: str) -> str:
    """Get list of administrators in a chat.
    
    Returns information about all administrators in the specified chat.
    """
    try:
        from telegram import Bot
        from dotenv import load_dotenv
        
        load_dotenv()
        bot_token = os.getenv('BOT_TOKEN')
        if not bot_token:
            return "Error: BOT_TOKEN not found"
        
        bot = Bot(token=bot_token)
        
        administrators = await bot.get_chat_administrators(chat_id)
        
        admin_list = []
        for admin in administrators:
            admin_info = {
                "user_id": admin.user.id,
                "user_name": admin.user.first_name,
                "username": admin.user.username or "No username",
                "status": admin.status,
                "custom_title": admin.custom_title or "No custom title",
                "can_manage_chat": getattr(admin, 'can_manage_chat', False),
                "can_delete_messages": getattr(admin, 'can_delete_messages', False),
                "can_manage_video_chats": getattr(admin, 'can_manage_video_chats', False),
                "can_restrict_members": getattr(admin, 'can_restrict_members', False),
                "can_promote_members": getattr(admin, 'can_promote_members', False),
                "can_change_info": getattr(admin, 'can_change_info', False),
                "can_invite_users": getattr(admin, 'can_invite_users', False),
                "can_post_messages": getattr(admin, 'can_post_messages', False),
                "can_edit_messages": getattr(admin, 'can_edit_messages', False),
                "can_pin_messages": getattr(admin, 'can_pin_messages', False)
            }
            admin_list.append(admin_info)
        
        return f"Chat administrators: {admin_list}"
    except Exception as e:
        return f"Error getting chat administrators: {str(e)}"

@mcp.tool()
async def pin_chat_message(chat_id: str, message_id: str, disable_notification: bool = False) -> str:
    """Pin a message in a chat.
    
    Pins a specific message in the chat. Only administrators can pin messages.
    """
    try:
        from telegram import Bot
        from dotenv import load_dotenv
        
        load_dotenv()
        bot_token = os.getenv('BOT_TOKEN')
        if not bot_token:
            return "Error: BOT_TOKEN not found"
        
        bot = Bot(token=bot_token)
        
        await bot.pin_chat_message(
            chat_id=chat_id,
            message_id=int(message_id),
            disable_notification=disable_notification
        )
        
        return f"Message {message_id} pinned successfully in {chat_id}"
    except Exception as e:
        return f"Error pinning message: {str(e)}"

@mcp.tool()
async def unpin_chat_message(chat_id: str, message_id: str) -> str:
    """Unpin a message in a chat.
    
    Unpins a specific message in the chat. Only administrators can unpin messages.
    """
    try:
        from telegram import Bot
        from dotenv import load_dotenv
        
        load_dotenv()
        bot_token = os.getenv('BOT_TOKEN')
        if not bot_token:
            return "Error: BOT_TOKEN not found"
        
        bot = Bot(token=bot_token)
        
        await bot.unpin_chat_message(
            chat_id=chat_id,
            message_id=int(message_id)
        )
        
        return f"Message {message_id} unpinned successfully in {chat_id}"
    except Exception as e:
        return f"Error unpinning message: {str(e)}"

@mcp.tool()
async def send_location(chat_id: str, latitude: float, longitude: float, live_period: int = 0) -> str:
    """Send a location to a Telegram chat.
    
    Sends a location with specified coordinates to the chat.
    """
    try:
        from telegram import Bot
        from dotenv import load_dotenv
        
        load_dotenv()
        bot_token = os.getenv('BOT_TOKEN')
        if not bot_token:
            return "Error: BOT_TOKEN not found"
        
        bot = Bot(token=bot_token)
        
        await bot.send_location(
            chat_id=chat_id,
            latitude=latitude,
            longitude=longitude,
            live_period=live_period if live_period > 0 else None
        )
        
        return f"Location sent successfully to {chat_id}"
    except Exception as e:
        return f"Error sending location: {str(e)}"

@mcp.tool()
async def send_contact(chat_id: str, phone_number: str, first_name: str, last_name: str = "") -> str:
    """Send a contact to a Telegram chat.
    
    Sends contact information to the specified chat.
    """
    try:
        from telegram import Bot
        from dotenv import load_dotenv
        
        load_dotenv()
        bot_token = os.getenv('BOT_TOKEN')
        if not bot_token:
            return "Error: BOT_TOKEN not found"
        
        bot = Bot(token=bot_token)
        
        await bot.send_contact(
            chat_id=chat_id,
            phone_number=phone_number,
            first_name=first_name,
            last_name=last_name
        )
        
        return f"Contact sent successfully to {chat_id}"
    except Exception as e:
        return f"Error sending contact: {str(e)}"