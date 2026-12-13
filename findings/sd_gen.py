"""SD: generate sd-* case-per-job fixtures. usage: python gen.py <fixture> (cases defined below)."""
import json, os, sys

ROOT = 'D:/Coding/lci-difftest/fixtures'

# case: (uses, with-dict, report-kind)
NODE = {
    'n215cache': ('actions/setup-node@v2.1.5', {'node-version': '18', 'cache': 'npm'}),
    'n240hit': ('actions/setup-node@v2.4.0', {'node-version': '18', 'cache': 'npm', 'cache-dependency-path': 'app/package-lock.json'}),
    'n250hit': ('actions/setup-node@v2.5.0', {'node-version': '18', 'cache': 'npm', 'cache-dependency-path': 'app/package-lock.json'}),
    'n240file': ('actions/setup-node@v2.4.0', {'node-version-file': 'vf/.nvmrc'}),
    'n252file': ('actions/setup-node@v2.5.2', {'node-version-file': 'vf/.nvmrc'}),
    'n252ver': ('actions/setup-node@v2.5.2', {'version': '18'}),
    'n146ver': ('actions/setup-node@v1.4.6', {'version': '18'}),
    'n341tv': ('actions/setup-node@v3.4.1', {'node-version-file': 'vf/tv/.tool-versions'}),
    'n350tv': ('actions/setup-node@v3.5.0', {'node-version-file': 'vf/tv/.tool-versions'}),
    'n341pkg': ('actions/setup-node@v3.4.1', {'node-version-file': 'vf/eng/package.json'}),
    'n400none': ('actions/setup-node@v4.0.0', {'node-version-file': 'vf/none/package.json'}),
    'n401none': ('actions/setup-node@v4.0.1', {'node-version-file': 'vf/none/package.json'}),
    'n401ext': ('actions/setup-node@v4.0.1', {'node-version-file': 'vf/ext/package.json'}),
    'n402ext': ('actions/setup-node@v4.0.2', {'node-version-file': 'vf/ext/package.json'}),
}

PY = {
    'p222cache': ('actions/setup-python@v2.2.2', {'python-version': '3.13', 'cache': 'pip'}),
    'p230cache': ('actions/setup-python@v2.3.0', {'python-version': '3.13', 'cache': 'pip'}),
    'p300hit': ('actions/setup-python@v3.0.0', {'python-version': '3.13', 'cache': 'pip', 'cache-dependency-path': 'req/requirements.txt'}),
    'p311hit': ('actions/setup-python@v3.1.1', {'python-version': '3.13', 'cache': 'pip', 'cache-dependency-path': 'req/requirements.txt'}),
    'p310file': ('actions/setup-python@v3.1.0', {'python-version-file': 'pyver.txt'}),
    'p400file': ('actions/setup-python@v4.0.0', {'python-version-file': 'pyver.txt'}),
    'p310path': ('actions/setup-python@v3.1.0', {'python-version': '3.13'}),
    'p400path': ('actions/setup-python@v4.0.0', {'python-version': '3.13'}),
    'p400none': ('actions/setup-python@v4.0.0', {}),
    'p410none': ('actions/setup-python@v4.1.0', {}),
    'p450pre': ('actions/setup-python@v4.5.0', {'python-version': '3.13', 'allow-prereleases': 'maybe'}),
    'p460pre': ('actions/setup-python@v4.6.0', {'python-version': '3.13', 'allow-prereleases': 'maybe'}),
}

GO = {
    'g320arch': ('actions/setup-go@v3.2.0', {'go-version': '1.21', 'architecture': 'x86', 'cache': 'false'}),
    'g330arch': ('actions/setup-go@v3.3.0', {'go-version': '1.21', 'architecture': 'x86', 'cache': 'false'}),
    'n200arch': ('actions/setup-node@v2.0.0', {'node-version': '18', 'architecture': 'x86'}),
    'n215arch': ('actions/setup-node@v2.1.5', {'node-version': '18', 'architecture': 'x86'}),
}

