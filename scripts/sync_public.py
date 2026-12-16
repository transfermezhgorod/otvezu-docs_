#!/usr/bin/env python3
"""Update the catalogue from the public sitemap and, optionally, homepage JSON-LD."""
import argparse
import datetime as dt
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from render_catalog import ROOT, DATA, dump, load, render

ORIGIN = 'https://otvezu.com/'
SITEMAP = ORIGIN + 'sitemap.xml'
ROUTE = re.compile(r'^/([a-z0-9]+(?:-[a-z0-9]+)+)/([a-z0-9]+(?:-[a-z0-9]+)+)/$')
PLACE_PREFIX = re.compile(r'^(gorod|airport|selo|pgt|rp|poselok|derevnya|stanitsa|khutor|aul|place|pos|st|snt|dt|dnp)-')
MAX_BYTES = 20 * 1024 * 1024


def same_site(url):
    p = urllib.parse.urlsplit(url)
    return p.scheme == 'https' and p.netloc == 'otvezu.com' and not p.query and not p.fragment


class SiteRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not same_site(newurl):
            raise ValueError(f'Unexpected redirect to {newurl}')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url):
    if not same_site(url):
        raise ValueError(f'Outside official domain: {url}')
    req = urllib.request.Request(url, headers={'User-Agent':'OTVEZU-public-docs/1.0 (sitemap synchronizer)'})
    with urllib.request.build_opener(SiteRedirect()).open(req, timeout=30) as reply:
        raw = reply.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('Response too large')
    return raw


def read_sitemap(url, local_dir=None):
    if not same_site(url):
        raise ValueError(f'Unexpected sitemap host: {url}')
    if local_dir is None:
        return fetch(url)
    name = Path(urllib.parse.urlsplit(url).path).name
    if not re.fullmatch(r'sitemap(?:[-_][a-zA-Z0-9_-]+)?\.xml', name):
        raise ValueError(f'Unexpected local sitemap name: {name}')
    return (local_dir / name).read_bytes()


def sitemap_urls(local_dir=None):
    pending = [SITEMAP]
    seen, urls = set(), set()
    while pending:
        url = pending.pop()
        if url in seen:
            continue
        seen.add(url)
        if len(seen) > 200:
            raise ValueError('Too many sitemap files')
        raw = read_sitemap(url, local_dir)
        root = ET.fromstring(raw)
        kind = root.tag.split('}')[-1]
        if kind == 'sitemapindex':
            children = [x.text.strip() for x in root.findall('./{*}sitemap/{*}loc') if x.text]
            if not children:
                raise ValueError('Empty sitemap index')
            pending.extend(children)
        elif kind == 'urlset':
            urls.update(x.text.strip() for x in root.findall('./{*}url/{*}loc') if x.text)
        else:
            raise ValueError('Expected sitemap XML; received another response')
    if not urls or any(not same_site(url) for url in urls):
        raise ValueError('Empty sitemap or noncanonical domain in catalogue')
    return urls


def update_routes(urls, existing, places):
    by_url = {r['url']:r for r in existing}
    by_id = {p['id']:p for p in places}
    selected = []
    for url in sorted(urls):
        if url in by_url:
            existing_route = by_url[url]
            selected.append({**existing_route, **{end:by_id.get(existing_route[end]['id'],existing_route[end]) for end in ('from','to')}})
            continue
        match = ROUTE.fullmatch(urllib.parse.urlsplit(url).path)
        if not match or not all(PLACE_PREFIX.match(x) for x in match.groups()) or match[1] == match[2]:
            continue
        ids = match.groups()
        a, b = [by_id.get(p, {'id':p,'name':None,'region':None}) for p in ids]
        selected.append({'from':a,'to':b,'url':url,'category':'airport_transfer' if any(x.startswith('airport-') for x in ids) else 'unclassified'})
    if not selected:
        raise ValueError('No valid route URLs found; existing snapshot retained')
    # Retain catalogue order for existing routes and stable URL order for newly published routes.
    rank = {r['url']:i for i,r in enumerate(existing)}
    selected.sort(key=lambda r:(rank.get(r['url'],len(rank)),r['url']))
    return selected


