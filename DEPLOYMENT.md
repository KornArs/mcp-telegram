# Руководство по развертыванию

## 🚀 Подготовка к публикации на GitHub

### 1. Проверка готовности проекта

Перед публикацией убедитесь, что все файлы готовы:

```bash
# Проверка структуры проекта
ls -la

# Проверка основных файлов
cat README.md | head -20
cat pyproject.toml | head -10
cat CHANGELOG.md | head -10
```

### 2. Настройка GitHub репозитория

#### Создание репозитория
1. Перейдите на [GitHub](https://github.com)
2. Нажмите "New repository"
3. Название: `mcp-telegram`
4. Описание: `MCP Server for Telegram - Connect LLMs to Telegram via Model Context Protocol`
5. Выберите "Public"
6. НЕ инициализируйте с README (у нас уже есть)

#### Настройка репозитория
1. Склонируйте репозиторий локально
2. Добавьте все файлы проекта
3. Настройте GitHub Actions secrets:
   - `BOT_TOKEN` - токен вашего Telegram бота
   - `PYPI_API_TOKEN` - токен для публикации на PyPI

### 3. Настройка GitHub Pages (опционально)

Если хотите создать сайт документации:

1. Перейдите в Settings → Pages
2. Source: "GitHub Actions"
3. Включите GitHub Pages в настройках

### 4. Настройка Dependabot

Dependabot уже настроен в `.github/dependabot.yml`:
- Автоматические обновления зависимостей Python
- Автоматические обновления GitHub Actions
- Игнорирование major версий критичных пакетов

### 5. Настройка безопасности

Включены следующие функции безопасности:
- Secret scanning
- Dependency graph
- Dependabot alerts
- Dependabot security updates

## 📦 Публикация на PyPI

### Подготовка к публикации

1. Обновите версию в `pyproject.toml`
2. Обновите `CHANGELOG.md`
3. Создайте тег: `git tag v0.1.12`
4. Запушьте тег: `git push origin v0.1.12`

### Автоматическая публикация

При создании релиза на GitHub автоматически:
1. Запускаются тесты
2. Собирается пакет
3. Публикуется на PyPI

### Ручная публикация

```bash
# Сборка пакета
uv run python -m build

# Проверка пакета
uv run python -m twine check dist/*

# Публикация на PyPI
uv run python -m twine upload dist/*
```

## 🏷️ Создание релизов

### Автоматическое создание

1. Создайте тег: `git tag v0.1.12`
2. Запушьте тег: `git push origin v0.1.12`
3. GitHub Actions автоматически создаст релиз

### Ручное создание

1. Перейдите в Releases на GitHub
2. Нажмите "Create a new release"
3. Выберите тег
4. Используйте шаблон из `RELEASE_TEMPLATE.md`
5. Загрузите собранные файлы

## 🔧 Настройка CI/CD

### GitHub Actions Workflows

- **test.yml** - тестирование на разных версиях Python
- **publish.yml** - публикация на PyPI при релизе
- **docs.yml** - проверка документации
- **release.yml** - создание релизов
- **version-bump.yml** - автоматическое обновление версии
- **create-tag.yml** - создание тегов
- **update-changelog.yml** - обновление CHANGELOG

### Secrets

Настройте следующие secrets в GitHub:
- `BOT_TOKEN` - токен Telegram бота для тестов
- `PYPI_API_TOKEN` - токен для публикации на PyPI

## 📊 Мониторинг

### Статистика проекта

После публикации отслеживайте:
- Количество звезд
- Количество форков
- Количество загрузок с PyPI
- Issues и Pull Requests

### Аналитика

Настройте:
- GitHub Insights
- PyPI download statistics
- Google Analytics (если есть сайт)

## 🚨 Устранение неполадок

### Проблемы с публикацией

1. **Ошибка аутентификации PyPI**
   - Проверьте `PYPI_API_TOKEN`
   - Убедитесь, что токен имеет права на публикацию

2. **Ошибки в тестах**
   - Проверьте `BOT_TOKEN`
   - Убедитесь, что бот активен

3. **Проблемы с версионированием**
   - Проверьте формат версии в `pyproject.toml`
   - Убедитесь, что тег соответствует версии

### Полезные команды

```bash
# Проверка статуса
git status
git log --oneline -10

# Проверка тегов
git tag -l

# Проверка сборки
uv run python -m build --dry-run

# Проверка пакета
uv run python -m twine check dist/*
```

## 📝 Чек-лист перед публикацией

- [ ] Все тесты проходят
- [ ] Документация обновлена
- [ ] Версия обновлена в `pyproject.toml`
- [ ] CHANGELOG обновлен
- [ ] Лицензия указана
- [ ] README содержит инструкции по установке
- [ ] GitHub Actions настроены
- [ ] Secrets добавлены
- [ ] Теги созданы
- [ ] Релиз готов

---

**Удачи с публикацией! 🚀** 