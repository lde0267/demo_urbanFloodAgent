import os
import sys
from datetime import datetime, timedelta

import pandas as pd
from dotenv import load_dotenv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.font_manager as fm

from core.get_drain_data import SeoulDrainpipeAPI
from core.location_rainfall_min import SpatialLocator, WeatherAPIClient, AgentPayloadBuilder

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

# 로컬(Windows)엔 Malgun Gothic, 배포 서버(Linux + fonts-nanum)엔 NanumGothic이 있으므로
# 실제 설치된 폰트 중 먼저 발견되는 걸 사용 (없으면 기본 폰트로 깨진 채 표시됨)
_KOREAN_FONT_CANDIDATES = ['Malgun Gothic', 'NanumGothic', 'AppleGothic']
_installed_fonts = {f.name for f in fm.fontManager.ttflist}
for _font_name in _KOREAN_FONT_CANDIDATES:
    if _font_name in _installed_fonts:
        plt.rcParams['font.family'] = _font_name
        break
plt.rcParams['axes.unicode_minus'] = False

DRAIN_METADATA_PATH = './data/drainpipe/sensor_metadata_2022.csv'
AWS_GPKG_PATH = './data/station/aws_stations_5179.gpkg'
REPORT_DIR = './data/reports'


def get_station_info(unq_no: str, metadata_path: str = DRAIN_METADATA_PATH) -> dict:
    """
    하수관로 station의 메타데이터(위치, 좌표 등)를 조회합니다.
    """
    df = pd.read_csv(metadata_path, encoding='utf-8-sig')
    matched = df[df['unq_no'] == unq_no]
    if matched.empty:
        raise ValueError(f"'{unq_no}'에 해당하는 station 메타데이터를 찾을 수 없습니다.")
    return matched.iloc[0].to_dict()


def _render_rainfall_section(rainfall_series: list) -> str:
    lines = ["## 🌧️ 주변 강수량 데이터 (좌표 기반 IDW 보간, 15분 단위)\n"]

    if not rainfall_series:
        lines.append("_해당 시각 범위의 강수량 데이터를 가져오지 못했습니다._")
        return "\n".join(lines)

    lines.append("| 시각 | 15분 누적 강수량(mm) |")
    lines.append("|---|---|")
    for p in rainfall_series:
        lines.append(f"| {p.get('time')} | {p.get('rain_15m_mm')} |")

    total = sum(p.get("rain_15m_mm") or 0 for p in rainfall_series)
    lines.append(f"\n- 조회 구간(1시간) 누적 강수량: {round(total, 1)} mm")

    return "\n".join(lines)


def _render_drain_section(unq_no: str, drain_rows: list) -> str:
    lines = [f"## 🚰 하수관로 수위 데이터 ({unq_no})\n"]

    if not drain_rows:
        lines.append("_해당 시각 범위의 수위 데이터를 가져오지 못했습니다._")
        return "\n".join(lines)

    lines.append("| 시각 | 수위(m) | 통신상태 |")
    lines.append("|---|---|---|")
    for row in drain_rows:
        lines.append(f"| {row.get('MSRMT_YMD')} | {row.get('MSRMT_WATL')} | {row.get('SGN_STTS')} |")

    water_levels = [row.get("MSRMT_WATL", 0.0) for row in drain_rows]
    lines.append(f"\n- 최고 수위: {max(water_levels)} m")
    lines.append(f"- 최저 수위: {min(water_levels)} m")

    return "\n".join(lines)


def build_chart(unq_no: str, target_time: str, rainfall_series: list, drain_rows: list, output_path: str) -> str:
    """
    강수량(15분 단위 막대, 우측축 반전) + 수위(선, 좌측축)를 한 그래프에 겹쳐 그려 PNG로 저장합니다.
    """
    fig, ax1 = plt.subplots(figsize=(10, 5))
    ax2 = ax1.twinx()

    # 강수량 막대 (우측축, 반전: 위에서 아래로 내려오는 강수량계 스타일)
    if rainfall_series:
        rain_times = [
            datetime.strptime(p["time"], "%Y-%m-%d %H:%M") - timedelta(minutes=7.5)
            for p in rainfall_series
        ]
        rain_values = [p.get("rain_15m_mm") or 0 for p in rainfall_series]
        bar_width = timedelta(minutes=13) / timedelta(days=1)  # matplotlib 날짜 축 단위(일)로 변환
        ax2.bar(rain_times, rain_values, width=bar_width, align='center',
                color='#8fc4e8', label='15분 강수량(mm)', zorder=1)
        ax2.set_ylabel('강수량(mm)')
        ax2.invert_yaxis()
        max_rain = max(rain_values) if any(rain_values) else 10
        ax2.set_ylim(max_rain * 1.5 + 1, 0)

    # 수위 선 그래프 (좌측축)
    if drain_rows:
        water_times = [datetime.strptime(r["MSRMT_YMD"][:19], "%Y-%m-%d %H:%M:%S") for r in drain_rows]
        water_values = [r.get("MSRMT_WATL", 0.0) for r in drain_rows]
        ax1.plot(water_times, water_values, color='#2b4d8e', linewidth=1.8,
                  label='측정수위(m)', zorder=3)
        ax1.set_ylabel('수위(m)')
        ax1.set_ylim(0, max(water_values + [0.1]) * 1.3)

        # 최고/최저 수위 지점에 빨간 점 + 값 표시
        max_idx = max(range(len(water_values)), key=lambda i: water_values[i])
        min_idx = min(range(len(water_values)), key=lambda i: water_values[i])
        for idx in {max_idx, min_idx}:
            ax1.scatter(water_times[idx], water_values[idx], color='red', zorder=5, s=25)
            ax1.annotate(
                f"{water_times[idx].strftime('%H:%M')}, {water_values[idx]:.2f}m",
                (water_times[idx], water_values[idx]),
                textcoords="offset points", xytext=(0, 8),
                ha='center', fontsize=8,
            )

    ax1.set_xlabel('시간')
    ax1.set_title(f"〈{unq_no} 지점〉", pad=36)
    ax1.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
    ax1.set_zorder(ax2.get_zorder() + 1)
    ax1.patch.set_visible(False)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines2 + lines1, labels2 + labels1, loc='upper center',
               bbox_to_anchor=(0.5, 1.16), ncol=2, frameon=False)

    fig.tight_layout(rect=[0, 0, 1, 0.93])
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    fig.savefig(output_path, dpi=150)
    plt.close(fig)

    return output_path


