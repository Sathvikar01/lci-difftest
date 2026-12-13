"""Probe GitHub's built-in mask patterns. Token text is built at run time."""
import os, sys

A = 'Ab1' * 12            # 36 alnum
H = 'a1b2' * 10           # 40 hex
G, N, V = 'gh', 'np', 'v1'
H20 = 'ey' + 'JhbGciOiJIUzI1NiJ9'
P11 = 'ey' + 'J2bCI6MX0'
S20 = A[:20]
JWT = H20 + '.' + P11 + '.' + S20
cases = [
    ('k01', G + 's_' + A),
    ('k02', G + 's_' + A + '.x'),
    ('k03', G + 'p_' + A + '.' + G + 'p_' + A),
    ('k04', G + 's_' + A + ' ' + G + 's_' + A),
    ('k05', G + 's_' + A + '.' + A),
    ('k06', G + 's_' + A + '.ab'),
    ('k07', G + 's_' + A + '.'),
    ('k08', '_' + G + 'p_' + A),
    ('k09', G + 'p_' + A + '_'),
    ('k10', G + 'p_' + A + 'é'),
    ('k11', 'é' + G + 'p_' + A),
    ('k12', '-' + G + 'p_' + A + '-'),
    ('k13', G + 'p_' + A + ':x'),
    ('k14', G + 's_' + A + '/x'),
    ('k15', N + 'm_' + A + '.x'),
    ('k16', V + '.' + H + '.x'),
    ('k17', G + 'p_' + A + '.x'),
    ('k18', G + 'o_' + A + '.' + G + 'o_' + A),
    ('k19', G + 's_' + A + '.' + G + 'p_' + A),
    ('k20', G + 'p_' + A + '-x'),
    ('jw01', JWT),
    ('jw02', H20 + '.' + P11 + '.sig'),
    ('jw03', H20 + '.' + P11 + '.'),
    ('jw04', 'ey' + 'JhbGci' + '.' + P11 + '.' + S20),
    ('jw05', H20 + '.' + 'ey' + 'JzdWI' + '.' + S20),
    ('jw06', 'x' + JWT),
    ('jw07', JWT + ',b'),
    ('jw08', JWT + '\ttab'),
    ('jw09', JWT + ' nb'),
    ('jw10', 'ey' + 'J' + 'A' * 17 + '.' + P11 + '.' + S20),
    ('jw11', JWT + '.more'),
    ('jw12', 'ey' + 'JhbGciOiJ' + '.' + P11 + '.' + S20),
    ('jw13', H20 + '.' + 'ey' + 'J2bCI6' + '.' + S20),
    ('jw14', H20 + '.' + P11 + '.' + A[:10]),
    ('jw15', 'é' + JWT),
    ('jw16', '_' + JWT),
    ('jw17', '-' + JWT),
    ('jw18', H20 + '.' + P11 + '.' + A[:20] + '+/='),
    ('br01', 'Bearer abc'),
    ('br02', 'Bearer abc def'),
    ('br03', 'Bearer abc\x0bdef'),
    ('br04', 'Bearer\x0babc'),
    ('br05', '_Bearer abc'),
    ('br06', '-Bearer abc'),
    ('br07', 'éBearer abc'),
    ('br08', 'Bearer a'),
    ('br09', 'Bearer　abc'),
    ('br10', 'Bearer abc def'),
    ('br11', '1Bearer abc'),
    ('br12', 'Bearer\x0cabc'),
    ('pw01', 'épwd=x'),
    ('pw02', '_pwd=x'),
    ('pw03', 'password="a"'),
    ('pw04', 'password=" "'),
    ('pw05', 'pwd=a b'),
    ('pw06', 'pwd=a\x0bb'),
    ('pw07', 'paſſword=x'),
    ('pw08', 'pwd=x"y'),
    ('pw09', 'pwd="a"b'),
    ('pw10', 'pwd=a　b'),
    ('pw11', "pwd=x'y z"),
    ('pw12', '１pwd=x'),
    ('pw13', 'pwd==x'),
    ('pw14', 'pwd=x\x0cy'),
    ('ur01', 'https://u٣:p@h'),
    ('ur02', 'https://u:p٣@h'),
    ('ur03', 'h٣tps://u:p@h'),
    ('ur04', 'https://u３:p@h'),
]
out = sys.stdout.buffer
for k, v in cases:
    out.write(('DIFF::%s=[%s]\n' % (k, v)).encode('utf-8'))
out.flush()
# job outputs: over-mask and under-mask candidates
outs = {
    'o_pre': 'x' + G + 'p_' + A,
    'o_long': G + 'p_' + A + 'x',
    'o_emptyq': 'password=""',
    'o_jwt': H20 + '.' + P11 + '.sig',
    'o_xbearer': 'xBearer abc',
    'o_tab': 'Bearer\tabc',
    'o_dot': G + 's_' + A + '.x',
    'o_plain': 'plain',
}
with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
    for k, v in outs.items():
        f.write('%s=%s\n' % (k, v))
