# -*- coding: utf-8 -*-
"""
Этап 1. Тарифы, заказы, подписки, транзакции, триал.
"""
import pandas as pd, numpy as np, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load
sys.stdout.reconfigure(encoding="utf-8")
OUT = r"C:\Users\Admin\Desktop\практика\итог\кейс3\данные_разбор"
os.makedirs(OUT, exist_ok=True)

product = load("product", dtype={"id":"Int64","limit_id":"Int64"})
print("Продукты:")
print(product[["id","name","amount","currency"]].to_string(index=False))

trial = load("product_trial", dtype={"id":"Int64","product_id":"Int64","duration_days":"Int64"})
print("\nТриал:", trial.to_string(index=False))

per = load("product_periods", dtype={"id":"Int64","duration_months":"Int64"})
print("\nПериоды:", per.to_string(index=False))

disc = load("product_period_discounts", dtype={"id":"Int64"})
print("\nСкидки (product_id, period_id, %):", disc[["product_id","period_id","discount_percent"]].to_string(index=False))

# --- users ---
users = load("users")
users["created_at"] = pd.to_datetime(users["created_at"], errors="coerce")
users["trial_used_at"] = pd.to_datetime(users["trial_used_at"], errors="coerce")
print("\n=== users ===")
print("Всего users:", len(users))
print("created_at:", users["created_at"].min(), "->", users["created_at"].max())
print("Использовали триал:", users["trial_used_at"].notna().sum())

# --- orders ---
orders = load("orders", dtype={"user_id":"Int64","product_id":"Int64","period_id":"Int64","provider_id":"Int64","amount":"object"})
orders["created_at"] = pd.to_datetime(orders["created_at"], errors="coerce")
orders["status"] = orders["status"].astype(str)
orders["amount"] = pd.to_numeric(orders["amount"], errors="coerce")
orders["trial"] = orders["trial"].map({"t":True,"true":True,"f":False,"false":False}).fillna(False)
orders["pre_payment"] = orders["pre_payment"].map({"t":True,"true":True,"f":False,"false":False}).fillna(False)
print("\n=== orders ===")
print("Всего orders:", len(orders))
print("Статусы:", orders["status"].value_counts(dropna=False).to_dict())
print("trial-заказы:", orders["trial"].sum())
paid = orders[orders["status"]=="paid"]
print("paid-заказы:", len(paid))
print("paid по тарифам:")
print(paid.groupby("product_id")["amount"].agg(["count","sum","mean"]).round(2).to_string())

# --- subscribe ---
sub = load("subscribe", dtype={"user_id":"Int64","product_id":"Int64"})
sub["created_at"] = pd.to_datetime(sub["created_at"], errors="coerce")
sub["expired_time"] = pd.to_datetime(sub["expired_time"], errors="coerce")
sub["disabled_at"] = pd.to_datetime(sub["disabled_at"], errors="coerce")
print("\n=== subscribe ===")
print("Всего подписок:", len(sub))
print("По тарифам:")
print(sub.groupby("product_id").size().to_string())
print("\nРаспределение по пользователям:")
print(sub.groupby("user_id").size().value_counts().to_string())

# Сохраняем краткие датафреймы
users[["id","created_at","trial_used_at"]].to_csv(os.path.join(OUT,"users_краткий.csv"), index=False)
orders.to_csv(os.path.join(OUT,"orders_подряд.csv"), index=False)
sub.to_csv(os.path.join(OUT,"subscribe_подряд.csv"), index=False)
print("\nСохранено.")