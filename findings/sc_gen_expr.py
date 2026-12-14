#!/usr/bin/env python3
"""Generate fixtures/sc-expr1: expression cases evaluated by the runner (step env) and by the
server (strategy.matrix values), on ubuntu and windows. One workflow per category.

Runner side: one step per case (continue-on-error), env V = the expression, marker DIFF::<key>=<V>.
Server side: matrix key per case = toJSON(expression); marker DIFF::s_<key>=<value>.
"""
import json, os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CATS = {}

CATS['lit'] = [
    '1e21', '1e15', '1e16', '123456789012345678', '0.1', '1e-7', '-0', '-0.0', '0x10', '0xff', '0x7FFFFFFF',
    '0x80000000', '0xFFFFFFFF', '0o17', '1.5e3', '1E2', '-1e-7', '0.000001', '1.0', '2147483648',
    '-2147483649', '4294967296', '1e308', '1.7976931348623157e308', '5e-324', 'true', 'null', "'a''b'",
    "''", '-1', '- 1', '-(1)', '-0x10', '0x10 == 16', '-0 == 0', '0.1 + 0', 'toJSON(-0)', 'toJSON(-0.0)',
    'toJSON(0x80000000)', 'toJSON(0xFFFFFFFF)', 'toJSON(1e21)', 'toJSON(1e-7)', 'toJSON(123456789012345678)',
    'toJSON(0.1)', 'toJSON(1.0)', 'toJSON(2147483648)', "format('{0}', 0xFFFFFFFF)", "format('{0}', -0)",
    "format('{0}', 1e-7)", "format('{0}', 1e21)", "format('{0}', 0.30000000000000004)",
    "format('{0}', 1.23456789012345678)", "format('{0}', 100000000000000000000)",
]
CATS['lit2'] = ['.5', '5.', '1e+3', '007', '+1', '0O17', '0X10', '1e', '0x1p4', '1_0', 'Infinity', '-Infinity',
                'NaN', 'toJSON(Infinity)', 'toJSON(NaN)', 'TRUE', 'Null', 'False']

