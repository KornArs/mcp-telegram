#!/usr/bin/env python3
"""Скрипт для мониторинга входящих сообщений к боту."""

import asyncio
import sys
import os
from datetime import datetime

# Добавляем путь к модулю
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from mcp_telegram.telegram import Telegram
from telegram.ext import MessageHandler, filters

async def monitor_bot():
    """Мониторит входящие сообщения к боту."""
    print("Запускаем мониторинг бота...")
    
    application = None
    try:
        # Создаем экземпляр Telegram
        telegram = Telegram()
        print("Telegram клиент создан")
        
        # Создаем приложение
        application = telegram.create_client().build()
        print("Приложение создано")
        
        # Инициализируем приложение
        await application.initialize()
        print("Приложение инициализировано")
        
        # Получаем информацию о боте
        bot_info = await application.bot.get_me()
        print(f"Бот: {bot_info.first_name} (@{bot_info.username})")
        print(f"ID бота: {bot_info.id}")
        
        # Создаем обработчик сообщений
        async def handle_message(update, context):
            """Обрабатывает входящие сообщения."""
            message = update.message
            chat = message.chat
            user = message.from_user
            
            timestamp = datetime.now().strftime("%H:%M:%S")
            
            print(f"[{timestamp}] НОВОЕ СООБЩЕНИЕ:")
            print(f"  От: {user.first_name} (@{user.username})")
            print(f"  Чат: {chat.title or chat.first_name}")
            print(f"  Текст: {message.text}")
            print(f"  ID сообщения: {message.message_id}")
            print("-" * 30)
            
            # Отвечаем на сообщение
            response = f"Привет! Я получил ваше сообщение: '{message.text}'"
            await message.reply_text(response)
            print(f"[{timestamp}] Ответ отправлен")
            print()
        
        # Добавляем обработчик в приложение
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
        print("Обработчик сообщений установлен")
        
        # Запускаем приложение
        await application.start()
        print("Приложение запущено")
        
        print("\n" + "="*50)
        print("МОНИТОРИНГ ВКЛЮЧЕН")
        print("Бот готов принимать сообщения!")
        print("Отправьте сообщение боту @{}".format(bot_info.username))
        print("="*50 + "\n")
        
        print("Ожидаем сообщения... (Ctrl+C для остановки)")
        
        # Запускаем polling для получения обновлений
        await application.updater.start_polling()
        
        # Ждем бесконечно
        try:
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            print("\nОстанавливаем мониторинг...")
        
    except Exception as e:
        print(f"Ошибка: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # Останавливаем приложение
        if application:
            try:
                if hasattr(application, 'updater') and application.updater:
                    await application.updater.stop()
                await application.stop()
                await application.shutdown()
                print("Приложение остановлено")
            except Exception as e:
                print(f"Ошибка при остановке: {e}")

if __name__ == "__main__":
    asyncio.run(monitor_bot()) 