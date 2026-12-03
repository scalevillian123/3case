# -*- coding: utf-8 -*-
"""
Кейс 3 (Синаптик). Разбор выгрузки БД VPN-сервиса.
Этап 1: users, orders, subscribe, transactions, products, product_trial.
Читаем CSV с учётом кавычек; разделитель ';'.
"""
import pandas as pd
import numpy as np
import os, sys, io

ROOT = r"C:\Users\Admin\Desktop\3 кейс"
OUT = r"C:\Users\Admin\Desktop\практика\итог\кейс3\данные_разбор"
os.makedirs(OUT, exist_ok=True)
sys.stdout.reconfigure(encoding="utf-8")

def load(name, cols=None, dtype=None):
    path = os.path.join(ROOT, name)
    return pd.read_csv(path, sep=";", encoding="utf-8", dtype=dtype, usecols=cols,
                       on_bad_lines="skip", low_memory=False)

# ---------- Справочники ----------
product = load("product.csv")
print("Продукты:")
print(product[["id","name","amount"]].to_string(index=False))

prices = {"4":"Diamond","1":"Basic","2":"Silver","3":"Gold","5":"Lite"}

users = load("users.csv")
print("\nUsers: строк", len(users))
print(users.columns.tolist())
print(users.head(3).to_string())

# Ключевые даты
for c in ["created_at","trial_used_at","logout_at"]:
    if c in users.columns:
        users[c] = pd.to_datetime(users[c], errors="coerce")

print("\nДиапазон created_at:", users["created_at"].min(), "->", users["created_at"].max())
print("Всего users:", len(users))
print("Есть trial_used_at:", users["trial_used_at"].notna().sum())
print("deleted_at непусто:", users["deleted_at"].notna().sum() if "deleted_at" in users.columns else "нет")

users[["id","created_at","trial_used_at","deleted_at"]].to_csv(os.path.join(OUT,"users_краткий.csv"), index=False)