"""SY multi-commit publish (fast-forward push whose new commits change only .github/ files).
Usage (from D:\\Coding\\lci-difftest): python findings/sy_pub.py all|publish|win|linux|gh|compare <fixture>...
Plan: c1 = fixture files, pushed to fx/<name>; c2 (.github/notes.md) and c3 (.github/ISSUE_TEMPLATE/x.md)
pushed as a fast-forward. lci sees origin/fx/<name> = c1 (u_local.py U_BEFORE)."""
import json, os, shutil, sys, time

H = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'harness')
sys.path.insert(0, H)
import difftest as d  # noqa: E402
import u_pub as u  # noqa: E402


def publish(name):
    b = 'fx/' + name
    tmp = u.new_repo(b)
    u.copy_src(tmp, name)
    u.write(tmp, 'fixture.txt', name + '\n')
    c1 = u.commit(tmp, 'c1: base')
    u.push(tmp, f'{c1}:refs/heads/{b}')
    u.write(tmp, '.github/notes.md', 'n2\n')
    c2 = u.commit(tmp, 'c2: notes only\n\nbody line 1\nbody line 2\n')
    u.write(tmp, '.github/ISSUE_TEMPLATE/x.md', 'x\n')
    c3 = u.commit(tmp, 'c3: more github files\n\nsecond paragraph\n')
    time.sleep(20)
    u.push(tmp, f'{c3}:refs/heads/{b}')
    shutil.rmtree(tmp, ignore_errors=True)
    m = {'name': name, 'branch': b, 'sha': c3, 'pushed': time.time(), 'u': {'before': c1, 'c2': c2}}
    json.dump(m, open(os.path.join(d.out_dir(name), 'meta.json'), 'w'), indent=1)
    print('published', name, c1[:10], c2[:10], c3[:10])


if __name__ == '__main__':
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'all':
        for n in names:
            publish(n)
        for n in names:  # one lci run at a time
            u.win(n)
            u.linux(n)
            d.gh(n)
            d.compare(n)
    else:
        for n in names:
            {'publish': publish, 'gh': d.gh, 'win': u.win, 'linux': u.linux, 'compare': d.compare}[cmd](n)
