#!/usr/bin/env python3
"""SU generator: expression cases (current main), many cases per workflow, one DIFF:: marker per case.

Fixtures:
  su-g1   runner cases: one step per case with env V = ${{ e }} (whole value) and one step with
          the case in run: text (mixed text, heredoc). Workflows per category, matrix ubuntu+windows.
  su-s1   other sites: step if:, job if: (server), job outputs:, job env:, workflow env:,
          with: of a local composite action and a local JS action.
  su-ld   risky literals / status functions in wrong places: one workflow file per case.
Usage: python findings/su_gen.py [g1|s1|ld]...
"""
import json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

C = {}

# A. number literals and their text in every function
C['num'] = [
    '1.e5', '1E+3', '1e-0', '0e0', '00', '0.0', '-0.0e0', '1e-400', '-1e-400', '9007199254740993', '0x0', '0xA',
    '0xa', '0x7fffffff', '5.e3', '.5e1', '0.1e-6', '1e15', '1e16',
    '123456789012345', '1234567890123456', '0.30000000000000004', '100000000000000000000', '1.5e300', '-1e-300',
    "format('{0}', .5)", "format('{0}', 5.)", "format('{0}', 1e+3)", "format('{0}', 007)", "format('{0}', +1)",
    "format('{0}', 0o17)", "format('{0}', -0)", "format('{0}', 0xA)",
    "toJSON(fromJSON(format('[{0}]', .5)))", "toJSON(fromJSON('[1,2]')[.5])", "toJSON(fromJSON('[1,2]')[+1])",
    "toJSON(fromJSON('[1,2]')[1.])", "toJSON(fromJSON('[1,2]')[0x1])", "toJSON(fromJSON('[1,2]')[-0])",
    "toJSON(fromJSON('[1,2]')[1e0])", "join(fromJSON('[1,2]'), .5)", "join(fromJSON('[1,2]'), -0)",
    "contains(.5, '0.5')", "endsWith(5., '5')", "toJSON(-0)", "toJSON(-0.0e0)",
    "toJSON(1e-400)", "toJSON(-1e-400)", "toJSON(0.1e-6)", "toJSON(1e15)", "toJSON(1e16)", "toJSON(1234567890123456)",
    "toJSON(0.30000000000000004)", "toJSON(1.5e300)", "toJSON(.5)", "toJSON(007)", "toJSON(+1)",
    "toJSON(-1e-400 == 0)", "toJSON(-0 == -0.0)", "toJSON(startsWith(-0.0e0, '-'))", "toJSON(startsWith(-1e-400, '-'))",
    "'.5'", "'1e+3'", "'007'", "format('{0}', '.5')", "toJSON('+1')", "toJSON(fromJSON('[.5, 5., +1]'))",
    "toJSON(0.1 == 0.10)", "toJSON(.5 == '.5')", "toJSON(5. == '5.')", "toJSON(007 == '7')", "toJSON(0xA == 'A')",
]

# B. strings and escapes
C['str'] = [
    "'it''s'", "''''", "'a''''b'", "'${{'", "'}}'", "format('{0}', '}}')", "format('{0}', '${{ 1 }}')",
    "'a\\nb'", "'\\'", "'\\u0041'", "toJSON('a\\nb')", "toJSON('\\')", "toJSON('''')", "toJSON('a\"b')",
    "toJSON('${{')", "'x}}y'", "format('}}{0}{{', '}}')", "toJSON(format('{0}', ''''))", "'  pad  '",
    "toJSON('  pad  ')", "'\u00e9\u0301'", "toJSON('\u00e9\u0301')", "toJSON('\U0001F600')",
    "toJSON('\ufeff')", "toJSON('\u200b')", "toJSON('\u0085')", "toJSON('\u007f')", "toJSON('\u00a0')",
    "toJSON('/')", "toJSON('</script>')",
]

# C. comparisons of mixed types, NaN, Infinity, case
C['cmp'] = [
    "fromJSON('[]') == 0", "fromJSON('[]') == ''", "fromJSON('[]') == fromJSON('[]')", "fromJSON('{}') != 0",
    "fromJSON('[1]') == '1'", "fromJSON('[]') < 1", "fromJSON('[]') >= 0", "fromJSON('{}') == fromJSON('{}')",
    "fromJSON('[]') == null", "fromJSON('{}') == true", "fromJSON('[]') == false",
    "fromJSON('NaN') == fromJSON('NaN')", "fromJSON('NaN') != fromJSON('NaN')", "fromJSON('NaN') < 1",
    "fromJSON('NaN') <= fromJSON('NaN')", "fromJSON('NaN') >= 1", "fromJSON('NaN') > 1", "'abc' < 1", "'abc' >= 1",
    "'abc' == NaN", "NaN == NaN", "NaN != NaN", "NaN < Infinity", "NaN <= NaN", "Infinity > 1e308",
    "'Infinity' == Infinity", "'infinity' == Infinity", "' Infinity ' == Infinity", "'-Infinity' < 0",
    "'\u221e' == Infinity", "'1e400' == Infinity", "'1e-400' == 0", "'-0' == 0", "'NaN' == 'nan'",
    "'NaN' == NaN", "'+Infinity' == Infinity", "'Inf' == Infinity", "'1e400' > 1e308",
    "true == 'TRUE'", "'1' == true", "' 1 ' == true", "'0' == false", "null == fromJSON('null')",
    "null < 'a'", "null == ' '", "null <= ''", "null >= false", "true > '0.5'", "false < 'x'",
    "'ABC' == 'abc'", "'\u01c5' == '\u01c6'", "'\ufb00' == 'FF'", "'\u00e4' == '\u00c4'", "'i' == 'I'",
    "'\u0131' == 'i'", "'\u03c3' == '\u03c2'", "'\u03a3' == '\u03c2'", "'_' < 'a'", "'[' < 'a'", "'a' < '['",
    "'\U0001F600' < '\uff5a'", "'\uff5a' > '\U0001F600'", "'\U0001F600' == '\U0001F600'",
    "'\u00e9' == 'e\u0301'", "'\U00010428' == '\U00010400'", "'\u1e9e' == '\u00df'",
    "github == github", "github.event == github['event']", "github.event == github.event", "env == env",
    "matrix == matrix", "steps == steps", "job == job", "runner == runner", "strategy == strategy",
    "github.event.repository == github.event.repository", "github == fromJSON(toJSON(github.event))",
    "matrix.os == matrix['OS']", "1 == '1.0'", "1 == ' 0x1 '", "16 == '0x10 '", "'0x10' == '16'",
    "'1e3' == 1000", "' 1 ' == 1", "'0x10' == 16", "'0X10' == 16", "'1E3' == 1000", "'1e3' == '1000'",
    "'0x1F' == 31", "'0xg' == 0", "'0x-1' == -1", "'-0x1' == -1", "'+0x1' == 1", "'0o17' == 15", "'0O17' == 15",
    "'1.' == 1", "'.1' == 0.1", "'1d' == 1", "'1f' == 1", "'1,5' == 15", "'\u0661' == 1", "'\uff11' == 1",
    "'1\u00a0' == 1", "'\u20001' == 1", "'\u30001' == 1",
]

