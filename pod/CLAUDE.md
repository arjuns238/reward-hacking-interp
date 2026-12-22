# LEGACY: rented GPU pods (RunPod) — kept for reference, not the default

Use only if a project needs a GPU Azure will not provide (H100, multi-GPU). Scripts: `pod_setup.sh`, `connect.sh`, `pod/` (see `~/Projects/mech-interp-template/pod/README.md`). The rules that were specific to pods:

- Pods bill while idle: **stop the pod when done**; for unattended batches start `pod/deadman_stop.sh` (RunPod-only) as the safety net.
- A pod stop/restart wipes the container disk; only `/workspace` survives. Re-run `pod_setup.sh` then `pod/post_setup.sh` after every restart; put every environment fix into `pod/post_setup.sh`.
- Order of operations: start pod → `./pod/remote_setup.sh <host> <port>` → `./connect.sh <host> <port>` (SSH tunnel to `localhost:8888`) → Jupyter MCP. Push code with `pod/push.sh` (scp a locally-written file; heredoc-over-SSH with kill/pkill has silently failed before); pull with `pod/pull_results.sh`.
- Single-driver lock file was `/workspace/DRIVER_LOCK`; the `runpodctl` part of `pod/post_setup.sh` and `pod/deadman_stop.sh` are RunPod-specific.
- This project ran on RunPod until 2026-10-06 (tracer pilot, RH-A, School of Reward Hacks). The RunPod network volume holding those adapters was deleted when the account balance hit $0; the adapters retrained since are in the private Hugging Face repo `Aj2308/judge-rewards-hacking-adapters` and on the Azure share (`adapters/`). `pod/pause_for_probe.sh` and `pod/resume_main.sh` are dated RunPod one-offs.
- Never `pkill -f <name>` over SSH when the command contains the name (use a `[x]name` bracket pattern) — it kills the SSH session itself.
- Note: the run scripts in this folder are also what Azure jobs execute (`./azure/run_job.sh pod/<script>`); they no longer rely on pod-only environment files.
