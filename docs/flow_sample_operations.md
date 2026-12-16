# FLOW sample counts — development operations

This is an isolated pilot, not an installed production component. No SharePoint publication is performed.

## Startup
On the development laptop, pull the feature branch and run python -m pytest.
On the authorized workstation, replace only %LOCALAPPDATA%/MolStat-Dev/repository with the branch ZIP. Preserve runtime, including the isolated LVMS configuration, Edge profile and checkpoint. Run Start MolStat-Dev.cmd and paste the clipboard command into a fresh Python FELLES session. No new dependencies or administrator privileges are intended.

## Menu
1 shows confirmed dates and estimated remaining runtime; 2 previews a range; 3 previews and then requires typing FETCH before any live requests; 4 shows yearly and monthly coverage; 5 shows unresolved errors and recorded attempt history; 6 validates the checkpoint structure and reports out-of-range rows. 0 exits.

Use the default historical start (2024-01-01) and yesterday for backfill. Default limit is 30, maximum 100. Obtain LVMS owner approval before increasing request volume. Fast form is experimental, limited to seven calendar days; use standard mode for backfill until verified. No concurrent ordinary MolStat report collection.

## Recovery and interpretation
Close Excel before collecting. Ctrl+C stops the batch; already saved dates are retained. Restart with the same range to retry missing and failed dates. Three consecutive failures stop the batch. A zero is confirmed only by a valid zero report or the specific LVMS no-rows response. Never replace an error with zero manually.

pilot.csv is the authoritative checkpoint. attempts.jsonl is supplementary local history, not transactional with the checkpoint. Older attempts may be absent; logged attempt counts are lower bounds. Malformed journal lines are reported. ETA uses successful standard-mode durations plus two seconds per date; excludes future failures and downtime. No timing history means unknown ETA.

If browser cleanup fails, stop and verify the owned development browser is closed before restarting. Do not terminate unrelated Edge processes. If a checkpoint is invalid, preserve a copy and investigate before further collection. Keep runtime data and logs out of GitHub and external services.

Terminal colors are best-effort, disabled for unsupported terminals and NO_COLOR. The existing production installation is not modified.