# D. ! && || return values and precedence
C['logic'] = [
    "toJSON('a' && 'b')", "toJSON(0 || '')", "toJSON(null || null)", "toJSON(fromJSON('[]') && 1)",
    "toJSON(1 && fromJSON('[1]'))", "toJSON(!fromJSON('{}'))", "toJSON(!NaN)", "toJSON(!fromJSON('NaN'))",
    "toJSON(!-0)", "toJSON(!'0')", "toJSON(!' ')", "toJSON(-0 || 'x')", "toJSON(NaN || 'x')", "toJSON('' && github.x.y)",
    "toJSON(!'a' == false)", "toJSON(!1 && 0)", "toJSON(1 || 0 && 0)", "toJSON(0 && 1 || 2)", "toJSON(1 == 1 && 'x')",
    "toJSON(0 || -0)", "toJSON(-0 && 1)", "toJSON(null && 1)", "toJSON(false || null)", "toJSON('' || false)",
    "toJSON(fromJSON('NaN') || fromJSON('NaN'))", "toJSON(fromJSON('-0.0') || 'y')", "toJSON(1e-400 || 'z')",
    "toJSON(fromJSON('1e-400') || 'z')", "toJSON(!!fromJSON('[]'))", "toJSON(!!'false')", "toJSON(!(1 == 2) && 'q')",
    "toJSON(1 && 2 && 3)", "toJSON(0 || 0 || 0)", "toJSON(true && fromJSON('{\"a\":1}'))", "1 && 'mixed' || 0",
    "0 && 'a' || fromJSON('[]')", "toJSON(!null == !0)", "toJSON(!'' == !null)", "!fromJSON('[]')", "'' || -0",
    "toJSON(env.NOPE || 'd')", "toJSON(github.nope && 'x')", "toJSON(steps.nope.outputs.x || 'q')",
    # short-circuit with an erroring right side
    "toJSON(false && fromJSON('{'))", "toJSON(true || fromJSON('{'))", "toJSON(null && format('{1}'))",
    "toJSON('' && join(fromJSON('x')))", "toJSON(1 || format('{', 1))", "toJSON(0 && format('{0}'))",
    "toJSON(true || fromJSON('[1]')[9].x)", "toJSON(false && hashFiles('../x'))", "toJSON(true || hashFiles('../x'))",
    "toJSON((false && fromJSON('{')) || 'r')", "toJSON(1 == 2 && fromJSON('{'))", "toJSON(!true && fromJSON('{'))",
    "toJSON(contains('a', 'b') && fromJSON('{'))", "toJSON(fromJSON('[]') || fromJSON('{'))",
    "toJSON('a' == 'A' || fromJSON('{'))", "toJSON(0 && fromJSON('{') || 'k')",
    # errors on the right side that is evaluated
    "toJSON(true && fromJSON('{'))", "toJSON(false || format('{1}'))", "toJSON(1 && format('{', 1))",
]

# E. format
C['fmt'] = [
    "format('{0}{1}{2}{3}{4}{5}{6}{7}{8}{9}{10}', 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10)",
    "format('{10}', 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 't')", "format('{11}', 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 't')",
    "format('{19}{0}', 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 'n')",
    "format('{{{0}}}', 1)", "format('{{0}}', 1)", "format('}}{{', 1)", "format('{{', 1)", "format('{0}}}', 1)",
    "format('{{{0}', 1)", "format('{0', 1)", "format('0}', 1)", "format('{0:}', 1)", "format('{0:D3}', 1)",
    "format('{0,3}', 1)", "format('{0}', fromJSON('[1]'))", "format('{0}', fromJSON('{}'))",
    "format('{0}', 1e21)", "format('{0}', 0.1)", "format(1, 2)", "format(null)", "format(true, 1)",
    "format(fromJSON('[1]'))", "format('{0}', fromJSON('0.30000000000000004'))", "format('{0}', fromJSON('1e-7'))",
    "format('{0}', fromJSON('123456789012345678'))", "format('{0}', fromJSON('1.5e300'))",
    "format('{0}', fromJSON('-1e-300'))", "format(format('{{0}}{0}', 'x'), 'y')", "format('{0}', null, 1)",
    "format('{1}{0}', 'a')", "format('{}', 1)", "format('{{}}', 1)", "format('{a}', 1)", "format('{0}{', 1)",
    "format('}', 1)", "format('{', 1)", "format('{0}}', 1)", "format('a}}b{{c', 1)", "format('{01}', 'a', 'b')",
    "format('{0}', fromJSON('-0'))", "format('{0}', fromJSON('-0.0'))", "format('{0}', fromJSON('1e400'))",
    "format('{0}', fromJSON('NaN'))", "format('{0}', fromJSON('9007199254740993'))", "format('{0}', 2147483648)",
    "format('{0}', 4294967296)", "format('{0}', 1e-5)", "format('{0}', 1e-4)", "format('{0}', 123456789012345)",
    "format('{0}', 1234567890123456)", "format('{0}', 0.1 == 0.1)", "format('{0}{1}', fromJSON('[1]')[0], null)",
    "format('{0:x}', 1)", "format('{0:X4}', 255)", "format('{0:N2}', 1)", "format('{0:0.00}', 1)",
    "format('{0,-3}|', 1)", "format('{0:yyyy}', 1)", "format('{0}', format('{0}', format('{0}', 'deep')))",
    "toJSON(format('{0}', fromJSON('{\"a\":1}')))",
]

