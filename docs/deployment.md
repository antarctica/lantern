# Lantern - Deployment

## Python package

This application is distributed as a Python (Pip) package.

[Continuous Deployment](#continuous-deployment) will build the package and publish it to the project
[Package Registry 🛡️](https://gitlab.data.bas.ac.uk/MAGIC/lantern/-/packages) automatically.

> [!TIP]
> The package can be built manually by running the `build` [Development Task](/docs/dev.md#development-tasks).

### Using Python package as a dependency

To install this package as a dependency in other projects using `uv`:

- add the dependency, index and source pairing in `pyproject.toml` {1}
- install the package

> [!TIP]
> If using a default package cooldown, this package needs to be excluded as the GitLab package registry does not
> provide publishing times for packages {3}.

{1}

```toml
dependencies = [
    "lantern >= 0.16.0",
]

[[tool.uv.index]]
name = "lantern"
url = "https://gitlab.data.bas.ac.uk/api/v4/projects/1355/packages/pypi/simple"

[tool.uv.sources]
lantern = { index = "lantern" }
```

{2}

```text
% uv sync
```

{3}

```toml
[tool.uv.exclude-newer-package]
lantern = false  # GitLab hosted packages don't support publish times
```

## Environment module

This application is deployed as a custom [Environment Module](https://modules.readthedocs.io) on the BAS central
workstations to enable supported [Tasks and Workflows](/docs/usage.md#workstation-module).

The module:

- adds the `bin/` directory of a Python virtual environment containing the [Python Package](#python-package) to the PATH
- sets [Configuration Options](/docs/config.md)

Separate modules (and corresponding virtual environments) are created for each project [Release](/README.md#releases)
automatically by the [Ansible Playbook](#ansible-playbook).

## Non-interactive record publishing script

A [Shell Script 🛡️](https://gitlab.data.bas.ac.uk/station-data-management/ansible/-/blob/master/roles/magic/lantern/templates/pub-cat.sh.j2)
managed by [Ansible](#ansible-playbook) is deployed to the BAS Central workstations to implement the
[Non-Interactive Publishing Workflow](/docs/usage.md#non-interactive-publishing-workflow) using the
[Contrib Module](/docs/contrib.md#non-interactive-publishing-workflow).

## Site checks script

A [Cron shell script 🛡️](https://gitlab.data.bas.ac.uk/station-data-management/ansible/-/blob/master/roles/magic/lantern/templates/site-checks-cron.sh.j2)
managed by [Ansible](#ansible-playbook), is deployed to the BAS Central workstations for
[Scheduled Checks](/docs/monitoring.md#scheduled-checks) using the [Contrib Module](/docs/contrib.md#site-checks).

## Site updates script

A temporary [Shell Script 🛡️](https://gitlab.data.bas.ac.uk/station-data-management/ansible/-/blob/master/roles/magic/lantern/templates/post-deploy-updates.sh.j2)
managed by [Ansible](#ansible-playbook) is run during deployments to export a subset of site content using the
[Deployment Updates](/docs/contrib.md#deployment-updates) contrib module.

> [!NOTE]
> The live site is updated for production deployments, otherwise the testing site.

For all deployments:

- the [Site Health Output](/docs/outputs.md#site-health-output) is exported
  - to ensure the deployed version is reported accurately for post-deployment checks

For production deployments:

- all records are exported using the [Catalogue Item Output](/docs/outputs.md#catalogue-item-output)
  - only if deploying to production, to ensure [Cache Busting](/docs/site.md#cache-busting) values are updated

## Ansible role

This application is deployed using an Ansible role, which:

- creates a Python virtual environment containing the [Python Package](#python-package) for the app version
- generates an [Environment Module](#environment-module) for the app version
- configures a cron job for [Scheduled Checks](/docs/monitoring.md#scheduled-checks)
- updates some [Site Content](#site-updates-script)
- runs post-deployment checks including:
  - checking the expected version is loaded by the [Environment Module](#environment-module)
  - checking the configuration set by the [Environment Module](#environment-module) is
    [Valid](/docs/config.md#config-validation)
  - running the [Non-Interactive Publishing Workflow](#non-interactive-record-publishing-script) for a fixed test
    record and branch
  - checking the [Heartbeat](/docs/monitoring.md#heartbeat)
  - checking the [Health Check Endpoint](/docs/monitoring.md#health-check-endpoint) including:
    - the expected version is reported

## Ansible playbook

The [Ansible Role](#ansible-role) is applied target infrastructure by an
[Ansible Playbook 🛡️](https://gitlab.data.bas.ac.uk/station-data-management/ansible/-/blob/master/playbooks/magic/lantern.yml)
within the BAS IT [Ansible 🛡️](https://gitlab.data.bas.ac.uk/station-data-management/ansible/) project.

## Continuous Deployment

Tagged commits created for [Releases](/README.md#releases) will trigger a continuous deployment workflow for the
release to the production environment using GitLab's CI/CD configured in [`.gitlab-ci.yml`](/.gitlab-ci.yml).

> [!NOTE]
> CD will create a conda environment via Pixi to install Python 3.6, required for the Ansible version used.

Pre-releases can optionally be deployed to the staging environment by triggering the relevant CI job manually.

## Rotating access tokens

See [Infrastructure](/docs/infrastructure.md#rotating-tokens) documentation.
