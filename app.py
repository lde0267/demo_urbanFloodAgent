import streamlit as st

# 분리한 모듈 임포트
from utils.state_manager import init_session_state
from utils.data_loader import load_station_data, load_drainpoint_data, get_transformer
from components.map_panel import render_map
from components.info_panel import render_info
from components.chat_panel import render_chat
from components.report_panel import render_report_panel

# 1. 페이지 기본 설정
st.set_page_config(layout="wide", page_title="Urban Flood Agent UI", page_icon="🌊")

# 2. 세션 초기화 및 데이터 로드
init_session_state()
station_gdf_5179, station_gdf_4326 = load_station_data()
drain_gdf_5179, drain_gdf_4326 = load_drainpoint_data()
transformer = get_transformer()

# 3. 레이아웃 조립
col_left, col_center, col_right = st.columns([1, 4, 2])

with col_center:
    render_map(station_gdf_4326, drain_gdf_4326)

with col_left:
    render_info(transformer)

with col_right:
    render_chat(transformer)

# 4. 배수시설 통합 리포트 (지도 아래 전체 폭)
render_report_panel()