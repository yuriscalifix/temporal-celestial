# KNR Auto Catalog Scraper & Updater

Автоматизована система для збору та оновлення каталогу запчастин KNR Auto.

## 🎯 Можливості

- ⚡ **Швидкий скрейпінг**: 40 паралельних запитів
- 🔄 **Інкрементальні оновлення**: Відстеження змін цін та наявності
- 📊 **Детальна звітність**: Нові, оновлені, видалені товари
- 🎯 **JSON-LD парсинг**: Структуровані дані з сайту
- 🛡️ **Надійність**: Автоматичні повторні спроби при помилках
- 📈 **Progress bars**: Візуалізація прогресу

## 📦 Встановлення

```bash
pip install aiohttp beautifulsoup4 lxml tqdm pydantic
```

## 🚀 Використання

### Повний скрейпінг (перший запуск)

Зібрати весь каталог (~969 товарів):

```bash
python -m app.scraper.main
```

**Час виконання**: ~5-10 хвилин  
**Результат**: `data/catalog/all_products.jsonl`

### Тестовий запуск

Зібрати перші 10 товарів для тесту:

```bash
python -m app.scraper.main --limit 10
```

### Оновлення каталогу

Оновити існуючий каталог (ціни, наявність, нові товари):

```bash
python -m app.scraper.updater
```

**Що відстежується**:
- 📈 **Зміни цін**: Збільшення / зниження
- 📦 **Зміна наявності**: В наявності → Під замовлення
- 🆕 **Нові товари**: Додані на сайт
- 🗑️ **Видалені**: Зняті з продажу

**Результат**:
- Оновлений `all_products.jsonl`
- Backup попередньої версії
- `changelog.json` з детальним звітом

## 📁 Структура даних

```
data/catalog/
├── all_products.jsonl              # Всі товари
├── meta.json                        # Метадані скрейпінгу
├── changelog.json                   # Історія змін
├── all_products.backup.*.jsonl     # Бекапи
└── categories/                      # Товари по категоріях
    ├── jac/
    │   └── jac-n56.jsonl
    └── faw/
        └── faw-1031.jsonl
```

### Формат Product

```json
{
  "id": "product-slug",
  "sku": "12345",
  "name": "Фільтр масляний JAC N56",
  "url": "https://knr.net.ua/ua/...",
  "price": 252.0,
  "price_old": null,
  "stock_status": "✅ В наявності",
  "stock_available": true,
  "images": ["https://..."],
  "description": "...",
  "attributes": {},
  "category_path": ["Запчастини до вантажівок", "JAC"],
  "brand": "JAC",
  "model": "N56",
  "scraped_at": "2025-11-24T01:30:00"
}
```

## ⚙️ Налаштування

`app/scraper/config.py`:

```python
CONCURRENCY_LIMIT = 40  # Паралельні запити
RETRY_ATTEMPTS = 3       # Повторні спроби
REQUEST_TIMEOUT = 30     # Timeout (секунди)
```

## 🔄 Автоматизація (щотижня)

### Windows (Task Scheduler)

```powershell
# Створити задачу
$action = New-ScheduledTask Action -Execute "python" `
  -Argument "-m app.scraper.updater" `
  -WorkingDirectory "C:\path\to\project"

$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday -At 3am

Register-ScheduledTask -TaskName "KNR Catalog Update" `
  -Action $action -Trigger $trigger
```

### Linux/Mac (Cron)

```bash
# crontab -e
0 3 * * 1 cd /path/to/project && python -m app.scraper.updater
```

## 📊 Статистика

Переглянути статистику останнього скрейпінгу:

```bash
python check_stats.py
```

Вивід:
```
📊 **Статистика скрейпінгу**
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Всього товарів: 969
З SKU: 969/969 (100.0%)
З зображеннями: 969/969 (100.0%)
З брендом: 850/969 (87.7%)
Середня ціна: 2436.48 грн
```

## 🛠️ Розробка

### Тестування парсера

```python
from app.scraper.parser import parse_product_page

html = open('test.html').read()
product = parse_product_page(html, 'https://...')
print(product)
```

### Додавання нових полів

1. Оновити `app/scraper/models.py`
2. Додати логіку в `app/scraper/parser.py`
3. Запустити `python -m app.scraper.main --limit 5` для тесту

## 📝 Changelog

```json
{
  "updated_at": "2025-11-24T03:30:00",
  "new_products": 15,
  "updated_products": 42,
  "deleted_products": 3,
  "total_products": 969
}
```

## ⚠️ Примітки

- **Rate limiting**: 40 паралельних запитів + backoff при 403
- **404 помилки**: Автоматично пропускаються (видалені товари)
- **Timeout**: 30 секунд з 3 повторними спробами
- **Кодування**: UTF-8 для українських символів

## 📞 Підтримка

При проблемах перевірте:
1. `data/catalog/meta.json` - errors
2. Логи у консолі
3. Backup файли для відновлення
