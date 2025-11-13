# 환경 설정 가이드

## 1. Python 3.10 설치

### Windows

1. **Python 3.10.11 다운로드**
   - https://www.python.org/downloads/release/python-31011/
   - "Windows installer (64-bit)" 다운로드

2. **설치 시 주의사항**
   - ✅ "Add Python 3.10 to PATH" 체크
   - "Install Now" 클릭

3. **설치 확인**
   ```bash
   python --version
   # Python 3.10.11 출력되면 성공
   ```

## 2. 가상환경 생성 및 활성화

### 프로젝트 폴더로 이동
```bash
cd C:\Users\USER\Downloads\KSAE_AX-Water2025_dataset
```

### 가상환경 생성
```bash
python -m venv venv_water
```

### 가상환경 활성화
```bash
# Windows (CMD)
venv_water\Scripts\activate

# Windows (PowerShell)
venv_water\Scripts\Activate.ps1

# Mac/Linux
source venv_water/bin/activate
```

**성공 시**: 프롬프트 앞에 `(venv_water)` 표시됨

## 3. 패키지 설치

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**예상 소요 시간**: 5-10분

## 4. Jupyter Kernel 등록

```bash
python -m ipykernel install --user --name=venv_water --display-name="Python 3.10 (Water)"
```

## 5. Jupyter Notebook 실행

```bash
jupyter notebook
```

브라우저가 자동으로 열립니다.

### 노트북에서 커널 선택
1. `level1_eda_892.ipynb` 또는 `level2_timeseries_prediction_892.ipynb` 열기
2. 우측 상단 커널 클릭
3. **"Python 3.10 (Water)"** 선택
4. 셀 실행 (Shift + Enter)

## 6. 문제 해결

### TensorFlow 설치 실패 (Windows)

```bash
# Visual C++ Redistributable 설치 필요
# https://aka.ms/vs/17/release/vc_redist.x64.exe
```

### CUDA GPU 사용 (선택사항)

```bash
# CPU만 사용할 경우 현재 설치된 tensorflow 그대로 사용
# GPU 사용하려면:
pip uninstall tensorflow
pip install tensorflow[and-cuda]==2.15.0
```

### 한글 폰트 에러 (matplotlib)

```python
# 노트북 첫 셀에 추가
import matplotlib.pyplot as plt
plt.rcParams['font.family'] = 'Malgun Gothic'  # Windows
# plt.rcParams['font.family'] = 'AppleGothic'  # Mac
```

## 7. 설치 확인

```bash
python -c "import pandas, numpy, matplotlib, sklearn, xgboost, lightgbm, tensorflow; print('✓ 모든 패키지 설치 성공')"
```

## 8. 가상환경 비활성화

작업 완료 후:
```bash
deactivate
```

---

## 빠른 시작 (요약)

```bash
# 1. 가상환경 생성 및 활성화
python -m venv venv_water
venv_water\Scripts\activate

# 2. 패키지 설치
pip install -r requirements.txt

# 3. Jupyter 실행
jupyter notebook

# 4. 노트북 열고 실행
```

---

## 패키지 버전 업데이트

```bash
# 특정 패키지만 업데이트
pip install --upgrade pandas

# 전체 패키지 목록 저장
pip freeze > requirements_freeze.txt
```