# F. fromJSON / toJSON edge cases
C['json'] = [
    "fromJSON('{\"a\":1,\"a\":2}').a", "toJSON(fromJSON('{\"a\":1,\"a\":2}'))",
    "toJSON(fromJSON('{\"a\":{\"b\":1},\"a\":{\"c\":2}}'))", "toJSON(fromJSON('{\"a\":1,\"b\":2,\"a\":3}'))",
    "toJSON(fromJSON('9007199254740993'))", "toJSON(fromJSON('18446744073709551616'))",
    "toJSON(fromJSON('-9223372036854775809'))", "toJSON(fromJSON('9223372036854775807'))",
    "toJSON(fromJSON('9223372036854775808'))", "toJSON(fromJSON('-1e-400'))", "toJSON(fromJSON('-0.0'))",
    "toJSON(fromJSON('1.0'))", "toJSON(fromJSON('0.1'))", "toJSON(fromJSON('1.7976931348623157e308'))",
    "toJSON(fromJSON('5e-324'))", "toJSON(fromJSON('[0.30000000000000004]'))", "toJSON(fromJSON('1e15'))",
    "toJSON(fromJSON('1e16'))", "toJSON(fromJSON('1.5e300'))", "toJSON(fromJSON('-1e-7'))",
    "toJSON(fromJSON('123456789012345678'))", "toJSON(fromJSON('1E400'))", "toJSON(fromJSON('2.5E-3'))",
    "toJSON(fromJSON('\"\\ud83d\\ude00\"'))", "toJSON(fromJSON('\"\\ud800\"'))", "toJSON(fromJSON('\"\\udc00x\"'))",
    "fromJSON('\"\\ud800\"') == fromJSON('\"\\udbff\"')", "startsWith(fromJSON('\"\\ud83d\\ude00\"'), fromJSON('\"\\ud83d\"'))",
    "endsWith(fromJSON('\"\\ud83d\\ude00\"'), fromJSON('\"\\ude00\"'))", "contains(fromJSON('\"a\\ud83d\\ude00\"'), fromJSON('\"\\ude00\"'))",
    "toJSON(fromJSON('\"\\u0041\\/\"'))", "toJSON(fromJSON('\"\\u00E9\"'))", "toJSON(fromJSON('\"\\uFEFF\"'))",
    "toJSON(fromJSON('\"\\u2028\"'))", "toJSON(fromJSON('\"\\u001f\"'))", "toJSON(fromJSON('\"\\b\\f\\r\\t\"'))",
    "toJSON(fromJSON('{\"a\":[1,{\"b\":[]}],\"c\":{}}'))", "toJSON(fromJSON('[[[]]]'))", "toJSON(fromJSON('{\"a\":null}'))",
    "toJSON(fromJSON('[1.5, -0.0, 1e2]'))", "toJSON(fromJSON('{\"k\\\"\":\"v\\n\"}'))", "toJSON(fromJSON('{\"\u00e9\":1}'))",
    "toJSON(fromJSON('[{},[],{\"a\":[{}]}]'))", "toJSON(fromJSON('{\"\":{\"\":[]}}'))", "toJSON(fromJSON('[true,false,null]'))",
    "toJSON(fromJSON('[\"\\u0000\"]'))", "toJSON(fromJSON('  {\"a\" : 1 }  '))", "toJSON(fromJSON('[1,\n2]'))",
    "toJSON(fromJSON(' \"x\" '))", "toJSON(fromJSON('\"\"'))", "toJSON(fromJSON('{\"A\":1,\"a\":2}'))",
    "fromJSON('{\"A\":1,\"a\":2}').a", "fromJSON('{\"a\":1,\"A\":2}').A", "toJSON(fromJSON('{\"a\":{\"x\":1},\"A\":{\"y\":2}}').a)",
    "toJSON(toJSON(fromJSON('{\"a\":[1]}')))", "toJSON(fromJSON(toJSON('x')))", "toJSON(fromJSON(toJSON(fromJSON('[1,{}]'))))",
        "toJSON(fromJSON('" + '[' * 63 + '1' + ']' * 63 + "')) != ''",
    "toJSON(fromJSON('" + '[' * 64 + '1' + ']' * 64 + "')) != ''",
    "toJSON(fromJSON('" + '[' * 65 + '1' + ']' * 65 + "')) != ''",
    "toJSON(fromJSON('" + '{"a":' * 64 + '1' + '}' * 64 + "')) != ''",
    "toJSON(fromJSON('" + '{"a":' * 65 + '1' + '}' * 65 + "')) != ''",
]

# G. join / contains / startsWith / endsWith on arrays, objects, null
C['fn'] = [
    "join(fromJSON('{\"a\":1,\"b\":2}'))", "join(fromJSON('[1.0, 0.1, -0, 1e21, null, true, \"x\", [], {}]'), '|')",
    "join(fromJSON('[1,2]'), '')", "join(fromJSON('[1,2]'), fromJSON('{}'))", "join(fromJSON('[1,2]'), true)",
    "join(fromJSON('[1,2]'), 0.5)", "join(fromJSON('[\"a\"]'), fromJSON('[\"x\"]'))", "join(fromJSON('[]'))",
    "join(fromJSON('[null]'))", "join(fromJSON('[\"\"]'), 'z')", "join(fromJSON('[-0.0, 1e-7]'), ',')",
    "join(fromJSON('[0.30000000000000004]'))", "join(fromJSON('[123456789012345678]'))", "join(fromJSON('[NaN, Infinity]'))",
    "join('s', fromJSON('[1]'))", "join(fromJSON('[\"a\",\"b\"]'), '\u00e9')", "join(github.nope, ',')",
    "contains(fromJSON('{\"a\":1}'), 1)", "contains(fromJSON('[{\"a\":1}]'), fromJSON('{\"a\":1}'))",
    "contains(fromJSON('[null]'), null)", "contains(fromJSON('[NaN]'), fromJSON('NaN'))", "contains(fromJSON('[\"NaN\"]'), 'nan')",
    "contains('NaN', fromJSON('NaN'))", "contains(fromJSON('[1]'), '1.0')", "contains(fromJSON('[\"1.0\"]'), 1)",
    "contains(fromJSON('[\" \"]'), 0)", "contains(fromJSON('[false]'), 0)", "contains(fromJSON('[false]'), '')",
    "contains(fromJSON('[\"\"]'), false)", "contains(fromJSON('[\"0x10\"]'), 16)", "contains(fromJSON('[16]'), '0x10')",
    "contains(fromJSON('[\"Infinity\"]'), fromJSON('Infinity'))", "contains(fromJSON('[\"\u00df\"]'), 'SS')",
    "contains('\u00df', 's')", "contains('STRASSE', '\u00df')", "contains(fromJSON('[\"\u0130\"]'), 'i')",
    "contains(fromJSON('[\"a\"]'), fromJSON('[\"a\"]'))", "contains(fromJSON('[[]]'), fromJSON('[]'))",
    "contains(fromJSON('[1,2]'), fromJSON('[1,2]')[0])", "contains(null, null)", "contains('', null)",
    "contains(fromJSON('[true]'), 1)", "contains(fromJSON('[1]'), true)", "contains(fromJSON('[\"true\"]'), true)",
    "contains(fromJSON('{\"a\":\"x\"}'), 'x')", "contains(fromJSON('{\"a\":\"x\"}'), 'Obj')", "contains(fromJSON('[1]'), 'Arr')",
    "contains(1.5, '.')", "contains(1e-7, 'E-')", "contains(-0, '0')", "contains(fromJSON('-0.0'), '-')",
    "startsWith(fromJSON('[1]'), 'A')", "endsWith(fromJSON('{}'), 'ject')", "startsWith(null, null)",
    "endsWith(1.50, '5')", "startsWith(fromJSON('1e21'), '1E')", "startsWith(-0, '-0')", "startsWith('', null)",
    "endsWith('x', '')", "startsWith(fromJSON('[]'), '')", "endsWith(true, 'E')", "startsWith(1e-7, '1E-0')",
    "endsWith(fromJSON('NaN'), 'n')", "startsWith(fromJSON('Infinity'), 'inf')", "startsWith('\u00c4bc', '\u00e4')",
    "endsWith('a\u0131', 'I')", "startsWith('\U00010428x', '\U00010400')",
]

