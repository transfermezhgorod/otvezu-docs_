# Отвезу — междугороднее такси | OTVEZU

[![Site](https://img.shields.io/badge/website-otvezu.com-ffd231)](https://otvezu.com/)

**Отвезу** — сервис заказа такси между городами, трансферов в аэропорты и поездок на курорты России. Рассчитайте предварительную стоимость всего автомобиля, выберите класс и отправьте заявку на официальном сайте.

[Рассчитать стоимость и заказать поездку](https://otvezu.com/#booking) · [English overview](README.en.md)

## Справочник для пассажиров

- [О сервисе и контакты](ABOUT.md)
- [Услуги](SERVICES.md)
- [Классы автомобилей и базовые тарифы](TARIFFS.md)
- [Как оформить заявку](BOOKING.md)
- [Частые вопросы](FAQ.md)
- [Каталог междугородних маршрутов](ROUTES.md)
- [Трансферы в аэропорты](AIRPORTS.md)
- [Поездки на курорты](RESORTS.md)
- [География направлений](REGIONS.md)

## Данные и автоматическое обновление

| Формат | Содержание |
|---|---|
| [routes.json](data/routes.json), [routes.csv](data/routes.csv) | Направленные пары, названия и ссылки |
| [airports.json](data/airports.json), [resorts.json](data/resorts.json) | Подборки трансферов и курортных маршрутов |
| [places.json](data/places.json), [regions.json](data/regions.json) | Известные населённые пункты и регионы |
| [tariffs.json](data/tariffs.json) | Классы, вместимость, базовые ставки |
| [organization.json](data/organization.json), [services.json](data/services.json) | Публичные сведения о сервисе |
| [schema.jsonld](schema.jsonld) | Связанные сущности Organization, WebSite, TaxiService |
| [llms.txt](llms.txt), [llms-full.txt](llms-full.txt) | Краткий и полный справочник для автоматизированного чтения |

Первоначальная подборка содержит 654 маршрута из установленного каталога на 31 октября 2026 года. Актуальность состава отражена в [catalog-meta.json](data/catalog-meta.json). Данные подготовлены 16 декабря 2026 года по доступным материалам проекта. Внешняя проверка текущего сайта была ограничена BotHunt. Для расчёта и заказа используйте официальный сайт.

Состав каталога можно сверять с [sitemap.xml](https://otvezu.com/sitemap.xml) — см. [обновление данных](MAINTENANCE.md). Справочник описывает публичную услугу и не обрабатывает заявки.

[Источник и статус данных](SOURCES.md) · [История обновлений](CHANGELOG.md)
