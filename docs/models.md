# Lantern - Data Model

## Overview

![Entities Overview](/docs/img/entities-resources.png)

## Records

### Catalogue records

> [!NOTE]
> Unless stated otherwise, references to 'Records' generically elsewhere in this documentation SHOULD be read as
> references to [Record Revisions](#record-revisions).

`lantern.models.record.Record`

Catalogue Records represent [Records](#records) within the Data Catalogue specifically.

Implemented as a BAS Metadata Library [`Record`](/docs/libraries.md#records) subclass to enforce the Catalogue's
[Record Requirements](#record-requirements), including mandatory file identifier and hierarchy level properties.

### Record revisions

> [!NOTE]
> Unless stated otherwise, references to 'Records' elsewhere in this documentation refer to this concept of a record.

`lantern.models.record.revision.RecordRevision`

Record Revisions represent [Records](#records) at a particular state indicated by a revision identifier.

Revision identifiers are a local addition and not part of the ISO 19115 information model. Identifiers SHOULD come from
a version Control system (VCS) such as Git. Identifiers MUST be unique within the history of each Record.

Implemented as a (Catalogue) [`Record`](#catalogue-records) subclass with an additional `file_revision` property.

### Record requirements

In addition to [Record Validation](/docs/libraries.md#record-validation) against the BAS ISO 19115 JSON schema and any
profiles, the Data Catalogue requires all records:

- MUST use a UUID value for the `file_identifier`:
  - to ensure resources can be distinguished without relying on a value such as title that may change or not be unique
  - to ensure resource identifiers and aliases are distinct and can't be ambiguous
- MUST include an `identification.identifier`, as per {1}:
  - to determine if a record is part of the Catalogue
- MUST NOT use the `database.bas.ac.uk` namespace in any `identification.identifier` elements:
  - as this value is ambiguous across systems, use a more specific value (e.g. `foo.data.bas.ac.uk`)
- MUST include an `identification.identifier.contacts.*.contact` with at least the 'pointOfContact' role:
  - for use with the item contact tab
- MUST use unique identifiers for extents
- MUST structure any [Aliases](#item-aliases) as below if included:
  - MUST use values in the form: `{prefix}/{value}`
  - MUST use an allowed prefix for each hierarchy level, as per {2}
  - MUST NOT use UUIDs in values (to avoid conflicts with `file_identifier` values)
  - MUST set the `href` property to `https://lantern.data.bas.ac.uk/{alias}`
    (e.g. `https://lantern.data.bas.ac.uk/collections/foo`)
  - MUST use the namespace: `alias.lantern.data.bas.ac.uk`

These requirements are enforced by the `validate()` method in the [Catalogue Record](#catalogue-records) class.

<!-- pyml disable md028 -->
> [!NOTE]
> Whilst not required, records without
> [Administration Metadata](/docs/libraries.md#record-administration-metadata) will be interpreted as
> [Restricted Items](#item-access-levels).

> [!CAUTION]
> The catalogue does not enforce metadata access constraints if set.
<!-- pyml enable md028 -->

{1}

- identifier: `{file_identifier}`
- href: `https://lantern.data.bas.ac.uk/items/{file_identifier}`
- namespace: `lantern.data.bas.ac.uk`

{2}

| Hierarchy level           | Allowed Prefixes |
|---------------------------|------------------|
| `collection`              | `collections`    |
| `dataset`                 | `datasets`       |
| `initiative`              | `projects`       |
| `product`                 | `products`       |
| `mapProduct` (local)      | `maps`           |
| `paperMapProduct` (local) | `maps`           |
| `webMapProduct` (local)   | `maps`           |

## Items

Items are wrappers around Records to provide convenience properties and methods to access an underlying Record's
configuration for use in a specific context.

> [!NOTE]
> Items do not follow a formal specification and are not interoperable outside of this project.

### Item core

`lantern.models.item.base.ItemCore`

Provides minimal Record and [Administration Metadata](#item-administration-metadata) handling properties and methods
for use across all Item subclasses.

For example:

- `Item.record` returns the underlying Record instance for the item
- `Item.admin_metadata` returns parsed Administrative Metadata if defined and signing/encryption keys are provided
- `Item.resource_access` returns a local access type enumeration value by parsing any resource permissions set in
  optional Administrative Metadata

### Item base

`lantern.models.item.base.ItemBase`

A base item contains common properties and methods across all item subclasses.

For example:

- `Item.citation_html` returns an HTML formatted version of `identification.other_citation_details`, if set
- `Item.kv` returns a dict of key-values if `identification.supplemental_information` is a suitable JSON encoded object

### Item summary

`lantern.models.item.base.ItemSummaryBase`

A base summary item contains common properties and methods across all item summary subclasses.

For example:

- `Item.restricted` returns boolean evaluation of Administrative Metadata resource permissions
- `Item.date` returns a single representative date for the item

### Item super-types

`lantern.models.item.catalogue.enums.ItemSuperType`

Item types (set by their underlying Record's `hierarchy_level` property) can be sorted into two broad 'super-types':

- *containers*: for types such as collections and projects that group and organise records
- *resources*: for types such as datasets and products that represent actual data holdings

This higher level grouping is useful to simplify and generalise logic in catalogue item tabs and other elements. For
example, whether to enable the licence tab.

Implemented as an enumeration available as the `Item._super_type` private property (for use in Item elements and tabs).

### Item aliases

Items are canonically identified by their Record's UUIDv4 `file_identifier` property, including in URLs for item pages.
These values are intentionally non-meaningful, and due to their length and randomness, not memorable. Whilst useful for
ensuring uniqueness, they are not useful when referring to items, or providing self-describing URLs.

Item aliases provide a way to create additional URLs for an item with more useful values, such as a slugified title or
existing codes or shorthand.

Aliases are defined as Record identifiers using the `alias.lantern.data.bas.ac.uk` namespace. Values are prefixed by a
pluralised term related to the Record hierarchy level (e.g. `collections/foo` for a collection record). See the
[Record requirements](#record-requirements) section for allowed prefixes and other requirements.

> [!CAUTION]
> The catalogue does not enforce aliases to be unique across records, and the behaviour of conflicting aliases is left
> undefined. Any implicit behaviour MUST NOT be relied upon.

### Item key value data

The `ItemBase` class includes a `kv` property returning a dictionary of parsed
[Key Value](/docs/libraries.md#record-key-value-data), or an empty dict if no KV value is defined or is malformed.

### Item administration metadata

The `ItemBase` class includes an optional `admin_metadata` property returning:

- parsed [Administration Metadata](/docs/libraries.md#record-administration-metadata)
- `None` if no admin metadata is defined, or cannot be decrypted and verified

Administration metadata properties are available as `admin_` prefixed Item properties with optional return values.

JSON Web Keys (JWKs) for decrypting JWEs and verifying the signature of JWTs should be configured using the
`ADMIN_METADATA_ENCRYPTION_KEY_PRIVATE` and `ADMIN_METADATA_SIGNING_KEY_PUBLIC`
[Config Options](/docs/config.md#config-options) respectively.

> [!TIP]
> These keys can be accessed from [Export Metadata](#export-metadata) if created from a `Config` class instance.

### Item access levels

`lantern.models.item.base.enums.AccessLevel`

Access levels for each item are available via:

- `Item.admin_metadata_access` Item property (for who can view a description of the item)
- `Item.admin_resource_access` Item property (for who can access the item itself, if applicable)

Both properties return a set of one or more enumeration members, determined by permissions from
[Administration Metadata](#item-administration-metadata), themselves
[Mapped](/docs/libraries.md#administration-access-permissions) from supported permission presets from the MAGIC Access
Permissions Framework (v1), or `AccessLevel.NONE` if undefined.

<!-- pyml disable md028 -->
> [!CAUTION]
> The catalogue does not enforce metadata access permissions. They will always evaluate to open access (unrestricted).

> [!WARNING]
> External data access systems are responsible for enforcing any resource permissions that may apply. The catalogue
> only indicates whether restrictions may apply at an informative level.

> [!NOTE]
> The catalogue does not consider access constraints set in `metadata.costraints` or `identification.constraints`, as
> they cannot be verified as trustworthy.

> [!NOTE]
> Access constraints SHOULD still be set for visibility to end users and for interoperability with other systems.
<!-- pyml enable md028 -->

[Catalogue Items](#catalogue-items) simplify `admin_resource_access` access levels to a binary `restricted` property,
returning and defaulting to true unless `Item.admin_access_level == set(AccessLevel.OPEN_ACCESS)`.

Where restricted, [Item Templates](/docs/site.md#templates) display additional context in the data tab (if applicable)
and item summaries within collections and search results.

## Catalogue items

`lantern.models.item.catalogue.ItemCatalogue`.

Catalogue Items are tightly coupled to the Data Catalogue and its user interface. Features include:

- properties organised under classes for each UI tab (including logic to determine whether a tab should be shown)
- local enums mapping Record properties to UI values for improved readability
- a `render()` method to output an HTML page for each item
- classes (`lantern.models.item.catalogue.distributions`) for processing distribution options for the catalogue UI
- an item summary implementation (`lantern.models.item.catalogue.elements.ItemSummaryCatalogue`)

### Catalogue item limitations

Supported properties (references not normative or exhaustive):

- `file_identifier`
- `file_revision`
- `hierarchy_level`
- `metadata.date_stamp`
- `metadata.metadata_standard.name`
- `metadata.metadata_standard.version`
- `metadata.constraints[type='usage', restriction_code='licence']` (only where a `href` is included)
- `reference_system_info`
- `identification.citation.title`
- `identification.citation.dates`
- `identification.citation.edition`
- `identification.citation.contacts` ('author' and single 'point of contact' roles only, excludes `contact.position`)
- `identification.citation.series`
- `identification.citation.identifiers[namespace='doi']`
- `identification.citation.identifiers[namespace='isbn']`
- `identification.citation.identifiers[namespace='alias.lantern.data.bas.ac.uk']`
- `identification.abstract`
- `identification.aggregations` (only as below)
  - 'part of' (items in collections)
  - item and collection cross-references
  - supersedes (not 'superseded by')
  - 'one side of' (physical maps only)
  - 'opposite side of' (physical maps only)
- `identification.constraints[type='usage', restriction_code='licence']`
- `identification.maintenance`
- `identification.extent` (single bounding temporal and geographic bounding box extent only)
- `identification.other_citation_details`
- `identification.graphic_overviews` ('overview' image only)
- `identification.spatial_resolution`
- `identification.supplemental_information` ('physical_size_*' and 'admin_meta' KV's only)
- `data_quality.lineage.statement`
- `data_quality.domain_consistency`
- `distribution.distributor.format` (`format` and `href` only)
- `distribution.distributor.transfer_option` (except `online_resource.protocol`)
- [Administration Metadata](#item-administration-metadata) (in trusted contexts only)

Unsupported properties (references not normative or exhaustive):

- `identification.purpose` (except as used in ItemSummaries)
- `identification.citation.identifiers` (except `'doi'`, `'isbn'`, `'lantern.alias.data.bas.ac.uk'` namespaces)

Intentionally omitted properties (references not normative or exhaustive):

- `*.character_set` (not useful to end-users, present in underlying record)
- `*.language` (not useful to end-users, present in underlying record)
- `*.online_resource.protocol` (not useful to end-users, present in underlying record)
- `*.constraints[type='access']` (not trustworthy, see [Item Access](#item-access-levels))
- `distribution.distributor` (not useful to end-users)

### Catalogue item supported distribution options

`lantern.models.item.catalogue.distributions`

> [!TIP]
> See also the `lantern.models.item.catalogue.enums.DistributionType` enum for a concise summary.

Supported distribution option formats:

- services:
  - ArcGIS Feature Layer/Service
  - ArcGIS OGC API Features Layer/Service
  - ArcGIS (Raster) Tile Layer/Service
  - ArcGIS Vector Tile Layer/Service
  - ArcGIS Scene Layer/Service
  - ArcGIS Web Map
- file types:
  - CSV
  - Garmin FPL (aviation GPS data)
  - OGC GeoPackage (including when zipped for compression)
  - GPX
  - JPEG
  - GeoJSON (non-geo JSON files are not supported)
  - Mapbox Vector Tiles
  - PDF (with optional geo-referencing)
  - PNG
  - Esri Shapefile (specifically where zipped with other related files)
  - OGC GeoTIFF (non-geo TIFF images are not supported)
- other special cases:
  - BAS published maps purchasing options
  - BAS SAN references

> [!NOTE]
> These formats are intended to align with those supported by the
> [MAGIC Resource Distribution](/docs/libraries.md#supported-file-formats) service.

### Catalogue item live updates

Where the record includes a resource update frequency of 'continuous' {1}, Catalogue Items will include a 'live updates'
indicator in the item page and item summaries (including search results).

This is intended for items that updated in (near) real-time, such as asset position information.

{1} `identification.maintenance.maintenance_frequency=MaintenanceFrequencyCode.CONTINUAL`

## Special catalogue items

To support more complex use-cases, `ItemCatalogue` subclasses MAY be used to implement special handling for items.

Special catalogue items classes MUST implement a public `matches` class method returning a boolean indicating whether
the special class applies to a given Record.

Suitable logic needs to be implemented where Records are processed into items to call these `matches` methods to
determine which Catalogue Item class or subclass to use.

### Physical map items

`lantern.models.item.catalogue.special.physical_map.ItemCataloguePhysicalMap`.

Physical maps are represented by a trio of Records, one per side plus a third Record for the overall map itself.
Aggregations are used to associate the records together with the local 'physicalReverseOf' aggregation association {1}
and local 'paperMap' aggregation initiative {2}.

Records for each side are typical Catalogue Items. The overall Record is special Physical Map subclass, which is used
automatically when a Record:

- uses the local 'paperMapProduct' hierarchy level {3}
- includes at least one aggregation for a map side ('isComposedOf' association, 'paperMap' initiative)

This subclass overloads some properties in Catalogue Item tabs to show a common, aggregated, value, or separate values
per side:

- if the values in each side are the same, they are ignored and the value from the overall Record is shown
- if different, values for each side are shown - the value from the overall Record is ignored

{1} `lantern.lib.metadata_library.models.record.enums.AggregationAssociationCode.PHYSICAL_REVERSE_OF`

{2} `lantern.lib.metadata_library.models.record.enums.AggregationInitiativeCode.PAPER_MAP`

{3} `lantern.lib.metadata_library.models.record.enums.HierarchyLevelCode.PAPER_MAP_PRODUCT`

## Algolia search items

`lantern.models.item.algolia.item.ItemAlgolia`

Algolia items represent [Items](#items) as objects within an Algolia search index, for use in
[Site Search](/docs/site.md#search).

Consists of limited properties needed to query, refine (via filters/facets) and render Item summaries as search results.

| Record/Item Property                                 | Algolia Property | Algolia Type   | Comment                  |
|------------------------------------------------------|------------------|----------------|--------------------------|
| `item.resource_id`                                   | `objectID`       | String         | -                        |
| `item.resource_revision`                             | `objectRevID`    | String         | -                        |
| `record.metadata.date_stamp`                         | `objectRevDate`  | Integer        | As timestamp             |
| `item.resource_type.name`                            | `objectType`     | String         | As enum name             |
| `summary.resource_type_icon`                         | `objectTypeIcon` | String         | -                        |
| `summary.date`                                       | `objectDate`     | Integer / None | As timestamp             |
| -                                                    | `objectRecData`  | String         | *See note*               |
| `summary.resource_type_label`                        | `type`           | String         | -                        |
| `item.title_plain`                                   | `name`           | String         | Without formatting       |
| `item.title_html`                                    | `nameHtml`       | String         | As HTML formatted string |
| `item.summary_html`                                  | `summaryHtml`    | String / None  | As HTML formatted string |
| `summary.restricted`                                 | `restricted`     | Boolean        | -                        |
| `summary.date`                                       | `date`           | String / None  | As pre-formatted string  |
| `summary.edition`                                    | `edition`        | String / None  | As pre-formatted string  |
| `summary.graphic_href`                               | `imageUrl`       | String / None  | -                        |
| `summary.children`                                   | `childrenCount`  | String / None  | As pre-formatted string  |
| `record.identification.maintenance.update_frequency` | `liveUpdate`     | Boolean        | As pre-formatted string |

`_objectRecData` is a JSON encoded tuple/list of properties needed to reconstruct a valid minimal record from an object:

- organisation or individual name and email address for the metadata and resource point of contact
- creation date (as an ISO 8601 string)

## BAS public website search items

`lantern.models.item.public_website.ItemWebsiteSearch`

BAS public website search items represent [Items](#items) within the search index of the
[BAS Public Website](https://www.bas.ac.uk) for use with the
[BAS Public Website Search](/docs/outputs.md#bas-public-website-search-output) Output.

Consists of limited properties needed to render a search result for an Item. Includes logic to:

- select the most relevant date for the item (revision > publication > creation)
- select the most suitable description for the item (purpose > abstract)
- determining whether an item should be marked as removed/deleted (based on resource maintenance information)

## Artefacts

Artefacts represent a description of the contents of a resource, such as a file or service endpoint using a particular
format or protocol. Artefacts are implemented in Python through the
[MAGIC Resource Distribution](/docs/libraries.md#artefacts) library.

## ArcGIS items

`lantern.models.item.arcgis.ItemArcGIS`

ArcGIS items represent [Items](#items) as ArcGIS content.

> [!NOTE]
> ArcGIS items are considered to be [Artefacts](#artefacts) from the perspective of this project, referenced in
> [Records](#records) as distribution options. Typically, they are
> [Service Artefacts](/docs/libraries.md#service-artefacts) but ArcGIS
> CAN also represent [File Artefacts](/docs/libraries.md#file-artefacts).

Features include:

- reflecting Item properties, such as summary, description, access permissions and licence constraints, etc. in ArcGIS
  content items consistently
- establishing a one-to-many relationship between an Item and ArcGIS content items via ArcGIS item
  [Metadata](#arcgis-items-metadata)

Templates, stored in `src/lantern/resources/templates/_arcgis`, are used to:

- combine the record abstract, lineage and link to the catalogue item as the ArcGIS item description
- format supported licences to look consistent with [Catalogue Items](#catalogue-items)

ArcGIS items require a [Record](#records) and an ArcGIS content item, represented by the
`lantern.lib.arcgis.gis.dataclasses.Item` [Vendored Class](/docs/libraries.md#arcgis-vendored-classes), to set ArcGIS
specific properties, such the ArcGIS content `type`, needed to represent Items as valid ArcGIS content items
(via an `.item()` property).

### ArcGIS items sharing levels

The sharing level of an ArcGIS item is set based on the [Item Access Level](#item-access-levels).

> [!WARNING]
> This logic does not take account of group based sharing options. Use with caution if this applies to an item.

### ArcGIS items metadata

[ArcGIS Item Metadata](https://developers.arcgis.com/rest/users-groups-and-items/metadata-reference/#add-or-update-metadata)
can store full metadata instances using a range of information models, including ISO 19115 (via the ISO 19139 encoding).

The ArcGIS Item class uses this feature to associate a catalogue resource with ArcGIS resources. This is implemented by
storing the ISO file identifier, using the Esri vendor specific information model, as a one-way, one-to-many,
child-parent relationship.

> [!NOTE]
> Whilst uni-directional, the inverse of this relationship (from parent to children, between catalogue resources to
> ArcGIS resources) is effectively represented by ArcGIS layer distribution options within catalogue resources, which
> link to the respective ArcGIS content items.

### ArcGIS items thumbnails

ArcGIS items can optionally include a thumbnail image (a Esri generic default is used if not set). This property is
mapped to a `identification.graphic_overviews` with an identifier of `overview-agol` (other values are ignored).

TODO: for carousel, ignore `overview-agol` unless it's the only value.

#### ArcGIS items thumbnails syncing

To ensure accurate change detection when applying a record to an ArcGIS item, the `href` property of this
graphic overview MUST include a `sha1Agol` query parameter, set after an initial application and known accurate state.

> [!NOTE]
> Capturing the `sha1Agol` value is a manual action (by downloading the thumbnail image from the ArcGIS item page and
> hashing it). Captured values should then be appended to the relevant graphic overview in the source record.

See the [ArcGIS Thumbnails](/docs/libraries.md#arcgis-thumbnails) Libraries documentation for more information on how
thumbnail values are compared.

> [!TIP]
> As a best practice, graphic overviews SHOULD also include a `sha1` query parameter (in addition to `sha1Agol`) for
> the original, non-Arc processed, image.

### ArcGIS items limitations

> [!WARNING]
> This section is Work in Progress (WIP) and may not be complete/accurate.

- ArcGIS items are limited to the properties used in ArcGIS item pages, and that map to the ArcGIS content item
  information model (i.e. maintenance and progress information is not included as they cannot be represented)
- only the OGL v3 and MAGIC internal products licences are supported as a licence usage constraint
  - using others will raise an exception
- group based sharing options are not supported
- the Esri vendor specific [Metadata](#arcgis-items-metadata) used is too minimal to be considered valid by the ArcGIS
  Online/Portal metadata editor

## Site checks

`lantern.models.checks.Check`

Represent checks run as part of [Site Checks](/docs/monitoring.md#site-checks).

Consists of:

- a check type for configuring how checks are run
- properties to configure how to run a check (URL to check, expected HTTP status, etc.)
- properties to track the execution of a check and record results (lifecycle state, actual HTTP status, duration, etc.)

### Record checks

`lantern.models.checks.RecordChecks`

Represents a generator for additional checks to check selected properties in a given [Record](#records)
(e.g. distributions).

> [!TIP]
> These checks are included via the [Record ISO XML](/docs/outputs.md#iso-19115-record-xml-output) Output.

## Static site metadata

`lantern.models.site.SiteMeta`

Site metadata represents site-wide information and page specific context, including:

- base URL and time, etc.
- optional [Open Graph](https://ogp.me) metadata
  - which can be constructed via the `lantern.models.site.OpenGraphMeta` class
- optional [Schema.org](https://schema.org) metadata string
  - which can be constructed via the `lantern.models.site.SchemaOrgMeta` class
- optional keys or identifiers for external services
  - including [Site Search](/docs/site.md#search) and [Analytics](/docs/site.md#analytics)

## Export metadata

`lantern.models.site.ExportMeta`

Exporter metadata inherits from and extends [Site metadata](#static-site-metadata) with additional properties for use
by [Outputs](/docs/architecture.md#outputs) and [Exporters](/docs/architecture.md#exporters), including:

- keys for accessing [Administration Metadata](#item-administration-metadata)
- whether to use parallel processing for some tasks
- whether a [Trusted Publishing](/docs/architecture.md#trusted-publishing) context applies

## Static site content

`lantern.models.site.SiteEntry` and `lantern.models.site.SiteContent`

Static site entries and content represent pages or other files within a [Site](/docs/architecture.md#sites) generated
by [Outputs](/docs/architecture.md#outputs) for use by [Exporters](/docs/architecture.md#exporters).

`SiteEntry` instances hold properties of a file details about a file without its contents. `SiteContent` instances
inherit from `SiteEntry` and include a text or binary value for a file's contents.

> [!TIP]
> `SiteEntry`'s are useful where only the structure of the site, or file properties such as media type, are needed,
> such as calculating resource paths for cache invalidation.

`SiteEntry` instances hold properties for

- the relative path for the file within the static site
- its media type and any optional profiles
- optionally, [Content Metadata](#static-site-content-metadata)
- optionally, a redirect target (the URL the item should redirect to)
- optionally, a flag to prevent downstream caching:
  - e.g. for content that changes frequently
  - defaults to false (caching allowed where configured for an export destination)

> [!TIP]
> Where using a redirect, consider using a [Site Redirect](#static-site-redirects) instead.

### Static site content metadata

Site content items can optionally include a set of key-value pairs (as a dict).

These values MAY have a functional use, such as for determining outdated content, and/or for troubleshooting.

> [!NOTE]
> [Exporters](/docs/architecture.md#exporters) may not support content metadata where the target storage system does
> not support it.

### Static site redirects

`lantern.models.site.SiteRedirect`

Specialised form of [Static Site Content](#static-site-content) representing redirects.

Auto-generates a minimal HTML page including `lantern.models.site.SiteRedirect` tag as a content value.

### Static site page meta

`lantern.models.site.SitePageMeta`

Used by [Static Site Pages](/docs/site.md#site-pages) to set information needed for
[HTML Metadata](/docs/site.md#html-metadata) and [Item Previews](/docs/site.md#item-sharing-previews).