# H. object filters and property access
C['flt'] = [
    "toJSON(fromJSON('{\"a\":null}').a.*)", "toJSON(fromJSON('null').*.a)", "toJSON(fromJSON('{\"a\":{\"0\":\"x\"}}').a['0'])",
    "toJSON(fromJSON('{\"0\":\"x\"}')[0])", "toJSON(fromJSON('{\"0\":\"x\"}')['0'])", "toJSON(fromJSON('[\"x\"]')['0'])",
    "toJSON(fromJSON('[{\"b\":1},2,\"s\",null,[{\"b\":3}]]').*.b)", "toJSON(fromJSON('[[1,2],[3]]').*.*)",
    "toJSON(fromJSON('{\"x\":[1],\"y\":{\"z\":2}}').*.*)", "toJSON(fromJSON('{\"a\":null}').a.*.b)",
    "toJSON(fromJSON('[{\"a\":[1,2]},{\"a\":[3,4]}]').*.a[1])", "toJSON(fromJSON('[{\"a\":[1,2]},{\"a\":[3,4]}]').*.a.*)",
    "toJSON(fromJSON('{\"a-b\":1}').a-b)", "toJSON(fromJSON('{\"A-B\":1}').a-b)", "toJSON(fromJSON('{\"a_b\":1}').A_B)",
    "toJSON(fromJSON('{\"a-\":1}')['a-'])", "toJSON(fromJSON('{\"1a\":1}')['1a'])", 
    "toJSON(fromJSON('{\"\u00c4\":1}')['\u00e4'])", "toJSON(fromJSON('{\"K\":1}')['\u212a'])", "toJSON(fromJSON('{\"ss\":1}')['\u00df'])",
    "toJSON(fromJSON('{\"a\":{\"b\":1}}')['a']['b'])", "toJSON(fromJSON('{\"a\":{\"b\":1}}')['a'].b)",
    "toJSON(fromJSON('{\"a\":{\"b\":1}}').a['B'])", "toJSON(fromJSON('{\"a\":[{\"b\":1}]}').a.*.b)",
    "toJSON(fromJSON('{\"a\":[{\"b\":1}]}').*.*.b)", "toJSON(fromJSON('[{\"a\":{\"b\":{\"c\":1}}}]').*.a.b.c)",
    "toJSON(fromJSON('[{\"a\":{\"b\":{\"c\":1}}}]').*.*.*.*)", "toJSON(fromJSON('[{\"a\":1}]').*.a.b)",
    "toJSON(fromJSON('{\"a\":[1,2]}').a.*)", "toJSON(fromJSON('{\"a\":\"str\"}').a.*)", "toJSON(fromJSON('{\"a\":\"str\"}').a[0])",
    "toJSON(fromJSON('[1,2,3]')[1.9])", "toJSON(fromJSON('[1,2,3]')[-0.5])", "toJSON(fromJSON('[1,2,3]')['2'])",
    "toJSON(fromJSON('[1,2,3]')[' 2'])", "toJSON(fromJSON('[1,2,3]')['0x2'])", "toJSON(fromJSON('[1,2,3]')['2.0'])",
    "toJSON(fromJSON('[1,2,3]')['1e0'])", "toJSON(fromJSON('[1,2,3]')[fromJSON('\"2\"')])", "toJSON(fromJSON('[1,2,3]')[true])",
    "toJSON(fromJSON('[1,2,3]')[false])", "toJSON(fromJSON('[1,2,3]')[''])", "toJSON(fromJSON('[1,2,3]')[fromJSON('[]')])",
    "toJSON(fromJSON('{\"true\":1}')[true])", "toJSON(fromJSON('{\"1\":1}')[1.0])", "toJSON(fromJSON('{\"0.5\":1}')[.5])",
    "toJSON(fromJSON('{\"-0\":1}')[-0])", "toJSON(fromJSON('{\"0\":1}')[-0])", "toJSON(fromJSON('{\"1e+21\":1,\"1E+21\":2}')[1e21])",
    "toJSON(fromJSON('{\"Array\":1}')[fromJSON('[]')])", "toJSON(fromJSON('{\"\":1}')[null])",
    "toJSON(github['event_name'])", "toJSON(github['EVENT_NAME'])", "toJSON(github.Event_Name)", "toJSON(github['event-name'])",
    "toJSON(runner['OS'] == runner.os)", "toJSON(matrix['os'] == matrix.OS)", "toJSON(env['NOPE'])", "toJSON(steps['nope'])",
    "toJSON(job['STATUS'])", "toJSON(strategy['FAIL-FAST'])", "toJSON(strategy.Job-Index)", "toJSON(github.event.*.nope)",
    "toJSON(fromJSON('{\"a\":1}').*[0])", "toJSON(fromJSON('[[1],[2]]')[0].*)", "toJSON((fromJSON('[[1],[2]]').*)[1])",
]

