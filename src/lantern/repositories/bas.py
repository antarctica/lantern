from __future__ import annotations

import re
from contextlib import contextmanager
from functools import cached_property
from http import HTTPStatus
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast
from urllib.parse import urlparse

from gitlab import Gitlab, GitlabGetError
from pathvalidate import sanitize_filepath

from lantern.models.repository import GitUpsertContext, GitUpsertResults
from lantern.repositories.base import RecordsProtocol, RepositoryBase
from lantern.stores.algolia import AlgoliaStore
from lantern.stores.gitlab import GitLabSource, GitLabStore
from lantern.stores.gitlab_cache import GitLabCachedStore

if TYPE_CHECKING:
    import logging
    from collections.abc import Collection, Generator

    from gitlab.v4.objects import Project as GitlabProject
    from gitlab.v4.objects import ProjectIssue as GitlabIssue
    from gitlab.v4.objects import ProjectMergeRequest as GitlabMergeRequest

    from lantern.config import Config
    from lantern.models.record.record import Record
    from lantern.models.record.revision import RecordRevision


class ProtectedGitBranchError(Exception):
    """Raised when trying to commit directly to a protected branch in a Git like store."""


class MergeRequestNotFoundError(Exception):
    """Raised when trying to get a merge request from a GitLab project that doesn't exist."""


class IssueNotFoundError(Exception):
    """Raised when trying to get an issue from a GitLab project that doesn't exist."""


