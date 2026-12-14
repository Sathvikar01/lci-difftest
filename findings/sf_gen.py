"""SF: generate sf-* case-per-job fixtures (current majors of the shimmed actions).
usage: python findings/sf_gen.py [<fixture>...]   (no args: all)
A case is a list of steps; step i gets id s<i>. Each step: (uses, with, env)."""
import json, os, sys

ROOT = 'D:/Coding/lci-difftest/fixtures'

GO6 = 'actions/setup-go@v6'
PY6 = 'actions/setup-python@v6'
ND6 = 'actions/setup-node@v6'


def st(uses, w=None, env=None):
    return (uses, w or {}, env or {})


VER = {
    # setup-go
    'g_tc': [st(GO6, {'go-version-file': 'gm/tc/go.mod', 'cache': 'false'})],
    'g_tcloc': [st(GO6, {'go-version-file': 'gm/tc/go.mod', 'cache': 'false'}, {'GOTOOLCHAIN': 'local'})],
    'g_two': [st(GO6, {'go-version-file': 'gm/tc/go.mod', 'cache': 'false'}),
              st(GO6, {'go-version-file': 'gm/tc/go.mod', 'cache': 'false'})],
    'g_work': [st(GO6, {'go-version-file': 'gw/go.work', 'cache': 'false'})],
    'g_cr': [st(GO6, {'go-version-file': 'gm/cr/go.mod', 'cache': 'false'})],
    'g_ls': [st(GO6, {'go-version-file': 'gm/ls/go.mod', 'cache': 'false'})],
    'g_upper': [st(GO6, {'go-version-file': 'gm/up/GO.MOD', 'cache': 'false'})],
    'g_tvmulti': [st(GO6, {'go-version-file': 'gt/.tool-versions', 'cache': 'false'})],
    'g_x64up': [st(GO6, {'go-version': '1.21.13', 'architecture': 'X64', 'cache': 'false'})],
    'g_foo': [st(GO6, {'go-version': '1.21.13', 'architecture': 'foo', 'cache': 'false'})],
    'g_clyes': [st(GO6, {'go-version': '1.21.13', 'check-latest': 'yes', 'cache': 'false'})],
    'g_cacheYes': [st(GO6, {'go-version': '1.21.13', 'cache': 'Yes'})],
    # setup-python
    'p_multi': [st(PY6, {'python-version-file': 'pv/multi/.python-version'})],
    'p_hashsp': [st(PY6, {'python-version-file': 'pv/hashsp/.python-version'})],
    'p_venvptr': [st(PY6, {'python-version-file': 'pv/ptr/.python-version'})],
    'p_pipci': [st(PY6, {'python-version-file': 'pf/Pipfile.ci'})],
    'p_piplow': [st(PY6, {'python-version-file': 'pf2/pipfile'})],
    'p_pipdir': [st(PY6, {'python-version-file': 'Pipfile.d/.python-version'})],
    'p_inmulti': [st(PY6, {'python-version': '3.12\n3.13'})],
    'p_inblank': [st(PY6, {'python-version': '3.13\n   \n3.12'})],
    'p_x64up': [st(PY6, {'python-version': '3.13', 'architecture': 'X64'})],
    'p_foo': [st(PY6, {'python-version': '3.13', 'architecture': 'foo'})],
    'p_clyes': [st(PY6, {'python-version': '3.13', 'check-latest': 'yes'})],
    'p_tvcmt': [st(PY6, {'python-version-file': 'pt/.tool-versions'})],
    'p_pypy': [st(PY6, {'python-version': 'pypy3.10'})],
    # setup-node
    'n_cmt': [st(ND6, {'node-version-file': 'nv/cmt/.nvmrc'})],
    'n_inline': [st(ND6, {'node-version-file': 'nv/inline/.nvmrc'})],
    'n_x64up': [st(ND6, {'node-version': '20', 'architecture': 'X64'})],
    'n_foo': [st(ND6, {'node-version': '20', 'architecture': 'foo'})],
    'n_clyes': [st(ND6, {'node-version': '20', 'check-latest': 'yes'})],
    'n_tv': [st(ND6, {'node-version-file': 'nv/tv/.tool-versions'})],
}

