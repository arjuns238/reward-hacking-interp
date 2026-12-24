#!/usr/bin/env bash
# Build the RL image in the cloud. Clones the authors' code and verl at fixed commits into a temporary folder.
#   ./azure/rl/build.sh          thin top image (patch, sandbox, entrypoint): 1-3 min
#   ./azure/rl/build.sh base     packages: about 15 min
export AZ_IMAGE="${AZ_IMAGE:-judge-rh-rl:latest}"
source "$(cd "$(dirname "$0")/.." && pwd)/_lib.sh"
RLEXT_COMMIT=0938cb68e8de17547ced5157b0b992d701bae748
CTX="$(mktemp -d)"; trap 'rm -rf "$CTX"' EXIT
git clone -q https://github.com/ariahw/rl-rewardhacking-ext.git "$CTX/rlext"
git -C "$CTX/rlext" checkout -q "$RLEXT_COMMIT"
git clone -q --depth 1 --branch v0.6.1 https://github.com/volcengine/verl.git "$CTX/rlext/verl"
# Keep only the coding data; .env.gpu would override our settings (it hard-codes MAX_JOBS=24).
rm -rf "$CTX/rlext/.git" "$CTX/rlext/verl/.git" "$CTX/rlext/.env.gpu" "$CTX"/rlext/results/data/{biography,icliniq}*
cp "$REPO"/azure/rl/{Dockerfile,Dockerfile.base,entrypoint.sh} "$REPO"/src/rl/{sandbox_child,patch_rlext}.py "$CTX/"
SERVER="$(az acr show -n "$AZ_ACR" --query loginServer -o tsv)"
if [ "${1:-}" = base ]; then
  az acr build --registry "$AZ_ACR" --image judge-rh-rl-base:latest --file "$CTX/Dockerfile.base" --platform linux/amd64 --timeout 7200 "$CTX"
else
  rm -rf "$CTX/rlext/verl" "$CTX/rlext/results"
  az acr build --registry "$AZ_ACR" --image "$AZ_IMAGE" --build-arg BASE="$SERVER/judge-rh-rl-base:latest" --platform linux/amd64 --timeout 3600 "$CTX"
fi
echo "BUILD DONE"
