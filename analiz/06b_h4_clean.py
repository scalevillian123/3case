# -*- coding: utf-8 -*-
"""
Гипотеза 4 (чистый итог). Паттерны ошибок в логах инцидентов.
Считаем по каждому инциденту (папке) типовые ошибки и выводим агрегат.
Основной вывод про шум DNS и reality handshake уже виден; здесь даём чистые числа.
"""
import zipfile, os, glob, re, collections, sys
sys.stdout.reconfigure(encoding="utf-8")
LOGS = r"C:\Users\Admin\Desktop\3 кейс\logs"
OUT = r"C:\Users\Admin\Desktop\практика\итог\кейс3\данные_разбор"
os.makedirs(OUT, exist_ok=True)

folders = sorted([d for d in os.listdir(LOGS) if os.path.isdir(os.path.join(LOGS,d))])
print("Папок инцидентов:", len(folders))

def cls(line):
    low=line.lower()
    # app/dns - всё, что уходит в dns
    if "app/dns" in low:
        if "cannot find the pending request" in low: return "dns_pending_request"
        return "dns_flood"
    if "reality" in low: return "reality_handshake"
    if "connection was refused" in low or "connection refused" in low: return "conn_refused"
    if "operation time" in low or "operation timed" in low: return "runtimeout"
    if "operation aborted" in low: return "op_aborted"
    if "network is unreach" in low or "network unreach" in low: return "net_unreachable"
    # классы из peepster/vulkan/native
    if "hisi.video.decoder" in low or "acodec" in low: return "video_decode"
    if "vulkan" in low or "failed to load layer" in low: return "vulkan"
    if "googleplayservices not available" in low or "phonesky" in low: return "gms_missing"
    return "other"

comp_total=collections.Counter()
cls_total=collections.Counter()
inc_by_cls=collections.defaultdict(set)
n=0
for folder in folders:
    for zf in glob.glob(os.path.join(LOGS,folder,"*.zip")):
        try: z=zipfile.ZipFile(zf)
        except Exception: continue
        if "vpn_error_log.txt" not in z.namelist():
            z.close(); continue
        try:
            with z.open("vpn_error_log.txt") as fh:
                txt=fh.read().decode("utf-8",errors="replace")
        except Exception:
            z.close(); continue
        for line in txt.splitlines():
            if "[Error]" not in line and "[error]" not in line: continue
            c=cls(line)
            cls_total[c]+=1
            inc_by_cls[c].add(folder)
            m=re.search(r"(?:\[error\]|\[Error\])\s*([A-Za-z0-9_/\-.]+)",line)
            if m: comp_total[m.group(1)]+=1
        z.close()
        n+=1
print("\nОбработано архивов:",n)

print("\n=== Компоненты ===")
for k,v in comp_total.most_common(): print("  %-35s %10d"% (k,v))
print("\n=== Классы ошибок (строк) ===")
for k,v in cls_total.most_common(): print("  %-28s %10d"% (k,v))
print("\n=== Инцидентов, где встречается класс ===")
for k,st in inc_by_cls.items():
    print("  %-28s %6d инцидентов"% (k,len(st)))

tot=sum(cls_total.values())
with open(os.path.join(OUT,"гипотеза4_сводка.txt"),"w",encoding="utf-8") as f:
    f.write("Папок инцидентов: %d\n"%len(folders))
    f.write("Обработано архивов: %d\n"%n)
    f.write("Всего строк с [error]: %d\n"%tot)
    f.write("Компоненты:\n")
    for k,v in comp_total.most_common(): f.write("  %s %d\n"%(k,v))
    f.write("Классы ошибок (строк):\n")
    for k,v in cls_total.most_common(): f.write("  %s %d (%.2f%%)\n"%(k,v,100*v/tot))
    f.write("Инцидентов по классам:\n")
    for k,st in inc_by_cls.items(): f.write("  %s %d\n"%(k,len(st)))
print("\nСводка сохранена в гипотеза4_сводка.txt")