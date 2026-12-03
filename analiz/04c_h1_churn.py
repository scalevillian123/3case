# -*- coding: utf-8 -*-
"""
Гипотеза 1 (глубже). Триал-мультиаккаунты: churn аккаунтов.
Фокус: аккаунты, которые использовали триал, затем удалены/вышли,
и на том же устройстве создан новый аккаунт (тоже триал/бесплатно).
Дополнительно: доля всех триал-пользователей, которые НИКОГДА не платили.
"""
import pandas as pd, numpy as np, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load
sys.stdout.reconfigure(encoding="utf-8")
OUT = r"C:\Users\Admin\Desktop\практика\итог\кейс3\данные_разбор"
os.makedirs(OUT, exist_ok=True)
def tz_naive(s): return pd.to_datetime(s, errors="coerce").dt.tz_localize(None)

users = load("users", dtype={"id":"Int64"})
users["created_at"]=tz_naive(users["created_at"])
users["trial_used_at"]=tz_naive(users["trial_used_at"])
users["deleted_at"]=tz_naive(users["deleted_at"])
users["logout_at"]=tz_naive(users["logout_at"])
users.rename(columns={"id":"user_id"},inplace=True)
sub = load("subscribe", dtype={"user_id":"Int64"})
paid_users = set(sub["user_id"].dropna().astype("int64"))
users["paid"]=users["user_id"].isin(paid_users)
users["trial"]=users["trial_used_at"].notna()

print("Всего users:",len(users))
print("trial:",users["trial"].sum()," paid:",users["paid"].sum())
print("trial И НЕ paid:", (users["trial"] & ~users["paid"]).sum())
print("trial И paid:", (users["trial"] & users["paid"]).sum())
print("Триал-пользователей, которые никогда не платили, от всех:", 
      ((users["trial"] & ~users["paid"]).sum()/users["trial"].sum()).round(4))

# --- device_code: посмотрим на его связь с аккаунтами ---
dc = load("device_code")
print("\ndevice_code колонки:", dc.columns.tolist(), "строк:", len(dc))
print(dc.head(3).to_string())

# --- device_code связывает пользователей через device: сколько аккаунтов на одном device через коды ---
dc["accepted_by_user_id"]=pd.to_numeric(dc["accepted_by_user_id"],errors="coerce").astype("Int64")
dc_acc = dc.dropna(subset=["accepted_by_user_id","device_id"])
acc_per_device = dc_acc.groupby("device_id")["accepted_by_user_id"].nunique()
print("\ndevice_code уникальных device:", dc_acc["device_id"].nunique())
print("device с несколькими аккаунтами (через коды):", (acc_per_device>1).sum())

# --- удалённые аккаунты, использовавшие триал, и их перерождение на том же устройстве ---
devs = load("devices", dtype={"user_id":"Int64"})
devs = devs[["device_identifier","user_id"]]
print("\ndevices строк:", len(devs))

# аккаунты, что удалены и пробовали триал
del_trial = users[(users["trial"]) & (users["deleted_at"].notna())]
print("Удалённых аккаунтов с триалом:", len(del_trial))
# аккаунты удалены и НЕ платили
del_notpaid = users[users["deleted_at"].notna() & ~users["paid"]]
print("Удалённых аккаунтов, не плативших:", len(del_notpaid))

# Соединяем: устройства удалённых триал-аккаунтов -> на каком ещё счётчике тот же device?
dt_dev = devs[devs["user_id"].isin(set(del_trial["user_id"]))]
print("Строк device для удалённых триал-аккаунтов:", len(dt_dev))
# те же device_identifier фигурируют ли у других аккаунтов
dt_ids = set(dt_dev["device_identifier"])
reused = devs[devs["device_identifier"].isin(dt_ids)].groupby("device_identifier")["user_id"].nunique()
print("Таких device связано с >1 аккаунтом:", (reused>1).sum())

# Финальная сводка H1
print("\n=== ИТОГ H1 ===")
print("Всего user_ов с триалом:", users["trial"].sum())
print("  из них в итоге платили:", (users["trial"] & users["paid"]).sum())
print("  из них НЕ платили (только триал, без покупки):", (users["trial"] & ~users["paid"]).sum())
print("Удалённых аккаунтов всего:", users["deleted_at"].notna().sum())
print("Аккаунтов, где триал и затем удалён:", len(del_trial))

# Заключение инструментов из логов: смотрим user_blocks (анти-спам)
bl = load("user_blocks")
print("\nuser_blocks типов:", bl["type"].value_counts(dropna=False).to_dict())
print("Причин блокировки:", bl["block_reason"].value_counts(dropna=False).to_dict())
bl.to_csv(os.path.join(OUT,"user_blocks_разбор.csv"), index=False)