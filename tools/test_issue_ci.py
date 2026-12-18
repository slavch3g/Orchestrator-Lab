"""Offline regression harness for the candidate workflow. GitHub Actions itself is not run."""
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile

import yaml


def invoke(cwd, env, *args, check=True):
    return sp.run(args, cwd=cwd, env=env, text=True, capture_output=True,
                  check=check, timeout=30)


class Fixture:
    """A synthetic upstream, one detached checkout, and a synthetic event payload."""
    def __init__(self, path, *, issue=141, event="push", defect=""):
        self.path = Path(path).resolve()
        self.issue = issue
        self.defect = defect
        self.branch = f"llm-{issue}"
        self.target = "s0-validation"
        self.origin = self.path / "origin"
        self.runner = self.path / "runner"
        self.origin.mkdir()
        self.env = {
            "PATH": os.environ["PATH"], "HOME": str(self.path),
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_ALLOW_PROTOCOL": "file", "GIT_TERMINAL_PROMPT": "0",
            "GIT_AUTHOR_NAME": "Test Owner", "GIT_COMMITTER_NAME": "Test Owner",
            "GIT_AUTHOR_EMAIL": "test@example.invalid", "GIT_COMMITTER_EMAIL": "test@example.invalid",
            "PYTHONDONTWRITEBYTECODE": "1",
            "GITHUB_WORKSPACE": str(self.runner),
            "GITHUB_ENV": str(self.path / "env"), "GITHUB_OUTPUT": str(self.path / "out"),
            "GITHUB_STEP_SUMMARY": str(self.path / "summary"), "RUNNER_TEMP": str(self.path),
            "GITHUB_EVENT_PATH": str(self.path / "event.json"), "GITHUB_EVENT_NAME": event,
            "GITHUB_RUN_ID": "1900", "GITHUB_RUN_ATTEMPT": "1",
            "GITHUB_SERVER_URL": "https://github.com", "GITHUB_REPOSITORY": "synthetic/example",
            "TEST_MARKERS": str(self.path / "markers"),
        }
        for f in ("GITHUB_STEP_SUMMARY", "GITHUB_ENV", "GITHUB_OUTPUT", "TEST_MARKERS"):
            Path(self.env[f]).touch()
        g = self.upstream
        g("init", "--quiet", "-b", self.target)
        if self.issue > 141:
            self.make_suites("fail_dev" if defect == "previous_fails" else "", issue=141)
            g("add", ".")
        g("commit", "--quiet", "--allow-empty", "-m", "Approved target")
        self.base = g("rev-parse", "HEAD")
        g("switch", "--quiet", "-c", self.branch)
        if defect == "previous_deleted":
            g("rm", "-r", "--quiet", "tests/dev_llm141", "tests/qa_llm141")
        self.make_suites(defect, issue=self.issue)
        g("add", ".")
        g("commit", "--quiet", "--allow-empty", "-m", "Synthetic candidate")
        self.head = g("rev-parse", "HEAD")
        invoke(self.path, self.env, "git", "clone", "--quiet", "--no-local", self.origin.as_uri(), self.runner.name)
        self.git("checkout", "--quiet", "--detach", self.base if defect == "checkout" else self.head)
        self.git("branch", "-D", self.branch)
        if defect == "latest_head":
            g("commit", "--quiet", "--allow-empty", "-m", "A later push")
        if defect == "latest_base":
            g("switch", "--quiet", self.target)
            g("commit", "--quiet", "--allow-empty", "-m", "Moved target")
        self.prepare_event(event, defect)

    def upstream(self, *args):
        return invoke(self.origin, self.env, "git", *args).stdout.strip()

    def git(self, *args):
        return invoke(self.runner, self.env, "git", *args).stdout.strip()

    def make_suites(self, defect, issue):
        for suite in ("qa", "dev"):
            if defect in ["missing_both", "missing_" + suite]:
                continue
            folder = self.origin / "tests" / f"{suite}_llm{issue}"
            folder.mkdir(parents=True)
            test = folder / "test_synthetic.py"
            if defect == "empty_" + suite:
                test.write_text("# no test cases\n")
                continue
            case = "self.fail('deliberate')" if defect == "fail_" + suite else "self.assertTrue(True)"
            if defect == "skip_" + suite:
                case = "self.skipTest('explicitly skipped')"
            test.write_text(
                "import os, unittest\n"
                "class Synthetic(unittest.TestCase):\n"
                "    def test_synthetic(self):\n"
                "        with open(os.environ['TEST_MARKERS'], 'a') as f:\n"
                f"            print('{suite}{issue}', file=f)\n"
                f"        {case}\n"
            )

    def prepare_event(self, event, defect):
        pr = event == "pull_request"
        ref = "refs/pull/42/merge" if pr else f"refs/heads/{self.branch}"
        target = self.target if defect != "wrong_target" else "unexpected"
        # Deliberately use a merge SHA distinct from the PR head.
        self.env.update(GITHUB_REF=ref, GITHUB_REF_NAME="42/merge" if pr else self.branch,
                        GITHUB_SHA="f" * 40 if pr else self.head,
                        GITHUB_HEAD_REF=self.branch if pr else "",
                        GITHUB_BASE_REF=target if pr else "")
        data = {"repository": {"full_name": self.env["GITHUB_REPOSITORY"]}, "ref": ref}
        if pr:
            data.update(action="opened", number=42, pull_request={
                "head": {"ref": self.branch, "sha": self.head, "repo": (
                    {"full_name":"another/example"} if defect == "fork" else data["repository"])},
                "base": {"ref": target, "sha": self.base if defect != "event_base" else "a"*40,
                         "repo": data["repository"]},
                "draft": False,
            })
        else:
            data.update(before=self.base, after=self.head, deleted=False)
        self.payload = data
        Path(self.env["GITHUB_EVENT_PATH"]).write_text(json.dumps(data))


