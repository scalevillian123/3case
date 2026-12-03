# -*- coding: utf-8 -*-
"""
Гипотеза 2 (заключение). Оптимальные лимиты бесплатного тарифа.
Потребление оцениваем по числу соединений бесплатного юзера в день и в месяц.
Также смотрим, как просмотры рекламы (расширение лимита) соотносятся с интенсивностью.
"""
import pandas as pd, numpy as np, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load
sys.stdout.reconfigure(encoding="utf-8")
OUT = r"C:\Users\Admin\Desktop\практика\итог\кейс3\данные_разбор"
os.makedirs(OUT, exist_ok=True)
def tz_naive(s): return pd.to_datetime(s, errors="coerce").dt.tz_localize(None)

# Загружаем сохранённые daily соединения free
df = pd.read_csv(os.path.join(OUT,"гипотеза2_free_connections_daily.csv"), dtype={"user_id":"str"})
df["day"]=pd.to_datetime(df["day"])
df["month"]=df["day"].dt.to_period("M").astype(str)
print("free (user,day):", len(df))
print(df["conn"].describe().round(2).to_string())

# распределение по количеству соединений в день
vc = df["conn"].value_counts().sort_index()
cum = vc.cumsum()/len(df)
print("\nПроцентили соединений/день (free):")
for p in [50,75,90,95,99]:
    print("  p%d = %d"%(p, np.percentile(df["conn"],p)))

# месячный трафик: сумма соединений на user в месяц
m = df.groupby(["user_id","month"])["conn"].sum().rename("conn_month").reset_index()
print("\nМесячные суммы соединений (user,month):", len(m))
print("Медиана:", m["conn_month"].median(), "среднее:", round(m["conn_month"].mean(),2),
      "p75:", np.percentile(m["conn_month"],75), "p90:", np.percentile(m["conn_month"],90),
      "p95:", np.percentile(m["conn_month"],95),"p99:", np.percentile(m["conn_month"],99))
print("max:", m["conn_month"].max())
m.to_csv(os.path.join(OUT,"гипотеза2_free_monthly.csv"), index=False)

# сколько "тяжёлых" юзеров: с большим числом соединений/день (число пар, а не юзеров уникальных)
heavy_day = df[df["conn"]>8]
print("\n(user,day) пар с >8 соединениями (top 5% порог):", len(heavy_day), "=", round(len(heavy_day)/len(df)*100,2),"%")
very_heavy = df[df["conn"]>30]
print("пар с >30 соединениями/день:", len(very_heavy), round(len(very_heavy)/len(df)*100,3),"%")

# уникальные активные бесплатные юзеры всего
print("\nУникальных бесплатных юзеров, замеченных в соединениях:", df["user_id"].nunique())
# из них сколько "тяжёлых"
h_users = set(df[df["conn"]>=8]["user_id"])
print("Из них с хоть одним днём >=8 соединений:", len(h_users))
vh_users = set(df[df["conn"]>=30]["user_id"])
print("с >=30 соединений/день:", len(vh_users), round(len(vh_users)/df["user_id"].nunique()*100,2),"%")

# Справочник: сколько всего бесплатных юзеров в системе
users = load("users", dtype={"id":"Int64"})
sub = load("subscribe", dtype={"user_id":"Int64"})
paid_users = set(sub["user_id"].dropna().astype("int64"))
all_u = set(users["id"].dropna().astype("int64"))
free_users_all = all_u - paid_users
print("\nВсего users:", len(all_u), "платных:", len(paid_users), "бесплатных (basic):", len(free_users_all))
print("Доля активных бесплатных (имели соединения):", round(df["user_id"].nunique()/len(free_users_all)*100,2),"%")

with open(os.path.join(OUT,"гипотеза2_итог.txt"),"w",encoding="utf-8") as f:
    f.write("free connections/day: median=%d mean=%.2f p90=%d p95=%d p99=%d max=%d\n" % (
        np.percentile(df['conn'],50), df['conn'].mean(), np.percentile(df['conn'],90),
        np.percentile(df['conn'],95), np.percentile(df['conn'],99), df['conn'].max()))
    f.write("free connections/month: median=%d mean=%.2f p90=%d p95=%d p99=%d max=%d\n" % (
        m['conn_month'].median(), m['conn_month'].mean(), np.percentile(m['conn_month'],90),
        np.percentile(m['conn_month'],95), np.percentile(m['conn_month'],99), m['conn_month'].max()))
    f.write("free (user,day) total=%d\n"%len(df))
    f.write("unique active free users=%d\n"%df['user_id'].nunique())
print("Итог сохранён.")