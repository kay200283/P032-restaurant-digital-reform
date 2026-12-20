# -*- coding: utf-8 -*-
# P032 系统开发日程：甘特条/里程碑标签文字截断防溢出糊字（张晓琳 2026-12-04）
ROOT = '/var/www/apps/P032-restaurant-digital-reform'

def patch(path, pairs):
    s = open(path, encoding='utf-8').read()
    for old, new, cnt in pairs:
        c = s.count(old)
        assert c == cnt, f'{path}: count {c} != {cnt}: {old[:60]!r}'
        s = s.replace(old, new)
    open(path, 'w', encoding='utf-8').write(s)
    print(f'OK {path}: {len(pairs)} replacements')

hp = f'{ROOT}/templates/work_gantt.html'
pairs = [
    # 1. 条内文字截断（flex 收缩 + ellipsis），不再溢出叠字
    ("  .bar .bar-txt{position:relative;z-index:1;white-space:nowrap;vertical-align:middle;}",
     "  .bar .bar-txt{position:relative;z-index:1;white-space:nowrap;vertical-align:middle;min-width:0;max-width:100%;overflow:hidden;text-overflow:ellipsis;}", 1),
    # 2. 里程碑标签截断
    ("""  .ms-label{
    position:absolute;top:50%;transform:translateY(-50%);
    font-size:11px;font-weight:600;white-space:nowrap;z-index:2;pointer-events:none;
    padding-left:9px;
  }""",
     """  .ms-label{
    position:absolute;top:50%;transform:translateY(-50%);
    font-size:11px;font-weight:600;white-space:nowrap;z-index:2;pointer-events:auto;
    padding-left:9px;max-width:200px;overflow:hidden;text-overflow:ellipsis;
  }""", 1),
    # 3. 里程碑标签加原生 title 兜底（label 自身悬停可见完整名）
    ("inner+='<span class=\"ms-label\" style=\"left:'+pct(t.start)+'%;color:'+color.dk+'\">'+esc(t.name)+'</span>';",
     "inner+='<span class=\"ms-label\" title=\"'+esc(t.name)+'\" style=\"left:'+pct(t.start)+'%;color:'+color.dk+'\">'+esc(t.name)+'</span>';", 1),
    # 4. 导出PDF窗口：条内文字同样截断
    ("win.document.write('.bar .bar-prog{background:rgba(0,0,0,.22) !important;-webkit-print-color-adjust:exact !important;print-color-adjust:exact !important;}');",
     "win.document.write('.bar .bar-prog{background:rgba(0,0,0,.22) !important;-webkit-print-color-adjust:exact !important;print-color-adjust:exact !important;}');\n    win.document.write('.bar-txt{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0;max-width:100%;}');", 1),
]
patch(hp, pairs)
print('DONE')
