#!/bin/sh
# MiyooMeeni shared shell helpers.
# Source this file:  . /mnt/SDCARD/.tmp_update/script/miyoomeeni/common.sh
#
# Used by the Game Downloader and RomM Sync apps, and available to
# user-provided downloader scripts. Keep it POSIX/busybox-ash compatible.

MM_SD=${MM_SD:-/mnt/SDCARD}
MM_SYSDIR="$MM_SD/.tmp_update"
MM_LIBDIR="$MM_SYSDIR/script/miyoomeeni"
MM_ROMS_DIR="$MM_SD/Roms"
MM_BIOS_DIR="$MM_SD/BIOS"
MM_SAVES_DIR="$MM_SD/Saves/CurrentProfile/saves"
MM_STATES_DIR="$MM_SD/Saves/CurrentProfile/states"
MM_PLATFORMS_MAP="$MM_LIBDIR/platforms.map"
MM_TMP_DIR="${MM_TMP_DIR:-$MM_SD/.tmp_update/tmp/miyoomeeni}"
MM_LOG_DIR="$MM_SYSDIR/logs"

export PATH="$MM_SYSDIR/bin:$PATH"
export LD_LIBRARY_PATH="/lib:/config/lib:/mnt/SDCARD/miyoo/lib:$MM_SYSDIR/lib:$MM_SYSDIR/lib/parasyte:$LD_LIBRARY_PATH"
export MM_SD MM_SYSDIR MM_LIBDIR MM_ROMS_DIR MM_BIOS_DIR MM_SAVES_DIR \
    MM_STATES_DIR MM_PLATFORMS_MAP MM_TMP_DIR MM_LOG_DIR

mkdir -p "$MM_TMP_DIR" "$MM_LOG_DIR" 2>/dev/null

# ---------------------------------------------------------------- output ---

mm_log() {
    # mm_log <logname> <message...>
    local _name
    _name=$1
    shift
    echo "$(date '+%Y-%m-%d %H:%M:%S') $*" >> "$MM_LOG_DIR/$_name.log"
}

mm_header() {
    clear
    echo "=============================================="
    echo "  $*"
    echo "=============================================="
}

mm_pause() {
    echo
    printf '%s' "${1:-Press A to continue}"
    read -n 1 -s -r _ 2>/dev/null || read _
    echo
}

# mm_menu <title> <footer> <option>...   -> prints chosen option (empty on B)
mm_menu() {
    local _footer _o _opts _title
    _title=$1
    _footer=$2
    shift 2
    _opts=""
    for _o in "$@"; do
        if [ -z "$_opts" ]; then _opts="$_o"; else _opts="$_opts
$_o"; fi
    done
    printf '%s\n' "$_opts" | "$MM_SYSDIR/script/shellect.sh" -t "$_title" -b "$_footer"
}

# mm_menu_stdin <title> <footer>   (options on stdin, one per line)
mm_menu_stdin() {
    "$MM_SYSDIR/script/shellect.sh" -t "$1" -b "$2"
}

# mm_confirm <message>  -> returns 0 for yes
mm_confirm() {
    local _c
    _c=$(mm_menu "$1" "A: select   B: cancel" "Yes" "No")
    [ "$_c" = "Yes" ]
}

# ---------------------------------------------------------------- network --

mm_has_network() {
    # Up when there is a default route (Wi-Fi connected) or wlan0 has an IPv4.
    ip route 2>/dev/null | grep -q '^default' && return 0
    ip -4 addr show wlan0 2>/dev/null | grep -q "inet "
}

mm_require_network() {
    if ! mm_has_network; then
        echo
        echo "No network connection."
        echo "Turn on Wi-Fi in Settings > Network and try again."
        mm_pause
        return 1
    fi
    return 0
}

# mm_download <url> <dest> [extra curl args...]
# Downloads to <dest>.part with a progress bar, then renames on success.
mm_download() {
    local _dest _url
    _url=$1
    _dest=$2
    shift 2
    mkdir -p "$(dirname "$_dest")"
    if curl -k -L --fail --retry 2 --connect-timeout 15 -# -o "$_dest.part" "$@" "$_url"; then
        mv -f "$_dest.part" "$_dest"
        return 0
    fi
    rm -f "$_dest.part"
    return 1
}

# ------------------------------------------------------------- filesystem --

# mm_extract <archive> <dest_dir>   (zip / 7z / rar via bundled 7z)
mm_extract() {
    mkdir -p "$2"
    7z x -y -o"$2" "$1" > /dev/null
}

mm_free_mb() {
    df -m "$MM_SD" 2>/dev/null | awk 'NR==2 {print $4}'
}

# Force MainUI to rebuild the game list of a ROM folder (or all of them).
mm_refresh_roms() {
    if [ -n "$1" ]; then
        rm -f "$MM_ROMS_DIR/$1/"*_cache6.db 2>/dev/null
    else
        rm -f "$MM_ROMS_DIR/"*/*_cache6.db 2>/dev/null
    fi
}

# ------------------------------------------------------------- platforms ---

# Print map lines without comments: FOLDER|slugs|savedir
mm_platforms() {
    grep -v '^#' "$MM_PLATFORMS_MAP" | grep '|'
}

# mm_folder_for_slug <romm-or-common-slug>  -> Roms folder name
mm_folder_for_slug() {
    mm_platforms | awk -F'|' -v s="$1" '
        { n = split($2, a, ",");
          for (i = 1; i <= n; i++) if (a[i] == s) { print $1; exit } }'
}

# mm_slugs_for_folder <FOLDER>  -> comma separated slugs
mm_slugs_for_folder() {
    mm_platforms | awk -F'|' -v f="$1" '$1 == f { print $2; exit }'
}

# mm_savedir_for_folder <FOLDER>  -> RetroArch save sub folder
mm_savedir_for_folder() {
    mm_platforms | awk -F'|' -v f="$1" '$1 == f { print $3; exit }'
}

# mm_rom_dir <slug-or-folder>  -> absolute ROM directory (created if needed)
mm_rom_dir() {
    local _f
    _f=$(mm_folder_for_slug "$1")
    if [ -z "$_f" ]; then
        _f=$(echo "$1" | tr 'a-z' 'A-Z')
        [ -z "$(mm_slugs_for_folder "$_f")" ] && _f=""
    fi
    [ -z "$_f" ] && return 1
    mkdir -p "$MM_ROMS_DIR/$_f"
    echo "$MM_ROMS_DIR/$_f"
}

# ------------------------------------------------------------------ misc ---

# Convert an ISO-8601 timestamp (2024-05-01T12:34:56.123+00:00) to epoch.
mm_iso_to_epoch() {
    local _d
    _d=$(echo "$1" | sed -E 's/\.[0-9]+//; s/(Z|[+-]00:?00)$//; s/T/ /')
    date -u -d "$_d" +%s 2>/dev/null || date -u -D '%Y-%m-%d %H:%M:%S' -d "$_d" +%s 2>/dev/null || echo 0
}

mm_mtime() {
    stat -c %Y "$1" 2>/dev/null || echo 0
}

mm_urlencode() {
    # Percent-encode a string for use in a URL path segment or query value.
    jq -rn --arg s "$1" '$s|@uri'
}