JAVA = {
    'j144': ('actions/setup-java@v1.4.4', {'java-version': '25'}),
    'j220cache': ('actions/setup-java@v2.2.0', {'distribution': 'temurin', 'java-version': '25', 'cache': 'maven'}),
    'j230cache': ('actions/setup-java@v2.3.0', {'distribution': 'temurin', 'java-version': '25', 'cache': 'maven'}),
}

PYENV = {
    'e310': ('actions/setup-python@v3.1.0', {'python-version': '3.13'}),
    'e400': ('actions/setup-python@v4.0.0', {'python-version': '3.13'}),
    'e410': ('actions/setup-python@v4.1.0', {'python-version': '3.13'}),
    'e560uef': ('actions/setup-python@v5.6.0', {'python-version': '3.13', 'update-environment': 'false'}),
    't_num': ('actions/setup-python@v5.6.0', {'python-version-file': 'tp/num/pyproject.toml'}),
    't_eq': ('actions/setup-python@v5.6.0', {'python-version-file': 'tp/eq/pyproject.toml'}),
    't_tbl': ('actions/setup-python@v5.6.0', {'python-version-file': 'tp/tbl/pyproject.toml'}),
    't_caret': ('actions/setup-python@v5.6.0', {'python-version-file': 'tp/caret/pyproject.toml'}),
}

MIN = {
    'sd-min-nodever': ({'ver252': ('actions/setup-node@v2.5.2', {'version': '18'}),
                        'ver146': ('actions/setup-node@v1.4.6', {'version': '18'})}, 'node'),
    'sd-min-nodefile': ({'pkg341': ('actions/setup-node@v3.4.1', {'node-version-file': 'vf/eng/package.json'}),
                         'none400': ('actions/setup-node@v4.0.0', {'node-version-file': 'vf/none/package.json'}),
                         'ext401': ('actions/setup-node@v4.0.1', {'node-version-file': 'vf/ext/package.json'})}, 'node'),
    'sd-min-nodein': ({'cache215': ('actions/setup-node@v2.1.5', {'node-version': '18', 'cache': 'npm'}),
                       'file240': ('actions/setup-node@v2.4.0', {'node-version-file': 'vf/.nvmrc'})}, 'node'),
    'sd-min-pyold': ({'file310': ('actions/setup-python@v3.1.0', {'python-version-file': 'pyver.txt'}),
                      'none400': ('actions/setup-python@v4.0.0', {}),
                      'pre450': ('actions/setup-python@v4.5.0', {'python-version': '3.13', 'allow-prereleases': 'maybe'}),
                      'env310': ('actions/setup-python@v3.1.0', {'python-version': '3.13'}),
                      'env400': ('actions/setup-python@v4.0.0', {'python-version': '3.13'})}, 'pyenv'),
    'sd-min-pytoml': ({'num': ('actions/setup-python@v5.6.0', {'python-version-file': 'tp/num/pyproject.toml'}),
                       'tbl': ('actions/setup-python@v5.6.0', {'python-version-file': 'tp/tbl/pyproject.toml'})}, 'pyenv'),
    'sd-min-javaold': ({'v144': ('actions/setup-java@v1.4.4', {'java-version': '25'}),
                        'cache220': ('actions/setup-java@v2.2.0', {'distribution': 'temurin', 'java-version': '25', 'cache': 'maven'})}, 'java'),
    'sd-min-pydef': ({'def222': ('actions/setup-python@v2.2.2', {}),
                      'def310': ('actions/setup-python@v3.1.0', {}),
                      'def410': ('actions/setup-python@v4.1.0', {})}, 'pyenv'),
    'sd-min-goarch': ({'arch320': ('actions/setup-go@v3.2.0', {'go-version': '1.21', 'architecture': 'x86', 'cache': 'false'})}, 'go'),
}

