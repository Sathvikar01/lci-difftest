"""Group report.md marker diffs of SN fixtures by field (location label removed). Usage: python findings/sn_group.py <fixture>..."""
import re, sys, collections
KNOWN = re.compile(r'(env\.ACTIONS_(ORCHESTRATION_ID|RUNNER_ACTION_ARCHIVE_CACHE|RUNNER_RETURN_JOB_RESULT_FOR_HOSTED)|'
                   r'env\.GITHUB_(TRIGGERING_)?ACTOR(_ID)?$|env\.GITHUB_REPOSITORY(_OWNER)?_ID|actor_eq_triggering|'
                   r'eq\.github\.(actor_id|repository_id)|event\.sender|event\.repository\.|event\.keys|'
                   r'github\.(actor|triggering_actor)\.empty|github\.(actor_id|repository_id|repository_owner_id)$|'
                   r'github\.token\.set|env\.ImageOS|env\.ImageVersion|RUNNER_ENVIRONMENT|runner\.environment|'
                   r'GITHUB_RUN_ID|github\.run_id|repository_visibility|head_commit\.(author|committer))')
FILECMD = re.compile(r"_runner_file_commands.{1,2}(set_env|set_output|add_path|save_state|step_summary)_")
rows = collections.defaultdict(set)
for fx in [a for a in sys.argv[1:] if a != '-a']:
    side = None
    for line in open(f'out/{fx}/report.md', encoding='utf-8'):
        m = re.match(r'## (windows|linux)', line)
        if m: side = m.group(1); continue
        m = re.match(r"- `([^`]+)` marker `([a-z0-9]+)\.([^`]+)`: GitHub=(.*?) lci=(.*)$", line.rstrip())
        if m:
            job, loc, key, g, l = m.groups()
            tag = 'K' if KNOWN.search(key) else ('F' if FILECMD.search(g) else ' ')
            rows[(tag, key, g, l)].add(side[0] + ':' + loc)
        elif line.startswith('- ') and side:
            rows[('J', line.strip()[:200], '', '')].add(side[0])
for (tag, key, g, l), locs in sorted(rows.items()):
    if tag in 'KF' and '-a' not in sys.argv: continue
    print(f'{tag} {key}: G={g} L={l}  [{",".join(sorted(locs))}]')
