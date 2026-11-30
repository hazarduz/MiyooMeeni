# MiyooMeeni

Custom firmware for the **Miyoo Mini / Mini+**: RetroArch and standalone
emulators, GameSwitcher, Tweaks, Package Manager, play activity and Wi-Fi
tools, plus:

| Feature | Where | What it does |
|---|---|---|
| **MiyooMeeni theme** | `Themes/MiyooMeeni` | New default theme (navy / coral / mint), drawn from code in `tools/theme/generate_theme.py` |
| **RomM Sync** | Apps > RomM Sync | Two-way save sync with your [RomM](https://github.com/rommapp/romm) server, plus browsing and downloading games from it |
| **Game Downloader** | Apps > Game Downloader | Runs downloader plugins (`*.sh`) dropped into `App/GameDownloader/scripts/` |

It runs entirely from the SD card. The internal flash is not
modified, so removing the card returns the device to stock.

## Installing

1. Format a microSD card as **FAT32**.
2. Extract the `MiyooMeeni-v*.zip` release onto the card root.
3. Put the card in the device and power on. The installer runs once.

## RomM Sync

1. On your computer, copy `App/RomMSync/romm.conf.example` to
   `App/RomMSync/romm.conf` and fill in `ROMM_URL` and either `ROMM_TOKEN`
   or `ROMM_USER` / `ROMM_PASS`.
2. On the device, turn on Wi-Fi and open **Apps > RomM Sync**.
3. Use **Test connection** first, then **Sync saves**.

How it matches things up:

* Each `Roms/<FOLDER>` is linked to a RomM platform through
  `.tmp_update/script/miyoomeeni/platforms.map` (e.g. `GBA` -> `gba`,
  `FC` -> `nes`, `MD` -> `genesis`).
* A game is matched by file name: `Roms/GBA/Metroid.gba` matches the RomM
  game whose file is `Metroid.gba`.
* Saves are RetroArch `.srm`/`.sav` files in
  `Saves/CurrentProfile/saves/<core>/`. The newer copy wins; the overwritten
  local file is kept as `<name>.rommbak`.
* Auto save states can be synced too (`ROMM_SYNC_STATES=1`).

It can also run from a terminal or another script:

```sh
sh /mnt/SDCARD/App/RomMSync/romm.sh sync          # all systems
sh /mnt/SDCARD/App/RomMSync/romm.sh push GBA GB   # upload only, two systems
```

The device clock decides which save is newer, so turn on network time in
Tweaks (the Mini+ keeps time with its RTC).

## Game Downloader plugins

Drop a `.sh` file into `App/GameDownloader/scripts/` and it appears in the
menu. Plugins get shared helpers for menus, downloads, extraction and ROM
folder lookup. See [`static/build/App/GameDownloader/README.md`](static/build/App/GameDownloader/README.md).

## Building

Builds use the Miyoo Mini toolchain container:

```sh
git submodule update --init --recursive
docker run --rm -v "$PWD":/root/workspace -w /root/workspace \
    aemiii91/miyoomini-toolchain:latest \
    bash -c "source /root/.bashrc && make release"
# -> release/MiyooMeeni-v<version>.zip
```

To restyle the theme, edit the palette at the top of
`tools/theme/generate_theme.py` and run `python3 tools/theme/generate_theme.py`
(needs Pillow).

## Default network login

FTP, Samba and the web file manager use **meeni / meeni**. The Wi-Fi hotspot
is `MiyooMeeni-AP` with password `miyoomeeni`.

To redraw the system artwork (boot screen, installer, Quick Guide) after
changing the palette, run `python3 tools/theme/generate_branding.py`.

## Updates

The built-in updater (Apps > MiyooMeeni OTA update) checks this repository's
GitHub releases for a `MiyooMeeni-v*.zip` asset. It only works if the
repository (or its releases) is public.

## Credits and license

MiyooMeeni is a derivative of **Onion OS** by the Onion team and
contributors (https://github.com/OnionUI/Onion), licensed under the
**GNU GPL v3** (see `LICENSE`). Bundled emulators, cores, tools and music
keep their own licenses and credits.
