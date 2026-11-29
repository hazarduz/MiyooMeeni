#!/bin/sh
# MiyooMeeni - RomM client
#
# Usage:
#   romm.sh test                     check the server and credentials
#   romm.sh sync   [FOLDER...]       two-way save sync (newest wins)
#   romm.sh push   [FOLDER...]       upload local saves that are newer
#   romm.sh pull   [FOLDER...]       download server saves that are newer
#   romm.sh browse                   interactive game downloader
#   romm.sh download FOLDER ROM_ID   download one game by its RomM id
#
# FOLDER is a /mnt/SDCARD/Roms folder name (GBA, FC, PS, ...). With no
# folder, every system that has ROMs on the SD card is synced.
#
# Configuration lives in romm.conf next to this script (see romm.conf.example).

APPDIR=$(cd "$(dirname "$0")" && pwd)
. /mnt/SDCARD/.tmp_update/script/miyoomeeni/common.sh

CONF="$APPDIR/romm.conf"
STATE="$APPDIR/.sync_state"
WORK="$MM_TMP_DIR/romm"
LOG=romm
mkdir -p "$WORK"

# ------------------------------------------------------------------ config -

load_config() {
    ROMM_URL=""
    ROMM_USER=""
    ROMM_PASS=""
    ROMM_TOKEN=""
    ROMM_SYNC_STATES=0
    ROMM_KEEP_BACKUPS=1
    if [ ! -f "$CONF" ]; then
        echo "Missing config: $CONF"
        echo
        echo "Copy romm.conf.example to romm.conf in"
        echo "App/RomMSync on the SD card and fill in"
        echo "your server address and login."
        return 1
    fi
    # shellcheck disable=SC1090
    . "$CONF"
    ROMM_URL=$(echo "$ROMM_URL" | sed 's#/*$##')
    if [ -z "$ROMM_URL" ]; then
        echo "ROMM_URL is not set in romm.conf"
        return 1
    fi
    if [ -z "$ROMM_TOKEN" ] && [ -z "$ROMM_USER" ]; then
        echo "Set ROMM_TOKEN, or ROMM_USER and ROMM_PASS, in romm.conf"
        return 1
    fi
    return 0
}

# --------------------------------------------------------------------- api -

# api <METHOD> <path?query> [curl args...]  -> body on stdout, status in $API_STATUS
api() {
    local _m _out _p
    _m=$1
    _p=$2
    shift 2
    _out="$WORK/resp.$$"
    if [ -n "$ROMM_TOKEN" ]; then
        set -- -H "Authorization: Bearer $ROMM_TOKEN" "$@"
    else
        set -- -u "$ROMM_USER:$ROMM_PASS" "$@"
    fi
    API_STATUS=$(curl -k -s -X "$_m" --connect-timeout 10 -o "$_out" \
        -w '%{http_code}' -H "Accept: application/json" "$@" "$ROMM_URL/api$_p")
    cat "$_out" 2>/dev/null
    rm -f "$_out"
    case "$API_STATUS" in 2*) return 0 ;; esac
    mm_log $LOG "$_m $_p -> HTTP $API_STATUS"
    return 1
}

# api_download <path> <dest>
api_download() {
    if [ -n "$ROMM_TOKEN" ]; then
        mm_download "$ROMM_URL/api$1" "$2" -H "Authorization: Bearer $ROMM_TOKEN"
    else
        mm_download "$ROMM_URL/api$1" "$2" -u "$ROMM_USER:$ROMM_PASS"
    fi
}

cmd_test() {
    load_config || return 1
    mm_require_network || return 1
    echo "Server: $ROMM_URL"
    hb=$(curl -k -s --connect-timeout 10 "$ROMM_URL/api/heartbeat")
    ver=$(echo "$hb" | jq -r '.SYSTEM.VERSION // .VERSION // empty' 2>/dev/null)
    if [ -z "$hb" ]; then
        echo "Could not reach the server."
        return 1
    fi
    echo "RomM version: ${ver:-unknown}"
    if ! api GET "/platforms" > "$WORK/platforms.json"; then
        echo "Login failed (HTTP $API_STATUS)."
        echo "Check ROMM_USER/ROMM_PASS or ROMM_TOKEN."
        return 1
    fi
    echo "Login OK - $(jq 'length' "$WORK/platforms.json") platforms on server."
    return 0
}