class JsonLD(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.active = False
        self.buffer = []
        self.docs = []
        self.canonical = None
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'link' and 'canonical' in (attrs.get('rel') or '').split():
            self.canonical = attrs.get('href')
        if tag == 'script' and (attrs.get('type') or '').lower() == 'application/ld+json':
            self.active = True
            self.buffer = []
    def handle_data(self, data):
        if self.active:
            self.buffer.append(data)
    def handle_endtag(self, tag):
        if tag == 'script' and self.active:
            self.docs.append(json.loads(''.join(self.buffer)))
            self.active = False


def nodes(value):
    if isinstance(value, dict):
        yield value
        for x in value.values():
            yield from nodes(x)
    elif isinstance(value,list):
        for x in value:
            yield from nodes(x)


def update_tariffs(raw, old, date):
    parser = JsonLD()
    parser.feed(raw.decode('utf-8-sig'))
    if parser.canonical != ORIGIN:
        raise ValueError('Homepage canonical does not match official URL')
    offers = {}
    for node in nodes(parser.docs):
        if node.get('@type') != 'Offer' or node.get('url') != ORIGIN:
            continue
        spec = node.get('priceSpecification')
        if not isinstance(spec, dict) or spec.get('@type') != 'UnitPriceSpecification' or spec.get('unitCode') != 'KMT' or spec.get('priceCurrency') != 'RUB':
            continue
        price = spec.get('price')
        if isinstance(price, bool) or not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', str(price)) or float(price) <= 0:
            raise ValueError('Invalid published base rate')
        name = node.get('name')
        if isinstance(name, str):
            value = float(price)
            if name in offers and offers[name] != value:
                raise ValueError('Conflicting offers')
            offers[name] = int(value) if value.is_integer() else value
    expected = {t['name'] for t in old['classes']}
    if set(offers) != expected:
        raise ValueError('Homepage markup did not provide all known vehicle classes; review manually')
    result = {**old, 'verified_on':date, 'price_type':'published_base_rate', 'note':'Ставки сверены с предложениями за километр в JSON-LD главной страницы. Итоговая стоимость поездки подтверждается диспетчером.'}
    result['classes'] = [{**t,'base_rub_per_km':offers[t['name']]} for t in old['classes']]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true',help='Save the validated snapshot; default is preview')
    parser.add_argument('--sitemap-dir',type=Path,help='Read a directory of public sitemap*.xml files instead of HTTP')
    parser.add_argument('--refresh-tariffs',action='store_true',help='Read published homepage JSON-LD')
    parser.add_argument('--home-html',type=Path,help='Use saved public homepage HTML for tariff verification')
    args = parser.parse_args()
    date = dt.datetime.now(dt.timezone.utc).date().isoformat()
    old = load('routes.json')
    urls = sitemap_urls(args.sitemap_dir)
    routes = update_routes(urls, old, load('places.json'))
    old_urls, new_urls = {r['url'] for r in old}, {r['url'] for r in routes}
    print(f'Sitemap URL count: {len(urls)}; route URLs: {len(routes)}; added: {len(new_urls-old_urls)}; removed: {len(old_urls-new_urls)}')
    unknown = sum(not r['from'].get('name') or not r['to'].get('name') for r in routes)
    print(f'Routes with place names to review: {unknown}')
    for prefix, changes in (('+',new_urls-old_urls),('-',old_urls-new_urls)):
        for url in sorted(changes)[:30]:
            print(prefix, url)
    tariffs = None
    if args.refresh_tariffs or args.home_html:
        raw = args.home_html.read_bytes() if args.home_html else fetch(ORIGIN)
        tariffs = update_tariffs(raw, load('tariffs.json'), date)
        print('Published home tariff classes:', len(tariffs['classes']))
    if not args.write:
        print('Preview only. Use --write to save.')
        return
    dump('routes.json',routes)
    meta = load('catalog-meta.json')
    meta.update(sitemap_checked_on=date,source_status='local_public_sitemap' if args.sitemap_dir else 'public_sitemap',route_count=len(routes),sitemap_url_count=len(urls),notes='Состав URL сверён с XML. Индивидуальные HTTP-статусы, цены маршрутов и возможность подачи отдельно не проверяются.')
    dump('catalog-meta.json',meta)
    if tariffs is not None:
        dump('tariffs.json',tariffs)
    render()


if __name__ == '__main__':
    try:
        main()
    except (OSError,ValueError,ET.ParseError,urllib.error.URLError) as exc:
        print(f'Update failed: {exc}',file=sys.stderr)
        sys.exit(1)
