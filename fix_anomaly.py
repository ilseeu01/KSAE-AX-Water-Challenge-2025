#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import pandas as pd
import numpy as np

RESERVOIR_ID = 892
DATA_FILE = f'output/{RESERVOIR_ID}/waterlevel_{RESERVOIR_ID}.csv'

# 데이터 로드
df = pd.read_csv(DATA_FILE, parse_dates=['obs_date'])

print("보간 전:")
print(df.iloc[23938:23943][['obs_date', 'item_wlvl', 'item_rate']])

# 저수지 제원 (사수위: 87.84m)
MIN_WLVL = 87.84

# item_rate == 0 또는 item_wlvl < 사수위인 경우 이상치로 판단
anomaly_mask = (df['item_rate'] == 0) | (df['item_wlvl'] < MIN_WLVL)

# 이상치를 NaN으로 변경
df.loc[anomaly_mask, 'item_wlvl'] = np.nan
df.loc[anomaly_mask, 'item_rate'] = np.nan

# 선형 보간
df['item_wlvl'] = df['item_wlvl'].interpolate(method='linear')
df['item_rate'] = df['item_rate'].interpolate(method='linear')

# 혹시 남은 NaN 처리
df['item_wlvl'] = df['item_wlvl'].ffill().bfill()
df['item_rate'] = df['item_rate'].ffill().bfill()

print("\n보간 후:")
print(df.iloc[23938:23943][['obs_date', 'item_wlvl', 'item_rate']])

# 저장
df.to_csv(DATA_FILE, index=False, encoding='utf-8')

print(f"\n수정 완료: {DATA_FILE}")
print(f"이상치 보간: {anomaly_mask.sum()}개 행")
