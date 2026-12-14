"""Print encoded forms of the value in env V as DIFF:: markers (tag = argv[1])."""
import base64, html, json, os, shlex, sys, urllib.parse

tag = sys.argv[1]
s = os.environ['V']
out = []


def d(k, v):
    out.append('DIFF::%s_%s=[%s]' % (tag, k, v))


d('plain', s)
for i, pre in enumerate(['', 'a', 'ab']):
    for j, post in enumerate(['', 'c', 'cd', '\n']):
        d('b64_%d%d' % (i, j), base64.b64encode((pre + s + post).encode()).decode())
up = urllib.parse.quote(s, safe='')
d('url_up', up)
d('url_low', ''.join(c.lower() if k and up[k - 1] == '%' or k > 1 and up[k - 2] == '%' else c for k, c in enumerate(up)))
d('url_slash', urllib.parse.quote(s))
d('url_plus', urllib.parse.quote_plus(s))
d('json', json.dumps(s)[1:-1])
d('json_html', json.dumps(s)[1:-1].replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026'))
d('json_apos', json.dumps(s)[1:-1].replace("'", '\\u0027'))
d('xml', s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;').replace("'", '&apos;'))
d('html', html.escape(s))
d('cmdq', s.replace('"', '\\"'))
d('exprq', s.replace("'", "''"))
d('shlex', shlex.quote(s))
d('upper', s.upper())
d('ansi', s[:5] + '\x1b[0m' + s[5:])
d('ps_pre', s[:s.rfind('&') + 1])
d('ps_post', s[s.rfind('&') + 1:])
d('half', s[:len(s) // 2])
d('bs', s.replace('/', '\\'))
d('pyrepr', repr(s))
sys.stdout.write('\n'.join(out) + '\n')
