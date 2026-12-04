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
    for flag in ["--drive-skip-gdocs", "--max-delete", "--conflict-suffix", "--resilient", "--recover", "--filters-file", "--max-lock"]:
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


# ---- runner ----

import time

from typewriter.sync import SyncRunner


class FakeSyncer:
    def __init__(self, result=SyncResult("ok", ""), delay=0.0):
        self.result, self.delay, self.runs = result, delay, 0

    def sync(self, force=False):
        self.runs += 1
        self.last_force = force
        time.sleep(self.delay)
        return self.result


def runner(syncer=None, **kw):
    return SyncRunner(syncer or FakeSyncer(), min_gap_s=120.0, poll_s=600.0, now_hhmm=lambda: "14:02", **kw)


def finish(r, now, wifi=True):
    """Tick until the background run hands back its result."""
    deadline = time.time() + 2
    while time.time() < deadline:
        result = r.tick(now, wifi)
        if result is not None:
            return result
        time.sleep(0.005)
    raise AssertionError("no result")


def test_no_run_without_wifi():
    syncer = FakeSyncer()
    r = runner(syncer)
    r.note_saved()
    assert r.tick(0.0, False) is None
    time.sleep(0.05)
    assert syncer.runs == 0


def test_first_save_runs_immediately_when_connected():
    syncer = FakeSyncer()
    r = runner(syncer)
    r.note_saved()
    finish(r, 0.0)
    assert syncer.runs == 1


def test_save_triggers_a_run_only_after_the_min_gap():
    syncer = FakeSyncer()
    r = runner(syncer)
    r.note_saved()
    finish(r, 1000.0)
    r.note_saved()
    r.tick(1100.0, True)
    time.sleep(0.05)
    assert syncer.runs == 1
    finish(r, 1121.0)
    assert syncer.runs == 2


def test_wifi_becoming_connected_triggers_a_run():
    syncer = FakeSyncer()
    r = runner(syncer)
    r.tick(0.0, False)
    finish(r, 1.0, True)
    assert syncer.runs == 1


def test_runs_every_poll_interval_while_connected_even_without_saves():
    syncer = FakeSyncer()
    r = runner(syncer)
    finish(r, 0.0)
    r.tick(300.0, True)
    time.sleep(0.05)
    assert syncer.runs == 1
    finish(r, 601.0)
    assert syncer.runs == 2


def test_request_now_ignores_the_gap_but_not_the_wifi_rule():
    syncer = FakeSyncer()
    r = runner(syncer)
    r.note_saved()
    finish(r, 1000.0)
    r.request_now()
    assert r.tick(1001.0, False) is None
    time.sleep(0.05)
    assert syncer.runs == 1
    finish(r, 1002.0, True)
    assert syncer.runs == 2


def test_a_result_is_returned_once_and_sets_the_label():
    cases = {"ok": "sync 14:02", "conflict": "sync !", "error": "sync !", "setup": "sync setup", "offline": "sync off", "n/a": "sync off"}
    for state, label in cases.items():
        r = runner(FakeSyncer(SyncResult(state, "")))
        r.note_saved()
        assert finish(r, 0.0).state == state
        assert r.label == label
        assert r.tick(1.0, True) is None


def test_initial_label_is_sync_off_and_running_label_is_sync_dots():
    r = runner(FakeSyncer(delay=0.3))
    assert r.label == "sync off"
    r.note_saved()
    r.tick(0.0, True)
    assert r.label == "sync ..."
    finish(r, 0.0)


def test_only_one_run_at_a_time():
    class Counting(FakeSyncer):
        active = peak = 0

        def sync(self, force=False):
            Counting.active += 1
            Counting.peak = max(Counting.peak, Counting.active)
            try:
                return super().sync(force)
            finally:
                Counting.active -= 1

    syncer = Counting(delay=0.2)
    r = runner(syncer)
    r.note_saved()
    r.tick(0.0, True)
    r.request_now()
    r.tick(1.0, True)
    finish(r, 2.0)  # the first run ends; the request made meanwhile then starts a second
    finish(r, 3.0)
    assert syncer.runs == 2
    assert Counting.peak == 1


def test_tick_never_blocks_while_the_syncer_is_slow():
    r = runner(FakeSyncer(delay=0.5))
    r.note_saved()
    started = time.time()
    r.tick(0.0, True)
    r.tick(0.1, True)
    assert time.time() - started < 0.1
    finish(r, 1.0)


def test_max_lock_lets_a_stale_lock_from_a_power_cut_expire(tmp_path):
    run = FakeRun()
    syncer(run, tmp_path).sync()
    argv = run.calls[0]
    assert argv[argv.index("--max-lock") + 1] == "2m"


def test_force_is_only_added_when_asked(tmp_path):
    run = FakeRun()
    syncer(run, tmp_path).sync()
    syncer(run, tmp_path).sync(force=True)
    assert "--force" not in run.calls[0] and "--force" in run.calls[1]


def test_init_resolves_files_on_both_sides_by_keeping_the_newer(tmp_path):
    run = FakeRun()
    syncer(run, tmp_path).init()
    argv = run.calls[0]
    assert argv[argv.index("--resync-mode") + 1] == "newer"


def test_a_retryable_abort_is_not_mistaken_for_a_missing_first_run(tmp_path):
    message = "Bisync aborted. Error is retryable without --resync due to --resilient mode."
    assert syncer(FakeRun(1, "", message), tmp_path).sync().state == "error"
    both = message + " dial tcp: lookup googleapis.com: no such host"
    assert syncer(FakeRun(1, "", both), tmp_path).sync().state == "offline"


def test_a_force_request_reaches_the_syncer():
    syncer_ = FakeSyncer()
    r = runner(syncer_)
    r.request_now(force=True)
    finish(r, 0.0)
    assert syncer_.last_force is True
    r.request_now()
    finish(r, 1.0)
    assert syncer_.last_force is False
