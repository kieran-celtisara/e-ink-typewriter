# Set up Google Drive sync (one time)

The Pi syncs `~/writing` with the folder `typewriter` in the root of your My Drive. Google needs a browser to sign in, so you sign in on your Mac and give the Pi the result.

## 1. Install rclone

On your Mac:

```bash
brew install rclone
```

On the Pi (it needs version 1.66 or newer):

```bash
ssh -t kbondy@typewriter.local 'sudo apt install rclone && rclone version'
```

If `rclone version` shows something older than 1.66, install the current one instead:
`curl https://rclone.org/install.sh | sudo bash` (run on the Pi).

## 2. Sign in to Google on your Mac

```bash
rclone authorize "drive"
```

A browser opens. Sign in and allow access. The Terminal then prints a block starting with `{"access_token"...`. Copy that whole line.

## 3. Create the remote on the Pi

```bash
ssh -t kbondy@typewriter.local rclone config
```

Choose `n` (new remote), name it **gdrive**, type **drive** (Google Drive). Leave client id and secret empty. For the scope choose **1** (full access, `drive`): the narrower scopes cannot see files you create elsewhere. Leave the rest as default, answer **n** to "Use auto config?" and paste the token block from step 2 when asked. Answer **n** to "Configure as team drive".

## 4. Create the folder and do the first sync

```bash
ssh -t kbondy@typewriter.local 'sudo systemctl stop typewriter; rclone mkdir gdrive:typewriter && cd ~/e-ink-typewriter && git pull && .venv/bin/python -m typewriter.sync --init'
```

This first sync merges what is on the Pi with what is in the Drive folder; if the same file exists on both sides, the newer copy wins. Check both look right first. The editor is stopped for this step so it cannot start its own sync at the same time. The editor never runs this step on its own: until it has been run, the top bar shows `sync setup`.

## 5. Restart the editor

```bash
ssh -t kbondy@typewriter.local 'sudo systemctl restart typewriter'
```

From then on the editor syncs by itself 2 minutes after saves, when WiFi connects, and every 10 minutes while connected. Ctrl+Y syncs right away.

## What you will see

- `sync 14:02` last good sync, `sync ...` running, `sync off` offline or clock not yet set, `sync !` an error or a conflict, `sync setup` first sync not done yet.
- If the same file changes on both sides between syncs, rclone keeps both and renames them `note.md.conflict1` and `note.md.conflict2`. The original name disappears until you next save, and the top bar shows `sync !` for a while. Both copies show in the Open list.
- If Drive changes the file you are writing while you have unsaved edits, the next save keeps Drive's version next to yours as `note.md.drive`, and the status says so. Nothing is lost.
- If you delete a file and the folder is small, the sync after a delete is told to go ahead, because rclone's delete safety (25% of files) would otherwise block deleting one of a few files.
- Ctrl+D on the Open screen deletes a file (after you confirm). It moves to a hidden `.trash` folder on the Pi and the next sync deletes it on Drive too. Drive's own trash can bring it back.
