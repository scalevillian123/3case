# -*- coding: utf-8 -*-
"""
Гипотеза 1 (уточнённая). Мультиаккаунты ради триала.
Ослабляем фильтры и смотрим распределения:
  - устройства, где много аккаунтов (device_identifier на много user).
  - у таких аккаунтов доля триал без оплаты.
  - повторные триалы на одном устройстве с новых аккаунтов и близко по времени.
  - совпадение email-паттернов (плюс-адреса, временные домены).
"""
import pandas as pd, numpy as np, os, sys, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load
sys.stdout.reconfigure(encoding="utf-8")
OUT = r"C:\Users\Admin\Desktop\практика\итог\кейс3\данные_разбор"
os.makedirs(OUT, exist_ok=True)
def tz_naive(s): return pd.to_datetime(s, errors="coerce").dt.tz_localize(None)

users = load("users", dtype={"id":"Int64"})
users["created_at"]=tz_naive(users["created_at"])
users["trial_used_at"]=tz_naive(users["trial_used_at"])
users.rename(columns={"id":"user_id"},inplace=True)
sub = load("subscribe", dtype={"user_id":"Int64"})
paid_users = set(sub["user_id"].dropna().astype("int64"))
users["paid"]=users["user_id"].isin(paid_users)
users["trial"]=users["trial_used_at"].notna()
print("users:",len(users)," paid:",users["paid"].sum()," trial:",users["trial"].sum())

# Подготовим email: нормализуем, вытащим паттерн
users["email"]=users["email"].astype(str)

# 1) Устройства с многими аккаунтами
devs = load("devices", dtype={"user_id":"Int64"})
devs=devs[["device_identifier","user_id","client_type","os","brand"]]
print("devices:",len(devs))
dev_cnt = devs.groupby("device_identifier")["user_id"].nunique().rename("n_acc")
devs = devs.merge(dev_cnt,on="device_identifier",how="left")
devs_multi = devs[devs["n_acc"]>=2].copy()
print("строк device у >=2 аккаунтов:",len(devs_multi),"устройств:",devs_multi["device_identifier"].nunique())

# присоединим инфо о пользователях
dm = devs_multi.merge(users[["user_id","paid","trial","trial_used_at","created_at","email"]],on="user_id",how="left")
# по каждому устройству: сколько аккаунтов имеют триал, сколько платных
dm["paid_b"]=dm["paid"].fillna(False).astype(bool)
dm["trial_b"]=dm["trial"].fillna(False).astype(bool)
per_dev = dm.groupby("device_identifier").agg(
        n_acc=("user_id","nunique"),
        n_trial=("trial_b","sum"),
        n_paid=("paid_b","sum"),
        n_no_paid_no_trial=("trial_b", lambda s: (~dm.loc[s.index,"paid_b"] & ~dm.loc[s.index,"trial_b"]).sum())
    ).reset_index()
per_dev["доля_триал_без_оплаты"]=(per_dev["n_trial"]/per_dev["n_acc"]).round(2)
# устройства со множеством триальных аккаунтов без оплаты
per_dev["trial_only"] = per_dev["n_paid"]==0
per_dev["только_триал_без_оплаты"] = per_dev["trial_only"] & (per_dev["n_trial"]>=1)
print("\nУстройств, где все аккаунты НЕ платили (в т.ч. триал):", (per_dev["trial_only"]&(per_dev["n_acc"]>=2)).sum())
print("Из них с >=1 триалом:", (per_dev["trial_only"]&(per_dev["n_trial"]>=1)).sum())
print("Устройств с >=2 триалами, ноль платных:", ((per_dev["n_trial"]>=2)&(per_dev["n_paid"]==0)).sum())

# TOP устройства по кол-ву триал-аккаунтов без оплаты
score = per_dev[per_dev["n_trial"]>=2].sort_values("n_trial",ascending=False)
print("\nТоп-устройства по числу триальных аккаунтов (все без оплаты):")
print(score[score["n_paid"]==0].head(12).to_string(index=False))
score.to_csv(os.path.join(OUT,"гипотеза1_устройства_по_триалам.csv"), index=False)

