---
name: gpu
description: How to run GPU work for this project on Azure (serverless A100) - start, drive and stop the Jupyter container, use the jupyter MCP server, launch batch jobs, check a run's outputs. Read before any azure/*.sh script or jupyter MCP call, and when a GPU cell hangs, returns 403 or 404, or a job fails.
---

# GPU work on Azure

`azure/README.md` has the files, costs and error list. This page is the working order and the traps.

**Limits.** One A100 80 GB per container, two at a time. No H100 or multi-GPU: Azure refuses GPU VM quota on
sponsorship subscriptions, and that is settled (history in `~/Projects/mech-interp-template/TEMPLATE.md`). For those,
the RunPod route in `pod/CLAUDE.md` still exists. The default request (8 vCPU / 64 GiB) costs about $3.20/h; the whole
node is about $6.25/h, set with `AZ_GPU_CPU` / `AZ_GPU_MEM`.

## Before starting

1. Check that no other session is driving: look for recently modified transcripts
   (`ls -lt ~/.claude/projects/<project>/*.jsonl`) and for `/workspace/<project>/DRIVER_LOCK` on the share. Then write
   your own lock with session id and timestamp. Two sessions once raced on one GPU, which duplicated sampling and
   judging and wasted about 2M subagent tokens.
2. `./azure/push.sh` after any code change. Only a new package needs `build.sh`.
3. Smoke-test: `./azure/smoke_gpu.sh` after a rebuild, then `./azure/run_job.sh pod/smoke_test.py` (tiny model), then
   2-3 real samples. Check that they parse, end in terminal punctuation and contain the committed answer.

## Notebook or job

- Notebook for exploration, probing, analysis, plots and smoke tests. Name it per experiment, start from
  `notebooks/00_template.ipynb`, say in the top cell what it does, and leave no dead cells. asri reads along at the
  same URL (token in `.env`).
- Job for anything unattended over about 20 minutes, or when the notebook gets unstable (kernel deaths, MCP
  disconnects). Keep the script in this repo and say in the notes that the run went job-mode and why.

## Jobs

`PREFETCH_MODEL=org/name ./azure/run_job.sh pod/<script>.sh`, then `./azure/job_logs.sh`. Jobs stop billing when they
exit. Scripts skip items whose output exists, so a job that died is re-run with the same command, and they print
`BATCH DONE` as the last line.

## Jupyter through the MCP

- `./azure/jupyter_up.sh <model>` prints the URL and updates the MCP config. The URL is fixed per project, so `/mcp`
  needs a reconnect only after the very first start or an edit to the MCP config. First call: `read_notebook` on
  `notebooks/00_template.ipynb`, before loading a model.
- Keep each cell under an hour (for example one model per cell). The MCP interrupts a cell after
  `JUPYTER_MCP_EXECUTION_TIMEOUT` (3600 s).
- While a cell runs, send nothing else to that kernel: the call queues, times out, and the timeout interrupts the
  running cell. Check progress with `list_files`, or `execute_code` on a different, idle kernel (`kernel_id`).
- An MCP restart opens a new kernel. Shut the old one down to free the GPU, then re-run the setup cells.
- 403, or calls that hang for a long time: the laptop's IP changed. Run `./azure/allow_my_ip.sh`, which keeps the
  kernel. Re-running `jupyter_up.sh` would restart the container.
- 404 on `/api/collaboration/...`: the image lacks `jupyter-collaboration`.
- The token is in `.env`, `.mcp.json` and `.codex/config.toml`. Don't print it; a `ps` on the container shows it too.

## Rebuilding the image

Keep the old image under a dated tag and pin the packages results depend on, or a rebuild can change the generation
stack (commands in `azure/README.md`). Start Jupyter only after `build.sh` has returned, because the push happens after
"Successfully built". The first cell of every notebook prints package versions.

## After a run

1. Check `max(len(response))` against the token cap and count answers with no terminal punctuation. Truncated data
   cost a re-run three times.
2. `./azure/pull_results.sh`.
3. After training, copy the adapters to a second place (private Hugging Face repo or the Azure share) before calling
   the run done. A single copy was lost once, when RunPod deleted the volume.
4. `./azure/jupyter_down.sh`, then `./azure/status.sh` to confirm nothing is billing.