def run(job, fixture):
    pr = fixture.payload.get("pull_request")
    env = dict(fixture.env,
               TARGET_BRANCH=job["env"]["TARGET_BRANCH"], CANDIDATE_SHA=fixture.head,
               PR_REPOSITORY=pr["head"]["repo"]["full_name"] if pr else "",
               ISSUE_BRANCH=fixture.branch,
               PR_BASE_SHA=pr["base"]["sha"] if pr else "",
               PR_BASE_REF=pr["base"]["ref"] if pr else "")
    outputs, logs = {}, []
    for step in job["steps"]:
        if "run" not in step:
            continue
        if step.get("name") in {"Install pinned offline test and service dependencies",
                                "Verify the disposable PostgreSQL service",
                                "Run CI tooling regression checks"}:
            # These Git/event simulations have no service container or package
            # installation. Real PostgreSQL is mandatory in the separate suites
            # and hosted job; assert its wiring below, never fake its results.
            continue
        for key, value in step.get("env", {}).items():
            value = re.sub(r"\$\{\{\s*steps\.(\w+)\.outputs\.(\w+)\s*\}\}",
                           lambda match: outputs[match[1]][match[2]], str(value))
            assert "${{" not in value, value
            env[key] = value
        script = step["run"]
        assert "${{" not in script and not re.search(r"\b(curl|wget|gh)\b",script),script
        for f in ("GITHUB_OUTPUT","GITHUB_ENV"):
            Path(env[f]).write_text("")
        r = invoke(fixture.runner, env, "bash", "--noprofile", "--norc", "-eo", "pipefail",
                   "-c", script, check=False)
        logs += [r.stdout, r.stderr]
        if "unittest" in script and fixture.defect in {"move_base", "move_head"}:
            if fixture.defect == "move_base":
                fixture.upstream("switch", "--quiet", fixture.target)
            fixture.upstream("commit", "--quiet", "--allow-empty", "-m", "New revision after checks")
        if r.returncode:
            return False, "".join(logs)
        def fields(path):
            return dict(l.split("=",1) for l in Path(path).read_text().splitlines() if "=" in l)
        env.update(fields(env["GITHUB_ENV"]))
        if "id" in step:
            outputs[step["id"]] = fields(env["GITHUB_OUTPUT"])
    return True, "".join(logs)


