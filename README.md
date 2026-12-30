# Погода по городам России — статический сервис на GitHub Pages

Сервис отдаёт текущую погоду и прогноз на сегодня/завтра для **1117 городов
России** в виде статических JSON-файлов. Данные получаются с открытого API
[Open-Meteo](https://open-meteo.com/) через GitHub Actions и публикуются на
GitHub Pages без серверной части и API-ключей.

- Сайт: **https://kostya4000.github.io/weather_service/**
- API: **https://kostya4000.github.io/weather_service/api/v1/**
- Обновление: примерно каждые 30 минут (GitHub Actions проверяет свежесть
  каждые 5 минут и пересобирает данные, если им больше 25 минут; сам планировщик
  GitHub может задерживать запуски)
- Города: `data/cities.json` (1117 городов, стабильные латинские `id`)

> GitHub Pages отдаёт сайт только по HTTPS: HTTP-запросы получают
> `301 Moved Permanently` на HTTPS. Для устройств без TLS (ESP8266 или
> сборки ESP32 без WiFiClientSecure) workflow дополнительно публикует те же
> файлы в ветку `weather-data`; их можно читать по HTTP через
> `http://rawcdn.githack.com/kostya4000/weather_service/weather-data/...`,
> например:
> `http://rawcdn.githack.com/kostya4000/weather_service/weather-data/api/v1/weather/izhevsk.json`.
>
> `rawcdn.githack.com` кэширует содержимое ветки по пути (immutable), поэтому
> workflow также публикует снимок в отдельную ветку `weather-data-YYYYMMDDHHMM`
> на каждый получасовой слот UTC (`weather-data-202612300600` и т.п.) и удаляет
> ветки старше 3 дней. Клиент без TLS читает ветку текущего/предыдущего слота,
> чтобы получать свежие данные, а не закэшированный снимок.

## Как это работает

```
Open-Meteo API (мульти-локационный запрос)
        ↓
GitHub Actions (scripts/build_weather.py)
        ↓
статические файлы dist/
  index.html, app.js, style.css, favicon.svg
  api/v1/index.json
  api/v1/cities/index.json
  api/v1/nearest.json
  api/v1/weather/<city-id>.json
        ↓
GitHub Pages (artifact deploy)
```

Сборка проверяется офлайн-тестом `scripts/test_build.py` с mock-API, затем
делается реальный запрос к Open-Meteo. Если Open-Meteo недоступен, workflow
не публикует неполные данные — остаётся предыдущий успешный деплой.

## API

Базовый адрес:

```
https://kostya4000.github.io/weather_service
```

Все пути ниже относительны базового адреса.

### Список городов

```http
GET /api/v1/cities/index.json
```

Возвращает JSON-массив из 1117 объектов:

```json
{
  "id": "moskva",
  "name": "Москва",
  "region": "Москва",
  "federal_district": "Центральный",
  "latitude": 55.754047,
  "longitude": 37.620405,
  "population": 11514330
}
```

`id` — стабильный латинский идентификатор для URL. У городов с одинаковыми
названиями к базовому `id` добавляется регион, например:
`kirov` (Кировская область) и `kirov-kaluzhskaya` (Калужская область),
`sovetsk` (Калининградская область) и `sovetsk-kirovskaya`.

### Погода города

```http
GET /api/v1/weather/<id>.json
```

Пример: `https://kostya4000.github.io/weather_service/api/v1/weather/moskva.json`

```json
{
  "id": "moskva",
  "city": "Москва",
  "region": "Москва",
  "federal_district": "Центральный",
  "latitude": 55.754047,
  "longitude": 37.620405,
  "timezone": "Europe/Moscow",
  "updated": "2026-12-29T17:45:00Z",
  "current": {
    "time": "2026-12-29T20:45",
    "temperature": -3.2,
    "feels_like": -6.4,
    "humidity": 78,
    "wind": 3.1,
    "weather_code": 3,
    "condition": "overcast"
  },
  "today": {
    "date": "2026-12-29",
    "temperature_min": -5.0,
    "temperature_max": -1.0,
    "precipitation_probability": 35,
    "weather_code": 3,
    "condition": "overcast"
  },
  "tomorrow": {
    "date": "2026-12-30",
    "temperature_min": -7.0,
    "temperature_max": -2.0,
    "precipitation_probability": 40,
    "weather_code": 71,
    "condition": "snow"
  }
}
```

Единицы: температура — °C, ветер — м/с, влажность и вероятность осадков — %.
`condition` — строковый код состояния:

`clear`, `mainly_clear`, `partly_cloudy`, `overcast`, `fog`, `drizzle`,
`freezing_drizzle`, `rain`, `freezing_rain`, `snow`, `snow_grains`,
`rain_showers`, `snow_showers`, `thunderstorm`, `thunderstorm_hail`,
`unknown`.

`weather_code` — исходный WMO-код Open-Meteo.

### Метаданные

```http
GET /api/v1/index.json
```

Содержит версию API, время генерации, количество городов, единицы измерения и
ссылки на эндпоинты.

### Примеры

```bash
curl -s https://kostya4000.github.io/weather_service/api/v1/weather/moskva.json
curl -s https://kostya4000.github.io/weather_service/api/v1/cities/index.json
```

## Локальная сборка

Нужен только Python 3.10+ (стандартная библиотека, без pip-зависимостей).

```bash
# 1. (необязательно) Пересобрать data/cities.json из data/cities_ru.csv
python3 scripts/prepare_cities.py

# 2. Офлайн-тест сборки с mock API (1117 городов, 0 внешних запросов)
python3 scripts/test_build.py

# 3. Реальная сборка в dist/ (нужен доступ к api.open-meteo.com)
python3 scripts/build_weather.py --out dist

# 4. Локальный просмотр
python3 -m http.server 8000 --directory dist
```

Скрипт `build_weather.py` поддерживает параметры `--api-url`, `--batch-size`
(по умолчанию 300 городов на запрос), `--locations-per-minute` (600),
`--delay` (пауза 65 с при исчерпании лимита), `--timeout`, `--retries`.
Бесплатный лимит Open-Meteo — 600 локаций в минуту, а слишком длинный URL
отклоняется с `414`, поэтому 1117 городов загружаются батчами по 300:
два батча подряд (600 городов), пауза, затем ещё два. При `429`
учитывается заголовок `Retry-After`.

## Публикация на GitHub Pages

Workflow `.github/workflows/pages.yml` запускается на push в `main`, по
расписанию каждые 5 минут и вручную (`workflow_dispatch`).
`scripts/should_build.py` проверяет `generated_at` опубликованного
`api/v1/index.json`: если данным меньше 25 минут, сборка и деплой
пропускаются. Так как GitHub Actions `schedule` может задерживать запуски на
часы (особенно в 2026 году), частый опрос повышает шанс своевременного
обновления; для строгого расписания нужен внешний триггер, вызывающий
`workflow_dispatch`.

Для публикации в настройках репозитория должно быть включено:
**Settings → Pages → Build and deployment → Source: GitHub Actions**.
После включения запустите workflow **Build and deploy weather service**
(вкладка Actions → Run workflow) или сделайте push.

## Структура репозитория

```
.
├── .github/workflows/pages.yml   # сборка и деплой на GitHub Pages
├── data/
│   ├── cities_ru.csv             # исходный справочник hflabs/city
│   ├── cities.json               # 1117 городов с id и координатами
│   └── SOURCES.md                # источники и лицензии данных
├── scripts/
│   ├── prepare_cities.py         # CSV → cities.json
│   ├── build_weather.py          # Open-Meteo → dist/ (сайт + API)
│   └── test_build.py             # офлайн-тест с mock API
├── site/
│   ├── index.html                # веб-интерфейс поиска и погоды
│   ├── app.js
│   ├── style.css
│   └── favicon.svg
├── LICENSE                       # MIT (код)
└── README.md
```

## Данные и лицензии

- Погода: [Open-Meteo.com](https://open-meteo.com/) — бесплатный API без
  ключа, данные по лицензии CC BY 4.0; сервис некоммерческий.
- Города: справочник [hflabs/city](https://github.com/hflabs/city)
  (1117 городов, Википедия + DaData.ru), лицензия CC BY-SA 4.0.
  Подробнее в [`data/SOURCES.md`](data/SOURCES.md).
- Код сервиса — MIT, см. [`LICENSE`](LICENSE).
