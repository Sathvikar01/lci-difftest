#!/usr/bin/env python3
"""SZ generator: local composite action fixtures. Usage: python findings/sz_gen.py <fixture>."""
import json, os, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fixtures')


def write(fx, rel, text):
    p = os.path.join(ROOT, fx, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text.lstrip('\n'))


HEAD = '''
on: push
jobs:
'''

MATRIX = '''
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    defaults:
      run:
        shell: bash
'''


def job(name, steps, extra=''):
    return f'  {name}:{MATRIX}{extra}    steps:\n      - uses: actions/checkout@v4\n' + steps


# Generic action that reports that it ran and the action path after the workspace.
PP = '''
name: pp
inputs:
  k: {description: key}
runs:
  using: composite
  steps:
    - shell: bash
      run: |
        s="${GITHUB_ACTION_PATH#"$GITHUB_WORKSPACE"}"
        s="${s//\\\\//}"
        echo "DIFF::p_${{ inputs.k }}=ran"
        echo "DIFF::ap_${{ inputs.k }}=$s"
        h="${{ github.action_path }}"
        h="${h#"$GITHUB_WORKSPACE"}"
        echo "DIFF::gap_${{ inputs.k }}=${h//\\\\//}"
'''


def comp1():
    fx = 'sz-comp1'
    write(fx, 'difftest.json', json.dumps({"lci_args": ["--parallel", "1"]}) + '\n')
    write(fx, 'README.md', 'SZ: local composite actions (types, outputs, paths, hashFiles, state, schema).\n')
    # --- types
    write(fx, 'acts/types/action.yml', '''
name: types
inputs:
  n: {description: n}
  b: {description: b}
  f: {description: f}
  e: {description: e}
  d7: {default: 7}
  dhex: {default: 0x10}
  dbool: {default: true}
  dfloat: {default: 1.50}
  dnone: {description: no default}
  My-Input: {default: mi}
  'sp ace': {default: sp}
runs:
  using: composite
  steps:
    - shell: bash
      env:
        T_N: ${{ toJSON(inputs.n) }}
        T_B: ${{ toJSON(inputs.b) }}
        T_E: ${{ toJSON(inputs.e) }}
        T_D7: ${{ toJSON(inputs.d7) }}
        T_DHEX: ${{ toJSON(inputs.dhex) }}
        T_DBOOL: ${{ toJSON(inputs.dbool) }}
        T_DFLOAT: ${{ toJSON(inputs.dfloat) }}
        T_DNONE: ${{ toJSON(inputs.dnone) }}
        T_UNDECL: ${{ toJSON(inputs.nope) }}
        T_BEQ: ${{ inputs.b == true }}
        T_BEQS: ${{ inputs.b == 'true' }}
        T_FEQ: ${{ inputs.f == false }}
        T_NEQ: ${{ inputs.n == 7 }}
        T_NLT: ${{ inputs.n < 10 }}
        T_HY: ${{ inputs.my-input }}
        T_HYU: ${{ inputs.MY-INPUT }}
        T_SP: ${{ inputs['sp ace'] }}
        T_ALL: ${{ toJSON(inputs) }}
        T_INN: ${{ inputs.n }}
      run: |
        echo "DIFF::t_n=$T_N"
        echo "DIFF::t_b=$T_B"
        echo "DIFF::t_e=$T_E"
        echo "DIFF::t_d7=$T_D7"
        echo "DIFF::t_dhex=$T_DHEX"
        echo "DIFF::t_dbool=$T_DBOOL"
        echo "DIFF::t_dfloat=$T_DFLOAT"
        echo "DIFF::t_dnone=$T_DNONE"
        echo "DIFF::t_undecl=$T_UNDECL"
        echo "DIFF::t_beq=$T_BEQ"
        echo "DIFF::t_beqs=$T_BEQS"
        echo "DIFF::t_feq=$T_FEQ"
        echo "DIFF::t_neq=$T_NEQ"
        echo "DIFF::t_nlt=$T_NLT"
        echo "DIFF::t_hy=$T_HY"
        echo "DIFF::t_hyu=$T_HYU"
        echo "DIFF::t_sp=$T_SP"
        echo "DIFF::t_all=$(printf '%s' "$T_ALL" | tr -d '\\r\\n ')"
        echo "DIFF::t_inputn_env=${INPUT_N-unset}"
    - if: inputs.f
      shell: bash
      run: echo "DIFF::if_f_plain=ran"
    - if: ${{ inputs.f == 'false' }}
      shell: bash
      run: echo "DIFF::if_f_str=ran"
    - if: ${{ !inputs.f }}
      shell: bash
      run: echo "DIFF::if_f_not=ran"
    - if: inputs.dnone
      shell: bash
      run: echo "DIFF::if_dnone=ran"
    - if: inputs.e == ''
      shell: bash
      run: echo "DIFF::if_e_empty=ran"
''')
    # --- outputs
    write(fx, 'acts/outs/action.yml', '''
name: outs
inputs:
  x: {default: xv}
outputs:
  o_num: {value: '${{ 3 }}'}
  o_bool: {value: '${{ true }}'}
  o_null: {value: '${{ null }}'}
  o_float: {value: '${{ 1.50 }}'}
  o_mix: {value: 'a-${{ inputs.x }}-b'}
  o_missing: {value: '${{ steps.nope.outputs.x }}'}
  o_case: {value: '${{ steps.w.outputs.VAL }}'}
  o_case2: {value: '${{ steps.W.outputs.val }}'}
  o_ml: {value: '${{ steps.w.outputs.ml }}'}
  o_job: {value: '${{ job.status }}'}
  o_outcome: {value: '${{ steps.w.outcome }}'}
  o_skip: {value: '${{ steps.sk.outcome }}/${{ steps.sk.outputs.z }}'}
  O_Upper: {value: up}
  o_lit: {value: 'plain text'}
runs:
  using: composite
  steps:
    - id: w
      shell: bash
      run: |
        echo "val=lower" >> "$GITHUB_OUTPUT"
        echo "leak=1" >> "$GITHUB_OUTPUT"
        printf 'ml<<EOF\\nl1\\nl2\\nEOF\\n' >> "$GITHUB_OUTPUT"
    - shell: bash
      run: echo "noid=1" >> "$GITHUB_OUTPUT"
    - id: sk
      if: false
      shell: bash
      run: echo "z=1" >> "$GITHUB_OUTPUT"
''')
    for name, val in [('oobj', '${{ fromJSON(\'{"a":1}\') }}'), ('oarr', '${{ fromJSON(\'[1,2]\') }}'),
                      ('oerr', "${{ fromJSON('x') }}"), ('ohf', "${{ hashFiles('acts/ohf/action.yml') != '' }}"),
                      ('osec', '${{ secrets.GITHUB_TOKEN != \'\' }}'), ('oobjtxt', 'x-${{ fromJSON(\'{"a":1}\') }}')]:
        write(fx, f'acts/{name}/action.yml', f'''
name: {name}
outputs:
  o: {{value: '{val.replace("'", "''")}'}}
runs:
  using: composite
  steps:
    - shell: bash
      run: echo "DIFF::{name}_inner=ran"
''')
    # --- paths
    for d in ['pp', 'sp ace', 'a.b', 'ünï', 'zz-tmpl']:
        write(fx, f'acts/{d}/action.yml', PP)
    write(fx, 'action.yml', PP)
    # --- hashFiles
    write(fx, 'acts/hf/marker.txt', 'm\n')
    write(fx, 'acts/hf/action.yml', '''
name: hf
outputs:
  o: {value: "${{ steps.s.outputs.v }}"}
runs:
  using: composite
  steps:
    - id: s
      shell: bash
      env:
        H1: ${{ hashFiles('marker.txt') != '' }}
        H2: ${{ hashFiles('acts/hf/marker.txt') != '' }}
        H3: ${{ hashFiles('**/hf/marker.txt') != '' }}
        H4: ${{ hashFiles(format('{0}/marker.txt', github.action_path)) != '' }}
        H5: ${{ hashFiles('marker.txt') == hashFiles('acts/hf/marker.txt') }}
      run: |
        echo "DIFF::hf_rel=$H1"
        echo "DIFF::hf_ws=$H2"
        echo "DIFF::hf_glob=$H3"
        echo "DIFF::hf_abs=$H4"
        echo "DIFF::hf_same=$H5"
        echo "v=$H1" >> "$GITHUB_OUTPUT"
    - if: hashFiles('marker.txt') != ''
      shell: bash
      run: echo "DIFF::hf_if_rel=ran"
''')
    # --- state / env
    write(fx, 'acts/state/action.yml', '''
name: state
inputs:
  x: {default: d}
runs:
  using: composite
  steps:
    - shell: bash
      run: |
        echo "k1=v1" >> "$GITHUB_STATE"
        echo "::save-state name=k2::v2"
        echo "DIFF::st_input_env=${INPUT_X-unset}"
        echo "DIFF::st_state_file_set=$([ -n "$GITHUB_STATE" ] && echo y || echo n)"
    - shell: bash
      run: |
        echo "DIFF::st_k1_next=${STATE_k1-unset}"
        echo "DIFF::st_k2_next=${STATE_k2-unset}"
''')
    # --- empty / repeated inputs
    write(fx, 'acts/empt/action.yml', '''
name: empt
inputs:
  a: {default: D}
  b: {default: D}
  c: {default: D}
  w: {default: D}
  s: {default: D}
  tag: {default: none}
runs:
  using: composite
  steps:
    - shell: bash
      env:
        V: "[${{ inputs.a }}][${{ inputs.b }}][${{ inputs.c }}][${{ inputs.w }}][${{ inputs.s }}]"
      run: echo "DIFF::em_${{ inputs.tag }}=$V"
''')
    # --- schema strictness
    schema = {
        's_tmo': '    - shell: bash\n      timeout-minutes: 1\n      run: echo "DIFF::s_tmo_inner=ran"\n',
        's_usesshell': '    - uses: ./acts/pp\n      shell: bash\n      with: {k: s_usesshell_nested}\n',
        's_runwith': '    - shell: bash\n      with: {a: 1}\n      run: echo "DIFF::s_runwith_inner=ran"\n',
        's_bogus': '    - shell: bash\n      bogus: 1\n      run: echo "DIFF::s_bogus_inner=ran"\n',
        's_usesworkdir': '    - uses: ./acts/pp\n      working-directory: acts\n      with: {k: s_usesworkdir_nested}\n',
        's_strategy': '    - shell: bash\n      strategy: {}\n      run: echo "DIFF::s_strategy_inner=ran"\n',
    }
    for name, step in schema.items():
        write(fx, f'acts/{name}/action.yml', f'name: {name}\nruns:\n  using: composite\n  steps:\n' + step)
    write(fx, 'acts/s_runsfoo/action.yml', 'name: s_runsfoo\nruns:\n  using: composite\n  foo: 1\n  steps:\n    - shell: bash\n      run: echo "DIFF::s_runsfoo_inner=ran"\n')
    write(fx, 'acts/s_runsmain/action.yml', 'name: s_runsmain\nruns:\n  using: composite\n  main: x.js\n  steps:\n    - shell: bash\n      run: echo "DIFF::s_runsmain_inner=ran"\n')
    write(fx, 'acts/s_outbogus/action.yml', 'name: s_outbogus\noutputs:\n  o:\n    value: v\n    bogus: 1\nruns:\n  using: composite\n  steps:\n    - shell: bash\n      run: echo "DIFF::s_outbogus_inner=ran"\n')
    write(fx, 'acts/s_intype/action.yml', 'name: s_intype\ninputs:\n  i:\n    type: string\n    default: v\n    bogus: [1]\nruns:\n  using: composite\n  steps:\n    - shell: bash\n      run: echo "DIFF::s_intype_inner=${{ inputs.i }}"\n')
    write(fx, 'acts/s_topfoo/action.yml', 'name: s_topfoo\nauthor: me\nfoo: {a: 1}\nruns:\n  using: composite\n  steps:\n    - shell: bash\n      run: echo "DIFF::s_topfoo_inner=ran"\n')
    write(fx, 'acts/s_outnomap/action.yml', 'name: s_outnomap\noutputs:\n  o: plain\nruns:\n  using: composite\n  steps:\n    - shell: bash\n      run: echo "DIFF::s_outnomap_inner=ran"\n')
    write(fx, 'acts/s_innomap/action.yml', 'name: s_innomap\ninputs:\n  i: plain\nruns:\n  using: composite\n  steps:\n    - shell: bash\n      run: echo "DIFF::s_innomap_inner=[${{ inputs.i }}]"\n')
    write(fx, 'acts/s_nameexpr/action.yml', 'name: s_nameexpr\nruns:\n  using: composite\n  steps:\n    - shell: bash\n      name: n-${{ inputs.zz }}\n      run: echo "DIFF::s_nameexpr_inner=ran"\n')
    # --- recursion
    write(fx, 'acts/rec/action.yml', 'name: rec\nruns:\n  using: composite\n  steps:\n    - uses: ./acts/rec\n')

    steps_types = '''
      - uses: ./acts/types
        with:
          n: 7
          b: true
          f: false
          e: ''
      - uses: ./acts/types
        with:
          n: ${{ 7 }}
          b: ${{ true }}
          f: ${{ false }}
          e: ${{ '' }}
'''
    steps_outs = '''
      - id: o
        uses: ./acts/outs
      - name: report outs
        env:
          J_NULL: ${{ toJSON(steps.o.outputs.o_null) }}
          J_NUM: ${{ toJSON(steps.o.outputs.o_num) }}
          J_BOOL: ${{ toJSON(steps.o.outputs.o_bool) }}
          ML: ${{ steps.o.outputs.o_ml }}
          OUT_UP: ${{ steps.o.outputs.o_upper }}
          OUT_UP2: ${{ steps.o.outputs.O_Upper }}
          HAS_LEAK: ${{ steps.o.outputs.leak }}|${{ steps.o.outputs.val }}|${{ steps.o.outputs.noid }}
          CMP_BOOL: ${{ steps.o.outputs.o_bool == true }}
          CMP_NUM: ${{ steps.o.outputs.o_num == 3 }}
        run: |
          echo "DIFF::o_num=${{ steps.o.outputs.o_num }}"
          echo "DIFF::o_bool=${{ steps.o.outputs.o_bool }}"
          echo "DIFF::o_null=[${{ steps.o.outputs.o_null }}]"
          echo "DIFF::o_float=${{ steps.o.outputs.o_float }}"
          echo "DIFF::o_mix=${{ steps.o.outputs.o_mix }}"
          echo "DIFF::o_missing=[${{ steps.o.outputs.o_missing }}]"
          echo "DIFF::o_case=${{ steps.o.outputs.o_case }}"
          echo "DIFF::o_case2=${{ steps.o.outputs.o_case2 }}"
          echo "DIFF::o_ml=$(printf '%s' "$ML" | tr '\\n' '|')"
          echo "DIFF::o_job=${{ steps.o.outputs.o_job }}"
          echo "DIFF::o_outcome=${{ steps.o.outputs.o_outcome }}"
          echo "DIFF::o_skip=${{ steps.o.outputs.o_skip }}"
          echo "DIFF::o_lit=${{ steps.o.outputs.o_lit }}"
          echo "DIFF::o_up=$OUT_UP/$OUT_UP2"
          echo "DIFF::o_leak=$HAS_LEAK"
          echo "DIFF::o_jnull=$J_NULL"
          echo "DIFF::o_jnum=$J_NUM"
          echo "DIFF::o_jbool=$J_BOOL"
          echo "DIFF::o_cmpbool=$CMP_BOOL"
          echo "DIFF::o_cmpnum=$CMP_NUM"
'''
    for name in ['oobj', 'oarr', 'oerr', 'ohf', 'osec', 'oobjtxt']:
        steps_outs += f'''
      - id: {name}
        continue-on-error: true
        uses: ./acts/{name}
      - if: always()
        env:
          V: ${{{{ steps.{name}.outputs.o }}}}
        run: echo "DIFF::{name}=${{{{ steps.{name}.outcome }}}}|$V"
'''
    paths = [('plain', './acts/pp'), ('slash', './acts/pp/'), ('dslash', './acts/pp//'), ('dot', './acts/pp/.'),
             ('file', './acts/pp/action.yml'), ('space', './acts/sp ace'), ('dotdir', './acts/a.b'),
             ('uni', './acts/ünï'), ('root', './'), ('rootdot', './.'), ('trail', "'./acts/pp '"),
             ('updown', './acts/../acts/pp'), ('escape', './../zz-sz-act')]
    steps_paths = '''
      - run: |
          rm -rf ../zz-sz-act && mkdir -p ../zz-sz-act && cp acts/zz-tmpl/action.yml ../zz-sz-act/action.yml
'''
    for k, u in paths:
        steps_paths += f'''
      - id: {k}
        continue-on-error: true
        uses: {u}
        with: {{k: {k}}}
      - if: always()
        run: echo "DIFF::po_{k}=${{{{ steps.{k}.outcome }}}}"
'''
    steps_paths += '''
      - if: always()
        run: rm -rf ../zz-sz-act
'''
    steps_hf = '''
      - id: hf
        continue-on-error: true
        uses: ./acts/hf
      - if: always()
        run: echo "DIFF::hf_out=${{ steps.hf.outcome }}|${{ steps.hf.outputs.o }}"
'''
    steps_state = '''
      - uses: ./acts/state
        with: {x: given}
      - run: |
          echo "DIFF::st_k1_job=${STATE_k1-unset}"
          echo "DIFF::st_k2_job=${STATE_k2-unset}"
          echo "DIFF::st_ap_job=${GITHUB_ACTION_PATH-unset}"
'''
    steps_empt = '''
      - uses: ./acts/empt
        with:
          a: ''
          b: ${{ '' }}
          c: "${{ '' }}"
          s: ' '
          tag: first
      - uses: ./acts/empt
        with:
          a: X
          w: W
          tag: second
      - uses: ./acts/empt
        with:
          tag: third
      - uses: ./acts/empt
'''
    steps_schema = ''
    for name in ['s_tmo', 's_usesshell', 's_runwith', 's_bogus', 's_usesworkdir', 's_strategy', 's_runsfoo',
                 's_runsmain', 's_outbogus', 's_intype', 's_topfoo', 's_outnomap', 's_innomap', 's_nameexpr']:
        steps_schema += f'''
      - id: {name}
        continue-on-error: true
        uses: ./acts/{name}
      - if: always()
        run: echo "DIFF::so_{name}=${{{{ steps.{name}.outcome }}}}"
'''
    steps_rec = '''
      - id: rec
        continue-on-error: true
        uses: ./acts/rec
      - if: always()
        run: echo "DIFF::rec=${{ steps.rec.outcome }}"
'''
    wf = HEAD + job('types', steps_types) + job('outs', steps_outs) + job('paths', steps_paths) + \
        job('hf', steps_hf) + job('state', steps_state) + job('empt', steps_empt) + \
        job('schema', steps_schema) + job('rec', steps_rec, '    timeout-minutes: 6\n')
    write(fx, '.github/workflows/sz.yml', wf)


