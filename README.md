# transcribe-meeting-summary

Claude Code skill для транскрибации записей встреч, интервью и созвонов с последующим созданием структурированного Markdown-резюме.

## Что умеет

- Транскрибирует MP4 и другие форматы, читаемые ffmpeg
- Обрабатывает как всю запись, так и конкретный временной диапазон
- Создаёт резюме с решениями, следующими шагами и открытыми вопросами
- При необходимости извлекает кадры из видео для уточнения визуального контекста
- Сохраняет итоговый документ в папку `docs/` текущего проекта

## Поддерживаемые агенты

| Файл | Агент |
|---|---|
| `agents/openai.yaml` | OpenAI Codex / ChatGPT |
| `agents/claude.yaml` | Claude Code (Anthropic) |
| `agents/gemini.yaml` | Gemini Code Assist |
| `agents/cursor.yaml` | Cursor |

## Бэкенды транскрибации

Скрипт автоматически выбирает бэкенд:

1. **Облачный API** — если задан `OPENROUTER_API_KEY` или `OPENAI_API_KEY`, используется Whisper API (OpenRouter или OpenAI). Работает на любой платформе без локальных зависимостей.
2. **Локальный транскрибер** — если ключей нет, запускается `media-transcriber` по пути `MEDIA_TRANSCRIBER_HOME` (только Windows).

## Настройка окружения

Скопируй `.env.example` → `.env` и заполни нужные переменные:

```bash
cp .env.example .env
```

| Переменная | По умолчанию | Описание |
|---|---|---|
| `OPENROUTER_API_KEY` | — | Ключ OpenRouter |
| `OPENAI_API_KEY` | — | Ключ OpenAI (альтернатива) |
| `TRANSCRIBE_API_BASE` | `https://api.openai.com/v1` | Базовый URL API |
| `TRANSCRIBE_MODEL` | `openai/whisper-large-v3-turbo` | Модель транскрибации |
| `TRANSCRIBE_LANGUAGE` | `ru` | Язык по умолчанию |
| `TRANSCRIBE_PROMPT` | — | Подсказка для модели |
| `TRANSCRIBE_REQUEST_FORMAT` | `json` | Формат ответа API |
| `MEDIA_TRANSCRIBER_HOME` | `C:\Users\PC\Videos\media-transcriber` | Путь к локальному транскрибeru |

## Зависимости

- `ffmpeg` — доступен в PATH
- Python 3.10+
- Для облачного режима: `OPENROUTER_API_KEY` или `OPENAI_API_KEY`
- Для локального режима: [media-transcriber](https://github.com/openai/whisper) на Windows

## Использование

Активировать скилл в Claude Code:

```
$transcribe-meeting-summary
```

### Транскрибация диапазона

```bash
python scripts/transcribe_segment.py "recording.mp4" --start 00:00:00 --end 00:14:00 --language ru
```

### Вся запись целиком

```bash
python scripts/transcribe_segment.py "recording.mp4"
```

### Аргументы скрипта

| Аргумент | По умолчанию | Описание |
|---|---|---|
| `input` | — | Путь к медиафайлу (обязательный) |
| `--start` | `00:00:00` | Начало отрезка (HH:MM:SS) |
| `--end` | — | Конец отрезка (абсолютный timestamp) |
| `--language` | `ru` | Язык записи |
| `--artifact-dir` | рядом с источником | Куда складывать транскрипт |
| `--transcriber-home` | из `MEDIA_TRANSCRIBER_HOME` | Путь к локальному транскриберу |

## Структура резюме

Документ сохраняется в `docs/YYYY-MM-DD-call-summary.md` (с суффиксом диапазона, если обработан фрагмент).

Разделы по необходимости:

- **Контекст** — фон встречи
- **Краткое резюме** — суть за 3–5 предложений
- **Обсуждённые процессы или функции**
- **Решения** — только подтверждённые, отдельно от предложений
- **Следующие шаги** — с ответственными и сроками, если упомянуты
- **Риски и открытые вопросы**
- **Артефакты** — источник, диапазон, путь к транскрипту, модель, язык, бэкенд

## Структура проекта

```
transcribe-meeting-summary/
├── SKILL.md                  # Описание скилла для Claude Code
├── .env.example              # Шаблон переменных окружения
├── agents/
│   ├── openai.yaml           # OpenAI Codex
│   ├── claude.yaml           # Claude Code
│   ├── gemini.yaml           # Gemini Code Assist
│   └── cursor.yaml           # Cursor
└── scripts/
    └── transcribe_segment.py # Скрипт нарезки и транскрибации
```
