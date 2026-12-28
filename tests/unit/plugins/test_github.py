# coding: utf-8
""" Tests for the GitHub plugin """

import json
import logging
import os
import time
from tempfile import NamedTemporaryFile
from unittest.mock import Mock, patch

import pytest
from _pytest.logging import LogCaptureFixture

import did.base
import did.cli

# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
#  Constants
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

INTERVAL = "--since 2015-09-05 --until 2015-09-06"

CONFIG = """
[general]
email = "Petr Splichal" <psplicha@redhat.com>

[gh]
type = github
url = https://api.github.com/
login = psss
"""

# GitHub has quite strict limits for unauthenticated searches
# https://developer.github.com/v3/search/#rate-limit
# Let's have a short nap after each test


def teardown_function():
    time.sleep(7)


# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
#  Tests
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

def test_github_issues_created():
    """ Created issues """
    did.base.Config(CONFIG)
    option = "--gh-issues-created "
    stats = did.cli.main(option + INTERVAL)[0][0].stats[0].stats[0].stats
    assert any(
        "psss/did#017 - What did you do" in str(stat) for stat in stats)


def test_github_issues_closed():
    """ Closed issues """
    did.base.Config(CONFIG)
    option = "--gh-issues-closed "
    stats = did.cli.main(option + INTERVAL)[0][0].stats[0].stats[2].stats
    assert any(
        "psss/did#017 - What did you do" in str(stat) for stat in stats)


def test_github_pull_requests_created():
    """ Created pull requests """
    did.base.Config("[gh]\ntype = github\nurl = https://api.github.com/")
    option = ("--gh-pull-requests-created "
              "--since 2016-10-26 --until 2016-10-26 "
              "--email mfrodl@redhat.com")
    stats = did.cli.main(option)[0][0].stats[0].stats[3].stats
    assert any(
        "psss/did#112 - Fixed test for Trac plugin" in str(stat)
        for stat in stats)


def test_github_pull_requests_closed():
    """ Closed pull requests """
    did.base.Config(CONFIG)
    option = "--gh-pull-requests-closed --since 2015-09-22 --until 2015-09-22"
    stats = did.cli.main(option)[0][0].stats[0].stats[5].stats
    assert any(
        "psss/did#037 - Skip CI users" in str(stat) for stat in stats)


@pytest.mark.skipif("GITHUB_TOKEN" not in os.environ,
                    reason="No GITHUB_TOKEN environment variable found")
def test_github_pull_requests_reviewed():
    """
    Reviewed pull requests.
    Requires the use of a GitHub token due to the extra per-pull-request
    queries needed to confirm the review submission date.
    """
    did.base.Config(
        CONFIG.replace('psss', 'evgeni')
        + f"\ntoken = {os.getenv(key='GITHUB_TOKEN')}")
    option = "--gh-pull-requests-reviewed --since 2017-02-22 --until 2017-02-23"
    stats = did.cli.main(option)[0][0].stats[0].stats[6].stats
    assert any("Katello/katello-client-bootstrap#164" in str(stat)
               for stat in stats)


@pytest.mark.skipif("GITHUB_TOKEN" not in os.environ,
                    reason="No GITHUB_TOKEN environment variable found")
def test_github_pull_requests_commented():
    """ Commented pull requests """
    did.base.Config(CONFIG)
    option = "--gh-pull-requests-commented --since 2023-01-10 --until 2023-01-23"
    stats = did.cli.main(option)[0][0].stats[0].stats[4].stats
    for stat in stats:
        print(stat)
    assert any(
        "psss/did#285 - Fix error when building SRPM in copr"
        in str(stat) for stat in stats)


def test_github_invalid_token(caplog: LogCaptureFixture):
    """ Invalid token """
    did.base.Config(f"{CONFIG}\ntoken = bad-token")
    with caplog.at_level(logging.ERROR):
        did.cli.main(INTERVAL)
        assert "Defined token is not valid" in caplog.text


def test_github_missing_url(caplog: LogCaptureFixture):
    """ Missing url """
    did.base.Config("""
                    [general]
                    email = "Petr Splichal" <psplicha@redhat.com>
                    [gh]
                    type = github
                    """)
    with caplog.at_level(logging.ERROR):
        did.cli.main(INTERVAL)
        assert "Skipping section gh due to error: No github url set" in caplog.text


def test_github_wrong_user(caplog: LogCaptureFixture):
    """
    Test non existing user error reporting
    @see: https://github.com/psss/did/issues/101
    """
    did.base.Config("""
                    [general]
                    email = "Petr Splichal" <psplicha@redhat.com>

                    [gh]
                    type = github
                    url = https://api.github.com/
                    login = nonexistantuser
                    """)
    with caplog.at_level(logging.ERROR):
        did.cli.main(INTERVAL)
        assert "The listed users cannot be searched" in caplog.text