VER_FILES = {
    'gm/tc/go.mod': 'module example.com/tc\n\ngo 1.21.13\n\ntoolchain go1.24.13\n',
    'gw/go.work': 'go 1.21.13\n\ntoolchain go1.24.13\n\nuse ./m\n',
    'gw/m/go.mod': 'module example.com/m\n\ngo 1.21.13\n',
    'gm/cr/go.mod': 'module example.com/cr\rgo 1.21.13\r',
    'gm/ls/go.mod': 'module example.com/ls\u2028go 1.21.13\n',
    'gm/up/GO.MOD': 'module example.com/up\n\ngo 1.21.13\n',
    'gt/.tool-versions': 'golang 1.24.13 1.21.13\n',
    'pv/multi/.python-version': '3.12\n3.13\n',
    'pv/hashsp/.python-version': '3.13\n  # pinned\n',
    'pv/ptr/.python-version': '3.13/envs/app\n',
    'pf/Pipfile.ci': '[requires]\npython_version = "3.13"\n',
    'pf2/pipfile': '[requires]\npython_version = "3.13"\n',
    'Pipfile.d/.python-version': '3.13\n',
    'pt/.tool-versions': 'nodejs 20.20.2\n# python 3.12\npython 3.13\n',
    'nv/cmt/.nvmrc': '# use 20\n20\n',
    'nv/inline/.nvmrc': '20 # LTS\n',
    'nv/tv/.tool-versions': 'nodejs 20.20.2\npython 3.13\n',
}

OUTS = ['node-version', 'python-version', 'python-path', 'go-version', 'cache-hit', 'version', 'distribution',
        'path', 'cache-primary-key', 'cache-matched-key', 'ref', 'commit', 'artifact-id', 'artifact-digest',
        'artifact-url', 'download-path', 'result']

TOOLS = (
    'nv=$(node --version 2>/dev/null || echo none); echo "DIFF::${C}_node=${nv%%.*}"\n'
    'na=$(node -p process.arch 2>/dev/null || echo none); echo "DIFF::${C}_nodearch=$na"\n'
    'pv=$(python -c "import sys;print(\'%d.%d\'%sys.version_info[:2])" 2>/dev/null || echo none); echo "DIFF::${C}_py=$pv"\n'
    'pi=$(python -c "import sys;print(sys.implementation.name)" 2>/dev/null || echo none); echo "DIFF::${C}_pyimpl=$pi"\n'
    'gv=$(go env GOVERSION 2>/dev/null || echo none); echo "DIFF::${C}_go=$gv"\n'
    'echo "DIFF::${C}_GOTOOLCHAIN=${GOTOOLCHAIN:-unset}"\n'
)


def short(v):
    """markers: keep values that must match, cut patch numbers of tool versions."""
    return v