class BasRepository(RepositoryBase):
    """
    GitLab based repository for the BAS Data Catalogue.

    Wrapper around GitLab stores plus partial support for Merge Requests and issues for publishing workflows.
    """

    def __init__(self, logger: logging.Logger, config: Config) -> None:
        super().__init__(logger)
        self._config = config

    @cached_property
    def _gitlab_client(self) -> Gitlab:
        """
        GitLab client.

        For instance containing the record store project/repo.
        """
        return Gitlab(url=self._config.STORE_GITLAB_ENDPOINT, private_token=self._config.STORE_GITLAB_TOKEN)

    @cached_property
    def _gitlab_project(self) -> GitlabProject:
        """GitLab project acting as record store."""
        return self._gitlab_client.projects.get(self._config.STORE_GITLAB_PROJECT_ID)

    @cached_property
    def gitlab_project_url(self) -> str:
        """URL to GitLab project acting as record store."""
        return self._gitlab_project.web_url

    @property
    def gitlab_default_branch(self) -> str:
        """Default branch for GitLab store project/repo."""
        return self._config.STORE_GITLAB_DEFAULT_BRANCH

    def _get_gitlab_project_by_url(self, url: str) -> GitlabProject:
        """
        Initialise a GitLab project from a URL.

        Intended for getting non-default projects. Uses the same GitLab endpoint/instance and access token. Therefore,
        ensure this credential is granted suitable permissions to the target project (minimum reporter).
        """
        path = urlparse(url).path
        # split off any GitLab UI suffix (/-/merge_requests/..., /-/issues/..., etc.)
        project_path = path.split("/-/", 1)[0].strip("/")
        self._logger.debug(project_path)
        if not project_path:
            msg = f"Invalid GitLab project URL: {url}"
            raise ValueError(msg) from None

        try:
            return self._gitlab_client.projects.get(project_path)
        except GitlabGetError as e:
            if e.response_code == HTTPStatus.NOT_FOUND:
                msg = f"Project '{project_path}' not found - check token has access."
                raise ValueError(msg) from e
            raise

    def _make_gitlab_store(
        self, branch: str | None = None, cached: bool = False, frozen: bool = False
    ) -> GitLabStore | GitLabCachedStore:
        """
        Initialise an optionally cached/frozen GitLab store, with selected or default branch.

        Generated store is not cached by default to allow switching between branches efficiently.
        Where frozen, the store's cache is proactively refreshed once to ensure present and current, then frozen.
        """
        if not cached and frozen:
            msg = "Cannot create a frozen GitLab store without caching."
            raise ValueError(msg) from None

        source = GitLabSource(
            endpoint=self._config.STORE_GITLAB_ENDPOINT,
            project=self._config.STORE_GITLAB_PROJECT_ID,
            ref=branch or self._config.STORE_GITLAB_DEFAULT_BRANCH,
        )

        store = GitLabStore(logger=self._logger, source=source, access_token=self._config.STORE_GITLAB_TOKEN)
        if not cached:
            return store

        cache_path = self._config.STORE_GITLAB_CACHE_PATH / sanitize_filepath(source.ref)
        cached_store = GitLabCachedStore.from_gitlab_store(
            store=store, parallel_jobs=self._config.PARALLEL_JOBS, cache_dir=cache_path
        )
        cached_store.freeze()
        return cached_store

    def _make_algolia_store(self) -> AlgoliaStore:
        """Initialise an Algolia search store with a selected index."""
        return AlgoliaStore(
            logger=self._logger,
            app_id=self._config.STORE_ALGOLIA_APP_ID,
            api_key=self._config.STORE_ALGOLIA_WRITE_API_KEY,
            index=self._config.STORE_ALGOLIA_INDEX_NAME,
        )

    @contextmanager
    def snapshot(self, branch: str | None = None, *, cached: bool = True) -> Generator[RecordsProtocol, None, None]:
        """Yield a frozen cached view or read directly from the selected or default branch's head commit."""
        ref = branch
        if not cached:
            ref = self._gitlab_project.branches.get(branch or self.gitlab_default_branch).commit["id"]
        store = self._make_gitlab_store(branch=ref, cached=cached, frozen=cached)
        yield cast("RecordsProtocol", store)

    @property
    def search_record_count(self) -> int:
        """Number of records currently indexed for search."""
        return len(self._make_algolia_store())

    @staticmethod
    def _get_gitlab_merge_id_by_url(url: str) -> int:
        """Get GitLab merge request identifier from a URL."""
        match = re.search(r"/-/merge_requests/(\d+)(?:/|$)", urlparse(url).path or "")
        if not match:
            msg = f"Invalid GitLab merge request URL: {url}"
            raise ValueError(msg) from None
        return int(match.group(1))

    @staticmethod
    def _get_gitlab_issue_id_by_url(url: str) -> int:
        """Get GitLab issue identifier from a URL."""
        match = re.search(r"/-/issues/(\d+)(?:/|$)", urlparse(url).path or "")
        if not match:
            msg = f"Invalid GitLab issue URL: {url}"
            raise ValueError(msg) from None
        return int(match.group(1))

    def select_branches(self) -> list[str]:
        """Return all branch names in the default GitLab project."""
        return [b.name for b in self._gitlab_project.branches.list(all=True)]

    def select_merge_requests(self, state: str = "opened", branch: str | None = None) -> list[GitlabMergeRequest]:
        """
        Return some or all GitLab merge requests for default GitLab project.

        Filtered to open requests by default, optionally filtered by a source branch.
        """
        return self._gitlab_project.mergerequests.list(state=state, source_branch=branch)

    def select_merge_request(self, url: str) -> GitlabMergeRequest:
        """
        Return a specific merge request from the default GitLab project.

        Or raise a `MergeRequestNotFoundError` exception.
        """
        mr_id = self._get_gitlab_merge_id_by_url(url)
        try:
            return self._gitlab_project.mergerequests.get(mr_id)
        except GitlabGetError:
            msg = f"Could not get merge request for: {url}"
            raise MergeRequestNotFoundError(msg) from None

    def create_merge_request(
        self, source_branch: str, target_branch: str, title: str, description: str
    ) -> GitlabMergeRequest:
        """Create a merge request in the default GitLab project."""
        return self._gitlab_project.mergerequests.create(
            {
                "source_branch": source_branch,
                "target_branch": target_branch,
                "title": title,
                "description": description,
            }
        )

    def complete_merge_request(self, mr: GitlabMergeRequest) -> None:
        """
        Merge a merge request in the default GitLab project.

        Pushes merged records into Algolia search store where merging into the default branch.
        """
        mr.merge(should_remove_source_branch=True)
        if mr.target_branch != self._config.STORE_GITLAB_DEFAULT_BRANCH:
            return

        gitlab = self._make_gitlab_store(mr.target_branch)
        mr_record_ids = {Path(d["new_path"]).stem for diff_ in mr.diffs.list() for d in mr.diffs.get(diff_.id).diffs}
        record_revisions = gitlab.select(file_identifiers=mr_record_ids)

        self._logger.info("Updating search index")
        algolia = self._make_algolia_store()
        algolia.push(records=record_revisions, admin_keys=self._config.ADMIN_METADATA_KEYS)

    def select_issue(self, url: str) -> GitlabIssue:
        """Return a specific issue from a GitLab project specified by URL or raise a `IssueNotFoundError` exception."""
        project = self._get_gitlab_project_by_url(url)
        issue_id = self._get_gitlab_issue_id_by_url(url)
        try:
            return project.issues.get(issue_id)
        except GitlabGetError:
            msg = f"Could not get issue for: {url}"
            raise IssueNotFoundError(msg) from None

    def select_records(
        self, file_identifiers: set[str] | None = None, branch: str | None = None, cached: bool = True
    ) -> list[RecordRevision]:
        """
        Return some or all records.

        Defaults to all records in the default branch of a cached store.

        Raises a `RecordsNotFoundError` exception if any selected records are not found.

        Proxy to a cached by default GitLab store. If cached, store is automatically frozen after being refreshed.
        """
        store = self._make_gitlab_store(branch=branch, cached=cached, frozen=bool(cached))
        return store.select(file_identifiers)

    def select_record(self, file_identifier: str, branch: str | None = None, cached: bool = True) -> RecordRevision:
        """
        Return a specific record or raise a `RecordNotFoundError` exception.

        Defaults to the default branch of a cached store.

        Where this method is called frequently, consider set `cached` to `True` for better performance.

        Proxy to a cached by default GitLab store. If cached, store is automatically frozen after being refreshed.
        """
        store = self._make_gitlab_store(branch=branch, cached=cached, frozen=bool(cached))
        return store.select_one(file_identifier)

    def upsert_records(
        self, records: Collection[Record], context: GitUpsertContext, cached: bool = True, **kwargs: Any
    ) -> GitUpsertResults:
        """
        Persist new or existing records.

        Proxy to GitLab store. Defaults to a cached store for better performance.

        Note: The search index is not updated as it only tracks main, and we block direct commits to main.
        """
        default_branch = self._config.STORE_GITLAB_DEFAULT_BRANCH
        if context.branch == default_branch:
            # Avoid rejection from branch protection rules.
            msg = f"Cannot commit to default branch ('{default_branch}')."
            raise ProtectedGitBranchError(msg) from None

        store = self._make_gitlab_store(branch=context.branch, cached=cached)
        results = store.push(
            records=records,
            title=context.title,
            message=context.message,
            author=(context.author_name, context.author_email),
        )
        return GitUpsertResults(
            branch=results.branch,
            commit=results.commit,
            new_identifiers=results.new_identifiers,
            updated_identifiers=results.updated_identifiers,
        )
