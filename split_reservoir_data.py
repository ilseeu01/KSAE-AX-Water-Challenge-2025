#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
저수지별 데이터 분할 스크립트
수위/기상/기상예보를 equip_no 기준으로 폴더별 저장
"""

import pandas as pd
import numpy as np
import os
from pathlib import Path
from datetime import datetime

# ========== 경로 설정 ==========
PATH_WATERLEVEL = "original_data/collected_waterlevel_data_final.csv"
PATH_WEATHER    = "original_data/collected_weather_data_final.csv"
PATH_FORECAST   = "original_data/collected_weather_forecast_data_final.csv"
PATH_META       = "original_data/facility_para_배포용.csv"
OUT_DIR         = "output"

# ========== 로그 초기화 ==========
log_lines = []

def log(msg):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] {msg}"
    print(line)
    log_lines.append(line)

# ========== 메인 처리 ==========
def main():
    log("=" * 60)
    log("저수지별 데이터 분할 시작")
    log("=" * 60)

    os.makedirs(OUT_DIR, exist_ok=True)

    # 0. 매핑 데이터 로드 (장비번호 → 지배관측소)
    log("\n[0/3] 매핑 데이터 로드 중...")
    equip_to_stn = {}
    try:
        df_meta = pd.read_csv(PATH_META, encoding='utf-8-sig')
        df_meta.columns = df_meta.columns.str.strip()

        # 장비번호 컬럼 찾기
        equip_col = None
        stn_col = None
        for col in df_meta.columns:
            if '장비번호' in col or 'EQUIP' in col.upper():
                equip_col = col
            elif '지배관측소' in col or 'STATION' in col.upper():
                stn_col = col

        if equip_col and stn_col:
            for idx, row in df_meta.iterrows():
                try:
                    # 장비번호: 콤마 제거 후 int 변환
                    equip_no = str(row[equip_col]).replace(',', '').strip()
                    equip_no = int(float(equip_no))

                    # 지배관측소
                    stn_id = int(float(row[stn_col]))

                    equip_to_stn[equip_no] = stn_id
                except:
                    continue

            log(f"  ✓ 매핑 데이터 로드 완료: {len(equip_to_stn)}개 저수지")
        else:
            log(f"  ✗ 매핑 컬럼을 찾을 수 없음")

    except Exception as e:
        log(f"  ✗ 매핑 데이터 로드 실패: {e}")

    # 1. 수위 데이터 처리
    log("\n[1/3] 수위 데이터 처리 중...")
    try:
        df_wl = pd.read_csv(PATH_WATERLEVEL, encoding='utf-8-sig')
        df_wl.columns = df_wl.columns.str.strip()

        # 컬럼명 표준화
        col_map = {}
        for col in df_wl.columns:
            col_upper = col.upper()
            if 'EQUIP' in col_upper and 'NO' in col_upper:
                col_map[col] = 'equip_no'
            elif 'OBS' in col_upper and 'DATE' in col_upper:
                col_map[col] = 'obs_date'
            elif 'WLVL' in col_upper:
                col_map[col] = 'item_wlvl'
            elif 'RATE' in col_upper:
                col_map[col] = 'item_rate'

        df_wl.rename(columns=col_map, inplace=True)
        df_wl['obs_date'] = pd.to_datetime(df_wl['obs_date'], errors='coerce')
        df_wl.dropna(subset=['equip_no', 'obs_date'], inplace=True)
        df_wl['equip_no'] = df_wl['equip_no'].astype(int)
        df_wl.drop_duplicates(inplace=True)
        df_wl.sort_values('obs_date', inplace=True)

        # 2025년 7월 1일 이후 데이터만 필터링
        df_wl = df_wl[df_wl['obs_date'] >= '2025-07-01'].copy()

        wl_count = 0
        fixed_count = 0
        for equip_no, group in df_wl.groupby('equip_no'):
            if len(group) == 0:
                log(f"  SKIP 저수지 {equip_no}: 수위 데이터 없음")
                continue

            # 저수율 0.0 결측치 보정 (선형 보간)
            group = group.sort_values('obs_date').reset_index(drop=True)
            zero_mask = (group['item_rate'] == 0.0)
            zero_count = zero_mask.sum()

            if zero_count > 0:
                # 0.0을 NaN으로 바꾸고 선형 보간
                group.loc[zero_mask, 'item_rate'] = np.nan
                group['item_rate'] = group['item_rate'].interpolate(method='linear', limit_direction='both')
                fixed_count += zero_count
                log(f"  저수지 {equip_no}: 저수율 0.0 값 {zero_count}개 보간")

            # 1시간 간격으로 리샘플링 (정시 데이터 보장)
            # 방법: 각 정시에 가장 가까운 데이터 선택 (±10분 이내)
            group['obs_date'] = pd.to_datetime(group['obs_date'])
            start = group['obs_date'].min().floor('h')
            end = group['obs_date'].max().ceil('h')
            hourly_range = pd.date_range(start, end, freq='h')

            resampled = []
            for target_time in hourly_range:
                # ±10분 이내 데이터 찾기
                mask = (group['obs_date'] >= target_time - pd.Timedelta(minutes=10)) & \
                       (group['obs_date'] <= target_time + pd.Timedelta(minutes=10))
                candidates = group[mask]

                if len(candidates) > 0:
                    # 가장 가까운 시간 선택
                    time_diff = (candidates['obs_date'] - target_time).abs()
                    closest_idx = time_diff.idxmin()
                    row = candidates.loc[closest_idx].copy()
                    row['obs_date'] = target_time  # 정시로 맞춤
                    resampled.append(row)

            if len(resampled) > 0:
                group_resampled = pd.DataFrame(resampled)

                folder = Path(OUT_DIR) / str(equip_no)
                folder.mkdir(exist_ok=True)
                out_file = folder / f"waterlevel_{equip_no}.csv"
                group_resampled.to_csv(out_file, index=False, encoding='utf-8')
                wl_count += 1
            else:
                log(f"  SKIP 저수지 {equip_no}: 리샘플링 후 데이터 없음")

        log(f"  ✓ 수위: {wl_count}개 저수지 저장 완료")
        if fixed_count > 0:
            log(f"  ✓ 저수율 0.0 결측치 총 {fixed_count}개 보간 완료")

    except Exception as e:
        log(f"  ✗ 수위 처리 실패: {e}")

    # 2. 기상 데이터 처리 (STN_ID → 장비번호 매핑)
    log("\n[2/3] 기상 데이터 처리 중...")
    if not os.path.exists(PATH_WEATHER):
        log(f"  SKIP: {PATH_WEATHER} 파일 없음")
    elif len(equip_to_stn) == 0:
        log(f"  SKIP: 매핑 데이터 없음")
    else:
        try:
            df_weather = pd.read_csv(PATH_WEATHER, encoding='utf-8-sig')
            df_weather.columns = df_weather.columns.str.strip()

            # TM 파싱 (YYYYMMDDHHmm 형식)
            if 'TM' in df_weather.columns:
                df_weather['TM'] = pd.to_datetime(df_weather['TM'], format='%Y%m%d%H%M', errors='coerce')

            # STN_ID 처리
            if 'STN_ID' in df_weather.columns:
                df_weather.dropna(subset=['TM', 'STN_ID'], inplace=True)
                df_weather['STN_ID'] = df_weather['STN_ID'].astype(int)
                df_weather.drop_duplicates(inplace=True)
                df_weather.sort_values('TM', inplace=True)

                # STN_ID → 장비번호 역매핑
                stn_to_equip = {v: k for k, v in equip_to_stn.items()}

                weather_count = 0
                for stn_id, equip_no in stn_to_equip.items():
                    weather_subset = df_weather[df_weather['STN_ID'] == stn_id].copy()

                    if len(weather_subset) == 0:
                        log(f"  SKIP 저수지 {equip_no}: STN_ID {stn_id} 기상 데이터 없음")
                        continue

                    # 2025년 데이터만 필터링
                    weather_subset_2025 = weather_subset[weather_subset['TM'].dt.year == 2025].copy()

                    if len(weather_subset_2025) == 0:
                        log(f"  SKIP 저수지 {equip_no}: 2025년 기상 데이터 없음")
                        continue

                    weather_subset_2025['equip_no'] = equip_no
                    folder = Path(OUT_DIR) / str(equip_no)
                    folder.mkdir(exist_ok=True)
                    out_file = folder / f"weather_{equip_no}.csv"
                    weather_subset_2025.to_csv(out_file, index=False, encoding='utf-8')
                    weather_count += 1

                log(f"  ✓ 기상: {weather_count}개 저수지 저장 완료")
            else:
                log(f"  ✗ STN_ID 컬럼 없음")

        except Exception as e:
            log(f"  ✗ 기상 처리 실패: {e}")

    # 3. 기상예보 데이터 처리
    log("\n[3/3] 기상예보 데이터 처리 중...")
    if not os.path.exists(PATH_FORECAST):
        log(f"  SKIP: {PATH_FORECAST} 파일 없음")
    else:
        try:
            df_fc = pd.read_csv(PATH_FORECAST, encoding='utf-8-sig')
            df_fc.columns = df_fc.columns.str.strip()

            # 컬럼명 표준화
            col_map = {}
            for col in df_fc.columns:
                col_upper = col.upper()
                if 'EQUIP' in col_upper and 'CODE' in col_upper:
                    col_map[col] = 'equip_no'
                elif 'F_CAST' in col_upper and 'TIME' in col_upper:
                    col_map[col] = 'F_CAST_TIME'
                elif col_upper == 'F_TIME':
                    col_map[col] = 'F_TIME'
                elif 'F_RAIN' in col_upper:
                    col_map[col] = 'F_RAIN'

            df_fc.rename(columns=col_map, inplace=True)
            df_fc['F_CAST_TIME'] = pd.to_datetime(df_fc['F_CAST_TIME'], errors='coerce')
            df_fc['F_TIME'] = pd.to_datetime(df_fc.get('F_TIME', pd.Series()), errors='coerce')
            df_fc.dropna(subset=['equip_no', 'F_CAST_TIME'], inplace=True)
            df_fc['equip_no'] = df_fc['equip_no'].astype(int)
            df_fc.drop_duplicates(inplace=True)
            df_fc.sort_values('F_CAST_TIME', inplace=True)

            fc_count = 0
            for equip_no, group in df_fc.groupby('equip_no'):
                if len(group) == 0:
                    log(f"  SKIP 저수지 {equip_no}: 기상예보 데이터 없음")
                    continue

                # F_CAST_TIME, F_TIME 순으로 정렬
                group_sorted = group.sort_values(['F_CAST_TIME', 'F_TIME']).reset_index(drop=True)

                folder = Path(OUT_DIR) / str(equip_no)
                folder.mkdir(exist_ok=True)
                out_file = folder / f"weather_forecast_{equip_no}.csv"
                group_sorted.to_csv(out_file, index=False, encoding='utf-8')
                fc_count += 1

            log(f"  ✓ 기상예보: {fc_count}개 저수지 저장 완료")

        except Exception as e:
            log(f"  ✗ 기상예보 처리 실패: {e}")

    # 로그 저장
    log("\n" + "=" * 60)
    log("처리 완료")
    log("=" * 60)

    log_file = Path(OUT_DIR) / "log.txt"
    with open(log_file, 'w', encoding='utf-8') as f:
        f.write("\n".join(log_lines))

    print(f"\n로그 저장: {log_file}")

if __name__ == "__main__":
    main()
