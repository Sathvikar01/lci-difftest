#!/usr/bin/env bash
# Print presence and shape of default step variables as DIFF:: markers.
p="$1"
pres() { if [ -z "${!1+x}" ]; then echo unset; elif [ -z "${!1}" ]; then echo empty; else echo set; fi; }
val() { if [ -z "${!1+x}" ]; then echo '<unset>'; else echo "${!1}"; fi; }
isint() { case "${!1}" in ''|*[!0-9]*) echo no;; *) echo yes;; esac; }
for n in CI GITHUB_ACTIONS RUNNER_ARCH RUNNER_OS GITHUB_RUN_ATTEMPT GITHUB_RETENTION_DAYS GITHUB_REF_PROTECTED \
  GITHUB_REF_TYPE GITHUB_REF_NAME GITHUB_REF GITHUB_EVENT_NAME GITHUB_JOB GITHUB_ACTION GITHUB_HEAD_REF GITHUB_BASE_REF \
  GITHUB_SERVER_URL GITHUB_API_URL GITHUB_GRAPHQL_URL GITHUB_REPOSITORY GITHUB_REPOSITORY_OWNER GITHUB_WORKFLOW; do
  echo "DIFF::${p}v_$n=$(val $n)"
done
for n in GITHUB_RUN_ID GITHUB_RUN_NUMBER GITHUB_REPOSITORY_ID GITHUB_REPOSITORY_OWNER_ID GITHUB_ACTOR_ID GITHUB_RETENTION_DAYS; do
  echo "DIFF::${p}int_$n=$(pres $n)/$(isint $n)"
done
for n in GITHUB_ACTOR GITHUB_TRIGGERING_ACTOR GITHUB_SHA GITHUB_WORKFLOW_SHA GITHUB_WORKFLOW_REF GITHUB_ACTION_REPOSITORY \
  GITHUB_ACTION_REF GITHUB_ACTION_PATH RUNNER_DEBUG RUNNER_NAME RUNNER_TOOL_CACHE RUNNER_WORKSPACE GITHUB_TOKEN \
  ACTIONS_RUNTIME_URL ACTIONS_RUNTIME_TOKEN ACTIONS_CACHE_URL ACTIONS_RESULTS_URL ACTIONS_ID_TOKEN_REQUEST_URL \
  ACTIONS_ID_TOKEN_REQUEST_TOKEN ImageOS ImageVersion RUNNER_ENVIRONMENT GITHUB_OUTPUT GITHUB_ENV GITHUB_PATH \
  GITHUB_STATE GITHUB_STEP_SUMMARY GITHUB_EVENT_PATH RUNNER_TEMP GITHUB_WORKSPACE HOME GITHUB_ARTIFACTS; do
  echo "DIFF::${p}p_$n=$(pres $n)"
done
echo "DIFF::${p}sha_eq_wfsha=$([ "$GITHUB_SHA" = "${GITHUB_WORKFLOW_SHA:-}" ] && echo yes || echo no)"
echo "DIFF::${p}wfref_shape=$(printf '%s' "${GITHUB_WORKFLOW_REF:-}" | sed -E 's#^[^/]+/[^/]+/(.*)@(refs/heads/).*#R/\1@\2B#')"
echo "DIFF::${p}rw_is_parent=$([ "${RUNNER_WORKSPACE:-x}" -ef "$GITHUB_WORKSPACE/.." ] && echo yes || echo no)"
for n in GITHUB_OUTPUT GITHUB_ENV GITHUB_PATH GITHUB_STATE GITHUB_STEP_SUMMARY; do
  f="${!n:-}"
  [ -n "$f" ] || { echo "DIFF::${p}f_$n=none"; continue; }
  ex=no; [ -f "$f" ] && ex=yes
  sz=x; [ -f "$f" ] && sz=$(wc -c < "$f" | tr -d ' ')
  ut=no; case "$(cd "$(dirname "$f")" 2>/dev/null && pwd -P)/" in "$(cd "$RUNNER_TEMP" && pwd -P)/"*) ut=yes;; esac
  base=$(basename "$f"); pre=${base%%_[0-9a-f]*}
  echo "DIFF::${p}f_$n=exists:$ex size:$sz under_temp:$ut prefix:$pre"
done
echo "DIFF::${p}summary_parent=$(basename "$(dirname "${GITHUB_STEP_SUMMARY:-/x/none}")")"
