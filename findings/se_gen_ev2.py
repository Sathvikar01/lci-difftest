"""se-ev2: regex escapes in filter patterns that Go regexp and .NET read differently (branch fx/se-ev2)."""
import json, os

FX = 'se-ev2'
D = 'D:/Coding/lci-difftest/fixtures/' + FX
CASES = [
    (r"branches: ['fx/se-ev2\9']", 'bref9'),
    (r"branches: ['fx/se-e\qv2']", 'esc_q'),
    (r"branches: ['fx/se-ev\Q2']", 'esc_bigq'),
    (r"branches: ['fx/se-ev\k2']", 'esc_k'),
    (r"branches: ['fx/se-e\iv2']", 'esc_i'),
    (r"branches: ['fx/se-ev\u0033']", 'esc_u_nomatch'),
    (r"branches: ['fx/se-ev\u0032']", 'esc_u_match'),
    (r"branches: ['fx/se-ev\p{L}']", 'esc_pL_nomatch'),
    (r"branches: ['fx/se-ev\P{L}']", 'esc_PL_match'),
    (r"branches: ['fx/se-ev\e2']", 'esc_e'),
    (r"branches: ['fx/se-ev\cA2']", 'esc_c'),
    (r"branches: ['fx/se-ev2\Z']", 'esc_Z'),
    (r"branches: ['\Gfx/se-ev2']", 'esc_G'),
    (r"branches: ['fx/se-ev\062']", 'esc_oct'),
    (r"branches: ['fx/se-ev\x32']", 'esc_x32'),
    (r"branches: ['fx/se-ev\b2']", 'esc_b'),
    (r"branches: ['fx/**']" + "\n    paths: ['a\\q']", 'paths_q'),
    (r"branches: ['fx/**']" + "\n    tags: ['v\\1']", 'tags_1'),
    (r"branches-ignore: ['fx/se-ev\u0032']", 'ign_u'),
]

os.makedirs(D + '/.github/workflows', exist_ok=True)
json.dump({'lci_args': ['--parallel', '1']}, open(D + '/difftest.json', 'w'))
open(D + '/README.md', 'w').write('branch filter escape fixture\n')
for filt, key in CASES:
    y = (f"name: ev2-{key}\non:\n  push:\n    {filt}\njobs:\n  j:\n    runs-on: ubuntu-latest\n"
         f"    steps:\n      - run: echo \"DIFF::{key}=ran\"\n")
    open(f'{D}/.github/workflows/{key}.yml', 'w', newline='\n').write(y)
print(len(CASES))
