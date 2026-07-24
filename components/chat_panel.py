import streamlit as st
import re
import os
from dotenv import load_dotenv

# core 모듈에서 임포트 (경로에 맞게 수정 필요)
from core.llm_process import analyze_weather_with_llm, analyze_drain_report_with_llm
from core.location_rainfall_min import SpatialLocator, WeatherAPIClient, AgentPayloadBuilder
from core.generate_report import generate_full_report

def render_chat(transformer):
    st.subheader("💬 에이전트 챗")

    # 이전 대화 출력
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # 사용자 입력 처리
    if prompt := st.chat_input("명령 입력 (예: 202208082100 날씨 분석)"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            if not st.session_state.clicked_point:
                response_text = "⚠️ 먼저 지도에서 분석할 타겟 지점(또는 배수시설)을 클릭해 주세요."
                st.markdown(response_text)
                st.session_state.messages.append({"role": "assistant", "content": response_text})
                return

            time_match = re.search(r'\d{12}', prompt)
            if not time_match:
                response_text = "⚠️ 조회하실 시각을 12자리(YYYYMMDDHHMM)로 입력해주세요. 예: 202208082130"
                st.markdown(response_text)
                st.session_state.messages.append({"role": "assistant", "content": response_text})
                return
            target_time = time_match.group()
            st.session_state.target_time = target_time

            unq_no = st.session_state.clicked_unq_no

            if unq_no:
                # 배수시설이 선택된 경우: 통합 리포트(강수량+수위) 생성 후 전문가 분석
                try:
                    cache_key = (unq_no, target_time)
                    with st.spinner(f"🚀 {unq_no} / {target_time} 통합 리포트를 생성하는 중..."):
                        result = generate_full_report(unq_no, target_time)
                        # report_panel에서도 재사용하도록 캐시에 공유
                        st.session_state.report_cache = {
                            "key": cache_key, "result": result, "error": None,
                        }

                    with st.spinner("🤖 침수 위험 전문가 에이전트가 데이터를 분석 중입니다..."):
                        analysis_result = analyze_drain_report_with_llm(result["markdown"])

                    st.markdown(analysis_result)
                    st.session_state.messages.append({"role": "assistant", "content": analysis_result})

                except Exception as e:
                    error_msg = f"❌ 처리 중 오류 발생: {str(e)}"
                    st.error(error_msg)
                    st.session_state.messages.append({"role": "assistant", "content": error_msg})
                return

            # 배수시설이 아닌 임의 지점을 클릭한 경우: 기존 좌표 기반 기상 분석
            try:
                lat = st.session_state.clicked_point["lat"]
                lon = st.session_state.clicked_point["lng"]
                x_5179, y_5179 = transformer.transform(lon, lat)

                load_dotenv()
                API_KEY = os.getenv("KMA_API_HUB_KEY")

                with st.spinner(f"🛰️ [{target_time}] 기준 주변 기상 데이터 수집 중..."):
                    locator = SpatialLocator(gpkg_path="./data/station/aws_stations_5179.gpkg")
                    api_client = WeatherAPIClient(api_key=API_KEY)
                    builder = AgentPayloadBuilder(locator=locator, api_client=api_client)
                    final_json = builder.build_payload(target_time, x_5179, y_5179)

                with st.expander("🔍 생성된 기상 데이터 JSON 확인"):
                    st.code(final_json, language="json")

                with st.spinner("🤖 기상 전문가 에이전트가 데이터를 분석 중입니다..."):
                    analysis_result = analyze_weather_with_llm(final_json)

                st.markdown(analysis_result)
                st.session_state.messages.append({"role": "assistant", "content": analysis_result})

            except Exception as e:
                error_msg = f"❌ 처리 중 오류 발생: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})