# ------------------------------------------------------------- platforms --

# Writes $WORK/platforms.tsv:  FOLDER<TAB>platform_id<TAB>name<TAB>rom_count
fetch_platforms() {
    api GET "/platforms" > "$WORK/platforms.json" || {
        echo "Could not list platforms (HTTP $API_STATUS)"
        return 1
    }
    jq -r '.[] | [.id, .slug, (.fs_slug // ""), .name, (.rom_count // 0)] | @tsv' \
        "$WORK/platforms.json" > "$WORK/server_platforms.tsv"
    : > "$WORK/platforms.tsv"
    mm_platforms | while IFS='|' read -r folder slugs savedir; do
        for s in $(echo "$slugs" | tr ',' ' '); do
            line=$(awk -F'\t' -v s="$s" '$2 == s || $3 == s { print; exit }' \
                "$WORK/server_platforms.tsv")
            if [ -n "$line" ]; then
                echo "$line" | awk -F'\t' -v f="$folder" \
                    '{ printf "%s\t%s\t%s\t%s\n", f, $1, $4, $5 }' >> "$WORK/platforms.tsv"
                break
            fi
        done
    done
}

platform_id_for_folder() {
    awk -F'\t' -v f="$1" '$1 == f { print $2; exit }' "$WORK/platforms.tsv"
}