def comp2(fx='sz-comp2'):
    write(fx, 'difftest.json', json.dumps({"lci_args": ["--parallel", "1"]}) + '\n')
    write(fx, 'README.md', 'SZ round 2: action_path in step env/if, expressions in inner uses, expression errors.\n')
    write(fx, 'acts/pp/action.yml', PP)
    write(fx, 'acts/apenv/action.yml', '''
name: apenv
runs:
  using: composite
  steps:
    - shell: bash
      run: |
        s="${APE#"$GITHUB_WORKSPACE"}"
        echo "DIFF::apenv_${APK}=[${s//\\\\//}]"
''')
    write(fx, 'acts/usesx/action.yml', '''
name: usesx
inputs:
  n: {default: pp}
runs:
  using: composite
  steps:
    - uses: ./acts/${{ inputs.n }}
      with: {k: usesx_inner}
''')
    errs = {
        'e_run': '      run: echo "${{ fromJSON(\'x\') }}"\n',
        'e_env': '      env: {V: "${{ fromJSON(\'x\') }}"}\n      run: echo "$V"\n',
        'e_name': '      name: n-${{ fromJSON(\'x\') }}\n      run: echo "DIFF::e_name_body=ran"\n',
        'e_wd': '      working-directory: ${{ fromJSON(\'x\') }}\n      run: echo "DIFF::e_wd_body=ran"\n',
        'e_coe': '      continue-on-error: ${{ fromJSON(\'x\') }}\n      run: echo "DIFF::e_coe_body=ran"\n',
    }
    for name, body in errs.items():
        write(fx, f'acts/{name}/action.yml', f'''
name: {name}
runs:
  using: composite
  steps:
    - shell: bash
{body}    - shell: bash
      run: echo "DIFF::{name}_next=ran"
    - if: always()
      shell: bash
      run: echo "DIFF::{name}_always=ran"
''')
    write(fx, 'acts/e_with/action.yml', '''
name: e_with
runs:
  using: composite
  steps:
    - uses: ./acts/pp
      with: {k: "${{ fromJSON('x') }}"}
    - shell: bash
      run: echo "DIFF::e_with_next=ran"
    - if: always()
      shell: bash
      run: echo "DIFF::e_with_always=ran"
''')
    write(fx, 'acts/e_emptyrun/action.yml', '''
name: e_emptyrun
runs:
  using: composite
  steps:
    - shell: bash
      run: ""
    - shell: bash
      run: echo "DIFF::e_emptyrun_next=ran"
''')
    write(fx, 'acts/e_wdempty/action.yml', '''
name: e_wdempty
inputs:
  wd: {default: ''}
runs:
  using: composite
  steps:
    - shell: bash
      working-directory: ${{ inputs.wd }}
      run: |
        p="$(pwd)"; w="$(cd "$GITHUB_WORKSPACE" && pwd)"
        echo "DIFF::e_wdempty_rel=[${p#"$w"}]"
''')
    write(fx, 'acts/annot/action.yml', '''
name: annot
inputs:
  req: {required: true, description: r}
  old: {deprecationMessage: use new, description: o}
  new: {default: n}
runs:
  using: composite
  steps:
    - shell: bash
      run: echo "DIFF::annot_req=[${{ inputs.req }}]"
''')
    steps_ap = '''
      - env:
          APE: ${{ github.action_path }}
          APK: s0_before
        run: echo "DIFF::ap_s0=[${APE}]"
      - uses: ./acts/apenv
        env:
          APE: ${{ github.action_path }}
          APK: s1_own
      - env:
          APE: ${{ github.action_path }}
        run: |
          s="${APE#"$GITHUB_WORKSPACE"}"
          echo "DIFF::ap_s2_after=[${s//\\\\//}]"
          echo "DIFF::ap_s2_script=[${{ github.action_path == '' }}]"
      - if: github.action_path != ''
        run: echo "DIFF::ap_s3_if=ran"
      - uses: ./acts/apenv
        if: github.action_path != ''
        env:
          APE: ${{ github.action_path }}
          APK: s4_second
'''
    steps_ux = '''
      - id: ux
        continue-on-error: true
        uses: ./acts/usesx
      - if: always()
        run: echo "DIFF::ux=${{ steps.ux.outcome }}"
'''
    steps_err = ''
    for name in list(errs) + ['e_with', 'e_emptyrun']:
        steps_err += f'''
      - id: {name}
        continue-on-error: true
        uses: ./acts/{name}
      - if: always()
        run: echo "DIFF::eo_{name}=${{{{ steps.{name}.outcome }}}}"
'''
    steps_wd = '''
      - uses: ./acts/e_wdempty
'''
    steps_annot = '''
      - id: an1
        uses: ./acts/annot
        with: {old: x, zzz: 1}
      - if: always()
        run: echo "DIFF::annot_o=${{ steps.an1.outcome }}"
'''
    # hashFiles inside a composite, without the absolute ./ case (sz-comp1 H4 failed the whole env on GitHub)
    write(fx, 'acts/hf2/marker.txt', 'm\n')
    write(fx, 'acts/hf2/action.yml', '''
name: hf2
runs:
  using: composite
  steps:
    - shell: bash
      env:
        H1: ${{ hashFiles('marker.txt') != '' }}
        H2: ${{ hashFiles('acts/hf2/marker.txt') != '' }}
        H3: ${{ hashFiles('**/hf2/marker.txt') != '' }}
        H5: ${{ hashFiles(format('{0}/acts/hf2/marker.txt', github.workspace)) != '' }}
      run: |
        echo "DIFF::hf2_rel=$H1"
        echo "DIFF::hf2_ws=$H2"
        echo "DIFF::hf2_glob=$H3"
        echo "DIFF::hf2_wsabs=$H5"
    - if: hashFiles('marker.txt') != ''
      shell: bash
      run: echo "DIFF::hf2_if_rel=ran"
''')
    write(fx, 'acts/hfabs/action.yml', '''
name: hfabs
runs:
  using: composite
  steps:
    - shell: bash
      env:
        H4: ${{ hashFiles(format('{0}/action.yml', github.action_path)) != '' }}
        OK: still
      run: echo "DIFF::hfabs_body=[$H4][$OK]"
''')
    # env: values that fail (object) inside a composite step
    write(fx, 'acts/e_envobj/action.yml', '''
name: e_envobj
runs:
  using: composite
  steps:
    - shell: bash
      env: {V: "${{ fromJSON('{\\"a\\":1}') }}", OK: still}
      run: echo "DIFF::e_envobj_body=[$V][$OK]"
''')
    write(fx, 'acts/e_env2/action.yml', '''
name: e_env2
runs:
  using: composite
  steps:
    - shell: bash
      env: {V: "${{ fromJSON('x') }}", OK: still}
      run: echo "DIFF::e_env2_body=[$V][$OK]"
''')
    write(fx, 'acts/innertrim/action.yml', '''
name: innertrim
runs:
  using: composite
  steps:
    - uses: './acts/pp '
      with: {k: inner_trail}
''')
    steps_hf = ''
    for name in ['hf2', 'hfabs', 'e_envobj', 'e_env2', 'innertrim']:
        steps_hf += f'''
      - id: {name}
        continue-on-error: true
        uses: ./acts/{name}
      - if: always()
        run: echo "DIFF::eo_{name}=${{{{ steps.{name}.outcome }}}}"
'''
    steps_hf += '''
      - id: jenv
        continue-on-error: true
        env: {V: "${{ fromJSON('x') }}", OK: still}
        run: echo "DIFF::jenv_body=[$V][$OK]"
      - if: always()
        run: echo "DIFF::eo_jenv=${{ steps.jenv.outcome }}"
'''
    wf = HEAD + job('apctx', steps_ap) + job('ux', steps_ux) + job('err', steps_err) + job('wd', steps_wd) + \
        job('annot', steps_annot) + job('hfenv', steps_hf)
    write(fx, '.github/workflows/sz.yml', wf)
    write(fx, '.github/workflows/sz-uexpr.yml', HEAD + job('uexpr', '''
      - id: ue
        continue-on-error: true
        uses: ./acts/${{ 'pp' }}
        with: {k: uexpr}
      - if: always()
        run: echo "DIFF::uexpr=${{ steps.ue.outcome }}"
'''))


