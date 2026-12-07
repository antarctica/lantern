# Lantern - Proto-CLI Reference (Supplemental)

## Overview

> [!IMPORTANT]
> This project does not include a formal CLI.
>
> The commands described here are [Development Tasks](/docs/dev.md#development-tasks) that resemble a CLI but are
> untested, possibly unstable scripts to workaround gaps in other projects. They may be removed or changed at any time.

### Summary

See the [Setup](/docs/usage.md#setup) section of the usage documentation before running these commands.

> [!TIP]
> Most commands will interactively prompt for missing arguments. Use the `--force` flag for non-interactive use-cases.

```yaml
# high-level publishing workflows
workflow-testing         Import records to testing site
workflow-live            Import records to live site

# single record commands
clone-record             Clone record from cache into import directory
deprecate-record         Indicate a record is deprecated without a replacement
supersede-record         Indicate a new record is the successor to another
retire-record            Indicate a record is retired and no longer available
issues-record            Set GitLab issues for a record
admin-record             View administrative metadata for a record
restrict-record          Set access permissions/constraints for a record
esri-record              Add Esri item distribution options to a record
ramadda-record           Add distribution options for a Ramadda entry to a record

# multiple records commands
select-records           Copy records from cache to import directory for editing
zap-records              Process Zap ⚡️ authored records from import directory
preview-records          Preview records as HTML items
import-records           Import records from directory
build-records            Build records as a catalogue site
check-records            Check static site and records contents
append-collections       Append records to any parent collections

# record utility commands
upgrade-records          Upgrade records
bootstrap-records        Bootstrap a new records repo

# artefact commands
check-artefacts          Check files are supported file artefact formats
deposit-artefacts        Deposit file artefacts to SharePoint Online as record distribution options

# search commands
reindex-search           Recreate catalogue search index
configure-search         Update catalogue search index settings

# other commands
esri-item                Apply record details to an AGOL item
esri-thumbnail           Log details about an AGOL item thumbnail for debugging
site-invalidate          Invalidate cached content in live site
upload-thumbnail         Upload an image to the BAS CDN as an item overview thumbnail
invalidate-thumbnails    Invalidate cached item thumbnails for an item in the BAS CDN

# utility commands
version                  Show app version
config-check             Check app config
keys-check               Check admin meta keys
```

## Publishing workflow commands

> [!NOTE]
> These commands do not support any options or arguments, and only run interactively.
>
> See the [Usage](/docs/usage.md#publishing-workflows) documentation for information on how they work.

### `workflow-testing`

Import records to the testing site.

```shell
% workflow-testing
```

Calls and coordinates other tasks to:

1. process any records authored in the Zap ⚡️editor (via the [`zap-records`](#zap-records) command)
1. prompt for the issue URL to use as a changeset identifier and branch name
1. commit new and/or updated records (via the [`import-records`](#import-records) command) to the changeset branch
1. if needed, create a merge request for the changeset branch, adding the record author as a reviewer
1. export committed records to the testing site (via the [`build-records`](#build-records) command)
1. check committed records in the testing site (via the [`check-records`](#check-records) command)
1. optionally, post a comment listing the records changed, preview URLs and links in the changeset merge request
1. if needed and optionally, post a comment on the changeset issue with a link to the merge request
1. save check results as a timestamped JSON file in `./workflow_results/testing/`

### `workflow-live`

Import records to the live site.

```shell
% workflow-live
```

Calls and coordinates other tasks to:

1. prompt for an existing changeset (merge request) to complete
   1. the workflow will check the merge request has been approved and is not a draft
1. merge the changeset branch into main
1. export and invalidate all changeset records to the live site (via the [`build-records`](#build-records) command)
1. check changeset records in the live site (via the (via the [`check-records`](#check-records) command)
1. optionally, post a comment listing the item and alias URLs for published records in the changeset issue
1. save check results as a timestamped JSON file in `./workflow_results/live/`

## Single record commands

### `clone-record`

Clone record from cache into import directory.

```shell
% task clone-record --help
```

Examples:

```shell
# set source reference, with interactive conformation of other defaults
% task clone-record --source https://data.bas.ac.uk/items/a16dd760-6d99-4fba-825a-99b7409efb94/
# set destination path, branch and source/target record reference/identifier, without interaction
% task clone-record --force --path ./x --branch main --source ff622870-a0ce-418a-a9a4-5803e57bc83c --target 9dacc12b-3cdb-4e08-972f-fdf8e51896e3
```

These fields are updated when cloning a record:

- `file_identifier`
- `identification.identifier[namespace='lantern.data.bas.ac.uk']` (data catalogue identifier)
- `identification.supplemental_information[admin_metadata[id]]` (admin metadata ID to match the new `file_identifier`)

> [!NOTE]
> Other fields (such as citation, aliases, edition, title, admin gitlab issues, permissions, etc.) are not changed and
> may need updating.

### `deprecate-record`

Indicate a new record is deprecated but still available for use.

```shell
% task deprecate-record --help
```

> [!TIP]
> See the [`supersede-record`](#supersede-record) command if the record has a replacement/successor.
>
> See the [`retire-record`](#retire-record) command if the record should no longer be used.

These fields are updated in the record:

- `identification.dates.deprecated` (set to the current date)
- `identification.maintenance.progress` (set as deprecated)
- `identification.abstract` (warning that record is deprecated)

Examples:

```shell
# set record without interaction
% task supersede-record --force --record ./import/9552b570-e633-4e6e-ac7a-47bd9cf66a01.json
```

### `supersede-record`

Indicate a new record is the successor to another, keeping or replacing references to the predecessor.

```shell
% task supersede-record --help
```

These fields are updated in the predecessor record:

- `identification.aggregations[assocation='largerWorkCitation',initiative='collection']` (removed if replace=true)
- `identification.abstract` (superseded note with link to successor appended)
- `identification.dates.superseded` (set to the current date)
- `identification.maintenance.progress` (set as superseded)

These fields are updated in the successor record:

- `identification.aggregations[assocation='revisionOf']` (pointing to predecessor)
- `identification.aggregations[assocation='largerWorkCitation',initiative='collection']` (any from predecessor)

These fields are updated in any collection records the predecessor contained:

- `identification.aggregations[assocation='isComposedOf',initiative='collection']`
  - (identifier updated to successor if replace=true, or cloned and prepended)

> [!NOTE]
> If working with a [`zap-records`](#zap-records) processed record, this command will separately update collections to
> correct back-references to the successor record. Other collection changes (e.g. extent updates) will need reapplying.

Examples:

```shell
# set current and successor records, without interaction
% task supersede-record --force --current 76c35d79-3611-4a12-adbc-8a1ce45200df --successor ./import/88d2ff3f-b159-42a4-826d-183c5c5dde70.json
```

### `retire-record`

Indicate a new record is retired and unavailable for use.

```shell
% task retire-record --help
```

> [!TIP]
> See the [`deprecate-record`](#supersede-record) command if the record is still available for use.

These fields are updated in the record:

- `identification.dates.unavailable` (set to the current date)
- `identification.maintenance.progress` (set as retired)
- `identification.abstract` (caution that record is retired)
- `identification.distribution` (any options removed)

> [!NOTE]
> Distribution options are only removed from the record, not underlying data access systems or other external resources.

Examples:

```shell
# set record without interaction and a custom message
% task retire-record --force --record ./import/542c4a8a-acb9-4139-8c44-87263a86709a.json --message 'See ... for an alternative.'
```

### `issues-record`

Set GitLab issues for a record.

```shell
% task issues-record --help
```

Examples:

```shell
# set record config and multiple gitlab issues, without interaction
% task issues-record --force --record ./import/8191d953-ebec-443d-aa95-6b07b5a63ab4.json --issue https://example.com/1 --issue https://example.com/1
```

### `admin-record`

View administrative metadata for a record config file.

```shell
% task admin-record --help
```

> [!TIP]
> See the [`select-records`](#select-records) command to get record configs for existing records.

Examples:

```shell
# set record config, without interaction
% task admin-record --force --record import/ed1fe01c-951f-4979-8339-00748d6bfb0b.json
```

### `restrict-record`

Set access permissions, and optionally access constraints, for a record.

```shell
% task restrict-record --help
```

<!-- pyml disable md028 -->
> [!TIP]
> This command has a large number of arguments. It is recommended to run this command interactively and record/re-run
> the generated command if needed.

> [!NOTE]
> Resource access permissions are limited to one well-known preset from the MAGIC Access Permissions Framework.
>
> Metadata access permissions are locked to the Open Access well-known preset as restricted metadata is not supported.

> [!NOTE]
> Setting multiple access constraints is not supported by this task. Where this is needed manually configure a record's
> permissions using the underlying
> [`framework_presets_to_permissions()`](/docs/libraries.md#administration-access-permissions) method.

> [!WARNING]
> Where the `--force` and `--constraints` flags are both set, a single existing constraint will be overwritten.
<!-- pyml enable md028 -->

Examples:

```shell
# set record config and metadata/resource permissions presets, without interaction
% task restrict-record --force --record ./import/2ba1206e-31fa-4e9b-ab01-ea6fe7ce3550.json --metadata-preset OPEN_ACCESS --resource-preset BAS_STAFF
# set resource permissions and update discovery access constraints to match, without interaction
% task restrict-record --force --set-constraints --record ./import/c7f56e4d-d5fd-430e-88b3-c4a778fd22a9.json --resource-preset MAGIC-TEAM --resource-comment '...'
```

### `esri-record`

Add Esri ArcGIS Online item to a record as a distribution option.

```shell
% task esri-record --help
```

> [!TIP]
> See the [`esri-item`](#esri-item) command to do the opposite (update an AGOL item to based on a catalogue record).

Examples:

```shell
# set source ArcGIS item and target record config, without interaction
% task esri-record --force --record ./import/af4acf4d-af76-46f8-bc6a-928cf72fa9ae.json --item 27a7eda22cf249748502ddfc3d31d6bf
% task esri-record --force --record ./import/07a2f1fc-d2a1-4397-96d4-6d0792467ca7.json --item https://maps.arcgis.com/home/item.html?id=4aad456e13d24c27a11fb05426332823#overview'
```

### `ramadda-record`

Add files in a Ramadda entry to a record as a distribution option.

```shell
% task ramadda-record --help
```

Examples:

```shell
# set source record config and target item, without interaction
% task ramadda-record --force --record ./import/c6e4ecd1-e023-435c-a437-9b3687b46b3e.json --entry https://ramadda.data.bas.ac.uk/repository/entry/show?entryid=c6e4ecd1-e023-435c-a437-9b3687b46b3e
```

## Multiple records commands

### `select-records`

Copy records from cache to import directory for editing.

```shell
% task select-records --help
````

### `zap-records`

Process Zap ⚡️ authored records from import directory.

```shell
% task zap-records --help
```

At a high level, this command:

- updates collections referenced in records, to create back-references and update the bounding extent of collections
- updates the metadata datestamp in any updated records, as well as the edition in any revised collection records
- upgrades records to the [MAGIC Discovery profile](https://metadata-standards.data.bas.ac.uk/profiles/magic-discovery/v2/)
  v2 if needed
- sets resource permissions within [Administration Metadata](/docs/libraries.md#record-administration-metadata) based
  on any resource access constraints in the record (not metadata access constraints, which are always ignored)
- moves any GitLab issue identifiers to administration metadata
- saves revised records to the import directory and remove original records, ready for import

<!-- pyml disable md028 -->
> [!CAUTION]
> Creating administrative metadata from access constraints is not safe where the origin of a record is not trusted.

> [!TIP]
> See also the [Restrict Record](#restrict-record) command to set administrative resource permissions once processed.
<!-- pyml enable md028 -->

### `preview-records`

Preview records as HTML items.

```shell
% task preview-records --help
```

> [!NOTE]
>
> - XML and JSON versions of items and related items are not available in previews.
> - links to a generic 'x' item will be used as a placeholder for other items.

Examples:

```shell
# set a specific record config to preview, without interaction
% task preview-records --force --path import/ed1fe01c-951f-4979-8339-00748d6bfb0b.json
```

### `import-records`

Import records from a directory.

```shell
% task import-records --help
```

> [!NOTE]
>
> - records cannot be commited directly to the default branch.
> - the commit author name and email will default to `user.name` and `user.email` from Git config if available
> - successfully imported record files are removed from the import directory as potentially outdated revisions

Examples:

```shell
# set non-default branch (with interactive conformation or prompts for other values)
% task import-records --branch not-main
# set non-default import dir & branch, and commit identifier, without interactive conformation
% task import-records --force --path ./x --branch not-main --title "..." --message "..." --author-name "Connie Watson" --author-email "conwat@bas.ac.uk"
```

### `build-records`

Build records as a catalogue site.

```shell
% task builds-records --help
```

Examples:

```shell
# set branch, export target and record identifiers (site environment doesn't apply when target is 'local')
% task build-records --target local --branch main 2f8816ad-6cf8-421f-a4ee-d766bfb36b80
# prompt for branch, export site environment and select all record identifiers
% task build-records --env testing 61ab0a3e-ea8d-49fe-bce6-6bfd994f8ac4
```

### `check-records`

Check static site and records contents.

```shell
% task check-records --help
```

### `upgrade-records`

Upgrade records.

```shell
% task upgrade-records --help
```

### `append-collections`

Appends records to collections they are stated members of and update collection bounding temporal and geographic extents.

```shell
% task append-collections --help
```

### `bootstrap-records`

Bootstrap a records repo.

```shell
% task bootstrap-records --help
```

## Artefact commands

### `check-artefacts`

Check files are [Supported](/docs/libraries.md#supported-file-formats) file artefact formats.

Intended for troubleshooting unsupported files when [Depositing Artefacts](#deposit-artefacts).

```shell
% task check-artefacts
```

Examples:

```shell
# set non-default artefacts directory without interaction
% task check-artefacts --force --artefacts-path ./path/to/files
```

### `deposit-artefacts`

Deposit [Supported](/docs/libraries.md#supported-file-formats) file artefacts for a resource to SharePoint Online.

```shell
% task artefacts-deposit
```

Selected files will be deposited as file artefacts within the
[MAGIC Resource Distribution](/docs/libraries.md#magic-distribution) SharePoint Online site.

Where the `--force` flag is not used, deposited artefacts can be added as new distribution options within the selected
record config, or overwrite properties of an existing option. With `--force`,  new options are always created.

Original files for successfully deposited artefacts CAN optionally be deleted after upload.

Examples:

```shell
# set record config without interaction
% task deposit-artefacts --force --record ./import/1cc0ed92-06d3-4c4f-ae06-efcadce7c6e5.json
```

> [!TIP]
> See the [`check-artefacts`](#check-artefacts) command to list supported files within the artefacts directory.

## Search commands

### `reindex-search`

Refresh the contents of the Algolia search index.

> [!NOTE]
> This index is normally maintained automatically whenever records are [Imported](#import-records)
> (directly or via [Publishing Workflows](#publishing-workflow-commands)).

```shell
% task reindex-search --help
```

> [!NOTE]
> The search index is always populated with all records from the default branch.
>
> This command does not wait for changes to be applied (due to being a batch operation). The index may therefore be
> temporarily inconsistent.

Examples:

```shell
# reindex the search index
% task reindex-search
```

### `configure-search`

Update the Algolia search index based on the `resources/configs/search.toml` config file, which reflects the index's
target configuration.

```shell
% task configure-search --help
```

> [!TIP]
> This command waits for Algolia to confirm changes have been applied to the index.

Examples:

```shell
# update the search index settings
% task configure-search
```

## Other commands

### `esri-item`

Apply record details to an Esri ArcGIS Online item.

```shell
% task esri-item --help
```

These ArcGIS item properties are updated:

- title
- snippet
- thumbnail
- description
- terms of use
- acknowledgements
- sharing (except where group sharing is already in use)
- minimal metadata (for file identifier only)

<!-- pyml disable md028 -->
> [!CAUTION]
> This task will prompt to update the target item's sharing level if the resource access permissions set in the source
> record's administration metadata differ, unless group sharing is used.

> [!NOTE]
> The source record will always be selected from the default branch.
<!-- pyml enable md028 -->

Examples:

```shell
# set source record config and target item, without interaction
% task esri-item --force --source f89be0bb-28d4-4148-afad-4460459d0efd --target 9942249081204e619531cbe144ffcf6e
```

> [!TIP]
> See the [`esri-record`](#esri-record) command to do the opposite (add an AGOL item to a catalogue record).

### `esri-thumbnail`

Get details of the current thumbnail for an Esri ArcGIS Online item.

```shell
% task esri-thumbnail --help
```

Examples:

```shell
# get the thumbnail file name (within internal structure) and URL to thumbnail including calculated checksum
% task esri-thumbnail --force --item 1ac1a0965395451aa86e21419f9fe5d6
```

### `site-invalidate`

Invalidate cached content in live site.

```shell
% task site-invalidate --help
```

Creates a CloudFront invalidation for specified S3 keys.

> [!TIP]
> See the [CloudFront](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/invalidation-specifying-objects.html)
> documentation for more information about cache invalidation keys.

Examples:

```shell
# invalidate all cached content
% task site-invalidate --key '/*'
# invalidate all record outputs
% task site-invalidate --key '/items/*'  --key '/records/*'
```

### `upload-thumbnail`

Process and upload an image to the BAS CDN and add as a graphic overview in a record.

> [!NOTE]
> Item thumbnails are hosted in the BAS CDN (`cdn.web.bas.ac.uk`), which is not managed by this project.

```shell
% task upload-thumbnail --help
```

> [!WARNING]
> This command replaces all graphic overviews in the selected record (and so only supports one overview per record).

This command is limited to 'overview' graphic overviews in JPEG format (original files MAY be a JPEG or PNG). Original
images are not modified.

Examples:

```shell
# set record config and source image without interaction
% task upload-thumbnail --force --record ./import/94dc85d9-dc8f-4ccd-b9ad-9de9ac74faaf.json --image ./artefacts/image.png
# further downsample source image (200px square rather than 800px) for sensitive resources
% upload-thumbnail --downsample
```

### `invalidate-thumbnails`

Invalidate all graphic overviews for an item in the BAS CDN.

> [!NOTE]
> Item thumbnails are hosted in the BAS CDN (`cdn.web.bas.ac.uk`), which is a separate CloudFront distribution to the
> live catalogue site.

```shell
% task invalidate-thumbnails --help
```

> [!TIP]
> This command doesn't accept a `--force` argument for some reason.

Examples:

```shell
# invalidate thumbnails for a specific item
% task invalidate-thumbnails --item 54b8c8d4-aef0-48d0-b4a2-97d02a8b6c0a --distribution E1Q02Y3X4Y5Z6Z
```

## Utility commands

### `version`

Print application version.

```shell
% task version
```

### `config-check`

Check and show app config.

```shell
% task config-check
```

### `keys-check`

Check admin metadata signing and encryption keys.

```shell
% task keys-check
```

> [!TIP]
> This command returns no output if keys are valid.
