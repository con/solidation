import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from click.testing import CliRunner
from solidation.__main__ import Configuration, Consolidator, RepoDetails, Report, main


def test_status_dir(tmp_path: Path) -> None:
    runner = CliRunner()
    report = Report(config=Configuration())
    draft = SimpleNamespace(draft=True, pull_request=True)
    for name in ["org/first", "org/second"]:
        report.add_repo_details(
            RepoDetails(
                full_name=name,
                size=10,
                stargazers_count=2,
                watchers_count=3,
                forks_count=4,
                open_issues_count=5,
                network_count=6,
                subscribers_count=7,
                open_prs=[draft],
                active_prs=[],
                active_issues=[],
                open_ip=[draft],
            )
        )
    with patch.object(Consolidator, "run", return_value=report):
        config = tmp_path / "config.yaml"
        config.write_text("{}")
        args = ["--config", str(config)]
        env = {"GITHUB_TOKEN": "test"}
        default = runner.invoke(main, args, env=env)
        assert default.exit_code == 0, default.output
        assert list(tmp_path.iterdir()) == [config]
        directory = tmp_path / "reports/status"
        result = runner.invoke(main, [*args, "--status-dir", str(directory)], env=env)
        assert result.exit_code == 0, result.output
        assert result.output == default.output
        assert sorted(p.name for p in directory.iterdir()) == [
            "org__first.json",
            "org__second.json",
        ]
        for name in report.repostats:
            path = directory / (name.replace("/", "__") + ".json")
            assert json.loads(path.read_text()) == {
                "full_name": name,
                "size": 10,
                "stargazers_count": 2,
                "watchers_count": 3,
                "forks_count": 4,
                "open_issues_count": 5,
                "network_count": 6,
                "subscribers_count": 7,
                "open_prs_count": 1,
            }


def test_no_open_issues_or_prs() -> None:
    report = Report(config=Configuration())
    assert "Active issues in the past 7 days: 0\n" in report.to_markdown()
