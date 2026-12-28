#!/bin/bash
# starts one private screen + sound server + Audacity. usage: session.sh start|stop <work folder>
# settings come from the environment: UI (GDK_SCALE), DPI, DISP, SCREEN, JP (JACK period)
set -u; : "${2:?a fresh work folder is needed}"
here=$(cd "$(dirname "$0")" && pwd); cmd=$1; W=$2
if [ "$cmd" = stop ]; then
  for n in aud ob jack xvfb; do [ -f "$W/$n.pid" ] && kill "$(cat "$W/$n.pid")" 2>/dev/null; rm -f "$W/$n.pid"; sleep .3; done
  exit 0
fi
UI=${UI:-2}; DPI=${DPI:-96}; DISP=${DISP:-:87}; SCREEN=${SCREEN:-2400x1900}; JP=${JP:-1024}
mkdir -p "$W/tmp" "$W/home/.config/audacity" "$W/home/.config/gtk-3.0" "$W/home/.config/openbox" "$W/run"; chmod 700 "$W/run"
export HOME=$W/home XDG_RUNTIME_DIR=$W/run DISPLAY=$DISP NO_AT_BRIDGE=1 LANG=en_US.UTF-8 LC_ALL=C.UTF-8
unset XDG_CONFIG_HOME XDG_DATA_HOME XDG_CACHE_HOME
cp "$here/openbox.xml" "$HOME/.config/openbox/rc.xml"
mkdir -p "$HOME/.themes/Dark2x"; cp -r "$here/theme/openbox-3" "$HOME/.themes/Dark2x/"
cp "$here/gtk.ini" "$HOME/.config/gtk-3.0/settings.ini"
# without a finished list of plug-ins Audacity starts a second copy of itself to make it, and that one takes over the script pipe
cp "$here/pluginregistry.cfg" "$HOME/.config/audacity/"
cp "$here/gtk.css" "$HOME/.config/gtk-3.0/gtk.css"
( sed "s#@W@#$W#" "$here/audacity.cfg"
  echo "[ModulePath]"; for m in aup pcm script-pipe; do echo "mod-$m=/usr/lib/audacity/modules/mod-$m.so"; done
  echo "[ModuleDateTime]"; for m in aup pcm script-pipe; do echo "mod-$m=$(date -r /usr/lib/audacity/modules/mod-$m.so +%Y-%m-%dT%H:%M:%S)"; done
) > "$HOME/.config/audacity/audacity.cfg"
for kv in ${SPEC:-}; do sed -i "s#^${kv%%=*}=.*#$kv#" "$HOME/.config/audacity/audacity.cfg"; done
run() { n=$1; shift; setsid "$@" >"$W/$n.log" 2>&1 </dev/null & echo $! >"$W/$n.pid"; }
run xvfb Xvfb "$DISP" -screen 0 "${SCREEN}x24" -dpi "$DPI" -nocursor
for i in $(seq 50); do xdotool getdisplaygeometry >/dev/null 2>&1 && break; sleep .1; done
echo "Xft.dpi: $DPI" | xrdb -merge 2>/dev/null
run ob openbox
run jack jackd -r -n default -d dummy -r ${JR:-96000} -p "$JP"
for i in $(seq 50); do jack_lsp >/dev/null 2>&1 && break; sleep .2; done
rm -f /tmp/audacity_script_pipe.to.0 /tmp/audacity_script_pipe.from.0
GDK_SCALE=$UI run aud audacity
for i in $(seq 300); do [ /tmp/audacity_script_pipe.from.$(id -u) -nt "$W/aud.pid" ] && xdotool search --onlyvisible --name '^(Audacity|beat)$' >/dev/null 2>&1 && break; sleep .1; done
sleep 2
