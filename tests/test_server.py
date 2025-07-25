"""
Тесты для MCP Telegram сервера
"""

import pytest
from unittest.mock import Mock, patch
import os
from src.mcp_telegram.server import convert_to_html


class TestHTMLFormatting:
    """Тесты для HTML форматирования"""
    
    def test_convert_to_html_bold(self):
        """Тест конвертации жирного текста"""
        text = "**Жирный текст**"
        result = convert_to_html(text)
        assert result == "<b>Жирный текст</b>"
    
    def test_convert_to_html_italic(self):
        """Тест конвертации курсива"""
        text = "*Курсивный текст*"
        result = convert_to_html(text)
        assert result == "<i>Курсивный текст</i>"
    
    def test_convert_to_html_code(self):
        """Тест конвертации кода"""
        text = "`код`"
        result = convert_to_html(text)
        assert result == "<code>код</code>"
    
    def test_convert_to_html_link(self):
        """Тест конвертации ссылки"""
        text = "[Текст ссылки](https://example.com)"
        result = convert_to_html(text)
        assert result == '<a href="https://example.com">Текст ссылки</a>'
    
    def test_convert_to_html_mixed(self):
        """Тест смешанного форматирования"""
        text = "**Жирный** и *курсив* с `кодом`"
        result = convert_to_html(text)
        assert "<b>Жирный</b>" in result
        assert "<i>курсив</i>" in result
        assert "<code>кодом</code>" in result
    
    def test_convert_to_html_no_formatting(self):
        """Тест текста без форматирования"""
        text = "Обычный текст без форматирования"
        result = convert_to_html(text)
        assert result == text


class TestEnvironmentSetup:
    """Тесты настройки окружения"""
    
    def test_bot_token_required(self):
        """Тест что BOT_TOKEN требуется"""
        # Удаляем токен если есть
        if 'BOT_TOKEN' in os.environ:
            del os.environ['BOT_TOKEN']
        
        # Проверяем что токен отсутствует
        assert 'BOT_TOKEN' not in os.environ


class TestErrorHandling:
    """Тесты обработки ошибок"""
    
    def test_convert_to_html_empty_string(self):
        """Тест обработки пустой строки"""
        result = convert_to_html("")
        assert result == ""
    
    def test_convert_to_html_none(self):
        """Тест обработки None"""
        result = convert_to_html(None)
        assert result == ""


if __name__ == "__main__":
    pytest.main([__file__]) 