CATS['fn'] = [
    "format('{0}{1}', 1, 2)", "format('{{0}}')", "format('{0}', null)", "format('{0}', true)",
    "format('{0}', 1.5)", "format('{0}', fromJSON('[1]'))", "format('{0}', fromJSON('{}'))",
    "format('{1}', 'a')", "format('{ 0}', 'a')", "format('{0}}', 'a')", "format('{00}', 'a')",
    "format('{0:x}', 1)", "format('a{', 1)", "format('{-1}', 1)", "format('}}{{')", "format('{0}{0}', 'x')",
    "format('', 1)", "format('{0 }', 'a')", "format('{+0}', 'a')", "format('{0,5}', 'a')",
    "format('{1}{0}', 'a', 'b')", "format('{2147483648}', 1)", "format('{0}', format('{{'))",
    "fromJSON(' 1 ')", "toJSON(fromJSON('1.0'))", "toJSON(fromJSON('01'))", "toJSON(fromJSON('-0'))",
    "toJSON(fromJSON('1e400'))", "toJSON(fromJSON('-1e400'))", "toJSON(fromJSON('true '))",
    "toJSON(fromJSON('[1,]'))", "toJSON(fromJSON('{a:1}'))", "toJSON(fromJSON('''x'''))",
    "toJSON(fromJSON('NaN'))", "toJSON(fromJSON('Infinity'))", "toJSON(fromJSON('-Infinity'))",
    "toJSON(fromJSON('0x10'))", "toJSON(fromJSON('1_0'))", "toJSON(fromJSON('+1'))", "toJSON(fromJSON('.5'))",
    "toJSON(fromJSON('5.'))", "toJSON(fromJSON('/* c */ 1'))", "toJSON(fromJSON('undefined'))",
    "toJSON(fromJSON('[1] [2]'))", "toJSON(fromJSON('\"\\x41\"'))", "toJSON(fromJSON('\"\\u00e9\"'))",
    "toJSON(fromJSON('1e21'))", "toJSON(fromJSON('123456789012345678901'))", "toJSON(fromJSON('0.1e1'))",
    "toJSON(fromJSON('1E2'))", "toJSON(fromJSON('{\"a\":1,\"A\":2}'))", "toJSON(fromJSON(''))",
    "toJSON(fromJSON(' '))", "toJSON(fromJSON('null'))", "toJSON(fromJSON('[]'))", "toJSON(fromJSON(null))",
    "toJSON(fromJSON(1))", "toJSON(fromJSON(true))", "toJSON(fromJSON('\"a\\u0000b\"'))",
    "toJSON('<>&')", "toJSON('\t')", "toJSON('\u0001\u007f')", "toJSON('\u2028\u2029')", "toJSON('\u00e9')",
    "toJSON('\U0001F600')", "toJSON(null)", "toJSON(true)", "toJSON('')", "toJSON('\"\\\\')",
    "toJSON(fromJSON('{\"b\":1,\"a\":[]}'))", "toJSON(fromJSON('[{}]'))",
    "contains('abc', 'B')", "contains(fromJSON('[1]'), '1')", "contains(fromJSON('[1]'), '01')",
    "contains(fromJSON('[\"1\"]'), 1)", "contains(fromJSON('[null]'), '')", "contains(fromJSON('[true]'), 'true')",
    "contains(123, 2)", "contains(true, 'ru')", "contains(null, '')", "contains(fromJSON('{\"a\":1}'), 'a')",
    "contains('', '')", "contains(1e21, 'E')", "contains(fromJSON('[1.0]'), 1)",
    "contains(fromJSON('[[1]]'), fromJSON('[1]'))", "contains(fromJSON('[\"A\"]'), 'a')",
    "contains(fromJSON('[\" 1 \"]'), 1)", "contains(fromJSON('[\"0x1\"]'), 1)", "contains(-0, '-')",
    "contains(fromJSON('[1]'), true)", "contains(fromJSON('[0]'), '')", "contains(fromJSON('[0]'), null)",
    "startsWith('Abc', 'a')", "startsWith(10, 1)", "endsWith(1.5, 5)", "startsWith(null, '')",
    "endsWith('a', null)", "startsWith(true, 'T')", "startsWith('abc', '')", "endsWith(fromJSON('[1]'), '')",
    "startsWith('\u00df', 'ss')", "startsWith('\u0130', 'i')", "endsWith(1e21, '21')", "startsWith(-0, '-')",
    "endsWith(0.1, '1')", "startsWith(fromJSON('{}'), 'O')",
    "join(fromJSON('[1,true,null,\"a\"]'), '-')", "join('abc', '-')", "join(fromJSON('[]'), '-')",
    "join(fromJSON('[1,2]'))", "join(fromJSON('[[1],{}]'), ',')", "join(fromJSON('[1.50,1e21]'), ',')",
    "join(fromJSON('[1]'), 2)", "join(null, ',')", "join(fromJSON('{\"a\":1}'), ',')", "join(1, ',')",
    "join(fromJSON('[1,2]'), null)", "join(fromJSON('[1,2]'), fromJSON('[0]'))", "join(true)",
    "case(true, 'a', 'b')", "case(false, 'a', 'b')", "case(1, 'a', 'b')", "case('true', 'a', 'b')",
    "case(null, 'a', 'b')", "case(false, 'a', true, 'b', 'c')", "toJSON(case(true, fromJSON('[1]'), 'b'))",
    "case(0, 'a', 'b')", "case(1 == 1, 'a', 'b')", "case(false, 'a', false, 'b', null)",
    "toJSON(case(false, 1, 2))", "case(fromJSON('true'), 'a', 'b')",
    "hashFiles('nomatch')", "hashFiles('**/nomatch', 'nomatch2')",
]

CATS['cmp'] = [
    "'0x10' == 16", "' 16 ' == 16", "'1e1' == 10", "'.5' == 0.5", "'1_0' == 10", "'+5' == 5", "'0o10' == 8",
    "'1,000' == 1000", "'' == 0", "null == 0", "null == ''", "null == false", "true == 1", "true == '1'",
    "'true' == true", "'abc' < 'ABD'", "'a' < 'B'", "1 < '2'", "'10' < '9'", "'10' < 9",
    "fromJSON('[1]') == fromJSON('[1]')", "fromJSON('{}') == fromJSON('{}')", "1 == 1.0", "-0 == 0",
    "0.1 == '0.1'", "'0.10' == 0.1", "' ' == 0", "'\t1' == 1", "'1e400' == 1", "'-0x10' == -16", "'0X10' == 16",
    "'0b1' == 1", "!'0'", "!0.0", "!-0", "!'false'", "!fromJSON('[]')", "'a' && 'b'", "'' || 'x'",
    "null || 0 || 'z'", "1 && 0", "'5.' == 5", "'1e+1' == 10", "'Infinity' == 'infinity'",
    "'0x1p4' == 16", "'1.0e1' == 10", "'00010' == 10", "'0x' == 0", "'-' == 0", "'.' == 0", "'e1' == 0",
    "'\u00a016' == 16", "'16\n' == 16", "'\u200b16' == 16", "1 == '1 '", "'a' == 'A'", "'\u00df' == 'SS'",
    "'\u0131' == 'I'", "'\u212a' == 'k'", "null < 1", "null > -1", "true > false", "'b' > 1", "'b' < 1",
    "'NaN' == 'NaN'", "fromJSON('[1]') != fromJSON('[1]')", "1 < 2 < 3", "3 > 2 > 1", "1 == 1 == 1",
    "(1 == 1) == true", "!1 == 0", "!!'0'", "0x10 == '16'", "1e21 == '1e21'", "1e21 == '1E+21'",
    "-0 == '-0'", "true == 'true'", "false == ''", "false == '0'", "false == ' '", "null == 'null'",
    "2147483648 == '2147483648'", "4294967295 == 0xFFFFFFFF", "0xFFFFFFFF == -1", "'abc' >= 'ABC'",
    "'abc' <= 'ABC'", "1 > null", "'' < 'a'", "fromJSON('null') == null",
    "github.event_name == 'PUSH'", "github['EVENT_NAME'] == 'push'", "github.EVENT_NAME",
]

