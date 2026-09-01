import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bot import compose


ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / 'expanded_dataset'


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding='utf-8'))


def _index_by_id(folder: Path, id_key: str) -> dict[str, dict]:
    indexed = {}
    for path in folder.glob('*.json'):
        payload = _load_json(path)
        indexed[payload[id_key]] = payload
    return indexed


def generate_submission():
    pairs = _load_json(DATASET / 'test_pairs.json')['pairs']
    categories = _index_by_id(DATASET / 'categories', 'slug')
    merchants = _index_by_id(DATASET / 'merchants', 'merchant_id')
    triggers = _index_by_id(DATASET / 'triggers', 'id')
    customers = _index_by_id(DATASET / 'customers', 'customer_id')

    output_path = ROOT / 'submission.jsonl'
    with output_path.open('w', encoding='utf-8', newline='\n') as f:
        for pair in pairs:
            merchant = merchants[pair['merchant_id']]
            trigger = triggers[pair['trigger_id']]
            category = categories[merchant['category_slug']]
            customer = customers[pair['customer_id']] if pair.get('customer_id') else None
            composed = compose(category, merchant, trigger, customer)
            row = {'test_id': pair['test_id'], **composed}
            f.write(json.dumps(row, ensure_ascii=False, separators=(',', ':')) + '\n')

    print(f'Generated {output_path} with {len(pairs)} composed challenge outputs')

if __name__ == '__main__':
    generate_submission()
