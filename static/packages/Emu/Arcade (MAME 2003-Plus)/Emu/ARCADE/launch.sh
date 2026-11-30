#!/bin/sh

sysdir=/mnt/SDCARD/.tmp_update
savedir=/mnt/SDCARD/Saves/CurrentProfile/saves

echo $0 $*
progdir=`dirname "$0"`
homedir=`dirname "$1"`

# Arcade save state tip (shown on the first launch only)

if ! [ -f "$savedir/MAME 2003-Plus/.mame2003plusTutorialDone" ]; then
	mkdir -p "$savedir/MAME 2003-Plus"
	$sysdir/bin/infoPanel --title "Arcade save states" --message "Your progress is saved automatically\nwhen you quit an arcade game,\nbut it is not restored automatically.\n \nTo continue: once the game is running,\npress MENU + SELECT, open Save States,\nchoose the state slot and select Load State."
	touch "$savedir/MAME 2003-Plus/.mame2003plusTutorialDone"
fi

cd /mnt/SDCARD/RetroArch/
HOME=/mnt/SDCARD/RetroArch/ $progdir/../../RetroArch/retroarch -v -L $progdir/../../RetroArch/.retroarch/cores/mame2003_plus_libretro.so "$1"
