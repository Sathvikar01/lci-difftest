"""se-min-cipempty: cancel-in-progress that evaluates to '' or null (job and workflow level)."""
import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from se_gen import write  # noqa: E402

JOB = r'''name: job-@P@
on: push
jobs:
  src:
    runs-on: @OS@
    outputs:
      none: ${{ steps.s.outputs.none }}
    steps:
      - id: s
        shell: bash
        run: echo "nothing written"
  deploy:
    needs: src
    runs-on: @OS@
    concurrency:
      group: cip-empty-@P@
      cancel-in-progress: ${{ needs.src.outputs.none }}
    steps:
      - shell: bash
        run: echo "DIFF::deploy=ran"
  deploy_null:
    runs-on: @OS@
    strategy:
      matrix:
        v: [1]
    concurrency:
      group: cip-null-@P@
      cancel-in-progress: ${{ matrix.none }}
    steps:
      - shell: bash
        run: echo "DIFF::deploy_null=ran"
  report:
    needs: [deploy, deploy_null]
    if: always()
    runs-on: @OS@
    steps:
      - shell: bash
        run: echo "DIFF::report=${{ needs.deploy.result }}:${{ needs.deploy_null.result }}"
'''

WF_EMPTY = r'''name: wfempty-@P@
on: push
concurrency:
  group: cip-wfempty-@P@
  cancel-in-progress: ${{ github.event_name == 'nope' && 'true' || '' }}
jobs:
  j:
    runs-on: @OS@
    steps:
      - shell: bash
        run: echo "DIFF::wfempty=ran"
'''

WF_NULL = r'''name: wfnull-@P@
on: push
concurrency:
  group: cip-wfnull-@P@
  cancel-in-progress: ${{ github.event.nope }}
jobs:
  j:
    runs-on: @OS@
    steps:
      - shell: bash
        run: echo "DIFF::wfnull=ran"
'''

write('se-min-cipempty', {'job': JOB, 'wfempty': WF_EMPTY, 'wfnull': WF_NULL})
print('ok')