def main():
    workflow = Path(sys.argv[1]) if len(sys.argv)>1 else (
        Path(__file__).resolve().parents[1] / ".github/workflows/s0-contract.yml")
    doc = yaml.safe_load(workflow.read_text())
    events = doc.get('on', doc.get(True))
    assert events["push"]["branches"] == ["llm-*"]
    assert events["pull_request"]["branches"] == ["s0-validation"]
    assert {"opened","reopened","synchronize","edited"} <= set(events["pull_request"]["types"])
    assert doc["permissions"] == {"contents":"read"}
    job = doc["jobs"]["s0-contract"]
    postgres = job["services"]["postgres"]
    assert postgres["image"] == "postgres:17"
    assert postgres["env"]["POSTGRES_DB"] == "s0_qa"
    assert "pg_isready" in postgres["options"]
    assert job["env"]["S0_QA_DISPOSABLE"] == "1"
    assert job["env"]["S0_QA_DATABASE_URL"].endswith("/s0_qa")
    install = next(s for s in job["steps"] if s.get("name") == "Install pinned offline test and service dependencies")
    assert "-r requirements-s0.txt" in install["run"]
    ready = next(s for s in job["steps"] if s.get("name") == "Verify the disposable PostgreSQL service")
    assert "psycopg.connect" in ready["run"]
    tooling = next(s for s in job["steps"] if s.get("name") == "Run CI tooling regression checks")
    assert all(path in tooling["run"] for path in ("tools/test_check_publication.py", "tools/test_issue_ci.py"))
    checkout = next(s for s in job["steps"] if s.get("uses","").startswith("actions/checkout@"))
    assert checkout["with"]["fetch-depth"] == 0
    assert checkout["with"]["persist-credentials"] is False
    assert "env.CANDIDATE_SHA" in checkout["with"]["ref"]
    assert "github.event.pull_request.head.sha || github.sha" in job["env"]["CANDIDATE_SHA"]
    assert "github.head_ref || github.ref_name" in job["env"]["ISSUE_BRANCH"]
    count, errors = 0, []
    for event in ("push", "pull_request"):
        cases = [(141, v) for v in ("", "checkout", "latest_base", "missing_qa", "missing_dev",
                  "empty_qa", "empty_dev", "fail_qa", "fail_dev", "missing_both",
                  "skip_qa", "skip_dev", "latest_head", "move_head", "move_base")]
        cases += [(142, v) for v in ("", "previous_fails", "previous_deleted", "missing_qa", "missing_dev", "missing_both")]
        if event == "pull_request":
            cases += [(141, "event_base"), (141, "wrong_target"), (141, "fork")]
        for issue, defect in cases:
            count += 1
            with tempfile.TemporaryDirectory() as d:
                f = Fixture(d, issue=issue, event=event, defect=defect)
                ok, log = run(job, f)
                summary = Path(f.env["GITHUB_STEP_SUMMARY"]).read_text()
                ran = Path(f.env["TEST_MARKERS"]).read_text().splitlines()
                expected = sorted(f"{s}{i}" for i in {141, issue} for s in ["qa","dev"])
                if ok != (not defect):
                    errors.append((event, issue, defect, "outcome", ok, log[-500:]))
                elif defect in {"move_base", "move_head"} and sorted(ran) != expected:
                    errors.append((event, issue, defect, "must have run suites", ran, expected))
                elif ok and sorted(ran) != expected:
                    errors.append((event, issue, defect, "suites", ran, expected))
                elif ok and not all(s in summary for s in [f.base, f.head, event, f.env["GITHUB_RUN_ID"]]):
                    errors.append((event,issue,defect,"evidence",summary))
    for failure in errors:
        print("FAIL:", failure)
    print(f"{count-len(errors)}/{count} offline workflow simulations passed.")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
