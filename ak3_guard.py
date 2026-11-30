import sys

GUARD = '''guard_device() {
  local want_name="RMX5200"
  local want_dev="RE6030L1"
  local want_pl="canoe"
  local got_name="$(getprop ro.product.name)"
  local got_dev="$(getprop ro.product.device)"
  local got_pl="$(getprop ro.board.platform)"
  ui_print "  设备校验: name=$got_name device=$got_dev platform=$got_pl"
  local dev_ok=0
  [ "$got_name" = "$want_name" ] && dev_ok=1
  [ "$got_dev" = "$want_dev" ] && dev_ok=1
  [ "$got_dev" = "$want_name" ] && dev_ok=1
  if [ "$dev_ok" != "1" ]; then
    ui_print "  !! 机型不符，拒绝刷入 !!"
    ui_print "  本包仅适用于 $want_name / $want_dev ($want_pl)"
    exit 1
  fi
  if [ "$got_pl" != "$want_pl" ]; then
    ui_print "  !! 平台不符 ($got_pl != $want_pl)，拒绝刷入 !!"
    exit 1
  fi
  ui_print "  机型校验通过"
}
guard_device
'''

ANCHOR = 'ui_print "内核构建者: Coolapk@cctv18"'

p = sys.argv[1] if len(sys.argv) > 1 else 'anykernel.sh'
s = open(p, encoding='utf-8').read()

if 'guard_device()' in s:
    print('guard already present')
    sys.exit(0)

if ANCHOR not in s:
    print('anchor not found, fallback to functions section')
    alt = '. tools/ak3-core.sh'
    if alt not in s:
        print('NO ANCHOR, aborting')
        sys.exit(1)
    s = s.replace(alt, alt + '\n' + GUARD, 1)
else:
    s = s.replace(ANCHOR, ANCHOR + '\n' + GUARD, 1)

open(p, 'w', encoding='utf-8').write(s)
print('guard inserted')
