"""Write .github/workflows/h.yml: one step per hashFiles case (python gen.py)."""
import os
S = "github.sha"
RW = "runner.workspace"
CASES = [
    # absolute patterns above / around the workspace
    ('abs_up_star', f"hashFiles(format('{{0}}/*/abs-{{1}}.txt', {RW}, {S}))", None),
    ('abs_up_dstar', f"hashFiles(format('{{0}}/*/**/abs-{{1}}.txt', {RW}, {S}))", None),
    ('abs_up_neg', f"hashFiles('t/a.txt', 'abs-*.txt', format('!{{0}}/*/abs-{{1}}.txt', {RW}, {S}))", None),
    ('abs_ws_glob', f"hashFiles(format('{{0}}*/abs-{{1}}.txt', github.workspace, {S}))", None),
    ('abs_ws', "hashFiles(format('{0}/t/a.txt', github.workspace))", None),
    ('abs_ws_slash', "hashFiles(format('{0}/', github.workspace)) == hashFiles('.')", None),
    ('abs_ws_dstar', f"hashFiles(format('{{0}}/**/abs-{{1}}.txt', github.workspace, {S}))", None),
    ('abs_temp', "hashFiles(format('{0}/rdtmp/a.txt', runner.temp))", None),
    ('abs_temp_ws', "hashFiles(format('{0}/rdtmp/a.txt', runner.temp), 't/a.txt')", None),
    # Windows drive-relative and rooted forms (drive from a step output)
    ('drv_rel', "hashFiles(format('{0}t/a.txt', steps.drv.outputs.d))", None),
    ('drv_only', "hashFiles(steps.drv.outputs.d || '.') == hashFiles('.')", None),
    ('drv_lower', "hashFiles(format('{0}t/a.txt', steps.drv.outputs.dl))", None),
    ('drv_other', "hashFiles('Q:t/a.txt')", None),
    ('rooted', "hashFiles('/t/a.txt')", None),
    ('unc_glob', "hashFiles('//*/rdshare/x.txt')", 'Windows'),
    ('bslash', "hashFiles('t\\a.txt')", None),
    # Windows path forms that Win32 resolves
    ('wdot', "hashFiles('t/a.txt.')", None),
    ('wdotdir', "hashFiles('t./a.txt')", None),
    ('wads', "hashFiles('t/a.txt::$DATA')", None),
    ('wdots2', "hashFiles('t/a.txt..')", None),
    # classes and ranges
    ('cls_inv', "hashFiles('cls/x[z-a].txt')", None),
    ('cls_invAZ', "hashFiles('cls/[a-Z].txt')", None),
    ('cls_Az', "hashFiles('cls/x[A-z].txt')", None),
    ('cls_posix', "hashFiles('cls/x[[:digit:]].txt')", None),
    ('cls_posix2', "hashFiles('cls/x[[:alpha:]]*')", None),
    ('cls_neg', "hashFiles('cls/x[!a-z].txt')", None),
    ('cls_caret', "hashFiles('cls/x[^a].txt')", None),
    ('cls_dash', "hashFiles('cls/x[-_].txt')", None),
    ('cls_dash2', "hashFiles('cls/x[_-].txt')", None),
    ('cls_slash', "hashFiles('cls/x[a/b].txt')", None),
    ('cls_esc', "hashFiles('cls/x\\[z-a\\].txt')", None),
    ('cls_open', "hashFiles('cls/x[.txt')", None),
    ('cls_uni', "hashFiles('cls/x[é].txt')", None),
    ('cls_unirange', "hashFiles('cls/x[à-ÿ].txt')", None),
    ('cls_upper', "hashFiles('cls/x[Z].txt')", None),
    ('cls_q', "hashFiles('cls/x?.txt')", None),
    # stars
    ('st_ab', "hashFiles('star/a**b.txt')", None),
    ('st_dstxt', "hashFiles('star/**.txt')", None),
    ('st_pre', "hashFiles('s**/x/ab.txt')", None),
    ('st_tri', "hashFiles('star/***')", None),
    ('st_tri2', "hashFiles('star/***/ab.txt')", None),
    ('st_mid', "hashFiles('star/**/ab.txt')", None),
    ('st_end', "hashFiles('star/x/**')", None),
    ('st_two', "hashFiles('star/**/**/ab.txt')", None),
    ('st_dsq', "hashFiles('star/**/?b.txt')", None),
    ('fil_ds', "hashFiles('fil.txt/**')", None),
    ('fil_slash', "hashFiles('fil.txt/')", None),
    ('fil_dsx', "hashFiles('fil.txt/**/x')", None),
    ('fil_star', "hashFiles('fil.txt/*')", None),
    ('dir_slash', "hashFiles('t/sub/')", None),
    ('dir_starslash', "hashFiles('t/*/')", None),
    ('dir_dsslash', "hashFiles('t/**/')", None),
    ('dir_plain', "hashFiles('t/sub')", None),
    # order
    ('ord_all', "hashFiles('o/**')", None),
    ('ord_star', "hashFiles('o/*')", None),
    ('ord_list', "hashFiles('o/b0', 'o/a.b', 'o/B')", None),
    ('ord_two', "hashFiles('o/a*', 'o/**')", None),
    ('ord_neg', "hashFiles('o/**', '!o/a*', 'o/a.b')", None),
    # negation order and edge forms
    ('neg_back', "hashFiles('t/**', '!t/sub/**', 't/sub/c.txt')", None),
    ('neg_first', "hashFiles('!t/a.txt', 't/a.txt')", None),
    ('neg_dirslash', "hashFiles('t/**', '!t/sub/')", None),
    ('neg_fileslash', "hashFiles('t/**', '!t/a.txt/')", None),
    ('neg_only', "hashFiles('!t/a.txt')", None),
    ('neg_dir', "hashFiles('t/**', '!t/sub')", None),
    ('neg_star', "hashFiles('t/**', '!*')", None),
    ('neg_dstar_all', "hashFiles('t/a.txt', '!**')", None),
    ('neg_abs', "hashFiles('t/**', format('!{0}/t/sub/**', github.workspace))", None),
    # comments, blanks, multi-line
    ('cmt', "hashFiles('#t/a.txt')", None),
    ('cmt_inline', "hashFiles('t/a.txt #c')", None),
    ('cmt_neg', "hashFiles('!#t/a.txt', 't/a.txt')", None),
    ('sp_lead', "hashFiles('  t/a.txt  ')", None),
    ('ml_env', "hashFiles(env.RD_P)", None),
    ('ml_env2', "hashFiles(env.RD_P2)", None),
    ('ml_args', "hashFiles('t/b.txt', '', 't/a.txt')", None),
    # dot files and .git
    ('dot_git', "hashFiles('**') == hashFiles('**', '!.git/**')", None),
    ('dot_githead', "hashFiles('.git/HEAD') != ''", None),
    ('dot_gitstar', "hashFiles('*/HEAD') != ''", None),
    ('dot_hid', "hashFiles('*/x.txt')", None),
    ('dot_q', "hashFiles('?hidden/x.txt')", None),
    ('dot_file', "hashFiles('*dotfile')", None),
    ('dot_root', "hashFiles('.*')", None),
    ('dot_dot1', "hashFiles('./t/a.txt')", None),
    ('dot_dotslash', "hashFiles('./') == hashFiles('.')", None),
    # names
    ('nm_space', "hashFiles('sp/a b.txt')", None),
    ('nm_space_q', "hashFiles('sp/a?b.txt')", None),
    ('nm_uni', "hashFiles('uni/é.txt')", None),
    ('nm_uni_q', "hashFiles('uni/?.txt')", None),
    ('nm_br', "hashFiles('br/[x].txt')", None),
    ('nm_br2', "hashFiles('br/[[]x].txt')", None),
    ('nm_empty', "hashFiles('t/empty.txt')", None),
    ('case_upper', "hashFiles('T/A.TXT')", None),
    ('case_cls', "hashFiles('t/[A]*')", None),
    # argument forms
    ('arg_empty', "hashFiles('')", None),
    ('arg_empty2', "hashFiles('', 't/a.txt')", None),
    ('arg_null', "hashFiles(null, 't/a.txt')", None),
    ('arg_follow_only', "hashFiles('--follow-symbolic-links')", None),
    ('arg_follow_2nd', "hashFiles('t/a.txt', '--follow-symbolic-links')", None),
    ('arg_follow_dup', "hashFiles('--follow-symbolic-links', '--follow-symbolic-links', 't/a.txt')", None),
    ('arg_follow_sp', "hashFiles(' --follow-symbolic-links', 't/a.txt')", None),
    ('arg_follow_eq', "hashFiles('--follow-symbolic-links=true', 't/a.txt')", None),
    ('arg_bad2nd', "hashFiles('t/a.txt', '--x')", None),
    ('arg_dash1', "hashFiles('-x', 't/a.txt')", None),
    ('arg_num', "hashFiles(1.50)", None),
    ('arg_true', "hashFiles(true, 't/a.txt')", None),
    ('arg_many', "hashFiles('t/a.txt', 't/b.txt', 't/sub/c.txt', 't/x.dat', 'fil.txt', 'o/B', 'o/Z', 'o/0', 'o/9z', 'o/b0', 't/a.txt')", None),
    ('cmp_hash', "hashFiles('t/a.txt') == hashFiles('T/a.txt')", None),
    ('fn_case', "HASHFILES('t/a.txt')", None),
]
# Linux-only cases (links, case, permissions), made by the links step.
LINUX = [
    ('ln_file', "hashFiles('lk/fa')", 'Linux'),
    ('ln_dirlit', "hashFiles('lk/dt/a.txt')", 'Linux'),
    ('ln_dirds', "hashFiles('lk/dt/**')", 'Linux'),
    ('ln_dir', "hashFiles('lk/dt')", 'Linux'),
    ('ln_dirf', "hashFiles('--follow-symbolic-links', 'lk/dt/**')", 'Linux'),
    ('ln_all', "hashFiles('lk/**')", 'Linux'),
    ('ln_allf', "hashFiles('--follow-symbolic-links', 'lk/**')", 'Linux'),
    ('ln_both', "hashFiles('lk/fa', 't/a.txt')", 'Linux'),
    ('ln_star', "hashFiles('lk/*')", 'Linux'),
    ('ln_out', "hashFiles('lk/out')", 'Linux'),
    ('ln_outdir', "hashFiles('--follow-symbolic-links', 'lk/outd/**')", 'Linux'),
    ('ln_outdir_nf', "hashFiles('lk/outd/a.txt')", 'Linux'),
    ('ln_negtarget', "hashFiles('lk/fa', '!t/a.txt')", 'Linux'),
    ('ln_neglink', "hashFiles('--follow-symbolic-links', 'lk/**', '!lk/dt')", 'Linux'),
    ('lcase_lower', "hashFiles('lc/ab.txt')", 'Linux'),
    ('lcase_both', "hashFiles('lc/*')", 'Linux'),
    ('lcase_cls', "hashFiles('lc/[a]b.txt')", 'Linux'),
    ('perm_out', "hashFiles(format('{0}/rdun/**', runner.temp))", 'Linux'),
    ('perm_out2', "hashFiles('t/a.txt', format('{0}/rdun/x/f', runner.temp))", 'Linux'),
    ('perm_file', "hashFiles('pf/secret.txt')", 'Linux'),
    ('bs_name', "hashFiles('bsn/a\\\\b.txt')", 'Linux'),
]
ALL = CASES + LINUX

