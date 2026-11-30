import sys

GUARD = '''show_device_info() {
  local got_pl="$(getprop ro.board.platform)"
  local got_model="$(getprop ro.product.model)"
  local got_name="$(getprop ro.product.name)"
  local kver="$(uname -r)"
  ui_print "  设备: model=$got_model name=$got_name platform=$got_pl"
  ui_print "  运行内核: $kver"
  ui_print "  本内核面向 SM8850/canoe，其他同代平台可自行测试"
}
show_device_info
'''

ANCHOR = 'ui_print "内核构建者: Coolapk@cctv18"'

p = sys.argv[1] if len(sys.argv) > 1 else 'anykernel.sh'
s = open(p, encoding='utf-8').read()

for fn in ['guard_device', 'show_device_info']:
    start = s.find(fn + '() {')
    if start != -1:
        marker = '\n' + fn + '\n'
        end = s.find(marker, start)
        if end != -1:
            end += len(marker)
            s = s[:start] + s[end:]

if 'show_device_info()' not in s:
    if ANCHOR in s:
        s = s.replace(ANCHOR, ANCHOR + '\n' + GUARD, 1)
    else:
        alt = '. tools/ak3-core.sh'
        if alt not in s:
            print('NO ANCHOR')
            sys.exit(1)
        s = s.replace(alt, alt + '\n' + GUARD, 1)
    print('info inserted')

open(p, 'w', encoding='utf-8').write(s)
print('done')