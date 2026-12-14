"""se-ev1: branch filter patterns against the branch fx/se-ev1 (one workflow per pattern)."""
import json, os

FX = 'se-ev1'
D = 'D:/Coding/lci-difftest/fixtures/' + FX
CASES = [
    ("branches: ['fx/se-ev\\d']", 'esc_d'),
    ("branches: ['fx/se-e\\v1']", 'esc_v'),
    ("branches: ['fx/se-e\\x761']", 'esc_x'),
    ("branches: ['fx/se-\\w\\w1']", 'esc_w'),
    ("branches: ['fx/se-ev\\D']", 'esc_upd'),
    ("branches: ['fx/se\\-ev1']", 'esc_dash'),
    ("branches: ['fx/se-ev\\1']", 'esc_1'),
    ("branches: ['fx/se-e[v]1']", 'cls'),
    ("branches: ['fx/se-ev[0-9]']", 'rng'),
    ("branches: ['fx/se-ev[!0]']", 'negcls'),
    ("branches: ['fx/se-ev[^0]']", 'caretcls'),
    ("branches: ['fx**1']", 'dstar'),
    ("branches: ['fx/*1']", 'star'),
    ("branches: ['fx/se-ev+1']", 'plus'),
    ("branches: ['fx/se-evv?1']", 'qmark'),
    ("branches: ['fx/SE-ev1']", 'case'),
    ("branches: ['fx/se-ev1/']", 'slash'),
    ("branches: ['fx/se-ev1/**']", 'slashdstar'),
    ("branches: ['fx/**', '!fx/se-*', 'fx/se-ev1']", 'reinc'),
    ("branches: ['fx/**', '!fx/se-ev?']", 'neg'),
    ("branches: ['refs/heads/fx/se-ev1']", 'fullref'),
    ("branches: ['**/se-ev1']", 'lead'),
    ("branches: ['fx/se-ev1*']", 'tstar'),
    ("branches: ['fx/se-ev{1,2}']", 'brace'),
    ("branches: ['fx/se-ev(1)']", 'paren'),
    ("branches: ['fx/se.ev1']", 'dot'),
    ("branches: ['fx/se-ev1', 'z\\']", 'trailbs'),
    ("branches-ignore: ['fx/se-ev\\d']", 'ign_esc_d'),
    ("branches-ignore: ['fx/SE-*']", 'ign_case'),
    ("branches-ignore: ['fx/*']", 'ign_star'),
    ("tags: ['*']", 'tags_only'),
    ("tags: ['*']\n    branches-ignore: ['nomatch']", 'tags_bign'),
    ("tags-ignore: ['*']", 'tagsign_only'),
    ("branches: ['fx/se-ev1']\n    tags-ignore: ['**']", 'br_tagsign'),
]

os.makedirs(D + '/.github/workflows', exist_ok=True)
json.dump({'lci_args': ['--parallel', '1']}, open(D + '/difftest.json', 'w'))
open(D + '/README.md', 'w').write('branch filter fixture\n')
for filt, key in CASES:
    y = (f"name: ev-{key}\non:\n  push:\n    {filt}\njobs:\n  j:\n    runs-on: ubuntu-latest\n"
         f"    steps:\n      - run: echo \"DIFF::{key}=ran\"\n")
    open(f'{D}/.github/workflows/{key}.yml', 'w', newline='\n').write(y)
print(len(CASES))
