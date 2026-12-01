#!/bin/sh
set -eu
HOST=${1:?host}
OUT=${2:-snapshots}/$HOST
CFG=${3:-/usr/local/etc/haproxy/haproxy.cfg}
HERE=$(cd "$(dirname "$0")" && pwd)
rm -rf "$OUT" && mkdir -p "$OUT"

"$HERE/jssh.py" --sudo --host "$HOST" '
cd /tmp && rm -rf hasnap && mkdir hasnap
for c in $(docker ps --format "{{.Names}} {{.Image}}" | awk "/haproxy/{print \$1}"); do
  mkdir -p hasnap/$c
  docker exec $c cat '"$CFG"' > hasnap/$c/haproxy.cfg
  docker inspect $c --format "name={{.Name}}
image={{.Config.Image}}
started={{.State.StartedAt}}
restart={{.HostConfig.RestartPolicy.Name}}
ports={{range \$p,\$b := .HostConfig.PortBindings}}{{\$p}}->{{(index \$b 0).HostPort}} {{end}}
mounts={{range .Mounts}}{{.Source}}->{{.Destination}} {{end}}" > hasnap/$c/container.txt
  grep haproxy /proc/$(docker inspect -f {{.State.Pid}} $c)/mountinfo | cut -d" " -f4 | sed "s/^/mount_source_in_kernel=/" >> hasnap/$c/container.txt
  md5sum hasnap/$c/haproxy.cfg | cut -d" " -f1 | sed "s/^/running_cfg_md5=/" >> hasnap/$c/container.txt
done
tar czf - hasnap' | tar xzf - -C "$OUT" --strip-components=1

date -u +%FT%TZ > "$OUT/CAPTURED_AT"
grep -l '//deleted' "$OUT"/*/container.txt 2>/dev/null && echo "!! a container is running a config whose host file was replaced (stale inode)" || true
find "$OUT" -type f | sort
