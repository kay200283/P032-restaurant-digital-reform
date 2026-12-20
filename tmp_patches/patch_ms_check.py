# -*- coding: utf-8 -*-
ROOT = '/var/www/apps/P032-restaurant-digital-reform'
p = f'{ROOT}/templates/work_gantt.html'
s = open(p, encoding='utf-8').read()

old = "  .ms .bar-check{position:absolute;right:-6px;top:0;transform:translateY(-50%) rotate(-45deg);font-size:10px;color:#2D4A3E;pointer-events:none;}"
new = "  .ms .bar-check{position:absolute;left:0;top:0;width:100%;height:100%;display:flex;align-items:center;justify-content:center;transform:rotate(-45deg);font-size:9px;color:#2D4A3E;pointer-events:none;}"
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
open(p, 'w', encoding='utf-8').write(s)
print('OK 1 replacement')
