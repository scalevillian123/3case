# -*- coding: utf-8 -*-
"""
Гипотеза 2. Оптимальные лимиты трафика на бесплатном тарифе.
Контекст: у бесплатного (Basic) тарифа лимит трафика "на глаз": 500 МБ/день и 15 ГБ/мес.
Трафик меряется по соединениям. В логах соединений нет байтов, поэтому косвенный признак
интенсивности - Число соединений (сессий) на пользователя в день/месяц.
Задача: по фактическому потреблению бесплатных пользователей оценить распределение
потребления и предложить оптимальный лимит.

Нужно разделить бесплатных (Basic, без подписки) и платных (с подпиской).
Условие: у бесплатных subscribe_id в логе пусто (у платных - есть).
Считаем статистику соединений по бесплатным.
"""
import pandas as pd, numpy as np, os, sys, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, header_of, COLS
sys.stdout.reconfigure(encoding="utf-8")
OUT = r"C:\Users\Admin\Desktop\практика\итог\кейс3\данные_разбор"
os.makedirs(OUT, exist_ok=True)
def tz_naive(s): return pd.to_datetime(s, errors="coerce").dt.tz_localize(None)

# list of connection log files (у них есть заголовок)
logs = ["user_connection_logs_02_26.csv","user_connection_logs_03_04_26.csv",
        "user_connection_logs_05_26.csv","user_connection_logs_06_26.csv",
        "user_connection_logs_07_26.csv","user_connection_logs_08_26.csv",
        "user_connection_logs_09_26.csv"]
ROOT=r"C:\Users\Admin\Desktop\3 кейс"

# У бесплатных пользователей subscribe_id пуст. Флаг "free" = subscribe_id пустой.
# Для оценки потребления нужно считать соединения по (user,day) отдельно для free и paid.
# Чтобы не тащить 2.5 ГБ в память, считаем агрегат потоком по файлам.
import collections
free_daily = collections.Counter()   # (user, date) -> count  только free
paid_daily = collections.Counter()   # (user, date) -> count  только paid

date_col = "created_at"
for fn in logs:
    path=os.path.join(ROOT,fn)
    print("Читаю", fn, end=" ... ")
    # эти CSV имеют собственный заголовок id;user_id;node_id;subscribe_id;created_at
    it = pd.read_csv(path, sep=";", encoding="utf-8",
                     usecols=["user_id","subscribe_id","created_at"],
                     dtype={"user_id":"str","subscribe_id":"str"}, low_memory=False, chunksize=2_000_000)
    total=0
    for ch in it:
        ch["created_at"]=tz_naive(ch["created_at"])
        ch["day"]=ch["created_at"].dt.strftime("%Y-%m-%d")
        chok = ch.dropna(subset=["day"])
        free = chok[chok["subscribe_id"].isna() | (chok["subscribe_id"].astype(str).str.strip()=="")]
        paid = chok[chok["subscribe_id"].notna() & (chok["subscribe_id"].astype(str).str.strip()!="")]
        for (u,d),c in free.groupby(["user_id","day"]).size().items():
            free_daily[(u,d)]+=c
        for (u,d),c in paid.groupby(["user_id","day"]).size().items():
            paid_daily[(u,d)]+=c
        total+=len(chok)
    print("строк", total)

print("\nfree (user,day) пар:", len(free_daily))
print("paid (user,day) пар:", len(paid_daily))

# Сводная статистика: соединений на user в день
fd = np.array([v for v in free_daily.values()])
pd_ = np.array([v for v in paid_daily.values()])
print("free: расход на user-день: медиана", np.median(fd), "среднее", fd.mean(), "p95", np.percentile(fd,95), "max", fd.max())
print("paid: расход на user-день: медиана", np.median(pd_), "среднее", pd_.mean(), "p95", np.percentile(pd_,95), "max", pd_.max())

# unique users daily
free_users_per_day = collections.Counter()
for (u,d) in free_daily: free_users_per_day[d]+=1
print("\nАктивных бесплатных пользователей/день: медиана", np.median(list(free_users_per_day.values())))

# сохраним
df_free = pd.DataFrame([(u,d,c) for (u,d),c in free_daily.items()], columns=["user_id","day","conn"])
df_free.to_csv(os.path.join(OUT,"гипотеза2_free_connections_daily.csv"),index=False)
print("Сохранено гипотеза2_free_connections_daily.csv строк", len(df_free))