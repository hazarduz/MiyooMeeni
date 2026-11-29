#!/bin/sh
# RomM Sync - on-device menu (runs inside the st terminal)
appdir=$(cd "$(dirname "$0")" && pwd)
. /mnt/SDCARD/.tmp_update/script/miyoomeeni/common.sh

run() {
    mm_header "RomM Sync"
    sh "$appdir/romm.sh" "$@"
    mm_pause
}

while :; do
    c=$(mm_menu "RomM Sync" "A: select   B: exit" \
        "Sync saves (both ways)" \
        "Upload saves to RomM" \
        "Download saves from RomM" \
        "Download games" \
        "Test connection" \
        "Exit")
    case "$c" in
        "Sync saves (both ways)") run sync ;;
        "Upload saves to RomM") run push ;;
        "Download saves from RomM") run pull ;;
        "Download games") sh "$appdir/romm.sh" browse || mm_pause ;;
        "Test connection") run test ;;
        *) break ;;
    esac
done