# I. -0 as an operand of && and || (follow-up of logic019/020/039)
C['neg0'] = [
    "toJSON(0 || -0)", "format('{0}', 0 || -0)", "toJSON(true && -0)", "toJSON(-0 || -0)", "toJSON(fromJSON('[]') && -0)",
    "toJSON(false || -0.0)", "toJSON(case(true, -0, 1))", "startsWith(0 || -0, '-')", "toJSON((-0))", "toJSON(-0 == 0 && -0)",
    "toJSON(fromJSON('[1,2]')[0] && -0)", "toJSON(null || -0.0e0)", "toJSON('' || -0 || 1)", "0 || -0", "-0 && 1",
    "join(fromJSON('[1]'), 0 || -0)", "contains(0 || -0, '-')", "toJSON(fromJSON(toJSON(0 || -0)))", "toJSON(!(0 || -0))",
    "toJSON(1 && -0.0)", "toJSON(-0.0 || 0)", "toJSON(0 || -1e-400)", "toJSON(-1e-400 && 1)", "toJSON(fromJSON('-0.0') || 0)",
    "toJSON(0 || fromJSON('-0.0'))", "toJSON(true && fromJSON('-1e-400'))", "toJSON(case(false, 1, -0))",
]
# J. numbers and strings read through a property path after fromJSON (key-order path, ADR 0117)
C['jpath'] = [
    "toJSON(fromJSON('{\"a\":1.0}').a)", "toJSON(fromJSON('{\"a\":1e400}').a)", "toJSON(fromJSON('{\"a\":[1.0,1e2,-0.0,0x10,.5,010]}').a)",
    "toJSON(fromJSON('[1.0]')[0])", "toJSON(fromJSON('{\"a\":{\"b\":1E2}}').a)", "toJSON((fromJSON('{\"a\":2.50}')).a)",
    "toJSON(fromJSON('{\"a\":\"\\u0041\"}').a)", "toJSON(fromJSON('{\"a\":NaN}').a)", "toJSON(fromJSON('{\"a\":1}') && fromJSON('{\"a\":1.0}').a)",
    "fromJSON('{\"a\":1.0}').a", "toJSON(fromJSON('{\"a\":{\"x\":1.0,\"y\":\"\\u00e9\",\"z\":1e400}}').a)",
    "toJSON(fromJSON('{\"a\":[{\"b\":1.50}]}').a.*.b)", "toJSON(fromJSON('{\"a\":1.0}').*)", "toJSON(fromJSON('{\"a\":\"x\\/y\"}').a)",
    "toJSON(fromJSON('{\"a\":123456789012345678}').a)", "toJSON(fromJSON('{\"a\":-0}').a)", "toJSON(fromJSON('{\"a\":-0.0}').a)",
    "toJSON(fromJSON('{\"a\":01}').a)", "toJSON(fromJSON('{\"a\":0x1F}').a)", "toJSON(fromJSON('{\"a\":''s''}').a)",
    "toJSON(fromJSON('{\"a\":[1,]}').a)", "toJSON(fromJSON('{a:1.0}').a)", "toJSON(fromJSON('{\"a\":/*c*/1.0}').a)",
    "toJSON(fromJSON('{\"a\":1.0}')['a'])", "toJSON(false || fromJSON('{\"a\":1.0}'))", "toJSON(fromJSON('{\"a\":{\"b\":[1.0]}}').a.b)",
    "toJSON(fromJSON('{\"a\":Infinity}').a)", "toJSON(fromJSON('{\"a\":-Infinity}').a)", "toJSON(fromJSON('{\"a\":1e-400}').a)",
    "toJSON(fromJSON('{\"a\":-1e-400}').a)", "toJSON(fromJSON('{\"a\":9007199254740993}').a)", "toJSON(fromJSON('{\"a\":18446744073709551616}').a)",
    "toJSON(fromJSON('{\"a\":\"\\ud83d\\ude00\"}').a)", "toJSON(fromJSON('{\"a\":\"<&>\"}').a)", "toJSON(fromJSON('{\"a\":\"\\u0085\"}').a)",
    "toJSON(fromJSON('{\"a\":\"\\u2028\"}').a)", "toJSON(fromJSON('{\"a\":\"\\u007f\"}').a)", "toJSON(fromJSON('{\"a\":true}').a)",
    "toJSON(fromJSON('{\"a\":undefined}').a)", "toJSON(fromJSON('{\"a\":1.0,\"a\":2.0}').a)", "toJSON(fromJSON('{\"a\":{\"b\":1.0},\"A\":{\"b\":2.0}}').a)",
    "toJSON(fromJSON('{\"a\":[[1.0]]}').a[0])", "toJSON(fromJSON('{\"a\":{\"b\":5e-324}}').a.b)", "toJSON(fromJSON('{\"a\":1.7976931348623157e308}').a)",
    "toJSON(fromJSON('{\"a\":0.30000000000000004}').a)", "toJSON(fromJSON('{\"a\":1e21}').a)", "toJSON(fromJSON('{\"a\":1E-7}').a)",
    "format('{0}', toJSON(fromJSON('{\"a\":1.0}').a))", "join(fromJSON('{\"a\":[1.0,1e400]}').a, ',')", "toJSON(fromJSON('{\"a\":[1.0,1e400]}').a.*)",
    "toJSON(fromJSON('{\"a\":1.0}').a == 1)", "toJSON(fromJSON('{\"a\":{\"b\":1.0}}')['a']['b'])", "toJSON(fromJSON('{\"a\":\"\\u0000\"}').a)",
]

GH_REFUSED = set()  # filled after GitHub runs (cases GitHub refuses at load must move to su-ld)


def esc(s):
    out = []
    for ch in s:
        o = ord(ch)
        if ch in '"\\':
            out.append('\\' + ch)
        elif o < 0x20 or 0x7f <= o < 0xa0 or ch in '\u2028\u2029\ufeff':
            out.append('\\u%04x' % o)
        else:
            out.append(ch)
    return '"' + ''.join(out) + '"'


ENC = "v=${v//$'\\r'/\\\\r}; v=${v//$'\\n'/\\\\n}; printf 'DIFF::%s=%s\\n' \"$K\" \"$v\"\n"
RUN_ENV = "v=$V; " + ENC


def run_text(k, e):
    return ("v=$(cat <<'SU_EOF'\n${{ " + e + " }}\nSU_EOF\n); K=" + k + "; " + ENC)


def g1_wf(cat, cases):
    out = [f'name: g-{cat}', 'on: push', 'jobs:', '  r:', '    strategy:', '      fail-fast: false', '      matrix:',
           '        os: [ubuntu-latest, windows-latest]', '    runs-on: ${{ matrix.os }}',
           '    defaults:', '      run:', '        shell: bash', '    steps:']
    for i, e in enumerate(cases):
        k = f'{cat}{i:03d}'
        if e in GH_REFUSED:
            continue
        out += [f'      - id: e{k}', '        if: always()', '        continue-on-error: true',
                '        env:', f'          K: e{k}', '          V: ' + esc('${{ ' + e + ' }}'),
                '        run: ' + esc(RUN_ENV)]
        out += [f'      - id: t{k}', '        if: always()', '        continue-on-error: true',
                '        run: ' + esc(run_text('t' + k, e))]
    return '\n'.join(out) + '\n'


