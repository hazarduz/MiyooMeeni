#!/bin/sh
# Game Downloader - lists downloader plugins and runs the chosen one.
#
# Plugins are *.sh files in App/GameDownloader/scripts/. Each one runs in
# this terminal with the MiyooMeeni helpers already loaded (see README.md).
appdir=$(cd "$(dirname "$0")" && pwd)
. /mnt/SDCARD/.tmp_update/script/miyoomeeni/common.sh

MM_DOWNLOADER_DIR="$appdir"
MM_SCRIPTS_DIR="$appdir/scripts"
export MM_DOWNLOADER_DIR MM_SCRIPTS_DIR

# "# name: ..." header line, or the file name
plugin_name() {
    n=$(sed -n 's/^# *name: *//p' "$1" | head -1)
    [ -n "$n" ] && echo "$n" || basename "$1" .sh
}

while :; do
    list=""
    for f in "$MM_SCRIPTS_DIR"/*.sh; do
        [ -f "$f" ] || continue
        list="$list$(plugin_name "$f")|$f
"
    done

    if [ -z "$list" ]; then
        mm_header "Game Downloader"
        echo "No downloader scripts installed."
        echo
        echo "Copy a .sh downloader into:"
        echo "  App/GameDownloader/scripts/"
        echo "on the SD card, then open this app again."
        mm_pause
        exit 0
    fi

    pick=$(printf '%s' "$list" | cut -d'|' -f1 | mm_menu_stdin "Game Downloader" "A: run   B: exit")
    [ -z "$pick" ] && exit 0
    script=$(printf '%s' "$list" | awk -F'|' -v n="$pick" '$1 == n { print $2; exit }')

    mm_header "$pick"
    if grep -q '^# *network: *required' "$script" && ! mm_require_network; then
        continue
    fi
    mm_log downloader "run $script"
    # $0 inside the plugin is its own path; helpers from common.sh are loaded
    ( cd "$MM_SCRIPTS_DIR" &&
        sh -c '. "$MM_LIBDIR/common.sh"; . "$0"' "$script" )
    rc=$?
    mm_log downloader "exit $rc $script"
    mm_refresh_roms
    sync
    echo
    [ $rc -eq 0 ] && echo "Finished." || echo "Script ended with error $rc."
    mm_pause
done