# многократные триалы на устройстве с новыми аккаунтами близко по времени:
# вытащим пары (device, user, trial_time) и проверим интервалы между триалами одного устройства
acc_trial = dm[dm["trial_b"]][["device_identifier","user_id","trial_used_at","created_at"]].dropna(subset=["trial_used_at"])
print("\nСтрок (device,user) с триалом:",len(acc_trial))
# сколько шагов триал-->повторный триал на одном устройстве < 14 дней
from itertools import combinations
count_repeat=0; total_style=0; repeat_rows=[]
g = acc_trial.groupby("device_identifier")
info=[]
for dev,gr in g:
    if gr["trial_used_at"].nunique()<2: continue
    lst = gr[["user_id","trial_used_at"]].sort_values("trial_used_at")
    for (u1,t1),(u2,t2) in zip(list(zip(lst["user_id"],lst["trial_used_at"])),
                                list(zip(lst["user_id"],lst["trial_used_at"]))[1:]):
        if (t2-t1).total_seconds()/86400 <= 30:
            info.append((dev,u1,u2,t1,t2,(t2-t1).total_seconds()/86400))
print("Пар соседних триалов одного устройства с интервалом<=30 дней:",len(info))
if info:
    df1=pd.DataFrame(info,columns=["device","user1","user2","trial1","trial2","gap_days"])
    df1["user1"],df1["user2"]=df1["user1"].astype("int64"),df1["user2"].astype("int64")
    # кем были эти users
    df1=df1.merge(users[["user_id","paid","email"]],left_on="user2",right_on="user_id",how="left",suffixes=("","_u2"))
    df1["user2_paid"]=df1["paid"]
    df1=df1.drop(columns=["paid","user_id"])
    # сколько таких пар где второй НЕ платил
    print("Пар, где повторный триал у НЕ-платящего:",(df1["user2_paid"]==False).sum())
    df1.to_csv(os.path.join(OUT,"гипотеза1_повторные_триалы_30д.csv"),index=False)
    print(df1.head(10).to_string())

# 2) IP
ses = load("sessions", cols=["user_id","ip_address","created_at"], dtype={"user_id":"Int64"})
ses["created_at"]=tz_naive(ses["created_at"])
uip = users[["user_id","paid","trial"]]
sm = ses.merge(uip,on="user_id",how="left")
per_ip = sm.groupby("ip_address").agg(n_acc=("user_id","nunique"),n_trial=("trial","sum"),
        n_paid=("paid","sum"),n_user=("user_id","count")).reset_index()
per_ip["trial_only"]=per_ip["n_paid"]==0
print("\nIP с >=2 аккаунтами, где все НЕ платили:",(per_ip["trial_only"]&(per_ip["n_acc"]>=2)).sum())
print("IP с >=3 триалами, ноль платных:",((per_ip["n_trial"]>=3)&(per_ip["n_paid"]==0)).sum())
top_ip=per_ip[(per_ip["n_trial"]>=3)&(per_ip["n_paid"]==0)].sort_values("n_trial",ascending=False)
print("\nТоп-IP по триалам без оплаты:")
print(top_ip.head(12).to_string(index=False))
top_ip.to_csv(os.path.join(OUT,"гипотеза1_IP_по_триалам.csv"),index=False)

# 3) email-паттерны: плюс-адреса (user+tag@) и временные домены среди триал-пользователей
plus = users["email"].str.contains(r"\+",regex=True,na=False)
print("\nEmail с '+' (плюс-адреса):",plus.sum()," из них триал:",users.loc[plus,"trial"].sum())
# домены
dom = users["email"].str.extract(r"@([\w.-]+)$")[0]
print("\nТоп-20 доменов у триал-пользователей (без оплаты):")
tno = users[(users["trial"])&(~users["paid"])]
print(tno["email"].str.extract(r"@([\w.-]+)$")[0].value_counts().head(20).to_string())