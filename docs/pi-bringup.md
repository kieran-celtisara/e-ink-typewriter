# Pi Zero 2 W bring-up (Phase 1, step 1)

Goal: Pi boots, joins WiFi, and answers over SSH. Screen comes after this.
Full research: https://claude.ai/artifact/WUPBUrFPN9opvipc1kQNPB

Hardware: Raspberry Pi Zero 2 W starter kit (piShop) + Waveshare 6" HD e-Paper kit (IT8951).

## Before you start
- [ ] Does the Pi have a soldered 40-pin header? (Needed later for the screen's driver board. Not needed for this step.)
- [ ] microSD card + a way to plug it into the Mac (SD slot or USB reader)
- [ ] Power supply from the kit, plugged into the Pi's **PWR IN** micro-USB port (the one nearer the corner)

## 1. Flash the SD card
1. Install Raspberry Pi Imager (`brew install --cask raspberry-pi-imager`).
2. Device: **Raspberry Pi Zero 2 W**. OS: **Raspberry Pi OS Lite (64-bit)** (under "Raspberry Pi OS (other)"). Storage: the SD card.
3. In the customisation settings:
   - Hostname: `typewriter` (so `typewriter.local` works)
   - Username and password: your choice
   - WiFi: your 2.4 GHz network (the Zero 2 W has no 5 GHz) and country
   - Services: enable SSH
4. Write, then eject.

## 2. First boot
1. SD card into the Pi, then power on. First boot takes a few minutes.
2. Green LED flickers during boot, then settles.

## 3. Connect
```bash
ssh <username>@typewriter.local
```
If `.local` does not resolve, find the Pi's IP in your router's device list.

## 4. Enable SPI (for the screen)
```bash
sudo raspi-config nonint do_spi 0
sudo reboot
```

Done when: you can SSH in and `ls /dev/spidev*` lists devices.

## 5. Waveshare demo and a "clear only" mode

Build (on the Pi): see Waveshare wiki, "Working with Raspberry Pi (SPI)". Repo: github.com/waveshare/IT8951-ePaper, folder `Raspberry`.
Run: `sudo ./epd -2.81 0` (VCOM -2.81 is printed on this panel's orange cable label; mode 0).

`main()` already clears the panel to white (INIT mode) right after init, before any demo image. To wipe without running the demo, patch `examples/main.c` so mode 9 exits right after that clear:

```bash
cd ~/IT8951-ePaper/Raspberry
perl -0pi -e 's/(EPD_IT8951_Clear_Refresh\(Dev_Info, Init_Target_Memory_Addr, INIT_Mode\);)/$1\n\tif (epd_mode == 9) { EPD_IT8951_Sleep(); DEV_Delay_ms(5000); DEV_Module_Exit(); return 0; }/' examples/main.c
sudo make clean && sudo make -j4
sudo ./epd -2.81 9      # wipes the screen to white and exits
```

Note: if the demo's start-up clear does not change the panel, updates are not reaching it (check the adapter board / cable connection first).
