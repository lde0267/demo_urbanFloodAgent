import os
import streamlit as st

from core.generate_report import generate_full_report


def render_report_panel():
    unq_no = st.session_state.clicked_unq_no
    if not unq_no:
        return

    st.markdown("---")
    st.subheader("🚰 배수시설 통합 리포트")

    col_a, col_b = st.columns([1, 2])
    with col_a:
        st.write(f"선택된 station: **{unq_no}**")
    with col_b:
        st.session_state.target_time = st.text_input(
            "조회 시각 (YYYYMMDDHHMM)",
            value=st.session_state.target_time,
            help="예: 202208082130 (2022-08-08 21:30). 이 시각과 그 이전 1시간 데이터를 조회합니다.",
        )
    target_time = st.session_state.target_time

    cache_key = (unq_no, target_time)
    if st.session_state.report_cache.get("key") != cache_key:
        with st.spinner(f"🚀 {unq_no} / {target_time} 리포트를 생성하는 중..."):
            try:
                result = generate_full_report(unq_no, target_time)
                st.session_state.report_cache = {"key": cache_key, "result": result, "error": None}
            except Exception as e:
                st.session_state.report_cache = {"key": cache_key, "result": None, "error": str(e)}

    cache = st.session_state.report_cache
    if cache.get("error"):
        st.error(f"리포트 생성 실패: {cache['error']}")
        return

    result = cache["result"]

    st.image(result["chart_path"], use_container_width=True)

    with st.expander("📄 마크다운 리포트 전체 보기"):
        st.markdown(result["markdown"])

    st.download_button(
        "마크다운 다운로드",
        data=result["markdown"],
        file_name=os.path.basename(result["markdown_path"]),
        mime="text/markdown",
    )
