#!/usr/bin/env bash
# Builds exactly the Docker images that SSH-State-Learner's client controllers
# (SSH-State-Learner/client-worker/.../desktopclients/controller/Docker*ClientController.kt)
# request, at the versions pinned with --client-sul-version in
# ../experiments/learning/client/*.args.
#
# A pinned version may carry a suffix (e.g. 10.0p1-hostkey): the image is built
# from this checkout's compose service for the base version (10.0p1), but
# tagged with the exact pinned version only. Base tags (e.g. 10.0p1) are never
# touched, so older images that other configurations still use survive.
#
# Usage: ./build-client-learning-images.sh [--dry-run] [SUL...]
#   SUL: only build these --client-sul values (default: all pinned ones)
#   ARGS_DIR overrides the directory of the *.args files.
set -euo pipefail
cd "$(dirname "$0")"

# --client-sul value -> compose service name prefix (as defined in
# images/<tool>/compose.yml). Must match the dockerImageTag each
# Docker*ClientController.kt uses, minus "rub-nds/" and the ":<version>" suffix.
# Every client is the automated client of its implementation's directory; gossh
# is go-crypto-ssh's, MINA SSHD apache-sshd's.
declare -A SERVICE_PREFIX=(
  [ASYNCSSH]=asyncssh-client-automated
  [DROPBEAR]=dropbear-client-automated
  [ERLANGSSH]=erlang-ssh-client-automated
  [GOSSH]=go-crypto-ssh-client-automated
  [JSCH]=jsch-client-automated
  [LIBSSH]=libssh-client-automated
  [MINASSHD]=apache-sshd-client-automated
  [NETSSHPERL]=net-ssh-perl-client-automated
  [NETSSHRUBY]=net-ssh-ruby-client-automated
  [OPENSSH]=openssh-client-automated
  [PARAMIKO]=paramiko-client-automated
  [RUSSH]=russh-client-automated
  [SSHNET]=ssh-net-client-automated
  [SWIFTNIOSSH]=swift-nio-ssh-client-automated
  [TERMIUS]=termius-client-automated
  [TWISTEDCONCH]=twisted-conch-client-automated
  [WOLFSSH]=wolfssh-client-automated
)

# Build arguments for the learning images on top of the compose service's: OpenSSH without its key exchange debug
# output, which slows it down under the learner's observer (see images/openssh/Dockerfile)
declare -A EXTRA_BUILD_ARGS=(
  [OPENSSH]="--build-arg=DEBUG_KEX=0"
)

ARGS_DIR="${ARGS_DIR:-../experiments/learning/client}"
DRY_RUN=0
if [ "${1:-}" = "--dry-run" ]; then
  DRY_RUN=1
  shift
fi
ONLY=("$@")

# --client-sul -> --client-sul-version from the *.args files (Windows clients have no version and are skipped)
declare -A PINNED
for f in "$ARGS_DIR"/*.args; do
  [ -e "$f" ] || continue
  mapfile -t lines < <(grep -v '^#' "$f")
  sul="" version=""
  for i in "${!lines[@]}"; do
    case "${lines[$i]}" in
    --client-sul) sul="${lines[$((i + 1))]}" ;;
    --client-sul-version) version="${lines[$((i + 1))]}" ;;
    esac
  done
  if [ -n "$sul" ] && [ -n "$version" ]; then
    PINNED[$sul]="$version"
  fi
done

# docker build arguments for a compose service: context, then --target/--file/--build-arg options, one per line
build_options() {
  docker compose --profile '*' config --format json | python3 -I -c '
import json, sys
service = json.load(sys.stdin)["services"].get(sys.argv[1])
if service is None:
    sys.exit(1)
build = service["build"]
print(build["context"])
if build.get("target"):
    print("--target=" + build["target"])
if build.get("dockerfile"):
    print("--file=" + build["context"] + "/" + build["dockerfile"])
for name, value in (build.get("args") or {}).items():
    print("--build-arg=%s=%s" % (name, value))
' "$1"
}

failed=() built=() skipped=()
for sul in $(printf '%s\n' "${!PINNED[@]}" | sort); do
  if [ "${#ONLY[@]}" -gt 0 ] && ! printf '%s\n' "${ONLY[@]}" | grep -qx "$sul"; then
    continue
  fi
  prefix="${SERVICE_PREFIX[$sul]:-}"
  if [ -z "$prefix" ]; then
    echo "Skipping $sul: no image known for it" >&2
    skipped+=("$sul")
    continue
  fi
  version="${PINNED[$sul]}"
  service="$prefix-${version%%-*}"
  tag="rub-nds/$prefix:$version"
  echo "=== $sul: $service -> $tag ==="
  if ! mapfile -t options < <(build_options "$service") || [ "${#options[@]}" -eq 0 ]; then
    echo "No compose service $service" >&2
    failed+=("$tag")
    continue
  fi
  extra=()
  [ -n "${EXTRA_BUILD_ARGS[$sul]:-}" ] && read -ra extra <<< "${EXTRA_BUILD_ARGS[$sul]}"
  command=(docker build --tag "$tag" "${options[@]:1}" "${extra[@]}" "${options[0]}")
  if [ "$DRY_RUN" -eq 1 ]; then
    echo "${command[*]}"
  elif "${command[@]}"; then
    built+=("$tag")
  else
    failed+=("$tag")
  fi
done

echo ""
echo "=== Summary ==="
echo "Built (${#built[@]}): ${built[*]:-none}"
echo "Skipped (${#skipped[@]}): ${skipped[*]:-none}"
echo "Failed (${#failed[@]}): ${failed[*]:-none}"
[ "${#failed[@]}" -eq 0 ]