def write(fx, files, extra=None):
    d = os.path.join(ROOT, 'fixtures', fx)
    if os.path.exists(d):
        shutil.rmtree(d)
    for rel, txt in files.items():
        p = os.path.join(d, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', newline='\n', encoding='utf-8') as f:
            f.write(txt)
    with open(os.path.join(d, 'difftest.json'), 'w') as f:
        json.dump(extra or {'lci_args': ['--parallel', '1']}, f)
    with open(os.path.join(d, 'README.md'), 'w', newline='\n') as f:
        f.write(f'SU expression cases ({fx}).\n')


def gen_g1(fx='su-g1', cats=None):
    files = {}
    allc = {}
    for cat, cases in C.items():
        if cats is not None and cat not in cats:
            continue
        # split long categories so one job has at most ~120 steps
        parts = [cases[i:i + 60] for i in range(0, len(cases), 60)]
        for j, part in enumerate(parts):
            name = cat if j == 0 else f'{cat}{j}'
            base = j * 60
            wf = g1_wf(cat, [])  # header only
            out = wf.rstrip('\n').split('\n')
            for i, e in enumerate(part):
                k = f'{cat}{base + i:03d}'
                allc[k] = e
                if e in GH_REFUSED:
                    continue
                out += [f'      - id: e{k}', '        if: always()', '        continue-on-error: true',
                        '        env:', f'          K: e{k}', '          V: ' + esc('${{ ' + e + ' }}'),
                        '        run: ' + esc(RUN_ENV)]
                out += [f'      - id: t{k}', '        if: always()', '        continue-on-error: true',
                        '        run: ' + esc(run_text('t' + k, e))]
            out[0] = f'name: g-{name}'
            files[f'.github/workflows/g-{name}.yml'] = '\n'.join(out) + '\n'
    files['cases.json'] = json.dumps(allc, indent=0, ensure_ascii=False) + '\n'
    write(fx, files)
    print(fx, 'cases', len(allc))


def gen_g2():
    # second half of cmp (g-cmp1 was refused whole by lci: raw NUL case) + follow-ups
    gen_g1('su-g2', ['cmp', 'neg0', 'jpath'])
    d = os.path.join(ROOT, 'fixtures', 'su-g2', '.github', 'workflows')
    os.remove(os.path.join(d, 'g-cmp.yml'))


# ---------------------------------------------------------------- su-s1: other sites
SCAL = [
    "1.0", "-0", "1e21", "0.1", "fromJSON('0.30000000000000004')", "fromJSON('1e-7')", "null", "true", "false", "''",
    "'0'", "fromJSON('NaN')", "fromJSON('-0.0')", "fromJSON('Infinity')", "Infinity", "NaN", "0x10", "github.nope",
    "fromJSON('123456789012345678')", "1e-400", "fromJSON('\"\"')", "fromJSON('\" \"')", "fromJSON('\"false\"')",
    "-0.0", "toJSON(fromJSON('{\"a\":[1]}'))", "format('{0}', fromJSON('[1]'))", "' x '", "'l1\nl2'", "007", ".5",
    "1 == 1", "'a' == 'A'", "fromJSON('1.50')", "fromJSON('100')", "2147483648", "0.000001", "1e-7",
]
OBJ = ["fromJSON('[1,2]')", "fromJSON('{\"a\":1}')", "fromJSON('[]')"]
TRUTH = [
    "fromJSON('NaN')", "-0", "'0'", "' '", "fromJSON('[]')", "fromJSON('{}')", "0.0", "'false'", "null",
    "fromJSON('-0.0')", "fromJSON('1e-400')", "1e-400", "5e-324", "0x0", "'0x0' == 0", "fromJSON('\"\"')",
    "fromJSON('false')", "format('')", "toJSON('')", "join(fromJSON('[]'))", "github.nope", "'a' && 0", "!0 && 'x'",
    "Infinity", "NaN", "fromJSON('Infinity')", "'NaN'", "fromJSON('\"0\"')", "1 == 1.0 && '0'",
    "contains(fromJSON('[]'), null)", "fromJSON('[]')[0]", "github.event.nope.x", "'' || 0", "0 || ''",
    "success() && fromJSON('NaN')", "always() && 0", "!cancelled() && '0'", "always() && fromJSON('[]')",
    "${{ 'false' }}", "${{ '0' }}", "${{ 0 }}", "${{ '' }}", "${{ fromJSON('[]') }}", "${{ null }}",
    " ${{ 0 }} ", "${{ 0 }} && true", "${{ false }}${{ false }}", "github.event_name == 'push' && -0",
    "toJSON(0) == '0'", "fromJSON('0.0')", "fromJSON('[0]')[0]", "fromJSON('{\"a\":0}').a || fromJSON('{\"a\":0}').*[0]",
]
STEP_ONLY_TRUTH = ["env.UNSET_SU", "steps.nope.outputs.x", "matrix.os && 0", "matrix.nope", "job.nope",
                   "steps.ran.outcome == 'Success' && 'x'", "contains(steps.*.outcome, 'SUCCESS')", "runner.nope || 0"]
# job if: may not read env/steps/matrix/job/runner


def key(prefix, i):
    return f'{prefix}{i:02d}'


def s1_files():
    files = {}
    hdr = ['    strategy:', '      fail-fast: false', '      matrix:', '        os: [ubuntu-latest, windows-latest]',
           '    runs-on: ${{ matrix.os }}']
    loop = ("for n in $(compgen -e | grep -E '^(W|J|N|T|M)_' | sort); do v=${!n}; v=${v//$'\\r'/\\\\r}; "
            "v=${v//$'\\n'/\\\\n}; printf 'DIFF::%s=%s\\n' \"$n\" \"$v\"; done\n")
    # sites.yml: workflow env, job env, outputs, step if, with:
    L = ['name: sites', 'on: push', 'env:']
    L += [f'  W_{key("s", i)}: ' + esc('${{ ' + e + ' }}') for i, e in enumerate(SCAL)]
    L += ['jobs:', '  prod:'] + hdr + ['    outputs:']
    L += [f'      o_{key("s", i)}: ' + esc('${{ ' + e + ' }}') for i, e in enumerate(SCAL)]
    L += ['    env:']
    L += [f'      J_{key("s", i)}: ' + esc('${{ ' + e + ' }}') for i, e in enumerate(SCAL)]
    L += ['    defaults:', '      run:', '        shell: bash', '    steps:',
          '      - id: ran', '        env:']
    L += [f'          T_W{key("s", i)}: ' + esc('${{ toJSON(env.W_' + key("s", i) + ') }}') for i in range(len(SCAL))]
    L += [f'          T_J{key("s", i)}: ' + esc('${{ toJSON(env.J_' + key("s", i) + ') }}') for i in range(len(SCAL))]
    L += ['        run: ' + esc(loop)]
    for i, e in enumerate(TRUTH + STEP_ONLY_TRUTH):
        k = key('if', i)
        L += [f'      - name: {k}', '        continue-on-error: true', '        if: ' + esc(e),
              f'        run: echo "DIFF::{k}=ran"']
    for i, e in enumerate(SCAL + OBJ):
        k = key('c', i)
        L += [f'      - name: {k}', '        continue-on-error: true', '        uses: ./.github/actions/comp',
              '        with:', f'          k: {k}', '          v: ' + esc('${{ ' + e + ' }}'),
              '          m: ' + esc('<${{ ' + e + ' }}>')]
    for i, e in enumerate(SCAL + OBJ):
        k = key('n', i)
        L += [f'      - name: {k}', '        continue-on-error: true', '        uses: ./.github/actions/js',
              '        with:', f'          k: {k}', '          v: ' + esc('${{ ' + e + ' }}'),
              '          m: ' + esc('<${{ ' + e + ' }}>')]
    L += ['  cons:', '    needs: prod'] + hdr + ['    defaults:', '      run:', '        shell: bash', '    steps:',
                                                 '      - env:']
    L += [f'          N_{key("s", i)}: ' + esc('${{ needs.prod.outputs.o_' + key("s", i) + ' }}') for i in range(len(SCAL))]
    L += [f'          T_N{key("s", i)}: ' + esc('${{ toJSON(needs.prod.outputs.o_' + key("s", i) + ') }}')
          for i in range(len(SCAL))]
    L += ['        run: ' + esc(loop)]
    files['.github/workflows/sites.yml'] = '\n'.join(L) + '\n'

    # jobif.yml: one job per case, server rules
    L = ['name: jobif', 'on: push', 'jobs:']
    for i, e in enumerate(TRUTH):
        k = key('jif', i)
        L += [f'  {k}:', '    if: ' + esc(e)] + hdr + ['    steps:', '      - shell: bash',
                                                        f'        run: echo "DIFF::{k}=ran"']
    files['.github/workflows/jobif.yml'] = '\n'.join(L) + '\n'

    # objects in job env / outputs (one job each), in workflow env (one file each)
    L = ['name: objs', 'on: push', 'jobs:']
    for i, e in enumerate(OBJ):
        L += [f'  je{i}:'] + hdr + ['    env:', '      M_v: ' + esc('${{ ' + e + ' }}'), '      M_m: ' + esc('<${{ ' + e + ' }}>'),
                                    '    steps:', '      - shell: bash', '        env:',
                                    '          T_v: ${{ toJSON(env.M_v) }}', '        run: ' + esc(loop)]
        L += [f'  jo{i}:'] + hdr + ['    outputs:', '      o: ' + esc('${{ ' + e + ' }}'), '      m: ' + esc('<${{ ' + e + ' }}>'),
                                    '    steps:', '      - shell: bash', '        run: echo DIFF::x=1']
        L += [f'  jc{i}:', f'    needs: jo{i}'] + hdr + ['    steps:', '      - shell: bash', '        env:',
                                                          f'          N_o: ${{{{ needs.jo{i}.outputs.o }}}}',
                                                          f'          N_m: ${{{{ needs.jo{i}.outputs.m }}}}',
                                                          f'          T_o: ${{{{ toJSON(needs.jo{i}.outputs) }}}}',
                                                          '        run: ' + esc(loop)]
        files[f'.github/workflows/wenv{i}.yml'] = '\n'.join(
            [f'name: wenv{i}', 'on: push', 'env:', '  W_v: ' + esc('${{ ' + e + ' }}'), '  W_m: ' + esc('<${{ ' + e + ' }}>'),
             'jobs:', '  w:'] + hdr + ['    steps:', '      - shell: bash', '        env:', '          T_v: ${{ toJSON(env.W_v) }}',
                                       '        run: ' + esc(loop)]) + '\n'
    files['.github/workflows/objs.yml'] = '\n'.join(L) + '\n'

    files['.github/actions/comp/action.yml'] = '\n'.join([
        'name: comp', 'inputs:', '  k: {required: true}', '  v: {required: false}', '  m: {required: false}', 'runs:',
        '  using: composite', '  steps:', '    - shell: bash', '      env:', '        V: ${{ inputs.v }}',
        '        T: ${{ toJSON(inputs.v) }}', '        M: ${{ inputs.m }}', '        K: ${{ inputs.k }}',
        '      run: ' + esc("for p in V T M; do v=${!p}; v=${v//$'\\r'/\\\\r}; v=${v//$'\\n'/\\\\n}; "
                           "printf 'DIFF::%s_%s=%s\\n' \"$K\" \"$p\" \"$v\"; done\n")]) + '\n'
    files['.github/actions/js/action.yml'] = '\n'.join([
        'name: js', 'inputs:', '  k: {required: true}', '  v: {required: false}', '  m: {required: false}', 'runs:',
        '  using: node20', '  main: index.js']) + '\n'
    files['.github/actions/js/index.js'] = (
        "const e = (s) => (s === undefined ? '<undef>' : s.replace(/\\r/g, '\\\\r').replace(/\\n/g, '\\\\n'));\n"
        "const k = process.env.INPUT_K;\n"
        "for (const p of ['V', 'M']) console.log(`DIFF::${k}_${p}=${e(process.env['INPUT_' + p])}`);\n")
    return files


def gen_s2():
    # with: sites again, with actions/checkout (su-s1 had none, so GitHub found no local action)
    f1 = s1_files()
    L = ['name: withs', 'on: push', 'jobs:', '  w:', '    strategy:', '      fail-fast: false', '      matrix:',
         '        os: [ubuntu-latest, windows-latest]', '    runs-on: ${{ matrix.os }}', '    steps:',
         '      - uses: actions/checkout@v4']
    src = f1['.github/workflows/sites.yml'].split('\n')
    i = next(n for n, l in enumerate(src) if l.startswith('      - name: c00'))
    j = next(n for n, l in enumerate(src) if l.startswith('  cons:'))
    L += src[i:j]
    files = {'.github/workflows/withs.yml': '\n'.join(L) + '\n',
             '.github/actions/comp/action.yml': f1['.github/actions/comp/action.yml'],
             '.github/actions/js/action.yml': f1['.github/actions/js/action.yml'],
             '.github/actions/js/index.js': f1['.github/actions/js/index.js']}
    write('su-s2', files)
    print('su-s2')


def gen_s1():
    files = s1_files()
    files['cases.json'] = json.dumps({'SCAL': SCAL, 'OBJ': OBJ, 'TRUTH': TRUTH, 'STEP_ONLY_TRUTH': STEP_ONLY_TRUTH},
                                     indent=0, ensure_ascii=False) + '\n'
    write('su-s1', files)
    print('su-s1', len(SCAL), len(OBJ), len(TRUTH), len(STEP_ONLY_TRUTH))


# ---------------------------------------------------------------- su-ld: one file per load-risky case
LD = {
    # literals
    'l01': ('env', "-.5"), 'l02': ('env', "-5."), 'l03': ('env', "-1e+3"), 'l04': ('env', "-007"), 'l05': ('env', "+.5"),
    'l06': ('env', "-.0"), 'l07': ('env', "+-1"), 'l08': ('env', "--1"), 'l09': ('env', "-+1"), 'l10': ('env', "+0x10"),
    'l11': ('env', ".e1"), 'l12': ('env', "0xFFFFFFFFF"), 'l13': ('env', "1.5.5"), 'l14': ('env', "1e1e1"),
    'l15': ('env', "1__0"), 'l16': ('env', "fromJSON('{\"Ä\":1}').ä"), 'l17': ('env', "github.event-name"),
    'l18': ('env', "github.a-"), 'l19': ('env', "github['a'].b-c"), 'l20': ('env', '"a"'), 'l21': ('env', "'a' 'b'"),
    'l22': ('env', "!!!0"), 'l23': ('env', "! 0"), 'l24': ('env', "null.a"), 'l25': ('env', "true.x"),
    'l26': ('env', "'abc'.length"), 'l27': ('env', "fromJSON('[1]').length"), 'l28': ('env', "NaN.x"), 'l29': ('env', "- -1"),
    'l30': ('env', "-(-1)"), 'l31': ('env', "0x1F"), 'l32': ('env', "0xff == 255"), 'l33': ('env', "-0x0"),
    'l34': ('env', "1e+"), 'l35': ('env', "1.e"), 'l36': ('env', "0e"), 'l37': ('env', "1e-"), 'l38': ('env', "00.5"),
    'l39': ('env', "0x.8"), 'l40': ('env', "github.x_1-2_"), 'l41': ('env', "github._x"), 'l42': ('env', "github.1x"),
    'l43': ('env', "fromJSON('{}').*.*.*"), 'l44': ('env', "github.*[0]"), 'l45': ('env', "(github).event_name"),
    'l46': ('env', "github .event_name"), 'l47': ('env', "github. event_name"), 'l48': ('env', "github ['event_name']"),
    'l49': ('env', "fromJSON ('1')"), 'l50': ('env', "FROMJSON('1')"), 'l51': ('env', "TRUE"), 'l52': ('env', "nan"),
    'l53': ('env', "infinity"), 'l54': ('env', "INFINITY"), 'l55': ('env', "Null"), 'l56': ('env', "1 != 2 == true"),
    'l57': ('env', "!1 == !0"), 'l58': ('env', "'a' == 'a' == 'a'"), 'l59': ('env', "toJSON(1,)"),
    'l60': ('env', "format('{0}', 1,,)"),
    # status functions and hashFiles in wrong places
    'f01': ('env', "success()"), 'f02': ('wenv', "always()"), 'f03': ('jenv', "failure()"), 'f04': ('out', "cancelled()"),
    'f05': ('with', "success()"), 'f06': ('name', "always()"), 'f07': ('runson', "success() && 'X'"),
    'f08': ('timeout', "success() && 5"), 'f09': ('coe', "failure()"), 'f10': ('wd', "success() && '.'"),
    'f11': ('jname', "success()"), 'f12': ('run', "success()"), 'f13': ('jif', "hashFiles('x') == ''"),
    'f14': ('jenv', "hashFiles('x')"), 'f15': ('stimeout', "always() && 5"), 'f16': ('out', "hashFiles('x')"),
    'f17': ('env', "success(1)"), 'f18': ('env', "always ()"), 'f19': ('sif', "success(1)"), 'f20': ('sif', "Success()"),
    'f21': ('sif', "ALWAYS() && false"), 'f22': ('jif', "Always() && false"), 'f23': ('sif', "hashFiles()"),
    'f24': ('sif', "case(true)"), 'f25': ('sif', "join()"), 'f26': ('sif', "toJSON()"), 'f27': ('sif', "contains('a')"),
    'c00': ('env', "'a' < 'a\u0000'"), 'c01': ('env', "'a\u0001'"), 'c02': ('env', "'a\u0008'"), 'c03': ('env', "'a\u000b'"),
    'c04': ('env', "'a\u000c'"), 'c05': ('env', "'a\u001f'"), 'c06': ('env', "'a\u007f'"), 'c07': ('env', "'a\u0085'"),
    'c08': ('env', "'a\u2028'"), 'c09': ('env', "'a\ufeff'"), 'c10': ('env', "'a\u0000b' == 'a'"), 'c11': ('env', "'\u0000'"),
    'c12': ('run', "'a\u0000'"), 'c13': ('env', "1\u0000"), 'c14': ('env', "'a'\u0001== 'a'"), 'c15': ('env', "'a'\t== 'a'"),
    'c16': ('env', "'a'\u00a0== 'a'"), 'c17': ('env', "'a'\u3000== 'a'"), 'c18': ('env', "'a'\u000c== 'a'"), 'c19': ('env', "'a'\u000b== 'a'"),
    'f28': ('sif', "fromJSON('1', '2')"), 'f29': ('sif', "startsWith('a', 'b', 'c')"), 'f30': ('sif', "format()"),
}


def ld_wf(k, site, e):
    ex = '${{ ' + e + ' }}'
    job = {'runson': None}
    L = [f'name: ld-{k}', 'on: push']
    if site == 'wenv':
        L += ['env:', '  W: ' + esc(ex)]
    L += ['jobs:', '  j:']
    if site == 'jname':
        L += ['    name: ' + esc('j ' + ex)]
    if site == 'jif':
        L += ['    if: ' + esc(e)]
    L += ['    strategy:', '      fail-fast: false', '      matrix:', '        os: [ubuntu-latest, windows-latest]']
    if site == 'runson':
        L += ['    runs-on: ' + esc('${{ ' + e.replace("'X'", 'matrix.os') + ' }}')]
    else:
        L += ['    runs-on: ${{ matrix.os }}']
    if site == 'jenv':
        L += ['    env:', '      J: ' + esc(ex)]
    if site == 'timeout':
        L += ['    timeout-minutes: ' + esc(ex)]
    if site == 'out':
        L += ['    outputs:', '      o: ' + esc(ex)]
    L += ['    steps:']
    step = ['      - shell: bash', '        continue-on-error: true']
    if site == 'name':
        step += ['        name: ' + esc('s ' + ex)]
    if site == 'sif':
        step += ['        if: ' + esc(e)]
    if site == 'coe':
        step[1] = '        continue-on-error: ' + esc(ex)
    if site == 'wd':
        step += ['        working-directory: ' + esc(ex)]
    if site == 'stimeout':
        step += ['        timeout-minutes: ' + esc(ex)]
    if site == 'env':
        step += ['        env:', '          V: ' + esc(ex)]
    if site == 'with':
        step = ['      - uses: actions/checkout@v4', '      - uses: ./.github/actions/comp', '        continue-on-error: true', '        with:', '          k: ' + k,
                '          v: ' + esc(ex)]
        L += step
    else:
        body = "v=${V-unset}; " if site != 'run' else "v=$(cat <<'SU_EOF'\n" + ex + "\nSU_EOF\n); "
        step += ['        run: ' + esc(body + "v=${v//$'\\r'/\\\\r}; v=${v//$'\\n'/\\\\n}; printf 'DIFF::" + k + "=%s\\n' \"$v\"\n")]
        L += step
    return '\n'.join(L) + '\n'


def gen_ld():
    files = {}
    for k, (site, e) in LD.items():
        files[f'.github/workflows/ld-{k}.yml'] = ld_wf(k, site, e)
    files['.github/actions/comp/action.yml'] = s1_files()['.github/actions/comp/action.yml']
    files['cases.json'] = json.dumps(LD, indent=0, ensure_ascii=False) + '\n'
    write('su-ld', files)
    print('su-ld', len(LD))


if __name__ == '__main__':
    for a in sys.argv[1:] or ['g1']:
        globals()['gen_' + a]()
