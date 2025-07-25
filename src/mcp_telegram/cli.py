#!/usr/bin/env python3
"""CLI для MCP Telegram сервера."""

import sys
import os
import asyncio
import typer

# Устанавливаем переменные окружения для кодировки
os.environ["PYTHONIOENCODING"] = "utf-8"
os.environ["PYTHONUTF8"] = "1"

# Добавляем путь к модулю
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from mcp_telegram.server import mcp

app = typer.Typer()

@app.command()
def start():
    """Запускает MCP Telegram сервер."""
    print("Создаем FastMCP сервер...")
    print("FastMCP сервер создан")
    
    try:
        print("Запускаем MCP сервер через stdio...")
        # Запускаем MCP сервер
        asyncio.run(mcp.run_stdio_async())
    except KeyboardInterrupt:
        print("Сервер остановлен пользователем")
    except Exception as e:
        print(f"Ошибка запуска сервера: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

@app.command()
def version():
    """Показывает версию."""
    print("MCP Telegram Server v1.0.0")

@app.command()
def tools():
    """Показывает доступные инструменты."""
    async def list_tools():
        try:
            tools = await mcp.list_tools()
            print(f"Доступно инструментов: {len(tools)}")
            for tool in tools:
                print(f"- {tool.name}: {tool.description}")
        except Exception as e:
            print(f"Ошибка при получении инструментов: {e}")
    
    asyncio.run(list_tools())

if __name__ == "__main__":
    app()
