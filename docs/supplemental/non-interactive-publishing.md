# Lantern - Non-interactive record publishing workflow (Supplemental)

## Overview

## Bootstrapping

To set up this workflow for an application:

1. [Create](/docs/usage.md#creating-records) a set of JSON encoded record configurations as files in a directory
1. import and publish these records using the [Interactive Workflow](/docs/usage.md#interactive-publishing-workflow):
   - publish to both the testing and live sites, merging the record into `main` {1}
1. then follow the [Routine Usage](#routine-usage) instructions for future updates

{1}

- this includes records in [Outputs](#outputs-filtering) normally filtered out
- it also adds new records under any parent collections or other container resources

## Routine usage

To update records as needed:

1. generate a set of updated JSON encoded record configurations as files in a directory
1. call the [Non-Interactive Publishing](/docs/contrib.md#non-interactive-publishing-workflow) contrib module with the
   required arguments and valid [Configuration](/docs/config.md#config-options)

<!-- pyml disable md028 -->
> [!WARNING]
> Routine changes SHOULD be made against a relevant branch for each workflow, not the default branch (i.e. `main`) as
> this will cause clients to frequently rebuild local caches.

> [!NOTE]
> Typically routine changes target a subset of properties, such as revision dates, edition, extents and distribution
> options (though this is not an enforced allowed/restricted list).
<!-- pyml enable md028 -->

## Manually updating records

> [!NOTE]
> This is an advanced topic and SHOULD NOT be used frequently within an automated workflow.

To manually update a record within a branch managed via automation:

> [!WARNING]
> Check any changes will not break any automation (i.e. removing or changing an updated or relied upon property).

- [Update](/docs/usage.md#updating-records) records, ensuring to select records from the relevant workflow branch
- [Import](/docs/usage.md#importing-records) the record, ensuring to target the relevant workflow branch

This will not update the (original) record in the default branch (created during [Bootstrapping](#bootstrapping).
Depending on the nature of the change you MAY wish to manually merge the workflow branch back into the default branch.

> [!TIP]
> Automation scripts should automatically recreate the relevant workflow branch when next triggered in
> [Routine Usage](#routine-usage).

### Example

```python
from pathlib import Path

from lantern.contrib.non_interactive_publishing_workflow import Args, entrypoint

args = Args(
    env="testing",
    path=Path(__file__).parent,
    changeset_base="auto-FOO",
    changeset_title="FOO routine updates",
    changeset_message="...",
    commit_title="FOO routine update",
    commit_message="Routine update reflecting ...",
    author_name="FOO",
    author_email="magicdev@bas.ac.uk",
    use_cache=False,
)

# commits records in the folder containing this script without a records cache
entrypoint(args)
```

> [!TIP]
> `entrypoint` returns an `lantern.contrib.non_interactive_publishing_workflow.Outputs` dataclass with information
> about the workflow run, intended for logging tools. Properties include:
>
> - arguments used (except `use_cache`)
> - changeset URL
> - commit information (including commit ID and new/updated record identifiers)
> - base_url used for publishing

### Publishing script

If you are using the BAS central workstations, and have access to
[MAGIC Environment Modules 🛡️](https://gitlab.data.bas.ac.uk/MAGIC/dev-docs/-/blob/main/service-magic-env-modules.md),
you can use the `/data/magic/projects/lantern/live/tasks/pub-cat` script to publish to the live site.

For example:

```shell
#!/usr/bin/env bash
set -e -u -o pipefail

# 'Automated publishing changeset: ' will always be prefixed to `--changeset-title`
# `--webook` is optional
# `--no-cache` is optional and should only be used for small numbers of records
# Replace 'FOO' with a suitable slug or name
/data/magic/projects/lantern/prod/tasks/pub-cat \
--site "live" \
--path "/path/to/records" \
--changeset-base "auto-FOO" \
--changeset-title "FOO routine updates" \
--changeset-message "..." \
--commit-title "FOO routine update" \
--commit-message "Routine update reflecting ..." \
--author-name "FOO" \
--author-email "magicdev@bas.ac.uk" \
--webhook "https://example.com/webhook" \
--no-cache
```

## Webhook

An optional webhook URL CAN be provided, which will be called if any records are successfully committed as part of the
workflow.

> [!NOTE]
> A configured webhook will not be called if an error occurs within the workflow, or no records need publishing.

If successful, a POST request will be made to the configured URL, with a JSON payload containing:

- the GitLab commit and merge request URL
- new and/or updated record file identifiers
- statistics about the number of files created and/or updated

> [!TIP]
> See `lantern.contrib.non-interactive-publishing-workflow-schema.json` for a JSON Schema and an example payload.

### Power Automate webhook receiver

To use a Power Automate flow as a webhook receiver:

- use a HTTP Request trigger
  - who can trigger the flow: *Anyone*
  - request body JSON schema: `{"type": "object", "properties": {}}`
  - method (advanced properties): *POST*
- add a Parse JSON action (from data operations):
  - content: `triggerBody()`
  - schema: as per the schema referenced in [Webhook](#webhook)

> [!TIP]
> Using the Parse JSON action provides richer references to webhook payload properties, and validates the payload.

To construct a list of links to new and updated records with HTML formatting:

```text
if(
  empty(union(triggerBody()?['commit']?['new_identifiers'], triggerBody()?['commit']?['updated_identifiers'])),
  '',
  concat(
    '<ul><li>',
    body('Parse')?['context']?['base_url'],
    join(
      union(triggerBody()?['commit']?['new_identifiers'], triggerBody()?['commit']?['updated_identifiers']),
      concat('</li><li>', body('Parse')?['context']?['base_url'])
    ),
    '</li></ul>'
  )
)
```

> [!NOTE]
> This assumes the Parse JSON action is used named 'Parse', not 'Parse JSON' (used by Power Automate by default).

## Records cache

By default, the [BAS Catalogue](/docs/architecture.md#bas-catalogue) uses record caching on a per-branch basis. This
has a high initial cost as all records are cloned and processed. When processing small (> 20) numbers of records, the
`--no-cache` CLI or `Args.use_cache=False` property CAN be set to bypass this cache.

### Outputs filtering

Global outputs are not called because:

- the [Site Index](/docs/outputs.md#site-index-output) Output for example only includes records from the Store passed
  to it, which would be limited to records managed by the workflow, clobbering outputs that include other (all)
  expected records and giving incomplete results
- calling exporters such as the [Site Pages Exporter](/docs/outputs.md#site-resources-output) is unnecessary, given
  they are not sensitive to record changes
