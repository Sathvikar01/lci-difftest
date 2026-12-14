Checked on main 6a2dd183: Runner-made error annotations missing for local composite actions: a composite
output value that fails to evaluate (`fromJSON('x')`, object, array: GitHub `The template is not valid. <path>
(Line: 3, Col: 14): ...`), a local `uses:` that names no action (`./acts/pp/action.yml`: GitHub `Can't find
'action.yml', 'action.yaml' or 'Dockerfile' under '<path>'. Did you forget to run actions/checkout before running
your local action?`) and an inner step `env:` that fails to evaluate: GitHub has an error annotation, lci none
(run https://github.com/sankalphs/lci-difftest/actions/runs/49223536536, jobs 151430468343 outs, 151430468805
paths, 151430468388 hf). For an action.yml that does not load, GitHub writes three error annotations (`Failed to
load <path>`, the `TemplateValidationException` text, the short text); lci two, and for an unknown key it says
`Unknown Property timeout-minutes` where GitHub says `Unexpected value 'timeout-minutes'` (same family as #167).
Also an inner step whose `run:`, `env:`, `with:` (of a nested `uses:`) or `working-directory:` fails to evaluate
(`fromJSON('x')`): GitHub writes an error annotation `The template is not valid. <workspace>/./acts/e_run/action.yml
(Line: 6, Col: 12): Unexpected character encountered while parsing value: x. ...` (and a warning `Encountered an
error when evaluating display name ...` for the default name of the `run:` case); lci writes none (it has only the
display-name warning of a `name:` expression) (run https://github.com/sankalphs/lci-difftest/actions/runs/49230319623,
jobs 151452470990 ubuntu, 151452471271 windows).

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
