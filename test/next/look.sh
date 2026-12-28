#!/bin/sh
# look.sh NAME SECONDS PROBE [SCENARIO LINE ...]: one run in the pinesy harness, with a Lua probe.
# IK_HARNESS is the folder of pinesy-harness, IK_BUILD is release or debug. Prints the folder of the run.
: "${IK_HARNESS:?the folder of pinesy-harness}"
here=$(cd "$(dirname "$0")" && pwd); root=$(cd "$here/../.." && pwd)
name=$1; seconds=$2; probe=$3; shift 3
build=$root/build/${IK_BUILD:-release}
mkdir -p "$root/build/test"; [ -f "$root/build/test/ik.dsk" ] || cp "$root/original/International Karate.dsk" "$root/build/test/ik.dsk"
scn="$root/build/test/$name.scn"
{
    echo "put $build/InternationalKarate.nex /ik/ik.nex"
    echo "put $root/build/test/ik.dsk /ik/ik.dsk"       # the harness takes no name with a space
    echo 'autostart .cd "/ik"'
    echo 'autostart MOVE "ik.dsk" TO "International Karate.dsk"'
    echo 'autostart .nexload ik.nex'
    echo no-network
    echo mame -nothrottle
    echo "seconds $seconds"
    echo timeout 100
    for l in "$@"; do echo "$l"; done
} > "$scn"
IK_MAP="$build/tmp/InternationalKarate.map" PINESY_HARNESS_PROBE=$probe python3 "$IK_HARNESS/run.py" "$scn" | sed -n 's/^run dir *//p'