def test_github_unicode():
    """ Created issues with Unicode characters """
    did.base.Config("[gh]\ntype = github\nurl = https://api.github.com/")
    option = ("--gh-pull-requests-created "
              "--since 2016-02-23 --until 2016-02-23 "
              "--email hasys@example.org")
    stats = did.cli.main(option)[0][0].stats[0].stats[3].stats
    assert any(
        "Boundary events lose it’s documentation" in str(stat)
        for stat in stats)


@pytest.mark.skipif("GITHUB_TOKEN" not in os.environ,
                    reason="No GITHUB_TOKEN environment variable found")
def test_github_issues_created_with_token_file():
    """ Created issues (config with token_file)"""
    token = os.getenv(key="GITHUB_TOKEN")
    with NamedTemporaryFile(mode="w+", encoding="utf-8") as file_handle:
        file_handle.writelines(token)
        file_handle.flush()
        config = CONFIG + f"\ntoken_file = {file_handle.name}"
        did.base.Config(config)
        option = "--gh-issues-created "
        stats = did.cli.main(option + INTERVAL)[0][0].stats[0].stats[0].stats
        assert any(
            "psss/did#017 - What did you do" in str(stat) for stat in stats)


@pytest.mark.skipif("GITHUB_TOKEN" not in os.environ,
                    reason="No GITHUB_TOKEN environment variable found")
def test_github_issues_commented():
    """
    Commented issues.
    Requires the use of a GitHub token due to the amount
    of queries needed.
    """
    did.base.Config(f"""
{CONFIG}
token = {os.getenv(key="GITHUB_TOKEN")}
"""
        )
    option = "--gh-issues-commented --since 2023-01-10 --until 2023-01-23"
    stats = did.cli.main(option)[0][0].stats[0].stats[1].stats
    assert any(
        "teemtee/tmt#1787 - tmt does not run test with local changes applied"
        in str(stat) for stat in stats)


def test_github_pull_requests_merged():
    """ Merged pull requests """
    did.base.Config(CONFIG)
    option = "--gh-pull-requests-merged --since 2019-12-09 --until 2019-12-09"
    # Note: The stats list index is 7 for PullRequestsMerged
    stats = did.cli.main(option)[0][0].stats[0].stats[7].stats
    assert any(
        "psss/did#214 - Enable copr builds in Packit" in str(stat)
        for stat in stats)


# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
#  Offline tests
# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

PULL_URL = "https://api.github.com/repos/psss/did/pulls/1"
ISSUE_URL = "https://api.github.com/repos/psss/did/issues/1"

SEARCH_RESULT = {
    "items": [{
        "number": 1,
        "title": "Test item",
        "html_url": "https://github.com/psss/did/pull/1",
        "url": ISSUE_URL,
        "comments_url": f"{ISSUE_URL}/comments",
        "pull_request": {"url": PULL_URL},
        }]
    }


def fake_github(timestamp):
    """ Respond with an item commented and reviewed at given time """
    activity = {
        "user": {"login": "psss"},
        "created_at": timestamp,
        "submitted_at": timestamp,
        }

    def get(url, **_):
        data = SEARCH_RESULT if "/search/issues?" in url else [activity]
        return Mock(
            status_code=200, headers={}, links={},
            text=json.dumps(data), json=lambda: data)

    return get


# In a class to avoid the nap in teardown_function
class TestGitHubTimeRange:  # pylint: disable=too-few-public-methods
    """ Comments and reviews are matched against the whole last day """

    @pytest.mark.parametrize(("timestamp", "included"), [
        ("2015-09-04T23:59:59Z", False),
        ("2015-09-05T00:00:00Z", True),
        ("2015-09-06T13:15:00Z", True),
        ("2015-09-06T23:59:59Z", True),
        ("2015-09-07T00:00:00Z", False),
        ])
    @pytest.mark.parametrize(("option", "index"), [
        ("--gh-issues-commented", 1),
        ("--gh-pull-requests-commented", 4),
        ("--gh-pull-requests-reviewed", 6),
        ])
    def test_range_limits(self, option, index, timestamp, included):
        """ Only activity within the range is reported """
        did.base.Config(CONFIG)
        with patch("did.plugins.github.requests.get", fake_github(timestamp)):
            result = did.cli.main(f"{option} {INTERVAL}")
        stats = result[0][0].stats[0].stats[index].stats
        assert len(stats) == (1 if included else 0)
