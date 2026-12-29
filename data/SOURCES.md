# Источники данных

## Города

`cities_ru.csv` — справочник городов России из проекта
[`hflabs/city`](https://github.com/hflabs/city) (1117 городов, данные Википедии
и DaData.ru). Лицензия:
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

Файл `cities.json` сгенерирован из `cities_ru.csv` скриптом
`scripts/prepare_cities.py`: добавлены стабильные латинские `id`, исправлены
пустые названия городов (Москва, Санкт-Петербург, Севастополь и др.),
дублирующимся названиям добавлен суффикс региона.

## Погода

Данные Open-Meteo: <https://open-meteo.com/>.
Бесплатный API для некоммерческого использования, без API-ключа;
погодные данные предоставляются по лицензии
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