def generate_full_report(unq_no: str, target_time: str, output_dir: str = REPORT_DIR) -> dict:
    """
    특정 하수관로 station(unq_no)과 시각(target_time)을 기준으로,
    좌표 기반 강우량 데이터 + station 기반 하수관로 수위 데이터를 종합해
    마크다운 리포트와 강수량/수위 결합 차트를 생성하고 저장합니다.

    :param unq_no: 하수관로 고유번호 (예: '23-0005')
    :param target_time: 조회 시각. 'YYYYMMDDHH' 또는 'YYYYMMDDHHMM' 형식.
    :return: {"markdown", "markdown_path", "chart_path", "rainfall_series", "drain_rows", "station_info"}
    """
    load_dotenv()

    station_info = get_station_info(unq_no)
    x_5179 = station_info["x_5179"]
    y_5179 = station_info["y_5179"]

    # 시 단위 입력을 분 단위로 보정
    full_target_time = target_time if len(target_time) > 10 else f"{target_time}00"

    # 1. 좌표 기반 강수량 시계열 (과거 1시간, 15분 단위 IDW 보간)
    kma_api_key = os.getenv("KMA_API_HUB_KEY")
    locator = SpatialLocator(gpkg_path=AWS_GPKG_PATH)
    weather_client = WeatherAPIClient(api_key=kma_api_key)
    payload_builder = AgentPayloadBuilder(locator=locator, api_client=weather_client)
    rainfall_series = payload_builder.build_rainfall_timeseries(full_target_time, x_5179, y_5179)

    # 2. station 고유번호 기반 하수관로 수위 데이터 (과거 1시간)
    drain_api = SeoulDrainpipeAPI()
    drain_rows = drain_api.fetch_by_station(unq_no=unq_no, target_time=target_time)

    # 3. 차트 생성
    chart_filename = f"chart_{unq_no}_{target_time}.png"
    chart_path = os.path.join(output_dir, chart_filename)
    build_chart(unq_no, target_time, rainfall_series, drain_rows, chart_path)

    # 4. 마크다운 조립
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        f"# 통합 관측 리포트 - {unq_no}",
        "",
        f"- 생성 시각: {generated_at}",
        f"- 조회 대상 시각: {target_time} (해당 시각과 그 이전 1시간)",
        f"- station 위치: {station_info.get('pstn_info')}",
        f"- 좌표: lat={station_info.get('lat')}, lon={station_info.get('lon')}, "
        f"x_5179={x_5179}, y_5179={y_5179}",
        "",
        f"![강수량-수위 결합 그래프]({chart_filename})",
        "",
        _render_rainfall_section(rainfall_series),
        "",
        _render_drain_section(unq_no, drain_rows),
    ]
    markdown = "\n".join(lines)

    os.makedirs(output_dir, exist_ok=True)
    markdown_path = os.path.join(output_dir, f"report_{unq_no}_{target_time}.md")
    with open(markdown_path, "w", encoding="utf-8") as f:
        f.write(markdown)

    return {
        "markdown": markdown,
        "markdown_path": markdown_path,
        "chart_path": chart_path,
        "rainfall_series": rainfall_series,
        "drain_rows": drain_rows,
        "station_info": station_info,
    }


if __name__ == "__main__":
    # 예시: 2022년 강남역 침수 당시 가장 가까웠던 station '23-0005'
    UNQ_NO = "23-0005"
    TARGET_TIME = "202208082130"

    print(f"🚀 {UNQ_NO} / {TARGET_TIME} 기준 통합 리포트를 생성합니다...")
    result = generate_full_report(UNQ_NO, TARGET_TIME)

    print(f"✅ 완료! 리포트: {result['markdown_path']}")
    print(f"✅ 차트: {result['chart_path']}")
    print("\n" + "=" * 60)
    print(result["markdown"])
