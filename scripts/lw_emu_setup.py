# -*- coding: utf-8 -*-
"""MuMu 模拟器环境一键就绪（可重复执行，幂等）。

做的事：
  1. 若实例未运行则启动（MuMuManager control -v 0 launch）
  2. adb connect 127.0.0.1:<port>
  3. adb root（让 adbd 以 root 运行，读 /data/data 需要）
  4. 用 tmpfs 覆盖 /system/xbin 并放入 su 兼容层
     —— 因为该模拟器把 root 做成了 root adbd，没有 su 二进制；
        而现有脚本统一用 `su -c '...'`，故补一个直通 shim。
     注意：tmpfs 在实例重启后消失，需重跑本脚本。
  5. 校验：su -c id 应为 uid=0

用法：
    python lw_emu_setup.py
    python lw_emu_setup.py --port 16384
之后建议在同一个 shell 里设置：
    $env:ANDROID_SERIAL='127.0.0.1:16384'
这样所有不带 -s 的 adb 调用都会打到模拟器，而不是同时插着的手机。
"""
import os, sys, subprocess, time

ROOT = os.path.dirname(os.path.abspath(__file__))

# 可在环境变量里覆盖
ADB = os.environ.get('LW_ADB') or r'E:\MuMuPlayer-12.0\shell\adb.exe'
MM = os.environ.get('LW_MUMU_MANAGER') or r'E:\MuMuPlayer-12.0\nx_main\MuMuManager.exe'
PORT = int(os.environ.get('LW_MUMU_PORT', '16384'))
SERIAL = f'127.0.0.1:{PORT}'

# su 兼容层内容（LF 换行）
SU_SHIM = (
    '#!/system/bin/sh\n'
    '# su 兼容层：本模拟器 adbd 已是 root，直接执行命令即可\n'
    'if [ "$1" = "-c" ]; then\n'
    '  shift\n'
    '  exec /system/bin/sh -c "$*"\n'
    'fi\n'
    'if [ -n "$1" ]; then\n'
    '  exec "$@"\n'
    'fi\n'
    'exec /system/bin/sh\n'
)


def run(args, **kw):
    r = subprocess.run([ADB] + args, capture_output=True,
                       encoding='utf-8', errors='replace', **kw)
    return ((r.stdout or '') + (r.stderr or '')).strip()


def sh(cmd):
    return run(['-s', SERIAL, 'shell', cmd])


def main():
    print(f'adb      : {ADB}')
    print(f'mumu mgr : {MM}')
    print(f'serial   : {SERIAL}\n')

    if not os.path.exists(ADB):
        print(f'[错误] 找不到 adb：{ADB}')
        print('       请设置环境变量 LW_ADB 指向 MuMu 的 adb.exe')
        return 1

    # 1. 启动实例（若未运行）
    if os.path.exists(MM):
        try:
            import json
            info = subprocess.run([MM, 'info', '-v', '0'], capture_output=True,
                                  encoding='utf-8', errors='replace').stdout
            started = '"is_android_started": true' in (info or '')
            if not started:
                print('[1] 实例未启动，正在启动…')
                subprocess.run([MM, 'control', '-v', '0', 'launch'],
                               capture_output=True)
                for _ in range(30):
                    time.sleep(2)
                    info = subprocess.run([MM, 'info', '-v', '0'], capture_output=True,
                                          encoding='utf-8', errors='replace').stdout
                    if '"is_android_started": true' in (info or ''):
                        break
                print('    已启动')
            else:
                print('[1] 实例已在运行')
        except Exception as e:
            print(f'[1] 跳过实例检查：{e}')

    # 2. adb connect
    print('[2] adb connect …')
    print('   ', run(['connect', SERIAL]) or '(无输出)')

    # 3. adb root
    print('[3] adb root …')
    out = run(['-s', SERIAL, 'root'])
    print('   ', out or '(无输出)')
    # adb root 会重启 adbd，需要等它回来
    for _ in range(20):
        time.sleep(1)
        who = sh('id')
        if 'uid=0' in who:
            break
    print('   id ->', sh('id')[:60])

    # 4. mount tmpfs over /system/xbin + 放 su shim
    print('[4] 布置 su 兼容层 …')
    mounts = sh('mount')
    if 'tmpfs on /system/xbin' not in mounts:
        out = sh('mount -t tmpfs tmpfs /system/xbin 2>&1; echo rc=$?')
        print('    mount:', out.replace('\n', ' '))
    else:
        print('    /system/xbin 已是 tmpfs')

    local = os.path.join(ROOT, '_su_tmp')
    with open(local, 'w', encoding='utf-8', newline='\n') as f:
        f.write(SU_SHIM)
    pr = subprocess.run([ADB, '-s', SERIAL, 'push', local, '/system/xbin/su'],
                        capture_output=True, encoding='utf-8', errors='replace')
    os.remove(local)
    if pr.returncode != 0:
        print('    push 失败:', ((pr.stderr or '') + (pr.stdout or '')).strip()[:120])
        return 1
    sh('chmod 755 /system/xbin/su')

    # 5. 校验
    print('\n[5] 校验')
    print('    su -c id        ->', sh('su -c id')[:50])
    print('    /data/data 可读 ->', sh('su -c "ls /data/data | head -1"'))
    print('    /system/xbin/su ->', sh('ls -l /system/xbin/su'))

    print('\n就绪。请在同一 shell 设置：')
    print(f'    $env:ANDROID_SERIAL=\'{SERIAL}\'')
    print('提醒：实例重启后 tmpfs 会消失，重跑本脚本即可。')
    return 0


if __name__ == '__main__':
    sys.exit(main())