# Writes $WORK/roms_<pid>.tsv:  rom_id<TAB>fs_name_no_ext<TAB>fs_name<TAB>multi<TAB>size
fetch_roms() {
    local _count _limit _offset _out _pid _total
    _pid=$1
    _out="$WORK/roms_$_pid.tsv"
    : > "$_out"
    _offset=0
    _limit=250
    while :; do
        api GET "/roms?platform_ids=$_pid&platform_id=$_pid&limit=$_limit&offset=$_offset&order_by=name&order_dir=asc" \
            > "$WORK/roms_page.json" || return 1
        jq -r '(if type == "array" then . else .items end)[] |
            [.id, .fs_name_no_ext, .fs_name,
             ((.has_multiple_files // .multi // false) | tostring),
             (.fs_size_bytes // 0)] | @tsv' "$WORK/roms_page.json" >> "$_out"
        _count=$(jq '(if type == "array" then . else .items end) | length' "$WORK/roms_page.json")
        _total=$(jq 'if type == "array" then length else (.total // 0) end' "$WORK/roms_page.json")
        _offset=$((_offset + _limit))
        [ "$_count" -lt "$_limit" ] && break
        [ "$_offset" -ge "$_total" ] && break
    done
}

# ------------------------------------------------------------------ saves -

# Find the local save file for a ROM name (prefers the default core folder).
local_save_for() {
    local _base _ext _folder _name _sd
    _folder=$1
    _name=$2
    _ext=$3
    _base=$4
    _sd=$(mm_savedir_for_folder "$_folder")
    if [ -n "$_sd" ] && [ -f "$_base/$_sd/$_name.$_ext" ]; then
        echo "$_base/$_sd/$_name.$_ext"
        return
    fi
    find "$_base" -maxdepth 2 -type f -name "$_name.$_ext" 2>/dev/null | head -1
}

# ------------------------------------------------------------ sync state --
# STATE file lines: kind<TAB>rom_id<TAB>md5 at last sync<TAB>server updated_at
# It lets a sync tell "changed here" from "changed on the server" without
# trusting the device clock.

state_get() {
    awk -F'\t' -v k="$1" -v r="$2" '$1 == k && $2 == r { print $3 "\t" $4; exit }' \
        "$STATE" 2>/dev/null
}

state_set() {
    # state_set <kind> <rom_id> <md5> <updated_at>
    local _tmp
    _tmp="$STATE.tmp"
    awk -F'\t' -v k="$1" -v r="$2" '!($1 == k && $2 == r)' "$STATE" 2>/dev/null > "$_tmp"
    printf '%s\t%s\t%s\t%s\n' "$1" "$2" "$3" "$4" >> "$_tmp"
    mv -f "$_tmp" "$STATE"
}

md5() {
    md5sum "$1" 2>/dev/null | cut -d' ' -f1
}

upload_save() {
    # upload_save <kind:saves|states> <rom_id> <file> <emulator>
    # On success prints the server's updated_at for the new version.
    local _em _field _resp
    _field=saveFile
    [ "$1" = states ] && _field=stateFile
    _em=$(mm_urlencode "$4")
    _resp=$(api POST "/$1?rom_id=$2&emulator=$_em&overwrite=true" -F "$_field=@$3") || return 1
    echo "$_resp" | jq -r '.updated_at // empty' 2>/dev/null
}

download_save() {
    # download_save <kind> <save_id> <dest> [download_path]
    local _dp
    if [ "$ROMM_KEEP_BACKUPS" = 1 ] && [ -f "$3" ]; then
        cp -f "$3" "$3.rommbak"
    fi
    api_download "/$1/$2/content" "$3" && return 0
    # older RomM releases only expose the raw asset path
    [ -n "$4" ] || return 1
    case "$4" in /api/*) _dp=${4#/api} ;; *) _dp=$4 ;; esac
    api_download "$_dp" "$3"
}

# do_upload <kind> <rom_id> <file> <label>
do_upload() {
    local _upd
    if _upd=$(upload_save "$1" "$2" "$3" "$(basename "$(dirname "$3")")"); then
        state_set "$1" "$2" "$(md5 "$3")" "$_upd"
        echo "  ^ $4"
        UP=$((UP + 1))
    else
        echo "  ! upload failed: $4 (HTTP $API_STATUS)"
        FAIL=$((FAIL + 1))
    fi
}

# do_download <kind> <rom_id> <save_id> <dest> <download_path> <updated_at> <label>
do_download() {
    mkdir -p "$(dirname "$4")"
    if download_save "$1" "$3" "$4" "$5"; then
        state_set "$1" "$2" "$(md5 "$4")" "$6"
        echo "  v $7"
        DOWN=$((DOWN + 1))
    else
        echo "  ! download failed: $7"
        FAIL=$((FAIL + 1))
    fi
}

# sync_kind <mode: sync|push|pull> <kind: saves|states> <FOLDER> <pid>
sync_kind() {
    local _base _exts _folder _kind _mode _pid _romtsv _savedir
    local rom_id name fs_name multi size lfile remote sid rupd rfile rem rpath rhash
    local dir ext lmd5 rec rec_md5 rec_upd lchg rchg rtime ltime e
    _mode=$1
    _kind=$2
    _folder=$3
    _pid=$4
    if [ "$_kind" = saves ]; then
        _base=$MM_SAVES_DIR
        _exts="srm sav"
    else
        _base=$MM_STATES_DIR
        _exts="state.auto"
    fi
    _romtsv="$WORK/roms_$_pid.tsv"

    api GET "/$_kind?platform_id=$_pid" > "$WORK/$_kind.json" || {
        echo "  could not list $_kind (HTTP $API_STATUS)"
        return 1
    }
    # rom_id, id, updated_at, file_name, emulator, download_path, content_hash
    # newest first, so the first match per rom is the latest version
    jq -r 'sort_by(.updated_at) | reverse | .[] |
        [.rom_id, .id, .updated_at, .file_name, (.emulator // ""),
         (.download_path // ""), (.content_hash // "")] | @tsv' \
        "$WORK/$_kind.json" > "$WORK/$_kind.tsv"

    _savedir=$(mm_savedir_for_folder "$_folder")

    while IFS="$(printf '\t')" read -r rom_id name fs_name multi size; do
        [ -z "$rom_id" ] && continue
        # only games that are on this SD card
        [ -e "$MM_ROMS_DIR/$_folder/$fs_name" ] || continue

        lfile=""
        for e in $_exts; do
            lfile=$(local_save_for "$_folder" "$name" "$e" "$_base")
            [ -n "$lfile" ] && break
        done
        remote=$(awk -F'\t' -v r="$rom_id" '$1 == r { print; exit }' "$WORK/$_kind.tsv")

        # local only -> upload
        if [ -z "$remote" ]; then
            [ -n "$lfile" ] && [ "$_mode" != pull ] && do_upload "$_kind" "$rom_id" "$lfile" "$name"
            continue
        fi

        sid=$(echo "$remote" | cut -f2)
        rupd=$(echo "$remote" | cut -f3)
        rfile=$(echo "$remote" | cut -f4)
        rem=$(echo "$remote" | cut -f5)
        rpath=$(echo "$remote" | cut -f6)
        rhash=$(echo "$remote" | cut -f7)

        # server only -> download into the core's save folder
        if [ -z "$lfile" ]; then
            [ "$_mode" = push ] && continue
            dir=$_savedir
            [ -n "$rem" ] && [ -d "$_base/$rem" ] && dir=$rem
            [ -z "$dir" ] && continue
            ext=${rfile#"$name".}
            [ "$ext" = "$rfile" ] && ext=${_exts%% *}
            do_download "$_kind" "$rom_id" "$sid" "$_base/$dir/$name.$ext" "$rpath" "$rupd" "$name"
            continue
        fi

        # both sides have it
        lmd5=$(md5 "$lfile")
        if [ -n "$rhash" ] && [ "$lmd5" = "$rhash" ]; then
            state_set "$_kind" "$rom_id" "$lmd5" "$rupd"
            continue
        fi

        rec=$(state_get "$_kind" "$rom_id")
        if [ -n "$rec" ]; then
            rec_md5=$(echo "$rec" | cut -f1)
            rec_upd=$(echo "$rec" | cut -f2)
            lchg=0
            rchg=0
            [ "$lmd5" != "$rec_md5" ] && lchg=1
            [ "$rupd" != "$rec_upd" ] && rchg=1
            if [ $lchg = 0 ] && [ $rchg = 0 ]; then
                continue
            fi
            if [ $lchg = 1 ] && [ $rchg = 1 ]; then
                CONFLICT=$((CONFLICT + 1))
                echo "  * changed on both sides: $name (newest wins)"
            elif [ $lchg = 1 ]; then
                [ "$_mode" != pull ] && do_upload "$_kind" "$rom_id" "$lfile" "$name"
                continue
            else
                [ "$_mode" != push ] &&
                    do_download "$_kind" "$rom_id" "$sid" "$lfile" "$rpath" "$rupd" "$name"
                continue
            fi
        fi

        # first sync of this game, or a conflict: compare clocks
        ltime=$(mm_mtime "$lfile")
        rtime=$(mm_iso_to_epoch "$rupd")
        if [ "$ltime" -ge "$rtime" ]; then
            [ "$_mode" != pull ] && do_upload "$_kind" "$rom_id" "$lfile" "$name"
        else
            [ "$_mode" != push ] &&
                do_download "$_kind" "$rom_id" "$sid" "$lfile" "$rpath" "$rupd" "$name"
        fi
    done < "$_romtsv"
}

local_folders() {
    for d in "$MM_ROMS_DIR"/*/; do
        f=$(basename "$d")
        [ -n "$(mm_slugs_for_folder "$f")" ] || continue
        # skip empty folders (ignore image/cache files)
        find "$d" -maxdepth 1 -type f ! -name '*.db' ! -name '*.png' \
            ! -name '*.xml' ! -name '*.txt' 2>/dev/null | grep -q . || continue
        echo "$f"
    done
}

cmd_sync() {
    mode=$1
    shift
    load_config || return 1
    mm_require_network || return 1
    echo "Connecting to $ROMM_URL ..."
    fetch_platforms || return 1
    UP=0
    DOWN=0
    FAIL=0
    CONFLICT=0
    folders="$*"
    [ -z "$folders" ] && folders=$(local_folders)
    for folder in $folders; do
        pid=$(platform_id_for_folder "$folder")
        if [ -z "$pid" ]; then
            continue
        fi
        echo "[$folder]"
        fetch_roms "$pid" || {
            echo "  could not list games"
            continue
        }
        sync_kind "$mode" saves "$folder" "$pid"
        [ "$ROMM_SYNC_STATES" = 1 ] && sync_kind "$mode" states "$folder" "$pid"
    done
    sync
    echo
    echo "Done: $UP uploaded, $DOWN downloaded, $FAIL failed."
    [ "$CONFLICT" -gt 0 ] && echo "$CONFLICT changed on both sides (the newer copy was kept; see .rommbak files)."
    mm_log $LOG "$mode: up=$UP down=$DOWN fail=$FAIL conflict=$CONFLICT"
    [ "$FAIL" -eq 0 ]
}

# ----------------------------------------------------------------- browse -

download_rom() {
    # download_rom <FOLDER> <rom_id> <fs_name> <multi>
    local _dir _enc _zip _m
    _dir="$MM_ROMS_DIR/$1"
    mkdir -p "$_dir"
    _enc=$(mm_urlencode "$3")
    if [ "$4" = true ]; then
        # multi-file games come down as a zip; unpack into a sub folder
        _zip="$MM_TMP_DIR/$2.zip"
        api_download "/roms/$2/content/$_enc.zip" "$_zip" || return 1
        mm_extract "$_zip" "$_dir/$3" || return 1
        rm -f "$_zip"
        # RomM names the playlist after the zip ("Game.zip.m3u")
        for _m in "$_dir/$3"/*.zip.m3u; do
            [ -f "$_m" ] && mv -f "$_m" "${_m%.zip.m3u}.m3u"
        done
    else
        api_download "/roms/$2/content/$_enc" "$_dir/$3" || return 1
    fi
    mm_refresh_roms "$1"
}

cmd_browse() {
    load_config || return 1
    mm_require_network || return 1
    echo "Loading platforms ..."
    fetch_platforms || return 1
    while :; do
        choice=$(awk -F'\t' '$4 > 0 { printf "%s  (%s games)  [%s]\n", $3, $4, $1 }' \
            "$WORK/platforms.tsv" | mm_menu_stdin "RomM - choose a system" "A: open   B: back")
        [ -z "$choice" ] && return 0
        folder=$(echo "$choice" | sed -E 's/.*\[([^]]+)\]$/\1/')
        pid=$(platform_id_for_folder "$folder")
        mm_header "Loading games ..."
        fetch_roms "$pid" || continue
        while :; do
            list=$(awk -F'\t' -v d="$MM_ROMS_DIR/$folder" '{
                    mark = (system("[ -e \"" d "/" $3 "\" ]") == 0) ? "[x] " : "[ ] ";
                    printf "%s%s\n", mark, $3 }' "$WORK/roms_$pid.tsv")
            pick=$(printf '%s\n' "$list" | mm_menu_stdin "$folder - [x] = on SD card" "A: download   B: back")
            [ -z "$pick" ] && break
            fs_name=${pick#\[?\] }
            row=$(awk -F'\t' -v n="$fs_name" '$3 == n { print; exit }' "$WORK/roms_$pid.tsv")
            rom_id=$(echo "$row" | cut -f1)
            multi=$(echo "$row" | cut -f4)
            size=$(echo "$row" | cut -f5)
            mm_header "Download"
            echo "$fs_name"
            echo "Size: $((size / 1048576)) MB   Free: $(mm_free_mb) MB"
            echo
            if download_rom "$folder" "$rom_id" "$fs_name" "$multi"; then
                echo "Saved to Roms/$folder"
            else
                echo "Download failed."
            fi
            mm_pause
        done
    done
}

cmd_download() {
    # cmd_download <FOLDER> <rom_id>
    local _pid _row
    load_config || return 1
    mm_require_network || return 1
    fetch_platforms || return 1
    _pid=$(platform_id_for_folder "$1")
    [ -z "$_pid" ] && { echo "No RomM platform for $1"; return 1; }
    fetch_roms "$_pid" || return 1
    _row=$(awk -F'\t' -v r="$2" '$1 == r { print; exit }' "$WORK/roms_$_pid.tsv")
    [ -z "$_row" ] && { echo "Game $2 not found on $1"; return 1; }
    echo "Downloading $(echo "$_row" | cut -f3) ..."
    download_rom "$1" "$2" "$(echo "$_row" | cut -f3)" "$(echo "$_row" | cut -f4)"
}

# ------------------------------------------------------------------- main -

case "$1" in
    test) cmd_test ;;
    sync | push | pull)
        m=$1
        shift
        cmd_sync "$m" "$@"
        ;;
    browse) cmd_browse ;;
    download) cmd_download "$2" "$3" ;;
    *)
        sed -n '2,/^$/p' "$0"
        exit 1
        ;;
esac
