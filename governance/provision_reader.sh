#!/usr/bin/env bash
set -euo pipefail
umask 077
set -a; source .env; set +a
: "$POLARIS_CLIENT_ID" "$POLARIS_CLIENT_SECRET" "$RUSTFS_ACCESS_KEY" "$RUSTFS_SECRET_KEY"
if grep -q '^POLARIS_READER_ID=' .env; then
    echo "Reader already recorded; inspect existing roles rather than recreate." >&2; exit 1
fi
TOKEN=$(curl -fsS http://127.0.0.1:8181/api/catalog/v1/oauth/tokens \
    -H "Polaris-Realm: EMAP" --user "$POLARIS_CLIENT_ID:$POLARIS_CLIENT_SECRET" \
    -d grant_type=client_credentials -d scope=PRINCIPAL_ROLE:ALL | jq -er .access_token)
api() {
    curl -fsS -X "$1" "http://127.0.0.1:8181/api/management/v1/$2" \
        -H "Authorization: Bearer $TOKEN" -H "Polaris-Realm: EMAP" \
        -H "Content-Type: application/json" -d "$3"
}
creds=$(api POST principals '{"principal":{"name":"emap_reader"}}')
api POST principal-roles '{"principalRole":{"name":"reader"}}'
api POST catalogs/emap/catalog-roles '{"catalogRole":{"name":"content_reader"}}'
api PUT principals/emap_reader/principal-roles '{"principalRole":{"name":"reader"}}'
api PUT principal-roles/reader/catalog-roles/emap '{"catalogRole":{"name":"content_reader"}}'
for privilege in CATALOG_READ_CONFIG CATALOG_READ_PROPERTIES NAMESPACE_LIST NAMESPACE_READ_PROPERTIES TABLE_LIST TABLE_READ_PROPERTIES TABLE_READ_DATA VIEW_LIST VIEW_READ_PROPERTIES; do
    api PUT catalogs/emap/catalog-roles/content_reader/grants \
        "$(jq -nc --arg p "$privilege" '{grant:{type:"catalog",privilege:$p}}')"
done
LAKEHOUSE_READER_ACCESS_KEY="EMAPREADER"
LAKEHOUSE_READER_SECRET_KEY=$(openssl rand -hex 24)
rc alias set emap-reader-admin http://127.0.0.1:9000 "$RUSTFS_ACCESS_KEY" "$RUSTFS_SECRET_KEY"
trap 'rc alias remove emap-reader-admin >/dev/null || true' EXIT
rc admin user add emap-reader-admin "$LAKEHOUSE_READER_ACCESS_KEY" "$LAKEHOUSE_READER_SECRET_KEY"
rc admin policy create emap-reader-admin emap-read-only infra/lakehouse/storage_reader_policy.json
rc admin policy attach emap-reader-admin emap-read-only --user "$LAKEHOUSE_READER_ACCESS_KEY"
printf '%s' "$creds" | python -c 'import json, sys, shlex
c=json.load(sys.stdin)["credentials"]
for k,v in [("POLARIS_READER_ID",c["clientId"]),("POLARIS_READER_SECRET",c["clientSecret"])]:
    print(k+"="+shlex.quote(v))' >> .env
printf 'LAKEHOUSE_READER_ACCESS_KEY=%s\nLAKEHOUSE_READER_SECRET_KEY=%s\n' \
    "$LAKEHOUSE_READER_ACCESS_KEY" "$LAKEHOUSE_READER_SECRET_KEY" >> .env
echo "Reader provisioned. Verify read allowed and write denied before approval."
