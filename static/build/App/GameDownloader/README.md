# Game Downloader plugins

Put downloader scripts (`*.sh`) in `App/GameDownloader/scripts/` on the SD card.
Each one appears in the Game Downloader menu and runs in a terminal window.

## Optional header lines

```sh
# name: My downloader        # label shown in the menu (default: file name)
# network: required          # stop with a message if Wi-Fi is off
```

## Environment

| Variable           | Value                                      |
|--------------------|--------------------------------------------|
| `MM_ROMS_DIR`      | `/mnt/SDCARD/Roms`                         |
| `MM_BIOS_DIR`      | `/mnt/SDCARD/BIOS`                         |
| `MM_TMP_DIR`       | scratch space on the SD card               |
| `MM_SCRIPTS_DIR`   | this scripts folder                        |
| `MM_PLATFORMS_MAP` | system/folder map (`FOLDER|slugs|savedir`) |

`curl`, `wget`, `jq`, `7z` and `sqlite3` are on the `PATH`.

## Helper functions

| Function                          | Does                                           |
|-----------------------------------|------------------------------------------------|
| `mm_menu TITLE FOOTER OPT...`     | list menu, prints the chosen option            |
| `mm_menu_stdin TITLE FOOTER`      | same, options read from stdin                  |
| `mm_confirm MESSAGE`              | Yes/No menu, returns 0 on Yes                  |
| `mm_header TEXT` / `mm_pause`     | clear screen with a title / wait for a button  |
| `mm_download URL DEST [curl args]`| download with progress bar                     |
| `mm_extract ARCHIVE DIR`          | unpack zip/7z/rar                              |
| `mm_rom_dir SLUG_OR_FOLDER`       | ROM folder for `gba`, `snes`, `psx`, `GBA`, ... |
| `mm_free_mb`                      | free space on the SD card in MB                |
| `mm_require_network`              | returns 1 (with message) if Wi-Fi is off       |
| `mm_urlencode TEXT`               | percent-encode a string                        |

Game lists are refreshed automatically after the script finishes.
See `scripts/example.sh.disabled` for a working template.