head = """on: push
jobs:
  hash:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    defaults:
      run:
        shell: bash
    env:
      RD_P: |
        t/b.txt

          # a comment
        !t/b.txt
          t/a.txt\x20\x20
        t/sub/**
        !t/sub/d/**
      RD_P2: "t/a.txt\\n\\t t/b.txt \\n#x\\n"
    steps:
      - uses: actions/checkout@v4
      - name: mk
        run: python mk.py
      - name: links
        if: runner.os == 'Linux'
        run: |
          mkdir -p lk lc pf bsn "$RUNNER_TEMP/rdun/x" "$RUNNER_TEMP/rdout"
          echo out > "$RUNNER_TEMP/rdout/a.txt"
          ln -s ../t/a.txt lk/fa
          ln -s ../t lk/dt
          ln -s "$RUNNER_TEMP/rdout/a.txt" lk/out
          ln -s "$RUNNER_TEMP/rdout" lk/outd
          echo A > lc/Ab.txt; echo a > lc/ab.txt
          echo s > pf/secret.txt; chmod 000 pf/secret.txt
          echo f > "$RUNNER_TEMP/rdun/x/f"; chmod 000 "$RUNNER_TEMP/rdun/x"
          printf 'b\\n' > 'bsn/a\\b.txt'
      - name: drv
        id: drv
        run: |
          if [ "$RUNNER_OS" = Windows ]; then
            d="${GITHUB_WORKSPACE:0:2}"
            echo "d=$d" >> "$GITHUB_OUTPUT"
            echo "dl=$(printf %s "$d" | tr A-Z a-z)" >> "$GITHUB_OUTPUT"
          fi
      - name: composite
        id: comp
        continue-on-error: true
        uses: ./act
"""
steps = []
for k, e, o in ALL:
    cond = f"\n        if: runner.os == '{o}'" if o else ''
    steps.append(f"""      - name: {k}
        id: {k}{cond}
        continue-on-error: true
        run: |
          echo "DIFF::{k}=${{{{ {e} }}}}"
""")
tail = """      - name: wd
        id: wd
        continue-on-error: true
        working-directory: t
        run: |
          echo "DIFF::wd_rel=${{ hashFiles('a.txt') }}"
          echo "DIFF::wd_full=${{ hashFiles('t/a.txt') }}"
      - name: stepif
        id: stepif
        continue-on-error: true
        if: hashFiles('t/a.txt') != ''
        run: echo "DIFF::stepif=ran"
      - name: hf ${{ hashFiles('nope-x') == '' }}
        id: stepname
        continue-on-error: true
        timeout-minutes: ${{ hashFiles('t/a.txt') != '' && 5 || 6 }}
        run: echo "DIFF::stepname=ran"
      - name: outcomes
        if: always()
        run: |
"""
outs = ''.join(f"          echo \"DIFF::o.{k}=${{{{ steps.{k}.outcome }}}}\"\n" for k, e, o in ALL + [('comp', '', None), ('wd', '', None), ('stepif', '', None), ('stepname', '', None)])
outs += "          echo \"DIFF::comp_out=${{ steps.comp.outputs.o }}\"\n"
outs += "          chmod 700 \"$RUNNER_TEMP/rdun/x\" pf/secret.txt 2>/dev/null || true\n"
os.makedirs('.github/workflows', exist_ok=True)
with open('.github/workflows/h.yml', 'w', encoding='utf-8', newline='\n') as f:
    f.write(head + ''.join(steps) + tail + outs)
print(len(ALL), 'cases')
