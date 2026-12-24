# 29: Running the RL experiment without the laptop

*2026-12-23, Claude. asri wants the next runs launched and analysed from the cloud, not from the laptop. The access list below comes
from reading the scripts; it has not been tested with a restricted account.*

## State

- **Done:** seed 1 for the untrained model and the grader (E15, E16 in `notes/00_results_log.md`).
- **Done 2026-12-24, from the cloud:** seed 2 for untrained, grader and describer (E17, `notes/28`, sha256 6879f0f6…).
- **Smoke test** for it: job `job-jrh-rl-describer-25xrgzc`, started 2026-12-24 05:29 UTC from the laptop just before asri said not to.
  At most 79 min, $4.40. Read its result before launching: it must end with `STAGE DONE` twice (describer, then untrained).

## Launching seed 2

```bash
RL_ARM=describer START_ADAPTER=adapters/desc4b_s0 MAX_HOURS=8 ./azure/rl/run_job.sh full 2
./azure/rl/run_job.sh chain untrained:-:full:2:28800 grader:qe4b_s0:full:2:999999
```

The second job runs the untrained model, then the grader. `budget.py` keeps the total of all RL jobs under $120. It reads
`results/rl/ledger.json`, so **commit the ledger after every launch** and never launch from two places at once.

## What is not in git

| needed | where on Azure |
|---|---|
| `adapters/desc4b_s0`, `adapters/qe4b_s0` (needed to launch) | share `judge-rewards-hacking`, folder `adapters/` |
| seed-1 rollouts and logs, untrained | share `jrh-rl`, `runs/full_1/qwen3-4b/20261223_224854_…/rollouts`, `logs/` |
| seed-1 rollouts and logs, grader | share `jrh-rl-grader`, `runs/full_1/qwen3-4b/20261224_004942_…/rollouts`, `logs/` |
| final RL adapters | same run folders, `checkpoints/global_step_123` (untrained) and `global_step_91` (grader), `actor/lora_adapter` |

Rollouts contain the RL authors' unlicensed problems and must stay out of git. Seed-2 rollouts will be in
`runs/full_2` (describer, share `jrh-rl-describer`) and `runs/untrained/full_2`, `runs/grader/full_2` (share `jrh-rl`).

Left on the laptop only, not needed here: raw writer files for the describer set (`data/rh/desc/`), the dropped principled grader
(`notes/23`, `data/rh/prin/`, its scripts), older `data/rh/w/` parts, `writeup/` changes, `notes/24`.

## What the cloud machine needs

**Tools:** Azure CLI with the `containerapp` extension, Python 3 with `tokenizers`, bash. `src/rl/summarize_runs.py` looks for the Qwen3-14B
`tokenizer.json` in the Hugging Face cache, so download that one file first. No GPU, and no Hugging Face token.

**Hosts:** `login.microsoftonline.com`, `management.azure.com`, `<storage account>.file.core.windows.net` (name: `azure/config.sh`),
`huggingface.co` and its download hosts. To install the tools: `pypi.org`, `files.pythonhosted.org`, `aka.ms`, `azcliprod.blob.core.windows.net`.

**Access:** a service principal with a custom role on the one resource group (`AZ_RG` in `azure/config.sh`), with only these actions:

```
Microsoft.Resources/subscriptions/resourceGroups/read
Microsoft.App/jobs/read, write, start/action, stop/action, listSecrets/action, executions/read
Microsoft.App/managedEnvironments/read, join/action, storages/read
Microsoft.Storage/storageAccounts/read, listKeys/action
Microsoft.Storage/storageAccounts/fileServices/shares/read, write
Microsoft.ContainerRegistry/registries/read, listCredentials/action
```

Status and analysis alone need only the `read` actions and `listKeys`. The built-in Contributor role would also work but can delete
everything in the group. Two limits of the custom role: the storage key opens every project's share in that account, and the role can
change any job in the group. Only a separate resource group and storage account for this project would avoid that.
