# -*- coding: utf-8 -*-
"""
Гипотеза 1. Мультиаккаунты ради триала.
Признаки:
  A) Один device_identifier у нескольких user_id (переустановка+новый аккаунт на том же устройстве).
  B) Один ip_address в sessions у нескольких аккаунтов без каких-либо подписок (или только триал).
  C) У таких аккаунтов есть trial_used_at и нет платных подписок.
  D) Часто повторяющиеся триалы на коротких интервалах.
"""
import pandas as pd, numpy as np, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load
sys.stdout.reconfigure(encoding="utf-8")
OUT = r"C:\Users\Admin\Desktop\практика\итог\кейс3\данные_разбор"
os.makedirs(OUT, exist_ok=True)
def tz_naive(s): return pd.to_datetime(s, errors="coerce").dt.tz_localize(None)

# devices: device_identifier
print("Читаю devices (большой) ...")
devs = load("devices", dtype={"user_id":"Int64"})
devs["last_seen"] = tz_naive(devs["last_seen"])
print("devices:", len(devs))
# группируем по device_identifier
dev_grp = devs.groupby("device_identifier")["user_id"].nunique()
multi = dev_grp[dev_grp>1]
print("Уникальных device_identifier:", len(dev_grp))
print("device, привязанных к >1 user:", len(multi))
print("к >2 user:", (dev_grp>2).sum())

# сохраним те устройства, что у >1 аккаунта, вместе со списком users
multi_ids = set(multi.index)
dev_multi = devs[devs["device_identifier"].isin(multi_ids)][["device_identifier","user_id","client_type","os","brand","last_seen"]]
dev_multi.to_csv(os.path.join(OUT,"гипотеза1_devices_multi.csv"), index=False)
print("Сохранено dev_multi:", len(dev_multi))

# Пользователи: нужно понять сколько из этих мульти-аккаунтов только триал/бесплатно (без покупки)
users = load("users", dtype={"id":"Int64"})
users["trial_used_at"]=tz_naive(users["trial_used_at"])
users.rename(columns={"id":"user_id"},inplace=True)
users_ids = set(users["user_id"].dropna().astype("int64"))

# подписки (платные)
sub = load("subscribe", dtype={"user_id":"Int64"})
paid_users = set(sub["user_id"].dropna().astype("int64"))
users["paid"]=users["user_id"].isin(paid_users)
users["trial"]=users["trial_used_at"].notna()

# свяжем device->user
um = dev_multi.merge(users[["user_id","paid","trial","trial_used_at"]], on="user_id", how="left")
print("\nСтроки device-multi с trial:", um["trial"].sum())
print("Строки device-multi с paid:", um["paid"].sum())

# Те устройства, где есть несколько аккаунтов и почти все только триал+бесплатно, без оплаты => подозрение на триал-мультиаккаунт
dev_sum = um.groupby("device_identifier").agg(
    n_users=("user_id","nunique"),
    n_trial=("trial","sum"),
    n_paid=("paid","sum")).reset_index()
dev_sum["доля_триал"]=(dev_sum["n_trial"]/dev_sum["n_users"]).round(2)
susp = dev_sum[(dev_sum["n_users"]>=2)&(dev_sum["n_paid"]==0)&(dev_sum["n_trial"]>=2)]
print("\nПодозрительных device (>=2 акка, все только триал, ноль платных):", len(susp))
print(susp.sort_values("n_users",ascending=False).head(15).to_string(index=False))
susp.to_csv(os.path.join(OUT,"гипотеза1_подозрительные_devices.csv"), index=False)

# Признак B: одна IP в sessions -> несколько аккаунтов только триал.
print("\nЧитаю sessions (большой) ...")
ses = load("sessions", cols=["user_id","ip_address","created_at"], dtype={"user_id":"Int64"})
ses["created_at"]=tz_naive(ses["created_at"])
print("sessions:", len(ses))
ip_grp = ses.groupby("ip_address")["user_id"].nunique()
ip_multi = ip_grp[ip_grp>1]
print("Уникальных IP:", len(ip_grp))
print("IP, который заходил >1 аккаунт:", len(ip_multi))
print("IP с >3 аккаунтами:", (ip_grp>3).sum())
ip_multi_ids = set(ip_multi.index)

# пользователи на этих IP
ses_multi = ses[ses["ip_address"].isin(ip_multi_ids)][["user_id","ip_address","created_at"]]
um2 = ses_multi.merge(users[["user_id","paid","trial"]], on="user_id", how="left")
ip_sum = um2.groupby("ip_address").agg(n_users=("user_id","nunique"),n_trial=("trial","sum"),n_paid=("paid","sum")).reset_index()
susp_ip = ip_sum[(ip_sum["n_users"]>=2)&(ip_sum["n_paid"]==0)&(ip_sum["n_trial"]>=2)]
print("\nПодозрительных IP (>=2 акка, только триал, ноль платных):", len(susp_ip))
print(susp_ip.sort_values("n_users",ascending=False).head(15).to_string(index=False))
susp_ip.to_csv(os.path.join(OUT,"гипотеза1_подозрительные_ip.csv"), index=False)

# Собираем пользователей-подозреваемых (на подозрительных IP и/или devices)
susp_user_dev = set(dev_multi[dev_multi["device_identifier"].isin(set(susp["device_identifier"]))]["user_id"])
susp_user_ip = set(um2[um2["ip_address"].isin(set(susp_ip["ip_address"]))]["user_id"])
all_susp = susp_user_dev | susp_user_ip
print("\nВсего подозреваемых user (device или ip, все только триал без оплаты):", len(all_susp))
print("  по devices:", len(susp_user_dev), " по ip:", len(susp_user_ip))

# Доля от всех триал-пользователей
print("Всего пробовали триал:", users["trial"].sum())
print("Доля подозреваемых среди триал-пользователей: {:0.2%}".format(len(all_susp)/users["trial"].sum()))

with open(os.path.join(OUT,"гипотеза1_итог.txt"),"w",encoding="utf-8") as f:
    f.write("Всего устройств с >1 аккаунтом: %d\n"%len(multi))
    f.write("Подозрительных устройств (только триал, без оплаты): %d\n"%len(susp))
    f.write("Всего IP с >1 аккаунтом: %d\n"%len(ip_multi))
    f.write("Подозрительных IP (только триал, без оплаты): %d\n"%len(susp_ip))
    f.write("Всего подозреваемых users: %d\n"%len(all_susp))
    f.write("Всего триал-пользователей: %d\n"%users["trial"].sum())
    f.write("Доля подозреваемых среди триал: %.4f\n"%(len(all_susp)/users["trial"].sum()))
print("\nИтог сохранён.")