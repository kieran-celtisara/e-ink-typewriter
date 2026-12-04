import subprocess
import time

from typewriter.wifi import Network, Wifi, WifiMonitor


class FakeRun:
    """Stands in for subprocess.run: replies by matching words in the command."""

    def __init__(self, replies):
        self.replies = replies  # list of (word that must be in argv, CompletedProcess args)
        self.calls = []

    def __call__(self, argv, **kwargs):
        self.calls.append((argv, kwargs))
        for word, (code, out, err) in self.replies:
            if word in argv:
                return subprocess.CompletedProcess(argv, code, out, err)
        return subprocess.CompletedProcess(argv, 0, "", "")


def listing(out):
    return FakeRun([("list", (0, out, ""))])


def test_scan_parses_terse_output_with_escaped_colons():
    wifi = Wifi(run=listing("Home\\:2G:78:WPA2\n"))
    assert wifi.scan() == [Network("Home:2G", 78, True)]


def test_scan_collapses_duplicate_ssids_to_the_strongest():
    wifi = Wifi(run=listing("Home:40:WPA2\nHome:80:WPA2\nHome:60:WPA2\n"))
    assert wifi.scan() == [Network("Home", 80, True)]


def test_scan_drops_empty_ssids_and_sorts_strongest_first():
    wifi = Wifi(run=listing(":90:WPA2\nCafe:30:\nHome:70:WPA2\n"))
    assert [n.ssid for n in wifi.scan()] == ["Home", "Cafe"]


def test_scan_marks_open_networks_unsecured():
    wifi = Wifi(run=listing("Cafe:30:\n"))
    assert wifi.scan()[0].secured is False


def test_scan_handles_non_ascii_and_backslashes():
    wifi = Wifi(run=listing("Café \\\\ 5G:55:WPA2\n"))
    assert wifi.scan()[0].ssid == "Café \\ 5G"


def test_scan_is_empty_when_nmcli_is_missing():
    def missing(argv, **kwargs):
        raise FileNotFoundError("nmcli")

    assert Wifi(run=missing).scan() == []


def test_connect_passes_ssid_and_password_as_separate_arguments():
    run = FakeRun([])
    ok, message = Wifi(run=run).connect("My Home", 'my pass:"word"')
    argv, kwargs = run.calls[0]
    assert ok is True
    assert argv[argv.index("connect") + 1] == "My Home"
    assert argv[argv.index("password") + 1] == 'my pass:"word"'
    assert not kwargs.get("shell")


def test_connect_failure_message_does_not_contain_the_password():
    run = FakeRun([("connect", (4, "", "Error: secrets 'hunter2' were wrong"))])
    ok, message = Wifi(run=run).connect("Home", "hunter2")
    assert ok is False
    assert "hunter2" not in message


def test_connect_open_network_omits_the_password_argument():
    run = FakeRun([])
    Wifi(run=run).connect("Cafe", None)
    assert "password" not in run.calls[0][0]


def test_connect_reports_failure_when_nmcli_is_missing():
    def missing(argv, **kwargs):
        raise FileNotFoundError("nmcli")

    assert Wifi(run=missing).connect("Home", "pw")[0] is False


def test_state_is_wifi_n_a_when_nmcli_is_missing():
    def missing(argv, **kwargs):
        raise FileNotFoundError("nmcli")

    assert Wifi(run=missing).state() == "wifi n/a"


def test_state_reports_the_active_ssid():
    run = FakeRun([("ACTIVE,SSID", (0, "no:Cafe\nyes:Home\n", ""))])
    assert Wifi(run=run).state() == "wifi Home"


def test_state_is_wifi_off_when_none_active():
    run = FakeRun([("ACTIVE,SSID", (0, "no:Cafe\n", ""))])
    assert Wifi(run=run).state() == "wifi off"


def test_monitor_updates_its_label_and_stops():
    states = iter(["wifi Home", "wifi off"])

    class Fake:
        def state(self):
            return next(states, "wifi off")

    monitor = WifiMonitor(Fake(), every_s=0.01)
    assert monitor.label == "wifi ..."
    monitor.start()
    deadline = time.time() + 2
    while monitor.label == "wifi ..." and time.time() < deadline:
        time.sleep(0.01)
    assert monitor.label in ("wifi Home", "wifi off")
    monitor.stop()
    assert not monitor._thread.is_alive()


def test_scan_remembers_why_it_failed_and_clears_it_on_success():
    run = FakeRun([("list", (1, "", "Error: Not authorized to control networking."))])
    wifi = Wifi(run=run)
    assert wifi.scan() == []
    assert "Not authorized" in wifi.last_error
    wifi._run = listing("Home:70:WPA2\n")
    assert wifi.scan()
    assert wifi.last_error is None


def test_the_state_poll_does_not_start_a_radio_scan():
    run = FakeRun([("ACTIVE,SSID", (0, "yes:Home\n", ""))])
    Wifi(run=run).state()
    argv = run.calls[0][0]
    assert argv[argv.index("--rescan") + 1] == "no"
