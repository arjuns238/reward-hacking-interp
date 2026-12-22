#!/usr/bin/env bash
# Interactive mode: let the laptop's CURRENT public IP reach the running JupyterLab, in place. jupyter_up.sh locks the
# URL to the IP it saw at start; after a network change every request gets 403 and the Jupyter MCP hangs until its
# idle timeout (found 2026-10-20: ~56 min lost). Re-running jupyter_up.sh would restart the container and lose the
# kernel; this only swaps the ingress rule (no new revision, the kernel and loaded model survive).
#   ./azure/allow_my_ip.sh
source "$(cd "$(dirname "$0")" && pwd)/_lib.sh"
NEW="$(curl -s --max-time 10 https://api.ipify.org)"
[ -n "$NEW" ] || { echo "could not read the current public IP" >&2; exit 1; }
RULE="allow-${NEW//./-}"
OLD="$(az containerapp ingress access-restriction list -g "$AZ_RG" -n "$AZ_APP" --query "[?name!='$RULE'].name" -o tsv)"
az containerapp ingress access-restriction set -g "$AZ_RG" -n "$AZ_APP" --rule-name "$RULE" \
  --ip-address "$NEW/32" --action Allow -o none
for r in $OLD; do
  az containerapp ingress access-restriction remove -g "$AZ_RG" -n "$AZ_APP" --rule-name "$r" -o none
done
echo "JupyterLab now reachable from $NEW only (removed: ${OLD:-none})"
