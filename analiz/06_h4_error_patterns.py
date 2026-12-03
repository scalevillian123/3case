# -*- coding: utf-8 -*-
"""
Гипотеза 4. Паттерны поведения, приводящие к типовым ошибкам (логи инцидентов).
Сканируем все папки инцидентов, извлекаем vpn_error_log.txt и vpn_access_log.txt,
считаем частоту типовых ошибок, связываем с устройством (brand/os по стеку).
Вывод: наиболее частые ошибки и их причины (по контексту сообщений).
"""
import zipfile, os, glob, re, collections, sys
sys.stdout.reconfigure(encoding="utf-8")
LOGS = r"C:\Users\Admin\Desktop\3 кейс\logs"
OUT = r"C:\Users\Admin\Desktop\практика\итог\кейс3\данные_разбор"
os.makedirs(OUT, exist_ok=True)

# Соберём все папки инцидентов
folders = sorted([d for d in os.listdir(LOGS) if os.path.isdir(os.path.join(LOGS,d))])
print("Папок инцидентов:", len(folders))

# Регулярки для типизации строк vpn_error_log
pat_err = re.compile(r"^(\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2}\.\d+)\s*\[Error\]\s*(.+)$")
# Ключевые сигнатуры
def classify(line):
    line = line.strip()
    low = line.lower()
    if "connection was refused" in low: return "connection_refused"
    if "cannot find the pending request" in low: return "dns_pending_request"
    if "unable to match the desired swap" in low: return "swap_behavior"
    if "googleplayservices not available" in low or "phonesky is not installed" in low: return "gms_not_available"
    if "failed to load layer" in low: return "vulkan_layer"
    if "hisi.video.decoder" in low or "acodec" in low: return "video_decode"
    if "anchor" in low and "prior" in low: return "anchor_later"
    if "negative" in low and "prior" in low: return "negative_prior"
    if "reality" in low: return "reality_handshake"
    if "dialog result" in low: return "dialog"
    if "dns" in low: return "dns_other"
    return "other:"+ low[:60]

comp_total = collections.Counter()
err_sig = collections.Counter()     # сигнатура -> count
err_class = collections.Counter()   # класс -> count
incidents_with_err = collections.Counter()  # класс -> число инцидентов
per_incident = collections.defaultdict(set)

n=0
for folder in folders:
    dpath = os.path.join(LOGS,folder)
    zips = glob.glob(os.path.join(dpath,"*.zip"))
    for zf in zips:
        try:
            z = zipfile.ZipFile(zf)
        except Exception:
            continue
        if "vpn_error_log.txt" not in z.namelist():
            z.close(); continue
        with z.open("vpn_error_log.txt") as fh:
            try:
                txt = fh.read().decode("utf-8", errors="replace")
            except Exception:
                z.close(); continue
        for line in txt.splitlines():
            if "[Error]" not in line: continue
            cls = classify(line)
            err_class[cls]+=1
            per_incident[cls].add(folder)
            # структура компонента
            m = re.search(r"\[Error\]\s*([A-Za-z0-9_/]+)", line)
            if m: comp_total[m.group(1)]+=1
        z.close()
        n+=1
        if n>=350: break
    if n>=350: break
print("Обработано архивов:", n)

print("\n=== Компоненты с ошибками (счёт строк) ===")
for k,v in comp_total.most_common(): print(" ", k, v)

print("\n=== Классы ошибок (как часто) ===")
for k,v in err_class.most_common(): print(" ", k, v)

print("\n=== Число инцидентов, где встретился класс ===")
for k,v in per_incident.items():
    print(" ", k, len(v))

with open(os.path.join(OUT,"гипотеза4_ошибки_по_инцидентам.txt"),"w",encoding="utf-8") as f:
    f.write("Обработано архивов: %d\n"%n)
    f.write("Компоненты:\n")
    for k,v in comp_total.most_common(): f.write("  %s %d\n"%(k,v))
    f.write("Классы ошибок:\n")
    for k,v in err_class.most_common(): f.write("  %s %d\n"%(k,v))
    f.write("Инстиденты по классам:\n")
    for k,v in per_incident.items(): f.write("  %s %d\n"%(k,len(v)))
print("Сохранено.")