#!/bin/sh
appdir=$(dirname "$0")
sysdir=/mnt/SDCARD/.tmp_update
cd "$sysdir"
pressMenu2Kill st &
./bin/st -q -e sh "$appdir/menu.sh"
pkill -9 pressMenu2Kill
