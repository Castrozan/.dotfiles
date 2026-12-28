usage() {
	cat <<'HELP'
usage: bw-session [ACCOUNT]               unlock the account and print its session key
       bw-session [ACCOUNT] -- BW-ARGS    unlock the account and run bw with BW-ARGS in it

ACCOUNT defaults to personal. A search can find several items: list them, then get one by id.
  bw-session -- list items --search TERM
  bw-session -- get password ID
  bw-session -- get password ID | CMD     feed a secret to a command without showing it
Store with get template item, jq, encode and create item. Repeat the call when bw says it is locked.
HELP
}

accountName="personal"
if [ "$#" -gt 0 ] && [ "$1" != "--" ]; then
	case "$1" in
	-h | --help)
		usage
		exit 0
		;;
	esac
	accountName="$1"
	shift
fi
if [ "$#" -gt 0 ]; then
	shift
	if [ "$#" -eq 0 ]; then
		usage >&2
		exit 2
	fi
fi
registryPath="${BITWARDEN_ACCOUNTS_REGISTRY:-$HOME/.config/bitwarden-cli/accounts.json}"
secretsDirectory="$HOME/.secrets"

if [ ! -f "$registryPath" ]; then
	echo "bw-session: account registry not found at $registryPath" >&2
	exit 1
fi

if ! accountEntry="$(jq -e --arg account "$accountName" '.[$account]' "$registryPath")"; then
	echo "bw-session: unknown account '$accountName'; known accounts: $(jq -r 'keys | join(", ")' "$registryPath")" >&2
	exit 1
fi

applicationDataDirectory="$(jq -r '.applicationDataDirectory' <<<"$accountEntry")"
server="$(jq -r '.server // empty' <<<"$accountEntry")"
clientIdSecret="$(jq -r '.clientIdSecret' <<<"$accountEntry")"
clientSecretSecret="$(jq -r '.clientSecretSecret' <<<"$accountEntry")"
masterPasswordSecret="$(jq -r '.masterPasswordSecret' <<<"$accountEntry")"

mkdir -p "$applicationDataDirectory"
export BITWARDENCLI_APPDATA_DIR="$applicationDataDirectory"

status="$(bw status | jq -r '.status')"

if [ "$status" = "unauthenticated" ]; then
	if [ -n "$server" ]; then
		bw config server "$server" >/dev/null
	else
		bw config server https://bitwarden.com >/dev/null
	fi
	BW_CLIENTID="$(cat "$secretsDirectory/$clientIdSecret")"
	BW_CLIENTSECRET="$(cat "$secretsDirectory/$clientSecretSecret")"
	export BW_CLIENTID BW_CLIENTSECRET
	bw login --apikey >/dev/null
fi

BW_PASSWORD="$(cat "$secretsDirectory/$masterPasswordSecret")"
export BW_PASSWORD
sessionKey="$(bw unlock --passwordenv BW_PASSWORD --raw)"
unset BW_PASSWORD

if [ "$#" -eq 0 ]; then
	printf '%s\n' "$sessionKey"
else
	BW_SESSION="$sessionKey" exec bw "$@"
fi