REPORTS = {
    'pyenv': 'v=$(python -c "import sys;print(\'%d.%d\'%sys.version_info[:2])" 2>/dev/null || echo none)\n'
             'echo "DIFF::${C}_is313=$([ "$v" = 3.13 ] && echo y || echo n)"\n'
             'echo "DIFF::${C}_pkgcfg=${PKG_CONFIG_PATH:+set}"\necho "DIFF::${C}_rootdir=${Python_ROOT_DIR:+set}${Python3_ROOT_DIR:+3}"\n'
             'echo "DIFF::${C}_loc=${pythonLocation:+set}"\n',
    'java': 'v=$(java -version 2>&1 | head -1 | sed -E \'s/.*version "([0-9]+).*/\\1/\')\n'
            'echo "DIFF::${C}_is25=$([ "$v" = 25 ] && echo y || echo n)"\n'
            'echo "DIFF::${C}_dist=$X_distribution"\necho "DIFF::${C}_ver=${X_version%%.*}"\n',
    'node': 'v=$(node --version 2>/dev/null || echo none); a=$(node -p process.arch 2>/dev/null || echo none)\n'
            'case "$v" in v18.*) is18=y;; *) is18=n;; esac\n'
            'echo "DIFF::${C}_is18=$is18"\necho "DIFF::${C}_arch=$a"\n',
    'python': 'v=$(python -c "import sys;print(\'%d.%d\'%sys.version_info[:2])" 2>/dev/null || echo none)\n'
              'echo "DIFF::${C}_is313=$([ "$v" = 3.13 ] && echo y || echo n)"\n',
    'go': 'a=$(go env GOARCH 2>/dev/null || echo none); v=$(go env GOVERSION 2>/dev/null || echo none)\n'
          'echo "DIFF::${C}_goarch=$a"\necho "DIFF::${C}_is121=$(case $v in go1.21*) echo y;; *) echo n;; esac)"\n'
          'n=$(node -p process.arch 2>/dev/null || echo none); echo "DIFF::${C}_nodearch=$n"\n',
}

OUTS = ['distribution', 'version', 'cache-hit', 'node-version', 'python-version', 'python-path', 'go-version']


def gen(name, cases, kind):
    d = os.path.join(ROOT, name, '.github', 'workflows')
    os.makedirs(d, exist_ok=True)
    L = [f'name: {name}', 'on: push', 'jobs:', '  t:',
         '    strategy:', '      fail-fast: false', '      matrix:',
         '        os: [ubuntu-latest, windows-latest]',
         '        case: [' + ', '.join(cases) + ']',
         '    runs-on: ${{ matrix.os }}', '    steps:', '      - uses: actions/checkout@v4']
    for c, (uses, w) in cases.items():
        L += [f'      - id: {c}', f"        if: matrix.case == '{c}'", '        continue-on-error: true',
              f'        uses: {uses}']
        if w:
            L.append('        with:')
            L += [f"          {k}: '{v}'" for k, v in w.items()]
    env = {'C': '${{ matrix.case }}', 'O': '${{ steps[matrix.case].outcome }}'}
    for o in OUTS:
        env['X_' + o.replace('-', '_')] = '${{ steps[matrix.case].outputs.' + o + ' }}'
    L += ['      - name: report', '        if: always()', '        shell: bash', '        env:']
    L += [f"          {k}: '{v}'" for k, v in env.items()]
    rep = ('echo "DIFF::${C}_outcome=$O"\n'
           'echo "DIFF::${C}_hit=$X_cache_hit"\n'
           'echo "DIFF::${C}_nv=${X_node_version%%.*}"\n'
           'echo "DIFF::${C}_pv=$(echo "$X_python_version" | cut -d. -f1,2)"\n'
           'echo "DIFF::${C}_pp=${X_python_path:+set}"\n'
           'echo "DIFF::${C}_gv=${X_go_version:+set}"\n' + REPORTS[kind])
    L += ['        run: |'] + ['          ' + x for x in rep.splitlines()]
    # a plain passing job and a planted failing job
    L += ['  ok:', '    runs-on: ubuntu-latest', '    steps:', '      - run: echo "DIFF::ok=1"',
          '  planted:', '    runs-on: ubuntu-latest', '    steps:', '      - run: exit 3']
    open(os.path.join(d, 'ci.yml'), 'w', newline='\n').write('\n'.join(L) + '\n')
    json.dump({'lci_args': ['--parallel', '1']}, open(os.path.join(ROOT, name, 'difftest.json'), 'w'))