def min_outobj():
    fx = 'sz-min-outobj'
    write(fx, 'difftest.json', json.dumps({"lci_args": ["--parallel", "1"]}) + '\n')
    write(fx, 'README.md', 'SZ minimal: composite output value that is an object or an array.\n')
    write(fx, '.github/actions/o/action.yml', '''
name: o
outputs:
  obj: {value: "${{ fromJSON('{\\"a\\":1}') }}"}
  arr: {value: "${{ fromJSON('[1,2]') }}"}
  txt: {value: plain}
runs:
  using: composite
  steps:
    - shell: bash
      run: echo "DIFF::inner=ran"
''')
    write(fx, '.github/workflows/outobj.yml', HEAD + job('outobj', '''
      - id: o
        continue-on-error: true
        uses: ./.github/actions/o
      - if: always()
        run: |
          echo "DIFF::outcome=${{ steps.o.outcome }}"
          echo "DIFF::obj=${{ steps.o.outputs.obj }}"
          echo "DIFF::arr=${{ steps.o.outputs.arr }}"
          echo "DIFF::txt=${{ steps.o.outputs.txt }}"
      - name: passing job part
        run: echo "DIFF::ok=1"
'''))


def min_usestrim():
    fx = 'sz-min-usestrim'
    write(fx, 'difftest.json', json.dumps({"lci_args": ["--parallel", "1"]}) + '\n')
    write(fx, 'README.md', 'SZ minimal: blanks around a local uses: path.\n')
    write(fx, '.github/actions/pp/action.yml', PP)
    write(fx, '.github/actions/inner/action.yml', """
name: inner
runs:
  using: composite
  steps:
    - uses: './.github/actions/pp '
      with: {k: inner}
""")
    for name, u in [('trail', "'./.github/actions/pp '"), ('lead', "' ./.github/actions/pp'"),
                    ('tab', '"./.github/actions/pp\\t"'), ('inner', './.github/actions/inner')]:
        write(fx, f'.github/workflows/{name}.yml', HEAD + job(name, f"""
      - id: a
        continue-on-error: true
        uses: {u}
        with: {{k: {name}}}
      - if: always()
        run: echo "DIFF::outcome_{name}=${{{{ steps.a.outcome }}}}"
"""))


