#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
저수율(item_rate) 결측치(0 값) 보간 스크립트
"""

import pandas as pd
import numpy as np
from pathlib import Path

RESERVOIR_ID = 892
DATA_FILE = Path(f'output/{RESERVOIR_ID}/waterlevel_{RESERVOIR_ID}.csv')

print("=" * 60)
print("저수율 결측치 보간 시작")
print("=" * 60)

# 데이터 로드
df = pd.read_csv(DATA_FILE, parse_dates=['obs_date'])
print(f"\n원본 데이터: {len(df):,}행")

# 0 값 확인
zero_mask = df['item_rate'] == 0
n_zeros = zero_mask.sum()

print(f"\nitem_rate == 0인 행: {n_zeros}개")

if n_zeros > 0:
    print("\n결측치 위치:")
    print(df[zero_mask][['obs_date', 'item_wlvl', 'item_rate']].head(20))

    # 0을 NaN으로 변경 후 선형 보간
    df.loc[zero_mask, 'item_rate'] = np.nan

    # 선형 보간 (앞뒤 값의 선형 보간)
    df['item_rate'] = df['item_rate'].interpolate(method='linear', limit_direction='both')

    # 혹시 남은 NaN이 있으면 앞값으로 채우기
    df['item_rate'] = df['item_rate'].fillna(method='ffill').fillna(method='bfill')

    print(f"\n✓ 보간 완료")
    print("\n보간 후 값:")
    # 원래 0이었던 위치의 새 값 출력
    # zero_mask를 다시 사용할 수 없으므로, 전체를 다시 읽어야 하거나 인덱스를 저장해야 함

    # 백업 생성
    backup_file = DATA_FILE.parent / f'waterlevel_{RESERVOIR_ID}_backup.csv'
    df_backup = pd.read_csv(DATA_FILE)
    df_backup.to_csv(backup_file, index=False, encoding='utf-8')
    print(f"\n✓ 백업 저장: {backup_file}")

    # 수정된 파일 저장
    df.to_csv(DATA_FILE, index=False, encoding='utf-8')
    print(f"✓ 수정된 파일 저장: {DATA_FILE}")

    # 검증
    df_check = pd.read_csv(DATA_FILE)
    n_zeros_after = (df_check['item_rate'] == 0).sum()
    print(f"\n검증: item_rate == 0인 행: {n_zeros_after}개")

else:
    print("\n결측치 없음 - 처리 불필요")

print("\n" + "=" * 60)
print("완료")
print("=" * 60)
