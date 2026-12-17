# Change kinds

Every finding from `check` has:

- `kind`: what changed
- `severity`: how urgently to treat it
- `source_id` and `provider`
- `summary`
- optional `details`

Use this page to triage a report before changing consumers or refreshing the baseline.

## Severity quick guide

| Severity | Default with `--fail-on breaking` | Typical response |
| --- | --- | --- |
| `breaking` | fails | Migration work |
| `warning` | passes | Human review |
| `info` | passes | Awareness, often no consumer change |
| `error` | fails | Operations or retry first |

## Schema change kinds

### `field_removed`

Severity: `breaking`

A field present in the baseline is gone from the live schema.

Response:

1. Find consumers that select, join, or validate on that field.
2. Decide whether the field was renamed, replaced, or truly dropped.
3. Update consumers.
4. Refresh the baseline in the same change set.

### `field_added`

Severity: `info`

A new field appeared.

Response:

- Usually no immediate break
- Add it to consumers only if you need it
- Refresh the baseline when you are ready to accept the new contract

### `field_type_changed`

Severity: `breaking`

The same field name now has a different type.

Response:

1. Check casts, parsers, and database column types.
2. Watch for string to number or number to string flips. Those often break silently.
3. Update consumers, then refresh the baseline.

### `field_alias_changed`

Severity: `info`

The provider alias or display name changed while the field name stayed the same.

Response:

- Safe for most code paths that key on field name
- Update map legends or generated docs if they use aliases

### `field_rename_candidate`

Severity: `warning`

A removed field and an added field look like a rename. Matching uses type equality plus name or alias similarity.

Response:

1. Do not auto-rewrite.
2. Confirm with provider docs, a sample feature, or a known migration note.
3. If it is a rename, update consumers from old name to new name.
4. Refresh the baseline after the consumer change.

### `geometry_type_changed`

Severity: `breaking`

Example: polygon service became polyline or multipoint.

Response:

1. Inspect rendering, area calculations, and spatial joins.
2. Update layer symbology and validation rules.
3. Refresh the baseline after consumers are compatible.

### `spatial_reference_changed`

Severity: `breaking`

The recorded WKID or WKT changed.

Response:

1. Check reprojection assumptions in ETL and tiles.
2. Verify extent handling and on-the-fly projection settings.
3. Update consumers, then refresh the baseline.

### `deprecation_notice`

Severity: `breaking`

New deprecation or retirement language was detected in layer or item metadata. Signals include words such as deprecated, retire, sunset, replaced by, legacy, and end of support.

Response:

1. Read the captured description in the change details.
2. Find the replacement endpoint if one is named.
3. Plan the consumer cutover before the provider turns the old feed off.
4. Add the replacement as a new source early, then remove the old one after cutover.

## Inventory change kinds

### `source_new`

Severity: `info`

Config lists a source that the baseline does not yet contain.

Response:

- Run `snapshot` after reviewing the live schema
- Commit the new baseline entry with the config change

### `source_removed`

Severity: `breaking`

The baseline still has a source that current config no longer lists.

Response:

- Confirm the removal was intentional
- Remove consumer dependencies
- Refresh the baseline so the retired source disappears from future diffs

## Availability

### `source_unavailable`

Severity: `error`

The live fetch failed. This is not proof that the schema changed.

Response:

1. Retry the job.
2. Hit the URL manually.
3. Follow [troubleshooting.md](troubleshooting.md).
4. Do not refresh the baseline from a failed fetch.

## Suggested triage order

1. Clear `source_unavailable` first.
2. Handle `deprecation_notice`, `field_removed`, `field_type_changed`, geometry, and CRS changes next.
3. Review `field_rename_candidate` carefully.
4. Accept `field_added` and `field_alias_changed` when ready.

When multiple findings land on one source, fix consumers once, then take a single clean baseline snapshot.
