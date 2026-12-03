# -*- coding: utf-8 -*-
"""
Кейс 3 (Синаптик). Разбор выгрузки БД. Справочник колонок и загрузчики.
Корневые CSV не имеют строки заголовка -> берём структуру из db_structure/*.csv.
"""
import pandas as pd
import os

ROOT = r"C:\Users\Admin\Desktop\3 кейс"
DBSTRUCT = os.path.join(ROOT, "db_structure")

# Колонки таблиц из db_structure (первая строка файла структуры = список колонок)
def header_of(table_csv):
    p = os.path.join(DBSTRUCT, table_csv)
    with open(p, "r", encoding="utf-8") as f:
        h = f.readline().strip().split(";")
    # адресуем дубликаты и убираем BOM
    seen = {}
    out = []
    for c in h:
        c = c.lstrip("\ufeff")
        n = seen.get(c, 0)
        seen[c] = n + 1
        out.append(c if n == 0 else f"{c}.{n}")
    return out

COLS = {}

for t in ["adv_view_history","advertising_ids","client_app_config","country_disabled_products",
          "currency_rates","device_code","devices","external_accounts","goose_db_version",
          "locale","locations","metric_values","mobile_version","nodes","orders",
          "payment_categories","payment_providers","product","product_period_discounts",
          "product_periods","product_trial","proxy_user_connection_logs","referral_code_used",
          "referral_config","referral_history","saved_payment_methods","save_location",
          "server_categories","sessions","subscribe","task_history","transactions","user_blocks","users"]:
    COLS[t] = header_of(t + ".csv")

def load(name, cols=None, dtype=None, nrows=None):
    path = os.path.join(ROOT, name + ".csv")
    cols_full = COLS[name]
    use = cols if cols else cols_full
    return pd.read_csv(path, sep=";", encoding="utf-8", header=None, names=cols_full,
                       dtype=dtype, usecols=use, on_bad_lines="skip", low_memory=False,
                       nrows=nrows)

if __name__ == "__main__":
    for t in ["users","orders","subscribe","product","sessions","devices","adv_view_history"]:
        print(t, "->", COLS[t])
    print("users head:")
    print(load("users").head(2).to_string())