def gen(name, cases, files=None, tools=True, extra_env=None, report_lines='', lci_args=None):
    d = os.path.join(ROOT, name, '.github', 'workflows')
    os.makedirs(d, exist_ok=True)
    L = [f'name: {name}', 'on: push', 'jobs:', '  t:',
         '    strategy:', '      fail-fast: false', '      matrix:',
         '        os: [ubuntu-latest, windows-latest]',
         '        case: [' + ', '.join(cases) + ']',
         '    runs-on: ${{ matrix.os }}', '    steps:']
    if not name.startswith('sf-co'):
        L.append('      - uses: actions/checkout@v4')
    nmax = max(len(s) for s in cases.values())
    for c, steps in cases.items():
        for i, (uses, w, env) in enumerate(steps, 1):
            L += [f'      - id: s{i}_{c}', f"        if: matrix.case == '{c}'", '        continue-on-error: true']
            if uses == 'run':
                L += ['        shell: bash', '        run: |'] + ['          ' + x for x in w['run'].splitlines()]
                w = {}
            else:
                L.append(f'        uses: {uses}')
            if env:
                L.append('        env:')
                L += [f'          {k}: {json.dumps(v)}' for k, v in env.items()]
            if w:
                L.append('        with:')
                L += [f'          {k}: {json.dumps(v)}' for k, v in w.items()]
    env = {'C': '${{ matrix.case }}'}
    for i in range(1, nmax + 1):
        sid = f"format('s{i}_{{0}}', matrix.case)"
        env[f'O{i}'] = '${{ steps[' + sid + '].outcome }}'
        for o in OUTS:
            env[f'X{i}_' + o.replace('-', '_')] = '${{ steps[' + sid + '].outputs[\'' + o + '\'] }}'
    env.update(extra_env or {})
    L += ['      - name: report', '        if: always()', '        shell: bash', '        env:']
    L += [f"          {k}: {json.dumps(v)}" for k, v in env.items()]
    rep = ''
    for i in range(1, nmax + 1):
        rep += (f'[ -n "$O{i}" ] && echo "DIFF::${{C}}_s{i}_outcome=$O{i}"\n'
                f'for o in ' + ' '.join(o.replace('-', '_') for o in OUTS) + '; do\n'
                f'  n="X{i}_$o"; v="${{!n}}"\n'
                '  case $o in python_path|path|artifact_url|download_path|artifact_id|artifact_digest) v=${v:+set};;\n'
                '    python_version) v=$(echo "$v" | cut -d. -f1,2);; node_version|version) v=${v%%.*};; esac\n'
                '  v="${v//$GITHUB_RUN_ID/RID}"\n'
                f'  [ -n "$v" ] && echo "DIFF::${{C}}_s{i}_$o=$v"\n'
                'done\n')
    if tools:
        rep += TOOLS
    rep += report_lines
    L += ['        run: |'] + ['          ' + x for x in rep.splitlines()]
    L += ['  ok:', '    runs-on: ubuntu-latest', '    steps:', '      - run: echo "DIFF::ok=1"',
          '  planted:', '    runs-on: ubuntu-latest', '    steps:', '      - run: exit 3']
    open(os.path.join(d, 'ci.yml'), 'w', newline='\n', encoding='utf-8').write('\n'.join(L) + '\n')
    json.dump({'lci_args': (lci_args or []) + ['--parallel', '1']}, open(os.path.join(ROOT, name, 'difftest.json'), 'w'))
    for rel, text in (files or {}).items():
        p = os.path.join(ROOT, name, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', newline='', encoding='utf-8').write(text)


def K(c, s=''):
    return 'sfc-${{ github.run_id }}-${{ runner.os }}-' + c + s


def run(script):
    return ('run', {'run': script}, {})


MK = 'mkdir -p c && echo "$RANDOM" > c/a.txt && echo b > c/b.txt'


def cache_cases():
    c4, c5, c6 = 'actions/cache@v4', 'actions/cache@v5', 'actions/cache@v6'
    r4, r5, r6 = 'actions/cache/restore@v4', 'actions/cache/restore@v5', 'actions/cache/restore@v6'
    s4, s5, s6 = 'actions/cache/save@v4', 'actions/cache/save@v5', 'actions/cache/save@v6'
    return {
        'c_prefix': [run(MK), st(s4, {'path': 'c', 'key': K('c_prefix', '-full')}),
                     st(r4, {'path': 'c', 'key': K('c_prefix')})],
        'c_order': [run('mkdir -p c && echo x > c/f.txt'), st(s5, {'path': 'c', 'key': K('c_order', '-x')}),
                    run('echo y > c/f.txt'), st(s5, {'path': 'c', 'key': K('c_order', '-y')}),
                    st(r5, {'path': 'c', 'key': K('c_order', '-none'), 'restore-keys': K('c_order', '-')}),
                    st(r5, {'path': 'c', 'key': K('c_order', '-none'),
                            'restore-keys': K('c_order', '-x') + '\n' + K('c_order', '-')})],
        'c_lookup': [run(MK), st(s6, {'path': 'c', 'key': K('c_lookup', '-1')}), run('rm -rf c'),
                     st(r6, {'path': 'c', 'key': K('c_lookup', '-1'), 'lookup-only': 'true'}),
                     run('echo "DIFF::c_lookup_exists=$([ -e c/a.txt ] && echo y || echo n)"')],
        'c_lookmiss': [st(r4, {'path': 'c', 'key': K('c_lookmiss', '-none'), 'lookup-only': 'true'})],
        'c_failmiss': [st(r5, {'path': 'c', 'key': K('c_failmiss', '-none'), 'fail-on-cache-miss': 'true'})],
        'c_failmisc': [st(c4, {'path': 'c', 'key': K('c_failmisc', '-none'), 'fail-on-cache-miss': 'true'})],
        'c_failpart': [run(MK), st(s6, {'path': 'c', 'key': K('c_failpart', '-a')}),
                       st(r6, {'path': 'c', 'key': K('c_failpart', '-b'), 'restore-keys': K('c_failpart', '-'),
                               'fail-on-cache-miss': 'true'})],
        'c_pathord': [run(MK), st(s4, {'path': 'c/a.txt\nc/b.txt', 'key': K('c_pathord')}),
                      st(r4, {'path': 'c/b.txt\nc/a.txt', 'key': K('c_pathord')})],
        'c_dotslash': [run(MK), st(s4, {'path': 'c', 'key': K('c_dotslash')}),
                       st(r4, {'path': './c', 'key': K('c_dotslash')})],
        'c_comma': [st(r4, {'path': 'c', 'key': K('c_comma', ',x')})],
        'c_rkcomma': [st(r4, {'path': 'c', 'key': K('c_rkcomma', '-n'), 'restore-keys': K('c_rkcomma', ',x')})],
        'c_dupsave': [run(MK), st(s6, {'path': 'c', 'key': K('c_dupsave')}),
                      st(s6, {'path': 'c', 'key': K('c_dupsave')})],
        'c_case': [run(MK), st(s4, {'path': 'c', 'key': K('c_case', '-Up')}),
                   st(r4, {'path': 'c', 'key': K('c_case', '-up')})],
        'c_hitcomb': [run(MK), st(s6, {'path': 'c', 'key': K('c_hitcomb', '-h')}), run('rm -rf c'),
                      st(c6, {'path': 'c', 'key': K('c_hitcomb', '-h')}),
                      run('echo "DIFF::c_hitcomb_exists=$([ -e c/a.txt ] && echo y || echo n)"')],
        'c_partcomb': [run(MK), st(s5, {'path': 'c', 'key': K('c_partcomb', '-h')}),
                       st(c5, {'path': 'c', 'key': K('c_partcomb', '-other'), 'restore-keys': K('c_partcomb', '-h')})],
        'c_rkblank': [run(MK), st(s4, {'path': 'c', 'key': K('c_rkblank', '-a')}),
                      st(r4, {'path': 'c', 'key': K('c_rkblank', '-b'),
                              'restore-keys': '\n   \n' + K('c_rkblank', '-a') + '  \n'})],
    }


AN = 'sfa-${{ runner.os }}-'
U7, D8 = 'actions/upload-artifact@v7', 'actions/download-artifact@v8'
MKA = 'mkdir -p f && echo hello > f/a.txt'
ART = {
    'a_hexcl': [run(MKA), st(U7, {'name': AN + 'hexcl', 'path': 'f', 'compression-level': '0xA'})],
    'a_hexcl9': [run(MKA), st(U7, {'name': AN + 'hexcl9', 'path': 'f', 'compression-level': '0x9'})],
    'a_retbig': [run(MKA), st(U7, {'name': AN + 'retbig', 'path': 'f', 'retention-days': '99999999999'})],
    'a_ret91': [run(MKA), st(U7, {'name': AN + 'ret91', 'path': 'f', 'retention-days': '91'})],
    'a_cjk': [run(MKA), st(U7, {'name': AN + '成果', 'path': 'f'}),
              st(D8, {'name': AN + '成果', 'path': 'dl'}),
              run('echo "DIFF::a_cjk_dl=$(cat dl/a.txt 2>/dev/null || echo none)"')],
    'a_dlmism': [run(MKA), st(U7, {'name': AN + 'dlmism', 'path': 'f'}),
                 st(D8, {'name': AN + 'dlmism', 'path': 'dl', 'digest-mismatch': 'Warn'})],
}

def co_info(c):
    return run(f'c={c}\n'
               'echo "DIFF::${c}_head=$(git rev-parse HEAD 2>/dev/null | cut -c1-12 || echo none)"\n'
               'echo "DIFF::${c}_headok=$([ "$(git rev-parse HEAD 2>/dev/null)" = "$GITHUB_SHA" ] && echo y || echo n)"\n'
               'echo "DIFF::${c}_branch=$(git branch --show-current 2>/dev/null)"\n'
               'echo "DIFF::${c}_filter=$(git config --get remote.origin.partialclonefilter)"\n'
               'echo "DIFF::${c}_shallow=$(git rev-parse --is-shallow-repository 2>/dev/null)"\n'
               'echo "DIFF::${c}_tags=$([ -n "$(git tag 2>/dev/null)" ] && echo some || echo none)"\n'
               'echo "DIFF::${c}_file=$([ -e README.md ] && echo y || echo n)"\n')


SHORT = run('echo "short=${GITHUB_SHA:0:7}" >> "$GITHUB_OUTPUT"; echo "upper=${GITHUB_SHA^^}" >> "$GITHUB_OUTPUT"')
CO7, CO4 = 'actions/checkout@v7', 'actions/checkout@v4'


def co_cases():
    cs = {
        'k_ftags': [st(CO7, {'fetch-tags': 'true'})],
        'k_filter': [st(CO7, {'filter': 'blob:none'})],
        'k_filterbad': [st(CO7, {'filter': 'nope:1'})],
        'k_short': [SHORT, st(CO7, {'ref': '${{ steps.s1_k_short.outputs.short }}'})],
        'k_upper': [SHORT, st(CO7, {'ref': '${{ steps.s1_k_upper.outputs.upper }}'})],
        'k_heads': [st(CO7, {'ref': 'refs/heads/${{ github.ref_name }}'})],
        'k_branch': [st(CO7, {'ref': '${{ github.ref_name }}'})],
        'k_repobad': [st(CO7, {'repository': '${{ github.repository }}/x'})],
        'k_repocase': [st(CO7, {'repository': 'SANKALPHS/LCI-DIFFTEST'})],
        'k_pathout': [st(CO7, {'path': '../sfout'})],
        'k_fdneg': [st(CO7, {'fetch-depth': '-1'})],
        'k_nbsp7': [st(CO7, {'ref': ' ${{ github.sha }}'})],
        'k_nbsp4': [st('actions/checkout@v4.3.1', {'ref': ' ${{ github.sha }}'})],
        'k_tabsha7': [st(CO7, {'ref': '\t${{ github.sha }}'})],
        'k_unsafe': [st(CO7, {'allow-unsafe-pr-checkout': 'maybe'})],
        'k_v6ftag': [st('actions/checkout@v6', {'fetch-tags': 'true', 'fetch-depth': '0'})],
    }
    return {c: steps + [co_info(c)] for c, steps in cs.items()}


GO7, PY7, ND7 = 'actions/setup-go@v7', 'actions/setup-python@v7', 'actions/setup-node@v7'
MIN = {
    'sf-min-gomodle': ({
        'cr6': [st(GO6, {'go-version-file': 'gm/cr/go.mod', 'cache': 'false'})],
        'cr7': [st(GO7, {'go-version-file': 'gm/cr/go.mod', 'cache': 'false'})],
        'ls7': [st(GO7, {'go-version-file': 'gm/ls/go.mod', 'cache': 'false'})],
    }, {'gm/cr/go.mod': VER_FILES['gm/cr/go.mod'], 'gm/ls/go.mod': VER_FILES['gm/ls/go.mod']}),
    'sf-min-vfcase': ({
        'gomod7': [st(GO7, {'go-version-file': 'gm/up/GO.MOD', 'cache': 'false'})],
        'gotv7': [st(GO7, {'go-version-file': 'gt/.TOOL-VERSIONS', 'cache': 'false'})],
        'piplow7': [st(PY7, {'python-version-file': 'pf2/pipfile'})],
    }, {'gm/up/GO.MOD': VER_FILES['gm/up/GO.MOD'], 'gt/.TOOL-VERSIONS': 'golang 1.21.13\n',
        'pf2/pipfile': VER_FILES['pf2/pipfile']}),
    'sf-min-pipfile': ({
        'pipci7': [st(PY7, {'python-version-file': 'pf/Pipfile.ci'})],
        'pipdir7': [st(PY7, {'python-version-file': 'Pipfile.d/.python-version'})],
    }, {'pf/Pipfile.ci': VER_FILES['pf/Pipfile.ci'], 'Pipfile.d/.python-version': '3.13\n'}),
    'sf-min-pyplain': ({
        'hashsp7': [st(PY7, {'python-version-file': 'pv/hashsp/.python-version'})],
        'inblank7': [st(PY7, {'python-version': '3.13\n   \n3.12'})],
    }, {'pv/hashsp/.python-version': VER_FILES['pv/hashsp/.python-version']}),
    'sf-min-archcase': ({
        'go7': [st(GO7, {'go-version': '1.21.13', 'architecture': 'X64', 'cache': 'false'})],
        'node7': [st(ND7, {'node-version': '20', 'architecture': 'X64'})],
        'py7': [st(PY7, {'python-version': '3.13', 'architecture': 'X64'})],
        'pyfoo7': [st(PY7, {'python-version': '3.13', 'architecture': 'foo'})],
    }, {}),
    'sf-min-gotcexp': ({
        'cache7': [st(GO7, {'go-version': '1.21.13', 'cache': 'Yes'})],
        'cl7': [st(GO7, {'go-version': '1.21.13', 'check-latest': 'yes', 'cache': 'false'})],
    }, {}),
}

CO_MIN = {
    'nbsp7': [st(CO7, {'ref': ' ${{ github.sha }}'})],
    'nbsp6': [st('actions/checkout@v6', {'ref': ' ${{ github.sha }}'})],
    'nbsp4': [st('actions/checkout@v4', {'ref': ' ${{ github.sha }}'})],
    'filterbad': [st(CO7, {'filter': 'nope:1'})],
    'repobad': [st(CO7, {'repository': '${{ github.repository }}/x'})],
}
ART_MIN = {
    'hex7': [run(MKA), st(U7, {'name': AN + 'hex7', 'path': 'f', 'compression-level': '0xA'})],
    'hex4': [run(MKA), st('actions/upload-artifact@v4', {'name': AN + 'hex4', 'path': 'f', 'compression-level': '0x0A'})],
}

JV5 = 'actions/setup-java@v5'
JAVA = {
    'j_cmt': [st(JV5, {'distribution': 'temurin', 'java-version-file': 'jv/cmt/.java-version'})],
    'j_tvup': [st(JV5, {'distribution': 'temurin', 'java-version-file': 'jv/tvup/.tool-versions'})],
    'j_sdkind': [st(JV5, {'java-version-file': 'jv/sdkind/.sdkmanrc'})],
    'j_sdkok': [st(JV5, {'java-version-file': 'jv/sdkok/.sdkmanrc'})],
    'j_clyes': [st(JV5, {'distribution': 'temurin', 'java-version': '25', 'check-latest': 'yes'})],
}
JAVA_FILES = {
    'jv/cmt/.java-version': '# was 21\n25\n',
    'jv/tvup/.tool-versions': 'JAVA temurin-25\n',
    'jv/sdkind/.sdkmanrc': '  java=25-tem\n',
    'jv/sdkok/.sdkmanrc': 'java=25-tem\n',
}
JV6 = 'actions/setup-java@v6'
JAVA_MIN = {
    'cmt5': [st(JV5, {'distribution': 'temurin', 'java-version-file': 'jv/cmt/.java-version'})],
    'cmt6': [st(JV6, {'distribution': 'temurin', 'java-version-file': 'jv/cmt/.java-version'})],
    'tvup5': [st(JV5, {'distribution': 'temurin', 'java-version-file': 'jv/tvup/.tool-versions'})],
    'tvup6': [st(JV6, {'distribution': 'temurin', 'java-version-file': 'jv/tvup/.tool-versions'})],
}
JREP = ('jv=$(java -version 2>&1 | head -1 | sed -E \'s/.*version "([0-9]+).*/\\1/\'); echo "DIFF::${C}_java=$jv"\n')

ALL = {
    'sf-java': lambda: gen('sf-java', JAVA, JAVA_FILES, tools=False, report_lines=JREP),
    'sf-min-java': lambda: gen('sf-min-java', JAVA_MIN, {k: v for k, v in JAVA_FILES.items() if 'cmt' in k or 'tvup' in k},
                               tools=False, report_lines=JREP),
    **{n: (lambda n=n: gen(n, MIN[n][0], MIN[n][1])) for n in MIN},
    'sf-co-min-shared': lambda: gen('sf-co-min-shared', {c: s + [co_info(c)] for c, s in CO_MIN.items()},
                                    {'README.md': 'x\n'}, tools=False),
    'sf-co-min-iso': lambda: gen('sf-co-min-iso', {c: s + [co_info(c)] for c, s in CO_MIN.items()},
                                 {'README.md': 'x\n'}, tools=False, lci_args=['--isolate']),
    'sf-min-arthex': lambda: gen('sf-min-arthex', ART_MIN, tools=False),
    'sf-co': lambda: gen('sf-co', co_cases(), {'README.md': 'sf-co\n'}, tools=False, lci_args=['--isolate']),
    'sf-ver': lambda: gen('sf-ver', VER, VER_FILES),
    'sf-cache': lambda: gen('sf-cache', cache_cases(), tools=False),
    'sf-art': lambda: gen('sf-art', ART, tools=False),
}

if __name__ == '__main__':
    for n in (sys.argv[1:] or list(ALL)):
        ALL[n]()