CATS['flt'] = [
    "toJSON(fromJSON('[{\"a\":1},{\"b\":2},{\"a\":3}]').*.a)", "toJSON(fromJSON('{\"x\":{\"a\":1},\"y\":{\"a\":2}}').*.a)",
    "toJSON(fromJSON('[[1,2],[3]]').*[0])", "toJSON(fromJSON('[1,2]').*)", "toJSON(fromJSON('\"abc\"').*)",
    "toJSON(fromJSON('null').*)", "toJSON(fromJSON('[{\"a\":{\"b\":1}}]').*.a.b)",
    "toJSON(fromJSON('[{\"a\":[1,2]},{\"a\":[3]}]').*.a.*)", "toJSON(fromJSON('[1,2]')[1.7])",
    "toJSON(fromJSON('[1,2]')['1'])", "toJSON(fromJSON('[1,2]')[-1])", "toJSON(fromJSON('{\"1\":2}')[1])",
    "toJSON(fromJSON('{\"A\":1}').a)", "toJSON(fromJSON('{\"a\":1}')['A'])", "toJSON('abc'[0])",
    "toJSON(fromJSON('[1,2]')[true])", "toJSON(fromJSON('[1,2]')[null])", "toJSON(fromJSON('[1,2]')['0x1'])",
    "toJSON(fromJSON('[1,2,3]')[1e0])", "toJSON(fromJSON('[1,2]')[0.5])", "toJSON(fromJSON('[1,2]')[2147483648])",
    "toJSON(fromJSON('[{\"a\":1}]')[*].a)", "toJSON(fromJSON('{\"a b\":1}')['a b'])", "toJSON(fromJSON('{\"\":1}')[''])",
    "toJSON(fromJSON('[1,2]')[' 1 '])", "toJSON(fromJSON('[1,2]')[-0])", "toJSON(fromJSON('[1,2]')[0xFFFFFFFF])",
    "toJSON(fromJSON('{\"1.0\":2}')[1.0])", "toJSON(fromJSON('{\"1\":2}')[1.0])", "toJSON(fromJSON('{\"true\":2}')[true])",
    "toJSON(fromJSON('{\"null\":2}')[null])", "toJSON(fromJSON('{\"a\":{\"b\":2}}').*.*)",
    "toJSON(fromJSON('[[{\"a\":1}],[{\"a\":2}]]').*.*.a)", "toJSON(fromJSON('[1,[2]]').*[0])",
    "toJSON(fromJSON('[{\"a\":null},{\"a\":false}]').*.a)", "toJSON(fromJSON('[{\"a\":1}]').*['a'])",
    "toJSON(fromJSON('[{\"a\":1}]').*.A)", "toJSON(fromJSON('{\"a\":1}').*)", "toJSON(fromJSON('[]').*.a)",
    "toJSON((fromJSON('[{\"a\":1}]').*.a)[0])", "toJSON(fromJSON('[{\"a\":1}]').*.a[0])",
    "contains(fromJSON('[{\"a\":\"x\"}]').*.a, 'X')", "join(fromJSON('[{\"a\":1},{\"a\":2}]').*.a, '+')",
    "toJSON(fromJSON('[{\"a\":1}]').*.a.*)", "toJSON(fromJSON('1').*)", "toJSON(fromJSON('[\"ab\"]').*[0])",
    "toJSON(fromJSON('[1,2]')['*'])", "toJSON(fromJSON('{\"*\":1}')['*'])", "toJSON(fromJSON('{\"*\":1}').*)",
    "toJSON(fromJSON('[1,2]')[1e21])", "toJSON(fromJSON('[1,2]')[fromJSON('NaN')])",
    "toJSON(fromJSON('[1,2]')['1.5'])", "toJSON(fromJSON('[1,2]')['1e0'])",
]


