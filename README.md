# unlimitgen-marketing-pipeline-starter

Планировщик пакетных контент-конвейеров и генератор HTTP-запросов [UnlimitGen](https://unlimitgen.com) для маркетологов, SMM-команд и селлеров маркетплейсов.

> **English summary:** Zero-dependency Python 3.10+ batch workflow planner and HTTP API payload builder for marketing and SMM teams using UnlimitGen (`nano-banana-3`, `eleven_v4`, `gemini-omni-1.2-flash`, `claude-sonnet-5-5`) while respecting hourly quotas and concurrency caps (`5 / 15 / 25` across Creator, Pro, and Business).

## Зачем нужен этот стартер

В UnlimitGen подписка работает по часовым лимитам и ограничению на одновременные задачи (`5` на Creator, `15` на Pro, `25` на Business), а видео учитывается в кредитах за 30-дневный период. Этот скрипт помогает:

- разбить пакет креативов, карточек или роликов на часовые волны без превышения лимита подписки;
- ограничить размер параллельной пачки строго по тарифу (`5 / 15 / 25`);
- собрать готовые JSON-запросы для публичного API `https://api.unlimitgen.com/v1` с уникальным `Idempotency-Key` для каждой задачи;
- объединить в одном плане четыре ключевые модели:
  - текст и сценарии — **Claude Sonnet 5.5** (`claude-sonnet-5-5`),
  - визуалы и фоны — **Nano Banana 3** (`nano-banana-3`),
  - озвучка — **ElevenLabs v4** (`eleven_v4`),
  - короткие видеоклипы — **Gemini Omni 1.2 Flash** (`gemini-omni-1.2-flash`, клипы до 8 с, 720p).

## Сценарии (пресеты)

| Пресет | Что планирует | Документация API и разделы |
| --- | --- | --- |
| `marketplace-cards` | Тексты слайдов и фоны для карточек WB/Ozon (5 слайдов на SKU) | [Генерация изображений](https://unlimitgen.com/docs/api/images), [Текстовый чат](https://unlimitgen.com/docs/api/chat) |
| `reels-campaign` | Сценарии, обложки, дикторская озвучка и короткие 720p-клипы | [Синтез речи](https://unlimitgen.com/docs/api/speech), [Генерация видео](https://unlimitgen.com/docs/api/video) |
| `smm-monthly-pack` | Контент-план на месяц, рекламные креативы и пакетная озвучка | [Генерация изображений](https://unlimitgen.com/docs/api/images), [Синтез речи](https://unlimitgen.com/docs/api/speech), [Подключение MCP](https://unlimitgen.com/docs/mcp) |

## Быстрый старт (офлайн `--dry-run`)

```bash
python3 -B marketing_pipeline_starter.py --dry-run
```

Выбрать конкретный тариф и сценарий:

```bash
python3 -B marketing_pipeline_starter.py --dry-run --plan pro --preset reels-campaign --scale 2
python3 -B marketing_pipeline_starter.py --dry-run --plan business --preset marketplace-cards --scale 10
```

Скрипт работает полностью локально (`"network_calls": 0`), проверяет расчёт для всех трёх тарифов (`creator`, `pro`, `business`) и печатает структурированный JSON с волнами запуска, размером параллельных батчей и примерами запросов к `https://api.unlimitgen.com/v1`.

## Полезные ссылки

- [Тарифы и часовые лимиты UnlimitGen](https://unlimitgen.com/pricing)
- [Документация HTTP API](https://unlimitgen.com/docs/api)
- [Подключение AI-клиентов и n8n по MCP](https://unlimitgen.com/connect)
- [Генерация изображений API](https://unlimitgen.com/docs/api/images), [видео](https://unlimitgen.com/docs/api/video), [синтез речи](https://unlimitgen.com/docs/api/speech), [чат](https://unlimitgen.com/docs/api/chat)
- [Удалённый MCP-сервер UnlimitGen](https://unlimitgen.com/docs/mcp)
- Поддержка: [@Unlimitgen_bot](https://t.me/Unlimitgen_bot) ([unlimitgen.com/support](https://unlimitgen.com/support))

## Лицензия

[MIT](./LICENSE) — Copyright (c) 2026 UnlimitGen.