def w(name, rel, text):
    p = os.path.join(ROOT, name, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', newline='\n').write(text)


if __name__ == '__main__' and sys.argv[1:]:
    for n in sys.argv[1:]:
        gen(n, *MIN[n])
    sys.exit(0)

if __name__ == '__main__':
    gen('sd-nodeold', NODE, 'node')
    w('sd-nodeold', 'vf/.nvmrc', 'v18\n')
    w('sd-nodeold', 'vf/tv/.tool-versions', 'nodejs 18.20.4\n')
    w('sd-nodeold', 'vf/eng/package.json', '{\n  "name": "eng",\n  "engines": {\n    "node": "18"\n  }\n}\n')
    w('sd-nodeold', 'vf/none/package.json', '{\n  "name": "none",\n  "version": "1.0.0"\n}\n')
    w('sd-nodeold', 'vf/ext/package.json', '{\n  "name": "ext",\n  "volta": {\n    "extends": "../base.json"\n  }\n}\n')
    w('sd-nodeold', 'vf/base.json', '{\n  "volta": {\n    "node": "18.20.4"\n  }\n}\n')
    w('sd-nodeold', 'app/package.json', '{\n  "name": "app",\n  "version": "1.0.0",\n  "lockfileVersion": 3\n}\n')
    w('sd-nodeold', 'app/package-lock.json', '{\n  "name": "app",\n  "version": "1.0.0",\n  "lockfileVersion": 3,\n  "requires": true,\n  "packages": {\n    "": {\n      "name": "app",\n      "version": "1.0.0"\n    }\n  }\n}\n')
    gen('sd-pyold', PY, 'python')
    w('sd-pyold', 'pyver.txt', '3.13\n')
    w('sd-pyold', 'req/requirements.txt', '# none\n')
    gen('sd-archold', GO, 'go')
    gen('sd-javaold', JAVA, 'java')
    gen('sd-pyenv', PYENV, 'pyenv')
    for n, (cases, kind) in MIN.items():
        gen(n, cases, kind)
    for n in ('sd-min-nodefile', 'sd-min-nodein'):
        w(n, 'vf/.nvmrc', 'v18\n')
        w(n, 'vf/eng/package.json', '{\n  "name": "eng",\n  "engines": {\n    "node": "18"\n  }\n}\n')
        w(n, 'vf/none/package.json', '{\n  "name": "none",\n  "version": "1.0.0"\n}\n')
        w(n, 'vf/ext/package.json', '{\n  "name": "ext",\n  "volta": {\n    "extends": "../base.json"\n  }\n}\n')
        w(n, 'vf/base.json', '{\n  "volta": {\n    "node": "18.20.4"\n  }\n}\n')
    w('sd-min-pyold', 'pyver.txt', '3.13\n')
    w('sd-min-pytoml', 'tp/num/pyproject.toml', '[project]\nname = "num"\nrequires-python = 3.13\n')
    w('sd-min-pytoml', 'tp/tbl/pyproject.toml', '[tool.poetry.dependencies]\npython = { version = "^3.13" }\n')
    w('sd-pyenv', 'tp/num/pyproject.toml', '[project]\nname = "num"\nrequires-python = 3.13\n')
    w('sd-pyenv', 'tp/eq/pyproject.toml', '[project]\nname = "eq"\nrequires-python = "==3.13.*"\n')
    w('sd-pyenv', 'tp/tbl/pyproject.toml', '[tool.poetry.dependencies]\npython = { version = "^3.13" }\n')
    w('sd-pyenv', 'tp/caret/pyproject.toml', '[tool.poetry.dependencies]\npython = "^3.13"\n')
