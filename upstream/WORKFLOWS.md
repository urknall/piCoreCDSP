# Upstream monitoring: what works and how to read it

This repository monitors upstream changes; it does not automatically upgrade CamillaDSP or delete local code. A monitoring run succeeding does **not** mean the audio stack is compatible. Changes in this document dated 2026-12-31 are local until committed and deployed to GitHub Actions.

## What the automation does

| Workflow | Purpose | Where to find the output |
|---|---|---|
| `upstream-sync.yml` | Weekly sparse snapshots from the sources in `manifest.yml`; proposes changes in a PR. | The open upstream-sync PR and Actions log. Snapshot state on `main` remains old until that PR is reviewed and merged. |
| `upstream-release-watch.yml` | Lists recent releases; includes pyCamillaDSP and camilladsp-plot after the local update. | That run's Actions summary. It does not notify about a change or update a production version. |
| `upstream-capability-canary.yml` | Builds CamillaDSP `master` and `next5` and runs exploratory WebSocket/ALSA diagnostics. | Actions summary and `probe-results-*` artifacts. No real DAC or piCorePlayer hardware. |
| `upstream-removal-check.yml` | Stores probe results and generates `status.md`. | Dashboard, status JSON, and Actions summary. Automatic removal-candidate creation is disabled until accurate criteria-specific tests are implemented. |
| `upstream-branch-watch.yml` | Checks selected upstream branch names. | Actions summary; selected matches can create issues. |
| `canary.yml` | Manual diagnostic run, plus GUI/client watch. | Actions summary and artifacts. |

Schedules are defined in the workflow files. A separate [project status](../docs/STATUS.md) describes the runtime and hardware gate.

## Known findings from the 2026-12-28 GitHub runs

- The scheduled canary reported success but all CamillaDSP checkouts failed: `actions/checkout` was given `/tmp/camilladsp-src`, outside the GitHub workspace. Empty artifacts were uploaded. The local update moves checkout inside the workspace and exposes checkout, build and operational probe errors as job failures. It has not yet been run on GitHub.
- `next4.2.0` no longer resolved in the sync log. It was removed from the local canary matrix; `next5` is a development branch, not a production pin.
- The sync log showed zero files for both Linux kernel trees because the recursive GitHub tree response was truncated. The local update falls back to direct fetching for exact manifest paths; truncated trees with wildcard patterns now fail rather than claim success. Files removed upstream are not currently pruned automatically.
- [Sync PR #136](https://github.com/urknall/piCoreCDSP/pull/136) is continually refreshed. A dashboard regenerated on `main` does not incorporate its unmerged snapshots. The dashboard generation date and snapshot retrieval dates describe different things.
- The existing checks are **not** complete capability tests: for example module availability is not native sample-rate following; a stable config path is not a revision/CAS test; `GetPreviousConfig` returning something does not prove a persistent source-rate override. These exploratory outputs now use `diagnostic_*` keys and cannot trigger automatic removal recommendations. A live 4.1.3 run showed the old probe config was invalid; the local update fixes that startup config. The local update also rejects nested v4 API error replies; the diagnostics remain exploratory and are not removal-criteria tests.
- A PASS in a diagnostic only means its limited check passed; FAIL may indicate a changed API or test setup, not necessarily absence of a feature. ERROR means the test could not run. None proves a workaround can safely be removed. Probe semantics and v5 wire compatibility need independent validation.

## Read the results

1. Open the latest **Upstream Sync** run and the sync PR. Review the PR's changed files and compare the source SHAs and fetch dates; a SHA change is a lead, not a semantic compatibility analysis.
2. Open **Upstream Capability Canary**. Check each matrix job's actual conclusion and artifact. A failed checkout, build, startup, missing artifact or stale run means the corresponding result is unknown.
3. Check `upstream/status.md` for a summary. `pending`/`not validated` means no evidence, not that upstream lacks a feature. The dashboard generation timestamp alone says nothing about snapshot freshness.
4. Open **Upstream Release Watch** to see release listings, including prereleases where the upstream API returns them. These are currently visible only in that individual run's summary.
5. Before changing versions or removing workarounds, inspect the actual upstream release, test the exact engine/GUI/client combination, and complete hardware validation.

## Improvements still needed

- Replace exploratory diagnostics with independently verified contract tests for the precise criteria in `capabilities.yml`, preserving branch, commit and probe timestamp for every result. Test event delivery by deliberately causing an event, not by waiting for an unsolicited one.
- Promote a removal recommendation only after every relevant condition passes for the selected production version; never infer production readiness from a development branch.
- Publish one concise digest with new stable and prerelease versions, direct comparison links, changed paths, errors and a clear next action. Persist the last-seen release state and deduplicate notifications.
- Add pyCamillaDSP and camilladsp-plot to source monitoring if source-level change detection is desired; release-watch listing alone does not snapshot them. Add a clear policy for missing/deleted branches and stale snapshots.
- Fix snapshot deletion/rename handling, avoid timestamp-only PR and dashboard churn, and improve API failure/rate-limit visibility. Run the new workflow on GitHub and inspect artifacts and summaries before trusting it.
- Keep PR-origin artifacts isolated from workflows that can write to the default branch. The local update restricts the removal-check's automatic processing to non-PR runs on the default branch.

For local tests: `python3 -m unittest discover -s scripts -p 'test_*.py' -v` (requires PyYAML). Review workflow permissions and branch protection before deployment. No tests here replace validation on the actual device.
