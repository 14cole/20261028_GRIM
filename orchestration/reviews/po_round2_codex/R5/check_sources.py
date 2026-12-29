"""Read catalog metadata only. No articles, attachments, models, or responses."""
from concurrent.futures import ThreadPoolExecutor
import json
from urllib.request import Request, urlopen

AUSTIN = '10.21227/tbn0-sv67'
PLANE = '10.47037/2020.ACES.J.351173'
EMCC = '10.1109/74.210840'
SOURCES = [
    'https://api.datacite.org/dois/' + AUSTIN,
    'https://api.crossref.org/works/' + PLANE,
    'https://api.crossref.org/works/' + EMCC,
    'https://api.openalex.org/works/https://doi.org/' + EMCC,
]


def metadata(url):
    req = Request(url, headers={'Accept': 'application/json', 'User-Agent': 'ReferenceAudit/1.0'})
    with urlopen(req, timeout=30) as resp:
        return json.load(resp)


def check():
    with ThreadPoolExecutor(4) as pool:
        a, p, e, index = pool.map(metadata, SOURCES)
    a, p, e = a['data']['attributes'], p['message'], e['message']
    for doi, record in [(AUSTIN, a), (PLANE, p), (EMCC, e), (EMCC, index)]:
        found = (record.get('DOI') or record['doi']).lower().removeprefix('https://doi.org/')
        if found != doi.lower():
            raise ValueError(f'Unexpected identifier {found}')
    inv = index.get('abstract_inverted_index') or {}
    abstract = ' '.join(w for _, w in sorted((i, w) for w, ids in inv.items() for i in ids))
    evidence = {
        "Austin": (a['descriptions'][0]['description'],
                   ['1303', '83 unique problems', 'computations', 'analytical', 'measurement']),
        "EXPEDITE": (p['abstract'], ['scale-model', 'measured and predicted']),
        "EMCC": (abstract, ['measur', 'almond', 'ogive', 'double', 'cone', 'sphere', 'gap']),
    }
    for label, (source, terms) in evidence.items():
        missing = [term for term in terms if term not in ' '.join(source.lower().split())]
        if missing:
            raise ValueError(f'{label} metadata needs manual review for {missing}')
    rights = [x.get('rightsIdentifier', '') for x in a.get('rightsList', [])]
    if 'cc-by-4.0' not in rights:
        raise ValueError('Recheck Austin rights')
    return {
        'catalogs': SOURCES,
        'Austin': {'creator': a['creators'][0]['name'], 'year': a['publicationYear'],
                   'rights': rights, 'reference_sources': ['computed', 'analytical or measured']},
        'EXPEDITE': {'paper': p['title'][0], 'authors': [x['family'] for x in p['author']],
                     'data_kinds': ['measured', 'predicted']},
        'EMCC': {'paper': e['title'][0], 'authors': [x['family'] for x in e['author']],
                 'article_terms': [x['URL'] for x in e.get('license', []) if x['content-version'] == 'vor'],
                 'underlying_data_license': 'unverified'},
    }


if __name__ == '__main__':
    print(json.dumps(check(), indent=2, ensure_ascii=False))
