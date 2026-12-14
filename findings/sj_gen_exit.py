"""Generate fixtures/sj-exit: exit codes and error defaults per shell. Usage: python findings/sj_gen_exit.py"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (id, shell or None for the default shell, script)
LIN = [
    ('b256', 'bash', 'exit 256'),
    ('bm1', 'bash', 'exit -1'),
    ('b300', 'bash', 'exit 300'),
    ('sh256', 'sh', 'exit 256'),
    ('shm1', 'sh', 'exit -1'),
    ('bterm', 'bash', 'kill -TERM $$'),
    ('shterm', 'sh', 'kill -TERM $$'),
    ('bint', 'bash', 'kill -INT $$; sleep 1'),
    ('bkill', 'bash', 'kill -KILL $$'),
    ('bhup', 'bash', 'kill -HUP $$'),
    ('pyexit', 'python', 'import sys\nsys.exit("sj text")'),
    ('py300', 'python', 'import sys\nsys.exit(300)'),
    ('pyterm', 'python', 'import os, signal\nos.kill(os.getpid(), signal.SIGTERM)'),
    ('pyneg', 'python', 'import sys\nsys.exit(-2)'),
    ('pexit2g', 'pwsh', 'exit 2147483648'),
    ('pm1', 'pwsh', 'exit -1'),
    ('p256', 'pwsh', 'exit 256'),
    ('pthrow', 'pwsh', 'throw "sj boom"'),
    ('pnative', 'pwsh', "bash -c 'exit 7'\nWrite-Output \"DIFF::ex_l_pnative_after=1\""),
    ('plast', 'pwsh', '$global:LASTEXITCODE = 9\nWrite-Output "DIFF::ex_l_plast_after=1"'),
    ('pwerr', 'pwsh', 'Write-Error "sj err"\nWrite-Output "DIFF::ex_l_pwerr_after=1"'),
    ('pgi', 'pwsh', 'Get-Item /nosuch_sj | Out-Null\nWrite-Output "DIFF::ex_l_pgi_after=1"'),
    ('peap', 'pwsh', 'Write-Output "DIFF::ex_l_peap=$ErrorActionPreference/$PSNativeCommandUseErrorActionPreference"'),
    ('defpipe', None, 'false | true\necho "DIFF::ex_l_defpipe_after=1"'),
    ('bashpipe', 'bash', 'false | true\necho "DIFF::ex_l_bashpipe_after=1"'),
    ('shpipe', 'sh', 'false | true\necho "DIFF::ex_l_shpipe_after=1"'),
    ('defe', None, 'false\necho "DIFF::ex_l_defe_after=1"'),
    ('she', 'sh', 'false\necho "DIFF::ex_l_she_after=1"'),
    ('deffunc', None, 'f() { false; echo "DIFF::ex_l_deffunc_in=1"; }\nif f; then echo "DIFF::ex_l_deffunc_if=1"; fi'),
    ('stderronly', 'bash', 'echo only-err >&2'),
    ('closeout', 'bash', 'exec 1>&-\necho to-err >&2'),
    ('closeoutecho', 'bash', 'exec 1>&-\necho x'),
    ('closeerr', 'bash', 'exec 2>&-\necho "DIFF::ex_l_closeerr_out=1"'),
    ('closeboth', 'bash', 'exec 1>&- 2>&-\ntrue'),
    ('yeshead', 'bash', 'yes | head -n1'),
    ('custom', 'bash -e {0}', 'false | true\necho "DIFF::ex_l_custom_after=1"'),
    ('customnoe', 'bash {0}', 'false\necho "DIFF::ex_l_customnoe_after=1"'),
]

WIN = [
    ('pexit2g', 'pwsh', 'exit 2147483648'),
    ('pm1', 'pwsh', 'exit -1'),
    ('p256', 'pwsh', 'exit 256'),
    ('p4g', 'pwsh', 'exit 4294967295'),
    ('pthrow', 'pwsh', 'throw "sj boom"'),
    ('pnative', 'pwsh', 'cmd /c exit 7\nWrite-Output "DIFF::ex_w_pnative_after=1"'),
    ('plast', 'pwsh', '$global:LASTEXITCODE = 9\nWrite-Output "DIFF::ex_w_plast_after=1"'),
    ('pwerr', 'pwsh', 'Write-Error "sj err"\nWrite-Output "DIFF::ex_w_pwerr_after=1"'),
    ('pgi', 'pwsh', 'Get-Item C:\\nosuch_sj | Out-Null\nWrite-Output "DIFF::ex_w_pgi_after=1"'),
    ('peap', None, 'Write-Output "DIFF::ex_w_peap=$ErrorActionPreference/$PSNativeCommandUseErrorActionPreference"'),
    ('ps3', 'powershell', 'exit 3'),
    ('psm1', 'powershell', 'exit -1'),
    ('psthrow', 'powershell', 'throw "sj boom"'),
    ('psnative', 'powershell', 'cmd /c exit 6\nWrite-Output "DIFF::ex_w_psnative_after=1"'),
    ('pseap', 'powershell', 'Write-Output "DIFF::ex_w_pseap=$ErrorActionPreference"'),
    ('cexitb3', 'cmd', 'exit /b 3'),
    ('cexit4', 'cmd', 'exit 4'),
    ('cexitbm1', 'cmd', 'exit /b -1'),
    ('cdir', 'cmd', 'dir C:\\nosuch_sj'),
    ('cmid', 'cmd', 'cmd /c exit 5\necho DIFF::ex_w_cmid_after=1'),
    ('cmidok', 'cmd', 'cmd /c exit 5\nver > nul\necho DIFF::ex_w_cmidok_after=1'),
    ('pyexit', 'python', 'import sys\nsys.exit("sj text")'),
    ('py300', 'python', 'import sys\nsys.exit(300)'),
    ('pyterm', 'python', 'import os, signal\nos.kill(os.getpid(), signal.SIGTERM)'),
    ('pyneg', 'python', 'import sys\nsys.exit(-2)'),
    ('b256', 'bash', 'exit 256'),
    ('bm1', 'bash', 'exit -1'),
    ('bterm', 'bash', 'kill -TERM $$'),
    ('bashpipe', 'bash', 'false | true\necho "DIFF::ex_w_bashpipe_after=1"'),
    ('yeshead', 'bash', 'yes | head -n1'),
    ('shpipe', 'sh', 'false | true\necho "DIFF::ex_w_shpipe_after=1"'),
    ('sh256', 'sh', 'exit 256'),
    ('stderronly', 'pwsh', '[Console]::Error.WriteLine("only-err")'),
    ('pwerrstream', 'pwsh', '$host.UI.WriteErrorLine("sj errline")\nWrite-Output "DIFF::ex_w_pwerrstream_after=1"'),
]


def job(suffix, os_, cases):
    out = [f'  ex_{suffix}:', f'    runs-on: {os_}', '    steps:']
    for cid, shell, script in cases:
        out.append(f'      - id: {cid}')
        out.append('        continue-on-error: true')
        if shell:
            out.append(f"        shell: {shell}")
        out.append('        run: |')
        out += ['          ' + ln for ln in script.split('\n')]
    out += ['      - if: always()', '        shell: bash', '        run: |']
    for cid, _, _ in cases:
        out.append(f'          echo "DIFF::ex_{suffix}_{cid}=${{{{ steps.{cid}.outcome }}}}"')
    return '\n'.join(out)


wf = 'name: sj-exit\non: push\njobs:\n' + job('l', 'ubuntu-latest', LIN) + '\n' + job('w', 'windows-latest', WIN) + '\n'
p = os.path.join(ROOT, 'fixtures', 'sj-exit', '.github', 'workflows', 'exit.yml')
os.makedirs(os.path.dirname(p), exist_ok=True)
with open(p, 'w', encoding='utf-8', newline='\n') as f:
    f.write(wf)
print('wrote', p)
