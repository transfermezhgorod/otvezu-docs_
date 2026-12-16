#!/usr/bin/env python3
"""Render public documentation from the route catalogue. Standard library only."""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'


def load(name):
    return json.loads((DATA / name).read_text(encoding='utf-8'))


def dump(name, data):
    (DATA / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def label(place):
    return place.get('name') or f"Название уточняется ({place['id']})"


def line(route):
    return f"- [{label(route['from'])} → {label(route['to'])}]({route['url']})"


def write(name, text):
    (ROOT / name).write_text(text.rstrip() + '\n', encoding='utf-8')


def render():
    routes = load('routes.json')
    meta = load('catalog-meta.json')
    status = ('Состав URL сверён с sitemap сайта ' + meta['sitemap_checked_on'] + '. Статусы отдельных страниц не проверены.'
              if meta.get('sitemap_checked_on') else
              'Снимок опубликованной подборки от 31.10.2026. Состав текущего sitemap следует сверить перед использованием.')
    airports = [r for r in routes if any(p['id'].startswith('airport-') for p in (r['from'], r['to']))]
    resorts = [r for r in routes if r['category'] == 'resort']
    regions = defaultdict(set)
    groups = defaultdict(list)
    for r in routes:
        groups[label(r['from'])].append(r)
        for p in (r['from'], r['to']):
            if p.get('region') and p.get('name'):
                regions[p['region']].add(p['name'])
    dump('airports.json', airports)
    dump('resorts.json', resorts)
    dump('regions.json', [{'region': region, 'places': sorted(names)} for region,names in sorted(regions.items())])
    with (DATA / 'routes.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['from_id','from','from_region','to_id','to','to_region','category','url'])
        for r in routes:
            a,b = r['from'],r['to']
            writer.writerow([a['id'],a.get('name'),a.get('region'),b['id'],b.get('name'),b.get('region'),r['category'],r['url']])
    write('ROUTES.md', f'# Каталог направлений\n\n{status}\n\nНаправлений в каталоге: **{len(routes)}**. Список — подборка посадочных страниц. Заказ других поездок доступен через [калькулятор](https://otvezu.com/). Обратное направление рассчитывается отдельно.\n\n' + '\n\n'.join('## ' + name + '\n\n' + '\n'.join(map(line,rs)) for name,rs in sorted(groups.items())))
    airport_groups = defaultdict(list)
    for r in airports:
        airport = next(p for p in (r['from'],r['to']) if p['id'].startswith('airport-'))
        airport_groups[label(airport)].append(r)
    write('AIRPORTS.md', '# Трансферы в аэропорты и из аэропортов\n\n' + status + f'\n\nНаправлений с аэропортом в каталоге: **{len(airports)}**. Укажите номер рейса, терминал, время встречи, число пассажиров и багаж. Место посадки и условия ожидания согласуются при заказе.\n\n' + '\n\n'.join('## ' + name + '\n\n' + '\n'.join(map(line,rs)) for name,rs in sorted(airport_groups.items())))
    write('RESORTS.md', '# Такси на курорты\n\n' + status + f'\n\nВ курортной подборке — **{len(resorts)}** направлений. Укажите адрес отеля, базы отдыха или другого места назначения, количество пассажиров и объём багажа. Трансферы из аэропортов приведены в [AIRPORTS.md](AIRPORTS.md).\n\n' + '\n'.join(map(line,resorts)))
    write('REGIONS.md', '# География междугородних поездок\n\n' + status + '\n\nГеография известных точек выбранных страниц. Доступность поездки зависит от дорожного сообщения, конкретных адресов и подтверждения диспетчера.\n\n' + '\n'.join(f'- **{region}** — {", ".join(sorted(names))}' for region,names in sorted(regions.items())))
    tariffs=load('tariffs.json')
    verified = tariffs.get('verified_on')
    rate_status = ('Базовые ставки сверены с опубликованной микроразметкой '+verified+'.' if verified else 'Базовые ставки приведены по доступной редакции сайта. Актуальные значения уточняйте в калькуляторе.')
    write('TARIFFS.md', '# Тарифы междугороднего такси\n\n'+rate_status+'\n\n| Класс | Базовая ставка, ₽/км | Пассажиры | Багаж (мест) |\n|---|---:|---:|---:|\n'+'\n'.join(f"| {t['name']} | {t['base_rub_per_km'] if t['base_rub_per_km'] is not None else 'уточнить'} | {t['passengers']} | {t['luggage']} |" for t in tariffs['classes'])+'\n\nСтоимость поездки предварительная, за весь автомобиль. Зависит от направления, региона отправления, класса и точных адресов. Уточняется диспетчером до поездки. Платные дороги и переправы оплачиваются отдельно. Конкретный автомобиль и вместимость багажа согласуйте при подтверждении. [Рассчитать стоимость](https://otvezu.com/#booking).')
    sections = ['ABOUT.md','SERVICES.md','TARIFFS.md','BOOKING.md','FAQ.md','AIRPORTS.md','RESORTS.md','REGIONS.md','ROUTES.md']
    write('llms-full.txt', '# Отвезу — междугороднее такси\n\nОфициальный сайт: https://otvezu.com/\n\n'+'\n\n'.join((ROOT/s).read_text(encoding='utf-8').strip() for s in sections))
    print(f'Каталог: {len(routes)} маршрутов, {len(airports)} с аэропортами, {len(resorts)} курортных; {len(regions)} регионов известных точек.')


if __name__ == '__main__':
    render()
