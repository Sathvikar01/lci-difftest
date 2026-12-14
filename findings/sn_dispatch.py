"""SN dispatch driver: like harness/q_dispatch.py, but one lci run at a time (Windows cases, then WSL cases).

Usage (from D:\\Coding\\lci-difftest): python findings/sn_dispatch.py <fixture> <cases.json> [label ...]
"""
import json, os, subprocess, sys, concurrent.futures as cf

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'harness'))
import q_dispatch as q  # noqa: E402

d = q.d


def mem():
    o = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                        '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'],
                       capture_output=True, text=True).stdout.strip()
    return int(o or 0)


def main():
    fixture, cases_file = sys.argv[1], sys.argv[2]
    only = set(sys.argv[3:])
    cases = [c for c in json.load(open(cases_file, encoding='utf-8')) if not only or c['label'] in only]
    m = d.meta(fixture)
    pseudos = []
    for c in cases:
        p = fixture + '--' + c['label']
        pseudos.append(p)
        json.dump(m, open(os.path.join(d.out_dir(p), 'meta.json'), 'w'), indent=1)
    with cf.ThreadPoolExecutor(4) as ex:
        ghf = [ex.submit(q.gh_case, p, c, m) for p, c in zip(pseudos, cases)]
        for fn in (q.win_case, q.linux_case):
            for p, c in zip(pseudos, cases):
                fm = mem()
                print('free commit MB before', fn.__name__, p, fm, flush=True)
                if fm < 1500:
                    print('LOW MEMORY, skip', p, flush=True)
                    continue
                try:
                    fn(p, c, m)
                except Exception as e:
                    print('ERROR', fn.__name__, p, e, flush=True)
        for f in ghf:
            try:
                f.result()
            except Exception as e:
                print('ERROR gh', e, flush=True)
    for p, c in zip(pseudos, cases):
        try:
            d.compare(p)
            g = json.load(open(os.path.join(d.out_dir(p), 'gh.json'), encoding='utf-8'))['dispatch']
            rep = os.path.join(d.out_dir(p), 'report.md')
            txt = open(rep, encoding='utf-8').read()
            head = f'Case {c["label"]}: inputs {json.dumps(c.get("inputs", {}))}\nGitHub dispatch exit {g["exit"]}: {g["msg"][:300]}\n\n'
            open(rep, 'w', encoding='utf-8').write(head + txt)
            print(head, flush=True)
        except Exception as e:
            print('ERROR compare', p, e, flush=True)


if __name__ == '__main__':
    main()
