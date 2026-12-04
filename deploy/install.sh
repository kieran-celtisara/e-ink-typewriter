#!/usr/bin/env bash
# Run once on the Pi as the normal user (it asks for your password to use sudo):
#   ssh -t kbondy@typewriter.local 'bash ~/e-ink-typewriter/deploy/install.sh'
set -euo pipefail

if [ "$(id -u)" -eq 0 ]; then
    echo "Run this as your normal user, not root; it calls sudo itself." >&2
    exit 1
fi

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# The shutdown rule: check the file is valid before it can lock sudo.
sudo visudo -cf "$HERE/typewriter-shutdown.sudoers"
sudo cp "$HERE/typewriter-shutdown.sudoers" /etc/sudoers.d/typewriter-shutdown
sudo chmod 440 /etc/sudoers.d/typewriter-shutdown
echo "Installed the password-free shutdown rule."

# The boot service.
sudo cp "$HERE/typewriter.service" /etc/systemd/system/typewriter.service
sudo systemctl daemon-reload
sudo systemctl enable --now typewriter
echo "Installed the typewriter service; it starts at every boot."
echo "Logs: journalctl -u typewriter -f"