GH_REFUSED = {'- 1', '-(1)', '-0x10', '0.1 + 0', '0O17', '0X10', '1e', '0x1p4', '1_0', 'TRUE', 'Null', 'False',
              "toJSON('abc'[0])"}
SRV_ERR = {"format('{1}', 'a')", "format('{ 0}', 'a')", "format('{0}}', 'a')", "format('{0:x}', 1)", "format('a{', 1)",
           "format('{-1}', 1)", "format('{0 }', 'a')", "format('{+0}', 'a')", "format('{0,5}', 'a')",
           "format('{2147483648}', 1)", "hashFiles('nomatch')", "hashFiles('**/nomatch', 'nomatch2')"}
FIXTURE = os.environ.get('SC_EXPR_FIXTURE', 'sc-expr2')

for _c in list(CATS):
    if len(CATS[_c]) > 70:
        _all = CATS.pop(_c)
        CATS[_c] = _all[:len(_all) // 2]
        CATS[_c + 'b'] = _all[len(_all) // 2:]


def esc(s):
    out = []
    for ch in s:
        o = ord(ch)
        if ch in '"\\':
            out.append('\\' + ch)
        elif o < 0x20 or 0x7f <= o < 0xa0 or ch in '\u2028\u2029':
            out.append('\\u%04x' % o)
        else:
            out.append(ch)
    return '"' + ''.join(out) + '"'


RUN = "v=${V//$'\\r'/\\\\r}; v=${v//$'\\n'/\\\\n}; printf 'DIFF::%s=%s\\n' \"$K\" \"$v\"\n"


def runner_wf(cat, cases):
    out = [f'name: r-{cat}', 'on: push', 'jobs:', '  r:', '    strategy:', '      fail-fast: false', '      matrix:',
           '        os: [ubuntu-latest, windows-latest]', '    runs-on: ${{ matrix.os }}', '    steps:']
    for i, e in enumerate(cases):
        k = f'{cat}{i:03d}'
        if e in GH_REFUSED:
            continue
        out += [f'      - name: {k}', f'        id: {k}', '        if: always()', '        continue-on-error: true',
                '        shell: bash',
                '        env:', f'          K: {k}', '          V: ' + esc('${{ ' + e + ' }}'),
                '        run: ' + esc(RUN)]
    return '\n'.join(out) + '\n'


def server_wf(cat, cases):
    out = [f'name: s-{cat}', 'on: push', 'jobs:', '  s:', '    name: s-${{ matrix.os }}', '    strategy:', '      fail-fast: false',
           '      matrix:', '        os: [ubuntu-latest, windows-latest]']
    keys = []
    for i, e in enumerate(cases):
        k = f'{cat}{i:03d}'
        if e in GH_REFUSED or e in SRV_ERR:
            continue
        keys.append(k)
        out.append(f'        {k}: [' + esc('${{ toJSON(' + e + ') }}') + ']')
    out += ['    runs-on: ${{ matrix.os }}', '    steps:', '      - shell: bash', '        env:']
    out += [f'          S_{k}: ${{{{ matrix.{k} }}}}' for k in keys]
    out += ['        run: |', '          for k in ' + ' '.join(keys) + '; do',
            '            n=S_$k; v=${!n}; v=${v//$\'\\r\'/\\\\r}; v=${v//$\'\\n\'/\\\\n}',
            "            printf 'DIFF::s_%s=%s\\n' \"$k\" \"$v\"", '          done']
    return '\n'.join(out) + '\n'


def main():
    fx = os.path.join(ROOT, 'fixtures', FIXTURE)
    if os.path.exists(fx):
        shutil.rmtree(fx)
    wd = os.path.join(fx, '.github', 'workflows')
    os.makedirs(wd)
    for cat, cases in CATS.items():
        open(os.path.join(wd, f'r-{cat}.yml'), 'w', newline='\n', encoding='utf-8').write(runner_wf(cat, cases))
        open(os.path.join(wd, f's-{cat}.yml'), 'w', newline='\n', encoding='utf-8').write(server_wf(cat, cases))
    open(os.path.join(fx, 'README.md'), 'w', newline='\n').write('SC expression cases.\n')
    json.dump({'lci_args': ['--parallel', '1']}, open(os.path.join(fx, 'difftest.json'), 'w'))
    with open(os.path.join(fx, 'cases.json'), 'w', encoding='utf-8') as f:
        json.dump({f'{c}{i:03d}': e for c, cs in CATS.items() for i, e in enumerate(cs)}, f, indent=0,
                  ensure_ascii=False)
    print({c: len(v) for c, v in CATS.items()})


if __name__ == '__main__':
    main()
