# -*- coding: utf-8 -*-
"""扫描主线 3 包，统计所有「玩家应答类」文本字段的语言状态。

重点核对：ButtonOrder.m_strbtn（按钮式应答）
以及其它可能承载玩家文字的字段/脚本类。
"""
import os, re, collections
import UnityPy

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'lw_work', 'jpuc3')

MAIN = [
    ('48696ed27f68c8acd4ae91fcfd1ad6cb', '1d2d470e27aa6bc9e5e2a1b272c7e2c6', 'main0'),
    ('580339df439f3804b452f0120b0854d0', 'f1b3616d93c0177db247fb42ae622dbf', 'main1'),
    ('359f1d36f245cd68b87dbfaf9058ec92', 'b4dfaae3c99fce9525f61ceca3bb1bf9', 'main2'),
]
KANA = re.compile(r'[\u3041-\u3096\u309d-\u309f\u30a1-\u30fa\u30fc-\u30ff]')
HAN = re.compile(r'[\u4e00-\u9fff]')

# 已翻译的字段
DONE_FIELDS = {'m_text', 'm_strfst', 'm_strsnd', 'm_str3rd'}

stat = collections.defaultdict(lambda: {'total': 0, 'ja': 0, 'cn': 0})
samples = collections.defaultdict(list)

for a, b, name in MAIN:
    p = os.path.join(SRC, a, b, '__data')
    env = UnityPy.load(p)
    cls = {}
    for o in env.objects:
        if o.type.name == 'MonoScript':
            try:
                cls[o.path_id] = getattr(o.read(), 'm_ClassName', '')
            except Exception:
                pass
    for o in env.objects:
        if o.type.name != 'MonoBehaviour':
            continue
        try:
            t = o.read_typetree()
        except Exception:
            continue
        if not isinstance(t, dict):
            continue
        sp = t.get('m_Script') or {}
        cn = cls.get(sp.get('m_PathID')) if isinstance(sp, dict) else None
        for k, v in t.items():
            if not isinstance(v, str) or not v.strip():
                continue
            if k in ('m_GameObject', 'm_Script'):
                continue
            # 只看像文本的字段
            if not (KANA.search(v) or HAN.search(v)):
                continue
            key = f'{cn}.{k}'
            stat[key]['total'] += 1
            if KANA.search(v):
                stat[key]['ja'] += 1
                if len(samples[key]) < 4:
                    samples[key].append(v[:44])
            else:
                stat[key]['cn'] += 1

print('=== 剧情包里像文本的字段（按 脚本类.字段）===')
print(f'{"字段":34}{"总数":>7}{"含假名(未译)":>13}{"已中文":>8}')
for key, s in sorted(stat.items(), key=lambda x: -x[1]['total']):
    mark = '  ← 已翻译' if key.split('.')[1] in DONE_FIELDS else ''
    print(f'{key:34}{s["total"]:>7}{s["ja"]:>13}{s["cn"]:>8}{mark}')

print('\n=== 未翻译字段的样本 ===')
for key, s in sorted(stat.items(), key=lambda x: -x[1]['ja']):
    if key.split('.')[1] in DONE_FIELDS or s['ja'] == 0:
        continue
    print(f'\n[{key}]  未译 {s["ja"]}/{s["total"]}')
    for x in samples[key]:
        print(f'    {x!r}')
