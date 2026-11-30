import sys

GUARD = '''guard_device() {
  local want_pl="canoe"
  local got_pl="$(getprop ro.board.platform)"
  local got_hw="$(getprop ro.hardware)"
  local got_model="$(getprop ro.product.model)"
  local got_name="$(getprop ro.product.name)"
  local kver="$(uname -r)"
  ui_print "  设备信息: model=$got_model name=$got_name"
  ui_print "  平台: platform=$got_pl hardware=$got_hw"
  ui_print "  运行内核: $kver"
  local pl_ok=0
  [ "$got_pl" = "canoe" ] && pl_ok=1
  [ "$got_pl" = "sm8850" ] && pl_ok=1
  [ "$got_pl" = "sun" ] && pl_ok=1
  [ "$got_hw" = "qcom" ] && [ "$got_pl" = "canoe" ] && pl_ok=1
  case "$kver" in
    6.12.*) ;;
    *) ui_print "  !! 当前内核非 6.12 系列，本包不适用"
       exit 1 ;;
  esac
  if [ "$pl_ok" != "1" ]; then
    ui_print "  !! 平台不匹配: $got_pl (本次构建面向 SM8850/canoe)"
    ui_print "  同平台机型可继续；其他平台有变砖风险"
    ui_print "  确认继续请在 8 秒内按音量上键，否则自动取消"
    local pressed=0
    local i=0
    while [ $i -lt 8 ]; do
      local ev="$(getevent -lqc 1 2>/dev/null | grep -m1 'KEY_VOLUMEUP')"
      [ -n "$ev" ] && pressed=1 && break
      i=$((i+1))
    done
    if [ "$pressed" != "1" ]; then
      ui_print "  已取消刷入"
      exit 1
    fi
    ui_print "  已确认继续刷入"
    return 0
  fi
  ui_print "  平台校验通过"
}
guard_device
'''

ANCHOR = 'ui_print "内核构建者: Coolapk@cctv18"'

p = sys.argv[1] if len(sys.argv) > 1 else 'anykernel.sh'
s = open(p, encoding='utf-8').read()

start = s.find('guard_device() {')
if start != -1:
    marker = '\nguard_device\n'
    end = s.find(marker, start)
    if end != -1:
        end += len(marker)
        s = s[:start] + s[end:]
        print('old guard removed')

if 'guard_device()' not in s:
    if ANCHOR in s:
        s = s.replace(ANCHOR, ANCHOR + '\n' + GUARD, 1)
    else:
        alt = '. tools/ak3-core.sh'
        if alt not in s:
            print('NO ANCHOR')
            sys.exit(1)
        s = s.replace(alt, alt + '\n' + GUARD, 1)
    print('guard inserted')

open(p, 'w', encoding='utf-8').write(s)
print('done')