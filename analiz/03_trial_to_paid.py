# -*- coding: utf-8 -*-
"""
Этап 2. Транзакции + переход с триала на платный тариф + путь бесплатный->платный.
"""
import pandas as pd, numpy as np, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load
sys.stdout.reconfigure(encoding="utf-8")
OUT = r"C:\Users\Admin\Desktop\практика\итог\кейс3\данные_разбор"
os.makedirs(OUT, exist_ok=True)

# users
users = load("users")
def tz_naive(s):
    return pd.to_datetime(s, errors="coerce").dt.tz_localize(None)
users["created_at"] = tz_naive(users["created_at"])
users["trial_used_at"] = tz_naive(users["trial_used_at"])
users.rename(columns={"id":"user_id"}, inplace=True)

# orders (paid = реальная покупка), платные тарифы = 2,3,4 (Silver, Gold, Diamond), Lite=5, Basic=1
orders = load("orders")
orders["created_at"] = tz_naive(orders["created_at"])
orders["amount"] = pd.to_numeric(orders["amount"], errors="coerce")
orders["is_paid"] = orders["status"]=="paid"
orders["is_trial"] = (orders["trial"].astype(str).str.strip()=="t")
paid = orders[orders["is_paid"]].copy()
paid["is_paid_now"] = True
paid = paid[["user_id","product_id","amount","created_at","period_id","provider_id","is_trial"]]

# подписки
sub = load("subscribe")
sub["created_at"] = pd.to_datetime(sub["created_at"], errors="coerce")
sub["expired_time"] = pd.to_datetime(sub["expired_time"], errors="coerce")

# Строим платящих юзеров (кто имеет платный тариф 2/3/4 в подписках)
# подписка продукт 5 = Lite (платный лайт). product 1 = Basic бесплатный.
# В подписках только 2,3,4,5. Все платные.
paid_users = set(sub["user_id"].dropna().astype("int64"))
print("user'ов с подпиской(платной):", len(paid_users))

# Число пользователей всего и платящих
u = users["user_id"].dropna().astype("int64")
all_users = set(u)
print("Всего user_id в users:", len(all_users))

# Гипотеза 3: путь до покупки
# Сначала: среди платящих, сколько использовали триал до покупки?
# Для каждого платящего: дата первого paid non-trial order; и была ли trial_used_at < даты покупки
paid_non_trial = paid[~paid["is_trial"]].copy()
first_paid = paid_non_trial.sort_values("created_at").groupby("user_id").first().reset_index()
first_paid = first_paid[["user_id","created_at"]].rename(columns={"created_at":"first_paid_at"})

m = users.merge(first_paid, on="user_id", how="left")
m["paid_bool"] = m["first_paid_at"].notna()
print("\nПлатящих (первый оплаченный non-trial заказ):", m["paid_bool"].sum())
print("Всего users:", len(m))

# Использовали триал до первой покупки?
m["trial_before_purchase"] = (m["trial_used_at"].notna()) & (m["first_paid_at"].notna()) & (m["trial_used_at"] <= m["first_paid_at"])
tp = m[m["paid_bool"]]
print("Из платящих: использовали триал до покупки:", tp["trial_before_purchase"].sum())
print("Из платящих: купили БЕЗ триала:", (~tp["trial_before_purchase"]).sum())

# Время между регистрацией и первой покупкой
gd = tp[tp["first_paid_at"].notna() & tp["created_at"].notna()].copy()
gd["days_to_purchase"] = (gd["first_paid_at"] - gd["created_at"]).dt.total_seconds()/86400
print("\nДни от регистрации до первой покупки (платящие):")
print(gd["days_to_purchase"].describe().round(2).to_string())
print("\nРаспределение (дней):")
bins=[-1,0,1,3,7,14,30,60,90,180,365,99999]
labels=["0","<1","1-3","3-7","7-14","14-30","30-60","60-90","90-180","180-365","365+"]
gd["bin"]=pd.cut(gd["days_to_purchase"],bins=bins,labels=labels)
print(gd["bin"].value_counts().reindex(labels).to_string())

# Сколько пользователей вообще пробовали триал
print("\nПробовали триал (всего):", m["trial_used_at"].notna().sum())
trial_users = m[m["trial_used_at"].notna()]
print("Из пробовавших триал: купили:", trial_users["paid_bool"].sum())

# Будут ли платящие использовать триал-подписку (Lite)?
# Доля платящих по тарифу первой подписки
sub_first = sub.sort_values("created_at").groupby("user_id").first().reset_index()
print("\nПервый тариф подписки по платящим:")
sub_first_paid = sub_first[sub_first["user_id"].isin(paid_users)]
print(sub_first_paid["product_id"].value_counts().to_string())

# Сохраняем
gd[["user_id","created_at","first_paid_at","days_to_purchase","bin","trial_before_purchase"]].to_csv(
    os.path.join(OUT,"путь_покупки.csv"), index=False)
print("\nСохранено путь_покупки.csv")