import subprocess
from pathlib import Path

from typewriter import config
from typewriter.sync import Syncer, SyncResult, ntp_synchronised


class FakeRun:
    def __init__(self, code=0, out="", err=""):
        self.reply = (code, out, err)
        self.calls = []

    def __call__(self, argv, **kwargs):
        self.calls.append(argv)
        return subprocess.CompletedProcess(argv, self.reply[0], self.reply[1], self.reply[2])


def syncer(run, tmp_path, clock_ok=lambda: True):
    return Syncer(tmp_path / "writing", run=run, clock_ok=clock_ok)


def test_sync_runs_bisync_with_the_agreed_flags_and_paths(tmp_path):
    run = FakeRun()
    syncer(run, tmp_path).sync()
    argv = run.calls[0]
    assert argv[:4] == ["rclone", "bisync", str(tmp_path / "writing"), "gdrive:typewriter"]
    for flag in ["--drive-skip-gdocs", "--max-delete", "--conflict-suffix", "--resilient", "--recover", "--filter-from"]:
        assert flag in argv
    assert argv[argv.index("--max-delete") + 1] == "25"
    assert argv[argv.index("--conflict-suffix") + 1] == "conflict"
    assert "--resync" not in argv


def test_init_adds_resync(tmp_path):
    run = FakeRun()
    syncer(run, tmp_path).init()
    assert "--resync" in run.calls[0]


def test_clean_run_is_ok(tmp_path):
    assert syncer(FakeRun(), tmp_path).sync().state == "ok"


def test_output_mentioning_conflicts_is_a_conflict_result(tmp_path):
    result = syncer(FakeRun(0, "", "NOTICE: note.md: Renaming Path1 copy to note.md.conflict1"), tmp_path).sync()
    assert result.state == "conflict"


def test_resync_required_means_setup(tmp_path):
    out = "Bisync critical error: cannot find prior Path1 or Path2 listings. Must run --resync to recover."
    assert syncer(FakeRun(2, "", out), tmp_path).sync().state == "setup"


def test_network_failures_mean_offline(tmp_path):
    for message in ["dial tcp: lookup www.googleapis.com: no such host", "dial tcp 1.2.3.4:443: i/o timeout",
                    "connect: network is unreachable"]:
        assert syncer(FakeRun(1, "", message), tmp_path).sync().state == "offline"


def test_other_failures_are_errors_with_the_first_line_as_detail(tmp_path):
    result = syncer(FakeRun(1, "", "something odd happened\nsecond line"), tmp_path).sync()
    assert result == SyncResult("error", "something odd happened")


def test_missing_rclone_is_n_a(tmp_path):
    def missing(argv, **kwargs):
        raise FileNotFoundError("rclone")

    assert syncer(missing, tmp_path).sync().state == "n/a"


def test_a_timeout_means_offline(tmp_path):
    def slow(argv, **kwargs):
        raise subprocess.TimeoutExpired(argv, 600)

    assert syncer(slow, tmp_path).sync().state == "offline"


def test_clock_not_synchronised_means_offline_without_running_rclone(tmp_path):
    run = FakeRun()
    result = syncer(run, tmp_path, clock_ok=lambda: False).sync()
    assert result.state == "offline"
    assert run.calls == []


def test_ntp_synchronised_reads_timedatectl():
    assert ntp_synchronised(run=FakeRun(0, "yes\n")) is True
    assert ntp_synchronised(run=FakeRun(0, "no\n")) is False

    def missing(argv, **kwargs):
        raise FileNotFoundError("timedatectl")

    assert ntp_synchronised(run=missing) is False


def test_filter_file_excludes_backups_hidden_files_and_trash():
    text = (Path(config.__file__).parent.parent / "deploy" / "rclone-filter.txt").read_text()
    for line in ["- *.bak", "- .*", "- .trash/**"]:
        assert line in text.splitlines()
