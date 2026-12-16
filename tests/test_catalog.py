import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from sync_public import sitemap_urls, update_routes, update_tariffs
from render_catalog import load

ORIGIN='https://otvezu.com/'


class CatalogueTests(unittest.TestCase):
    def test_routes_and_generated_subsets(self):
        data=load('routes.json')
        self.assertTrue(data)
        self.assertEqual(len(data),len({r['url'] for r in data}))
        self.assertEqual(len(data),load('catalog-meta.json')['route_count'])
        for r in data:
            self.assertNotEqual(r['from']['id'],r['to']['id'])
            self.assertEqual(r['url'],ORIGIN+r['from']['id']+'/'+r['to']['id']+'/')
        with (ROOT/'data/routes.csv').open(encoding='utf-8-sig',newline='') as f:
            self.assertEqual({r['url'] for r in csv.DictReader(f)},{r['url'] for r in data})
        self.assertEqual(load('airports.json'),[r for r in data if any(p['id'].startswith('airport-') for p in (r['from'],r['to']))])
        self.assertEqual(load('resorts.json'),[r for r in data if r['category']=='resort'])

    def test_nested_sitemap_and_unknown_place(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            (folder/'sitemap.xml').write_text('<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><sitemap><loc>'+ORIGIN+'sitemap-1.xml</loc></sitemap></sitemapindex>')
            url=ORIGIN+'gorod-moskva/gorod-test-new/'
            (folder/'sitemap-1.xml').write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>'+ORIGIN+'</loc></url><url><loc>'+url+'</loc></url></urlset>')
            result=update_routes(sitemap_urls(folder),load('routes.json'),load('places.json'))
            self.assertEqual(len(result),1)
            row=result[0]
            self.assertEqual(row['url'],url)
            self.assertEqual(row['from']['name'],'Москва')
            self.assertIsNone(row['to']['name'])
            self.assertEqual(row['category'],'unclassified')
            self.assertEqual(update_routes({url},result,[{'id':'gorod-test-new','name':'Test','region':None}])[0]['to']['name'],'Test')

    def test_invalid_sitemap_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            (folder/'sitemap.xml').write_text('<html><body>Verification</body></html>')
            with self.assertRaises(ValueError):
                sitemap_urls(folder)
        with self.assertRaises(ValueError):
            update_routes({ORIGIN},load('routes.json'),load('places.json'))

    def test_homepage_tariff_parsing(self):
        data=load('tariffs.json')
        offers=[{'@type':'Offer','url':ORIGIN,'name':r['name'],'priceSpecification':{'@type':'UnitPriceSpecification','priceCurrency':'RUB','unitCode':'KMT','price':r['base_rub_per_km']+1}} for r in data['classes']]
        html='<link rel="canonical" href="'+ORIGIN+'"><script type="application/ld+json">'+json.dumps({'@graph':offers},ensure_ascii=False)+'</script>'
        new=update_tariffs(html.encode(),data,'2026-12-16')
        self.assertEqual(new['classes'][0]['base_rub_per_km'],data['classes'][0]['base_rub_per_km']+1)
        self.assertEqual(new['verified_on'],'2026-12-16')
        with self.assertRaises(ValueError):
            update_tariffs(b'<html>Verification</html>',data,'2026-12-16')

    def test_schema_ids(self):
        graph=json.loads((ROOT/'schema.jsonld').read_text())['@graph']
        ids={n['@id'] for n in graph}
        self.assertEqual(len(ids),len(graph))
        provider=next(n for n in graph if n['@type']=='TaxiService')['provider']['@id']
        self.assertIn(provider,ids)


if __name__ == '__main__':
    unittest.main()
