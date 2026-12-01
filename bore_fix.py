import re
import sys

def read(p):
    with open(p, 'r', encoding='utf-8', errors='surrogateescape') as f:
        return f.read()

def write(p, s):
    with open(p, 'w', encoding='utf-8', errors='surrogateescape') as f:
        f.write(s)

def fix_makefile():
    p = 'kernel/sched/Makefile'
    s = read(p)
    line = 'obj-$(CONFIG_SCHED_BORE) += bore.o'
    if line in s:
        return 'makefile: already'
    if not s.endswith('\n'):
        s += '\n'
    s += line + '\n'
    write(p, s)
    return 'makefile: appended'

def fix_waitwake():
    p = 'kernel/futex/waitwake.c'
    s = read(p)
    if 'bore.futex_waiting' in s:
        return 'waitwake: already'
    m = re.search(r'(\t\tif \(!timeout \|\| timeout->task\) \{\n)(.*?\n)(\t\t\t\tschedule\(\);\n)(\t\t\}\n)', s, re.S)
    if not m:
        return 'waitwake: PATTERN-MISS'
    head, mid, sched, tail = m.group(1), m.group(2), m.group(3), m.group(4)
    block = (
        head
        + '#ifdef CONFIG_SCHED_BORE\n'
        + '\t\t\tcurrent->bore.futex_waiting = true;\n'
        + '#endif\n'
        + mid
        + sched
        + '#ifdef CONFIG_SCHED_BORE\n'
        + '\t\t\tcurrent->bore.futex_waiting = false;\n'
        + '#endif\n'
        + tail
    )
    s = s[:m.start()] + block + s[m.end():]
    write(p, s)
    return 'waitwake: patched'

def fix_fair_tunable():
    p = 'kernel/sched/fair.c'
    s = read(p)
    if 'CONFIG_MIN_BASE_SLICE_NS' in s:
        return 'fair-tunable: already'
    old1 = 'unsigned int sysctl_sched_tunable_scaling = SCHED_TUNABLESCALING_LOG;\n'
    new1 = (
        '#ifdef CONFIG_SCHED_BORE\n'
        'unsigned int sysctl_sched_tunable_scaling = SCHED_TUNABLESCALING_NONE;\n'
        '#else\n'
        'unsigned int sysctl_sched_tunable_scaling = SCHED_TUNABLESCALING_LOG;\n'
        '#endif\n'
    )
    if old1 not in s:
        return 'fair-tunable: MISS-1'
    s = s.replace(old1, new1, 1)
    old2 = 'unsigned int sysctl_sched_base_slice\t\t\t= 700000ULL;\nEXPORT_SYMBOL_GPL(sysctl_sched_base_slice);\nstatic unsigned int normalized_sysctl_sched_base_slice\t= 700000ULL;\n'
    new2 = (
        '#ifdef CONFIG_SCHED_BORE\n'
        'static const unsigned int nsecs_per_tick\t= 1000000000ULL / HZ;\n'
        'unsigned int sysctl_sched_min_base_slice\t= CONFIG_MIN_BASE_SLICE_NS;\n'
        '__read_mostly uint sysctl_sched_base_slice\t= nsecs_per_tick;\n'
        '#else\n'
        'unsigned int sysctl_sched_base_slice\t\t\t= 700000ULL;\n'
        'static unsigned int normalized_sysctl_sched_base_slice\t= 700000ULL;\n'
        '#endif\n'
        'EXPORT_SYMBOL_GPL(sysctl_sched_base_slice);\n'
    )
    if old2 not in s:
        return 'fair-tunable: MISS-2'
    s = s.replace(old2, new2, 1)
    write(p, s)
    return 'fair-tunable: patched'

def fix_set_protect_slice():
    p = 'kernel/sched/fair.c'
    s = read(p)
    if 'u64 slice = sysctl_sched_base_slice;' in s:
        return 'set-protect-slice: already'
    old = 'u64 slice = normalized_sysctl_sched_base_slice;'
    if old not in s:
        return 'set-protect-slice: MISS'
    new = (
        '#ifdef CONFIG_SCHED_BORE\n'
        '\tu64 slice = sysctl_sched_base_slice;\n'
        '#else\n'
        '\tu64 slice = normalized_sysctl_sched_base_slice;\n'
        '#endif\n'
    )
    s = s.replace(old, new, 1)
    write(p, s)
    return 'set-protect-slice: patched'

