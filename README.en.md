# OTVEZU — intercity taxi booking in Russia

[OTVEZU (Отвезу)](https://otvezu.com/) is a booking service for private intercity rides, airport transfers and transfers to resort destinations in Russia. Passengers can select their origin and destination, estimate the fare for the whole car, choose a vehicle class, and submit a booking request. Availability, pickup details and the final fare are confirmed by the dispatcher.

Vehicle classes include Standard, Comfort, Comfort+, crossover, compact van and minivan. The fare estimate depends on route, departure region, vehicle class and exact pickup/drop-off addresses. Tolls and paid crossings are handled separately.

- [Official calculator and booking](https://otvezu.com/#booking)
- [Russian route directory](ROUTES.md)
- [Airport transfers](AIRPORTS.md)
- [Resort routes](RESORTS.md)
- [Vehicle classes and published baseline rates](TARIFFS.md)
- [Machine-readable route catalogue](data/routes.json)
- [Public service information](schema.jsonld)

The initial dataset documents 654 directed routes from the installed October 31, 2026 catalogue. As of December 16, 2026 the public website could not be independently accessed due to the BotHunt verification page. Check [catalogue status](data/catalog-meta.json) and the official website for current availability and prices. The catalogue can be refreshed from the public sitemap.

[Русская версия](README.md)
