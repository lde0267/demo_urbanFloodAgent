import pandas as pd
import os
import webbrowser
import pandas as pd
import folium
from folium.plugins import MousePosition

def filter_active_stations(input_path, output_path="current_active_stations.csv"):
    """
    기상청 관측지점 메타데이터 CSV 파일에서 종료일이 없는(현재 활성 상태인) 지점만 필터링하여 저장합니다.
    
    :param input_path: 기상청 원본 메타데이터 CSV 파일 경로 (str)
    :param output_path: 필터링 결과를 저장할 파일 경로 (str)
    :return: 필터링된 pandas.DataFrame (실패 시 None)
    """
    try:
        # 1. 파일 읽기 (기상청 기본 인코딩인 cp949 시도)
        df = pd.read_csv(input_path, encoding="cp949", skipinitialspace=True)
        return _process_and_save(df, output_path, is_utf8=False)

    except FileNotFoundError:
        print(f"❌ 에러: 지정한 경로에 파일이 존재하지 않습니다. (입력 경로: {input_path})")
        return None
        
    except UnicodeDecodeError:
        try:
            # 2. 인코딩 에러 발생 시 UTF-8로 재시도
            df = pd.read_csv(input_path, encoding="utf-8", skipinitialspace=True)
            return _process_and_save(df, output_path, is_utf8=True)
        except Exception as e:
            print(f"❌ 에러: 파일을 로드하지 못했습니다. ({e})")
            return None

def _process_and_save(df, output_path, is_utf8=False):
    """데이터를 필터링하고 저장하는 내부 처리 함수"""
    # '종료일' 컬럼이 결측치(NaN/None)인 행만 필터링
    if '종료일' in df.columns:
        # 문자열 공백 및 'nan' 문자열 처리 후 결측값 교체
        df['종료일'] = df['종료일'].astype(str).str.strip().replace({'nan': None, '': None})
        filtered_df = df[df['종료일'].isna()]
    else:
        # 종료일 컬럼명이 정확하지 않은 경우 인덱스 기준 3번째 컬럼(index 2)을 종료일로 간주
        filtered_df = df[df.iloc[:, 2].isna()]

    # CSV 파일 저장 (Excel 깨짐 방지 인코딩)
    filtered_df.to_csv(output_path, index=False, encoding="utf-8-sig")
    
    enc_status = " [UTF-8 인코딩]" if is_utf8 else ""
    print(f"🎉{enc_status} 필터링 완료! 현재 활성 지점 {len(filtered_df)}개가 '{output_path}'에 저장되었습니다.")
    
    return filtered_df

def create_interactive_map(csv_path="current_active_stations.csv", output_html="active_stations_map.html"):
    """
    CSV 파일을 읽어 실제 배경지도(OSM, 구글 위성 등) 위에 대화형(Zoom/Pan) 지도로 시각화하고
    기본 브라우저를 통해 즉시 화면에 띄웁니다.
    """
    if not os.path.exists(csv_path):
        print(f"❌ 에러: '{csv_path}' 파일이 존재하지 않습니다. 먼저 관측지점 필터링 코드를 실행해주세요.")
        return

    # 1. 데이터 불러오기 (한글 깨짐 방지 인코딩 대응)
    try:
        df = pd.read_csv(csv_path, encoding="utf-8-sig")
    except Exception:
        df = pd.read_csv(csv_path, encoding="cp949")

    # 위도, 경도 결측치가 있는 행은 제외
    df = df.dropna(subset=['위도', '경도'])

    # 2. 서울 중심부로 기본 지도 객체 생성 (배경은 깔끔한 상용 스타일인 CartoDB Positron 사용)
    seoul_center = [37.52, 126.98]
    m = folium.Map(
        location=seoul_center,
        zoom_start=11,
        tiles="CartoDB positron"  # 깔끔한 도로 지도 (기본 배경)
    )

    # 3. 추가 지도 레이어 등록 (QGIS의 TMS처럼 우측 상단 레이어 박스에서 변경 가능)
    folium.TileLayer('OpenStreetMap', name='오픈 스트리트 맵').add_to(m)
    folium.TileLayer(
        tiles='https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}',
        attr='Google Satellite Hybrid',
        name='구글 위성 하이브리드(실사 사진)',
        overlay=False
    ).add_to(m)

    # 4. 데이터프레임의 관측소들을 마커(Marker)로 추가
    for idx, row in df.iterrows():
        lat = row['위도']
        lon = row['경도']
        name = row['지점명']
        station_id = row['지점']
        address = row['지점주소']
        start_date = row['시작일']
        
        # 마커 클릭 시 나타날 세련된 HTML 팝업 디자인
        popup_html = f"""
        <div style="font-family: 'Malgun Gothic', sans-serif; width: 220px; font-size: 12px; line-height: 1.5;">
            <h4 style="margin: 0 0 5px 0; color: #1f4e79; font-size: 14px;">📍 {name} 관측소</h4>
            <b>지점 번호:</b> {int(station_id)}<br>
            <b>시작일:</b> {start_date}<br>
            <b>주소:</b> {address}<br>
            <b>좌표:</b> {lat:.4f}, {lon:.4f}
        </div>
        """
        popup = folium.Popup(popup_html, max_width=250)
        
        # 지도 위에 물방울 마커 추가
        folium.Marker(
            location=[lat, lon],
            popup=popup,
            tooltip=f"{name} AWS ({int(station_id)})",  # 마우스를 갖다 댔을 때 뜨는 설명
            icon=folium.Icon(color='red', icon='info-sign')
        ).add_to(m)

    # 마우스가 위치한 곳의 위경도 좌표를 실시간으로 보여주는 유용한 도구
    MousePosition().add_to(m)
    
    # 레이어 전환 컨트롤러 추가 (일반 지도 <-> 구글 위성지도 전환용)
    folium.LayerControl(collapsed=False).add_to(m)

    # 5. 대화형 지도 HTML 저장 및 브라우저 실행
    m.save(output_html)
    print(f"🎉 대화형 실제 배경 지도가 '{output_html}'로 저장되었습니다.")
    
    # 생성된 HTML 지도를 즉시 브라우저 팝업 창으로 오픈
    full_path = os.path.abspath(output_html)
    webbrowser.open(f"file://{full_path}")
    print("🖥️ 웹 브라우저에 실시간 지도가 열렸습니다!")


# =====================================================================
# 테스트 실행 영역 (이 스크립트를 직접 실행할 때만 동작하며, 다른 파일에서 import할 때는 실행되지 않습니다)
# =====================================================================
if __name__ == "__main__":
    # 설정값 정의
    INPUT_FILE = "C:/dongun/rainfallAgent/data/META_관측지점정보_20260714143025.csv"
    OUTPUT_FILE = "./data/current_active_stations.csv"
    OUTPUT_HTML = "./data/active_stations_map.html"
    
    # # 함수 호출 테스트
    # active_stations_df = filter_active_stations(INPUT_FILE, OUTPUT_FILE)
    
    # # 정상 작동 시 데이터프레임의 앞부분 출력해보기
    # if active_stations_df is not None:
    #     print("\n--- 필터링 결과 샘플 ---")
    #     print(active_stations_df[['지점', '지점명', '시작일', '지점주소']].head())

    create_interactive_map(csv_path=OUTPUT_FILE, output_html=OUTPUT_HTML)