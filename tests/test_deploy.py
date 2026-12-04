import subprocess
from pathlib import Path

DEPLOY = Path(__file__).parent.parent / "deploy"


def test_service_runs_the_editor_on_the_panel_as_kbondy():
    unit = (DEPLOY / "typewriter.service").read_text()
    assert "User=kbondy" in unit
    assert "Restart=on-failure" in unit
    assert "WorkingDirectory=/home/kbondy/e-ink-typewriter" in unit
    assert (
        "ExecStart=/home/kbondy/e-ink-typewriter/.venv/bin/python -m typewriter "
        "--display it8951 --input evdev --dir /home/kbondy/writing"
    ) in unit
    assert "WantedBy=multi-user.target" in unit
    assert "network-online" not in unit  # writing works offline


def test_install_script_installs_service_and_sudo_rule():
    script = (DEPLOY / "install.sh").read_text()
    assert "/etc/systemd/system/typewriter.service" in script
    assert "/etc/sudoers.d/typewriter-shutdown" in script
    assert script.index("visudo -cf") < script.index("/etc/sudoers.d/typewriter-shutdown")
    assert "chmod 440" in script
    assert "systemctl enable --now typewriter" in script


def test_install_script_is_valid_bash():
    assert subprocess.run(["bash", "-n", str(DEPLOY / "install.sh")]).returncode == 0


def test_service_gives_up_quickly_if_the_panel_hangs_on_stop():
    assert "TimeoutStopSec=15" in (DEPLOY / "typewriter.service").read_text()


def test_setup_guide_covers_every_step():
    guide = (DEPLOY / "setup-drive.md").read_text()
    for needle in ['brew install rclone', 'rclone authorize "drive"', "rclone config", "gdrive",
                   "scope", "python -m typewriter.sync --init", "apt install rclone", "rclone version"]:
        assert needle in guide, needle


def test_checklist_covers_drive():
    text = (Path(__file__).parent.parent / "docs" / "pi-acceptance-checklist.md").read_text()
    for needle in ["sync setup", "conflict", "delete", "sync off"]:
        assert needle in text, needle
