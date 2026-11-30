#!/bin/sh
# MiyooMeeni rebrand for cards installed before it:
# - network login onion/onion -> meeni/meeni (FTP, Samba, SSH, file browser)
# - hotspot name/password, FTP greeting
# - RetroArch menu theme preset and wallpaper renamed
# - removed Onion-branded media, renamed music files and the Quick Guide app
# Safe to run more than once; settings the user changed are left alone.

sd=/mnt/SDCARD
cfg=$sd/.tmp_update/config

# --- network login --------------------------------------------------------
if [ -f $cfg/passwd ]; then
    # default hash of "onion" -> hash of "meeni"; a custom hash is kept as is
    sed -i 's#^onion:a8wphFnlBn9kM:#meeni:mmUxWz737VNY6:#; s#^onion:#meeni:#' $cfg/passwd
fi
[ -f $cfg/group ] && sed -i 's#^oniongroup:#meenigroup:#' $cfg/group
if [ "$(cat $cfg/.password.txt 2> /dev/null)" = "onion" ]; then
    printf 'meeni' > $cfg/.password.txt
fi
[ -f $cfg/smb.conf ] && sed -i 's#valid users = onion#valid users = meeni#; s#^\#\# Onion smb.conf#\#\# MiyooMeeni smb.conf#' $cfg/smb.conf
for f in $cfg/bftpd.conf $cfg/bftpdauth.conf; do
    [ -f "$f" ] || continue
    sed -i 's#HELLO_STRING="Onion ftp at %i ready."#HELLO_STRING="MiyooMeeni ftp at %i ready."#' "$f"
    sed -i 's#^ALIAS="onion"#ALIAS="meeni"#; s#^user onion {#user meeni {#' "$f"
done

# --- hotspot (only the shipped defaults) -----------------------------------
if [ -f $cfg/hostapd.conf ]; then
    sed -i 's#^ssid=MiyooMini+APOnionOS$#ssid=MiyooMeeni-AP#; s#^wpa_passphrase=onionos+$#wpa_passphrase=miyoomeeni#' $cfg/hostapd.conf
fi

# --- file browser: re-apply branding on next boot --------------------------
rm -f $cfg/filebrowser/.branded

# --- RetroArch menu theme ---------------------------------------------------
for f in $sd/RetroArch/.retroarch/retroarch.cfg $sd/Saves/*/config/*/*.cfg; do
    [ -f "$f" ] || continue
    grep -q 'rgui/Onion.cfg' "$f" && sed -i 's#rgui/Onion.cfg#rgui/MiyooMeeni.cfg#' "$f"
done
rm -f $sd/RetroArch/.retroarch/assets/rgui/Onion.cfg
rm -f $sd/RetroArch/.retroarch/assets/rgui/wallpaper/onion.png
ra=$sd/RetroArch/.retroarch/retroarch.cfg
if [ -f $ra ]; then
    sed -i 's#^netplay_nickname = "0nion"$#netplay_nickname = "Meeni"#' $ra
    sed -i 's#^netplay_nickname = "0nion - \(.*\)"$#netplay_nickname = "Meeni - \1"#' $ra
fi

# --- media, music and apps --------------------------------------------------
# the arcade tutorial video was Onion-branded; a text tip replaces it
rm -f "$sd/Media/Videos/Onion/Mame2003Plus Save State Tutorial.mp4"
rmdir "$sd/Media/Videos/Onion" 2> /dev/null
rm -f "$sd/Media/PDF/Onion/PDF Reader Shortcuts & Onion Wiki.pdf"
rmdir "$sd/Media/PDF/Onion" 2> /dev/null
for n in 01 02; do
    old="$sd/Media/Music/Onion music theme - $n.mp3"
    [ -f "$old" ] && mv -f "$old" "$sd/Media/Music/MiyooMeeni music theme - $n.mp3"
done

# the Quick Guide now lives in App/Manual (installed with the system)
[ -d "$sd/App/Manual" ] && rm -rf "$sd/App/Onion_Manual"

nds=$sd/Emu/NDS/config/drastic.cfg
[ -f $nds ] && sed -i 's#^firmware.username = Onion$#firmware.username = Meeni#' $nds

for f in $sd/Saves/*/saves/README.txt $sd/Saves/*/states/README.txt; do
    [ -f "$f" ] && sed -i 's#^Onion help file#MiyooMeeni help file#' "$f"
done

sync