def min_usesexpr():
    fx = 'sz-min-usesexpr'
    write(fx, 'difftest.json', json.dumps({"lci_args": ["--parallel", "1"]}) + '\n')
    write(fx, 'README.md', 'SZ minimal: an expression in a local uses: path.\n')
    write(fx, '.github/actions/pp/action.yml', PP)
    write(fx, '.github/workflows/usesexpr.yml', HEAD + job('usesexpr', """
      - id: a
        continue-on-error: true
        uses: ./.github/actions/${{ 'pp' }}
        with: {k: usesexpr}
      - if: always()
        run: echo "DIFF::outcome=${{ steps.a.outcome }}"
"""))
    write(fx, '.github/workflows/plain.yml', HEAD + job('plain', """
      - run: echo "DIFF::plain=ran"
"""))


def min_envfail():
    fx = 'sz-min-envfail'
    write(fx, 'difftest.json', json.dumps({"lci_args": ["--parallel", "1"]}) + '\n')
    write(fx, 'README.md', 'SZ minimal: an env: value of a composite step that fails to evaluate.\n')
    write(fx, '.github/actions/e/action.yml', '''
name: e
runs:
  using: composite
  steps:
    - shell: bash
      env:
        BAD: ${{ fromJSON('x') }}
        GOOD: still
      run: |
        echo "DIFF::body=ran [$BAD][$GOOD]"
        echo side > "$RUNNER_TEMP/sz-envfail-side.txt"
    - shell: bash
      run: echo "DIFF::next=ran"
    - if: always()
      shell: bash
      run: echo "DIFF::always=ran"
''')
    write(fx, '.github/workflows/envfail.yml', HEAD + job('envfail', '''
      - id: e
        continue-on-error: true
        uses: ./.github/actions/e
      - if: always()
        run: |
          echo "DIFF::outcome=${{ steps.e.outcome }}"
          if [ -f "$RUNNER_TEMP/sz-envfail-side.txt" ]; then echo "DIFF::side=yes"; else echo "DIFF::side=no"; fi
          rm -f "$RUNNER_TEMP/sz-envfail-side.txt"
'''))


if __name__ == '__main__':
    {'sz-comp1': comp1, 'sz-comp2': comp2, 'sz-comp3': lambda: comp2('sz-comp3'), 'sz-min-usestrim': min_usestrim, 'sz-min-usesexpr': min_usesexpr, 'sz-min-envfail': min_envfail, 'sz-min-outobj': min_outobj}[sys.argv[1]]()
