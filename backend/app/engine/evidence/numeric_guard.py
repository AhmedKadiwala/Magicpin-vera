import re
from typing import List, Set, Tuple
from backend.app.schemas.evidence import FactPack

def extract_numbers_from_text(text: str) -> List[str]:
    tokens = re.findall(r'\b\d+(?:\.\d+)?%?\b', text)
    return tokens

def validate_numbers_against_facts(text: str, fact_pack: FactPack) -> Tuple[bool, List[str]]:
    fact_str = " ".join([f.claim_text + " " + str(f.key_metrics) for f in fact_pack.facts])
    text_nums = extract_numbers_from_text(text)
    
    unsupported = []
    for num in text_nums:
        clean_num = num.rstrip('%')
        if clean_num not in fact_str and num not in fact_str:
            try:
                val = float(clean_num)
                if val in [1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 30.0, 90.0]:
                    continue
            except ValueError:
                pass
            unsupported.append(num)

    return (len(unsupported) == 0, unsupported)
