import requests
import csv
from datetime import datetime, timedelta

# =========================
# 1. 기본 설정
# =========================

# (1) 공공데이터포털 일반 인증키 (Encoding 된 값 그대로)
SERVICE_KEY = "a8a0f1f3139b46bde8977e8d05efad21c8b0161f4645e1d4d557365928494eac"

# (2) 기상청 ASOS 시간자료 조회서비스 End Point
BASE_URL = "http://apis.data.go.kr/1360000/AsosHourlyInfoService/getWthrDataList"

# (3) 종관 번호(지점 번호): 예시로 서울(108)
#    다른 지점 쓰고 싶으면 표 참고해서 숫자만 바꾸면 됨.
STN_ID = "99" # 파주

# (4) 과제 제출일(문자열): YYYYMMDD 형식
#     예: 2025년 6월 10일 제출이면 "20250610"
DUE_DATE_STR = "20251119"  # 실제 제출일로 수정


# =========================
# 2. 공통 호출 함수
# =========================

def fetch_asos_hourly(start_dt: str, start_hh: str,
                      end_dt: str, end_hh: str,
                      stn_id: str = STN_ID,
                      num_of_rows: int = 24):
    """
    ASOS 시간자료 조회 함수

    :param start_dt: 시작일 (YYYYMMDD)
    :param start_hh: 시작시 (HH, 00~23, 2자리 문자열)
    :param end_dt:   종료일 (YYYYMMDD)
    :param end_hh:   종료시 (HH, 00~23, 2자리 문자열)
    :param stn_id:   지점 번호(예: 108 = 서울)
    :param num_of_rows: 한 페이지 결과 수
    :return: item(dict) 리스트
    """
    params = {
        "serviceKey": SERVICE_KEY,       # 인증키
        "pageNo": "1",                   # 페이지 번호
        "numOfRows": str(num_of_rows),   # 한 페이지 결과 수
        "dataType": "JSON",              # 응답 자료 형식 (XML/JSON)
        "dataCd": "ASOS",                # 자료 코드
        "dateCd": "HR",                  # 날짜 코드 (시간자료)
        "startDt": start_dt,             # 시작일
        "startHh": start_hh,             # 시작시
        "endDt": end_dt,                 # 종료일
        "endHh": end_hh,                 # 종료시
        "stnIds": stn_id,                # 지점 번호
    }

    response = requests.get(BASE_URL, params=params, timeout=10)
    response.raise_for_status()  # HTTP 에러 발생 시 예외

    data = response.json()

    header = data["response"]["header"]
    result_code = header.get("resultCode")
    result_msg = header.get("resultMsg")

    # 정상: 0 또는 00 로 오는 경우가 있으므로 둘 다 허용
    if result_code not in ("0", "00"):
        raise RuntimeError(f"API 오류 발생: {result_code} / {result_msg}")

    body = data["response"]["body"]
    items = body.get("items", {}).get("item", [])

    # 결과가 1개일 경우 dict 하나만 올 수 있으므로 리스트로 통일
    if isinstance(items, dict):
        items = [items]

    return items


def save_items_to_csv(items, filename: str):
    """
    API에서 받은 item 리스트를 CSV 파일로 저장
    :param items: dict 리스트
    :param filename: 저장할 파일 이름
    """
    if not items:
        print(f"[경고] {filename} : 저장할 데이터가 없습니다.")
        return

    # CSV 헤더는 첫 번째 item의 키들 사용
    fieldnames = list(items[0].keys())

    with open(filename, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(items)

    print(f"[완료] {filename} 파일로 {len(items)}건 저장")


# =========================
# 3. 과제에서 요구한 3개 구간 호출
# =========================

def main():
    all_items = []

    # ---------- (1) 2024년 12월 04일 15시~18시 ----------
    items1 = fetch_asos_hourly(
        start_dt="20241204",
        start_hh="15",
        end_dt="20241204",
        end_hh="18",
    )
    save_items_to_csv(items1, f"asos_20241204_15_18_stn{STN_ID}.csv")
    all_items.extend(items1)

    # ---------- (2) 2025년 06월 04일 12시~16시 ----------
    items2 = fetch_asos_hourly(
        start_dt="20250604",
        start_hh="12",
        end_dt="20250604",
        end_hh="16",
    )
    save_items_to_csv(items2, f"asos_20250604_12_16_stn{STN_ID}.csv")
    all_items.extend(items2)

    # ---------- (3) 숙제 제출일 이틀 전의 00시~03시 ----------
    due_date = datetime.strptime(DUE_DATE_STR, "%Y%m%d")
    target_date = due_date - timedelta(days=2)
    target_date_str = target_date.strftime("%Y%m%d")

    items3 = fetch_asos_hourly(
        start_dt=target_date_str,
        start_hh="00",
        end_dt=target_date_str,
        end_hh="03",
    )
    save_items_to_csv(items3, f"asos_{target_date_str}_00_03_stn{STN_ID}.csv")
    all_items.extend(items3)

    # ---------- (선택) 세 구간 전체를 하나의 파일로도 저장 ----------
    if all_items:
        save_items_to_csv(all_items, f"asos_all_periods_stn{STN_ID}.csv")


if __name__ == "__main__":
    main()
