# Android AI Agent (Termux, Python)

Автономный AI-агент для Android в Termux без root.

## Структура

- `core/` — ядро цикла агента.
- `ai/` — LLM-клиент, reasoning, planner.
- `memory/` — short-term + SQLite/JSON long-term.
- `actions/` — исполняемые Android/Termux действия.
- `android/` — запуск и логирование системных команд.
- `services/` — daemon/watchdog-механика.
- `voice/` — STT/TTS слой.
- `config/` — конфигурация.
- `utils/` — логгер и вспомогательные части.
- `main.py` — entrypoint.

## Запуск

```bash
pkg update -y
pkg install -y python termux-api
pip install -r requirements.txt
python main.py --config config/agent.json --goal "Открой Telegram и покажи toast"
```

Daemon режим:

```bash
python main.py --config config/agent.json --daemon --interval 90
```

## Примеры системных команд

```bash
termux-wake-lock
termux-notification --title "Agent" --content "Started"
termux-speech-to-text
termux-tts-speak -l ru-RU "Задача выполнена"
input tap 540 1800
input text hello%sworld
am start -a android.settings.SETTINGS
dumpsys window | grep mCurrentFocus
adb shell input swipe 100 1000 800 1000 250
```

## Конфиг LLM

`config/agent.json`:

- `provider=hf` для HuggingFace Inference API.
- `provider=llama.cpp` для локальной gguf модели через `llama-cli`.