def fix_fair_update_curr():
    p = 'kernel/sched/fair.c'
    s = read(p)
    bad = (
        '}\n'
        '\n'
        '#ifdef CONFIG_SCHED_BORE\n'
        '\t\tupdate_curr_bore(p, delta_exec);\n'
        '#endif /* CONFIG_SCHED_BORE */\n'
        '\taccount_cfs_rq_runtime(cfs_rq, delta_exec);\n'
    )
    good = (
        '#ifdef CONFIG_SCHED_BORE\n'
        '\t\tupdate_curr_bore(task_of(curr), delta_exec);\n'
        '#endif /* CONFIG_SCHED_BORE */\n'
        '\t}\n'
        '\taccount_cfs_rq_runtime(cfs_rq, delta_exec);\n'
    )
    if bad in s:
        s = s.replace(bad, good, 1)
        write(p, s)
        return 'fair-update-curr: relocated'
    if '\t\tupdate_curr_bore(task_of(curr), delta_exec);\n' in s:
        return 'fair-update-curr: already'
    old = '\t\tif (dl_server_active(&rq->fair_server))\n\t\t\tdl_server_update(&rq->fair_server, delta_exec);\n\t}\n'
    if old not in s:
        return 'fair-update-curr: PATTERN-MISS'
    new = (
        '\t\tif (dl_server_active(&rq->fair_server))\n'
        '\t\t\tdl_server_update(&rq->fair_server, delta_exec);\n'
        '#ifdef CONFIG_SCHED_BORE\n'
        '\t\tupdate_curr_bore(task_of(curr), delta_exec);\n'
        '#endif /* CONFIG_SCHED_BORE */\n'
        '\t}\n'
    )
    s = s.replace(old, new, 1)
    write(p, s)
    return 'fair-update-curr: patched'

def fix_pick_eevdf():
    p = 'kernel/sched/fair.c'
    s = read(p)
    if 'bore.futex_waiting' in s and 'run_to_parity' in s:
        return 'pick-eevdf: already'
    old = '\tif (curr && protect && protect_slice(curr))\n\t\treturn curr;\n'
    new = (
        '#if !defined(CONFIG_SCHED_BORE)\n'
        '\tif (curr && protect && protect_slice(curr))\n'
        '\t\treturn curr;\n'
        '#else\n'
        '\tbool run_to_parity = likely(sched_bore) ?\n'
        '\t\tsched_feat(RUN_TO_PARITY_BORE) : sched_feat(RUN_TO_PARITY);\n'
        '\tif (protect && run_to_parity && curr && protect_slice(curr) &&\n'
        '\t\t(!entity_is_task(curr) ||\n'
        '\t\t !task_of(curr)->bore.futex_waiting ||\n'
        '\t\t unlikely(!sched_bore)))\n'
        '\t\treturn curr;\n'
        '#endif\n'
    )
    if s.count(old) != 1:
        return 'pick-eevdf: PATTERN-MISS(%d)' % s.count(old)
    s = s.replace(old, new, 1)
    write(p, s)
    return 'pick-eevdf: patched'

def fix_bore_default_off():
    p = 'kernel/sched/bore.c'
    s = read(p)
    old = 'u8   __read_mostly sched_bore                   = 1;'
    new = 'u8   __read_mostly sched_bore                   = 0;'
    if new in s:
        return 'bore-default: already'
    if old not in s:
        return 'bore-default: MISS'
    s = s.replace(old, new, 1)
    write(p, s)
    return 'bore-default: patched'

def main():
    res = []
    res.append(fix_makefile())
    res.append(fix_waitwake())
    res.append(fix_fair_tunable())
    res.append(fix_set_protect_slice())
    res.append(fix_fair_update_curr())
    res.append(fix_pick_eevdf())
    res.append(fix_bore_default_off())
    for r in res:
        print(r)
    if any('MISS' in r for r in res):
        print('[ERROR] unmatched')
        sys.exit(1)
    print('[OK] BORE adapt done')

main()