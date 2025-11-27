from __future__ import annotations

import json
import math
import os
import random
from datetime import date, datetime, time, timedelta
from typing import Any, Dict

import streamlit as st
import time as time_module

# 대한민국 시간대 (KST, UTC+9) 설정
try:
    from zoneinfo import ZoneInfo
    KST = ZoneInfo("Asia/Seoul")
except ImportError:
    # Python 3.8 이하인 경우 pytz 사용
    try:
        import pytz
        KST = pytz.timezone("Asia/Seoul")
    except ImportError:
        # pytz도 없으면 UTC+9 오프셋 사용 (권장하지 않음)
        from datetime import timezone, timedelta
        KST = timezone(timedelta(hours=9))


def get_korea_time() -> datetime:
    """대한민국 현재 시간 반환"""
    if hasattr(KST, 'localize'):
        # pytz 사용 시
        return datetime.now(KST)
    else:
        # zoneinfo 사용 시
        return datetime.now(KST)


def get_korea_date() -> date:
    """대한민국 현재 날짜 반환"""
    return get_korea_time().date()


def get_korea_time_only() -> time:
    """대한민국 현재 시간(시:분:초) 반환"""
    return get_korea_time().time()


st.set_page_config(page_title="수행평가 알리미", page_icon="🗓️", layout="wide")

# 데이터 저장 파일 경로
DATA_FILE = "assessments_data.json"
COMPLETED_FILE = "completed_alarms.json"


def load_data() -> Dict[str, Dict[str, Any]]:
    """파일에서 수행평가 데이터 로드"""
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                # time 객체를 문자열로 저장했으므로 다시 time 객체로 변환
                for iso_date, details in data.items():
                    if "alarm_time" in details and isinstance(details["alarm_time"], str):
                        try:
                            parts = details["alarm_time"].split(":")
                            if len(parts) >= 2:
                                hour = int(parts[0])
                                minute = int(parts[1])
                                second = int(parts[2]) if len(parts) > 2 else 0
                                details["alarm_time"] = time(hour, minute, second)
                        except:
                            pass
                    if "random_time_window" in details and isinstance(details["random_time_window"], list):
                        try:
                            start_str = details["random_time_window"][0]
                            end_str = details["random_time_window"][1]
                            start_parts = start_str.split(":")
                            end_parts = end_str.split(":")
                            details["random_time_window"] = (
                                time(int(start_parts[0]), int(start_parts[1])),
                                time(int(end_parts[0]), int(end_parts[1]))
                            )
                        except:
                            pass
                    if "sleep_window" in details and isinstance(details["sleep_window"], list):
                        try:
                            start_str = details["sleep_window"][0]
                            end_str = details["sleep_window"][1]
                            start_parts = start_str.split(":")
                            end_parts = end_str.split(":")
                            details["sleep_window"] = (
                                time(int(start_parts[0]), int(start_parts[1])),
                                time(int(end_parts[0]), int(end_parts[1]))
                            )
                        except:
                            pass
                return data
        except:
            return {}
    return {}


def save_data(data: Dict[str, Dict[str, Any]]) -> None:
    """수행평가 데이터를 파일에 저장"""
    # time 객체를 문자열로 변환하여 저장
    data_to_save = {}
    for iso_date, details in data.items():
        details_copy = details.copy()
        if "alarm_time" in details_copy and isinstance(details_copy["alarm_time"], time):
            details_copy["alarm_time"] = f"{details_copy['alarm_time'].hour:02d}:{details_copy['alarm_time'].minute:02d}:{details_copy['alarm_time'].second:02d}"
        if "random_time_window" in details_copy and isinstance(details_copy["random_time_window"], tuple):
            start, end = details_copy["random_time_window"]
            details_copy["random_time_window"] = [f"{start.hour:02d}:{start.minute:02d}", f"{end.hour:02d}:{end.minute:02d}"]
        if "sleep_window" in details_copy and isinstance(details_copy["sleep_window"], tuple):
            start, end = details_copy["sleep_window"]
            details_copy["sleep_window"] = [f"{start.hour:02d}:{start.minute:02d}", f"{end.hour:02d}:{end.minute:02d}"]
        data_to_save[iso_date] = details_copy
    
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data_to_save, f, ensure_ascii=False, indent=2)


def load_completed_alarms() -> Dict[str, list[str]]:
    """완료된 알림 데이터 로드"""
    if os.path.exists(COMPLETED_FILE):
        try:
            with open(COMPLETED_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {}
    return {}


def save_completed_alarms(data: Dict[str, list[str]]) -> None:
    """완료된 알림 데이터 저장"""
    with open(COMPLETED_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def init_state() -> None:
    if "assessments" not in st.session_state:
        st.session_state.assessments: Dict[str, Dict[str, Any]] = load_data()
    if "modal_open" not in st.session_state:
        st.session_state.modal_open = False
    if "modal_step" not in st.session_state:
        st.session_state.modal_step = 1
    if "current_date" not in st.session_state:
        st.session_state.current_date: date | None = None
    if "form_values" not in st.session_state:
        st.session_state.form_values = {}
    if "active_alarms" not in st.session_state:
        st.session_state.active_alarms: Dict[str, Dict[str, Any]] = {}
    if "triggered_random_times" not in st.session_state:
        st.session_state.triggered_random_times: Dict[str, list[str]] = {}
    if "completed_alarms" not in st.session_state:
        st.session_state.completed_alarms: Dict[str, list[str]] = load_completed_alarms()


def reset_modal() -> None:
    st.session_state.modal_open = False
    st.session_state.modal_step = 1
    st.session_state.current_date = None
    st.session_state.form_values = {}


def open_modal(selected: date) -> None:
    st.session_state.modal_open = True
    st.session_state.modal_step = 1
    st.session_state.current_date = selected

    existing = st.session_state.assessments.get(selected.isoformat())
    if existing:
        # 기존 값들을 모두 복사 (deep copy)
        st.session_state.form_values = {
            "title": existing.get("title", ""),
            "description": existing.get("description", ""),
            "score": existing.get("score", 0),
            "alert_mode": existing.get("alert_mode", "무음"),
            "time_mode": existing.get("time_mode", "지정시간"),
            "alarm_time": existing.get("alarm_time", time(18, 0)),
            "random_time_window": existing.get("random_time_window", (time(9, 0), time(21, 0))),
            "random_alarm_count": existing.get("random_alarm_count", 1),
            "sleep_window": existing.get("sleep_window", (time(22, 0), time(7, 0))),
            "random_alarm_times": existing.get("random_alarm_times", []),
            "random_alarm_time": existing.get("random_alarm_time", ""),
        }
        # alarm_time이 문자열인 경우 time 객체로 변환
        if isinstance(st.session_state.form_values["alarm_time"], str):
            try:
                parts = st.session_state.form_values["alarm_time"].split(":")
                if len(parts) >= 2:
                    hour = int(parts[0])
                    minute = int(parts[1])
                    second = int(parts[2]) if len(parts) > 2 else 0
                    st.session_state.form_values["alarm_time"] = time(hour, minute, second)
            except:
                st.session_state.form_values["alarm_time"] = time(18, 0)
    else:
        st.session_state.form_values = {
            "title": "",
            "description": "",
            "score": 0,
            "alert_mode": "무음",
            "time_mode": "지정시간",
            "alarm_time": time(18, 0),
            "random_time_window": (time(9, 0), time(21, 0)),
            "random_alarm_count": 1,
            "sleep_window": (time(22, 0), time(7, 0)),
        }


def render_header() -> None:
    st.title("🗓️ 수행평가 알리미")
    
    # 현재 한국 시간 표시
    current_korea_time = get_korea_time()
    current_time_str = current_korea_time.strftime("%Y년 %m월 %d일 %H시 %M분 %S초 (KST)")
    st.info(f"⏰ 현재 한국 시간: **{current_time_str}**")
    
    st.markdown(
        "- 캘린더에서 수행평가 날짜를 선택하고 알림을 설정해 보세요.\n"
        "- 취침시간에는 알림이 울리지 않도록 시간대를 지정할 수 있어요."
    )


def render_calendar() -> date:
    today = get_korea_date()
    selected_date = st.date_input(
        "수행평가 날짜 선택", 
        value=today,
        min_value=today,
        help="이미 지난 날짜는 선택할 수 없습니다."
    )
    st.caption("달력에서 날짜를 클릭한 뒤 '수행평가 설정하기' 버튼을 눌러주세요.")
    return selected_date


def is_alarm_time_passed(iso_date: str, details: Dict[str, Any]) -> bool:
    """알림 시간이 지났는지 확인 (삭제하지 않고 확인만)"""
    now = get_korea_time()
    assessment_date = datetime.fromisoformat(iso_date).date()
    current_time = now.time()
    
    if details.get("time_mode") == "지정시간":
        alarm_time = details.get("alarm_time")
        if alarm_time:
            if isinstance(alarm_time, str):
                try:
                    hour, minute = map(int, alarm_time.split(":"))
                    alarm_time = time(hour, minute)
                except:
                    return False
            
            if assessment_date < now.date():
                return True
            elif assessment_date == now.date():
                alarm_seconds = alarm_time.hour * 3600 + alarm_time.minute * 60 + (alarm_time.second if hasattr(alarm_time, 'second') else 0)
                current_seconds = current_time.hour * 3600 + current_time.minute * 60 + current_time.second
                return current_seconds >= alarm_seconds
    else:
        # 랜덤시간
        random_times = details.get("random_alarm_times", [])
        if not random_times:
            return False
        
        # 모든 랜덤 알림 시간이 지났는지 확인
        for alarm_time_str in random_times:
            try:
                alarm_hour, alarm_minute = map(int, alarm_time_str.split(":"))
                alarm_time = time(alarm_hour, alarm_minute)
                alarm_datetime = datetime.combine(assessment_date, alarm_time)
                
                if alarm_datetime > now:
                    return False
            except:
                pass
        
        return True
    
    return False


def render_assessment_list() -> None:
    st.subheader("등록된 수행평가")
    
    # 활성 수행평가와 완료된 수행평가 분리
    active_assessments = {}
    completed_assessments = {}
    
    now = get_korea_time()
    today = now.date()
    
    for iso_date, details in st.session_state.assessments.items():
        # 완료된 알림이 있는지 확인
        completed = st.session_state.completed_alarms.get(iso_date, [])
        if completed:
            # 완료된 알림이 있으면 완료 섹션에 추가
            completed_assessments[iso_date] = details
        else:
            # 알림 시간이 지났지만 완료되지 않은 경우도 활성으로 표시
            active_assessments[iso_date] = details
    
    # 활성 수행평가 표시
    if not active_assessments:
        st.info("등록된 수행평가가 없습니다. 새로운 일정을 추가해 보세요.")
    else:
        for iso_date, details in sorted(active_assessments.items()):
            display_date = datetime.fromisoformat(iso_date).strftime("%Y년 %m월 %d일")
            
            # 알림 시간이 되었는지 확인
            is_alarm_time = False
            alarm_time_str = ""
            if iso_date in st.session_state.active_alarms:
                is_alarm_time = True
                if "alarm_time_str" in st.session_state.active_alarms[iso_date]:
                    alarm_time_str = st.session_state.active_alarms[iso_date]["alarm_time_str"]
                else:
                    alarm_time = st.session_state.active_alarms[iso_date].get("alarm_time")
                    if isinstance(alarm_time, time):
                        alarm_time_str = f"{alarm_time.hour:02d}:{alarm_time.minute:02d}:{alarm_time.second:02d}"
            
            # 알림 시간이 되었으면 강조 표시
            if is_alarm_time:
                st.warning(f"🔔 **알림 시간입니다!** {display_date} · {details['title'] or '제목 없음'} - {alarm_time_str}")
            
            with st.expander(f"{display_date} · {details['title'] or '제목 없음'}"):
                st.markdown(f"**제목:** {details['title'] or '제목 없음'}")
                st.markdown(f"**내용:** {details['description'] or '내용 없음'}")
                st.markdown(f"**점수:** {details['score']} 점")
                st.markdown(f"**알림 방식:** {details['alert_mode']}")
                st.markdown(f"**알림 시간 선택:** {details['time_mode']}")
                if details["time_mode"] == "지정시간":
                    alarm_time = details.get('alarm_time')
                    if isinstance(alarm_time, time):
                        # 12시간 형식으로 표시 (초 포함)
                        hour_12 = alarm_time.hour % 12
                        if hour_12 == 0:
                            hour_12 = 12
                        ampm = "오전" if alarm_time.hour < 12 else "오후"
                        second = alarm_time.second if hasattr(alarm_time, 'second') else 0
                        st.markdown(f"**알림 시간:** {ampm} {hour_12:02d}:{alarm_time.minute:02d}:{second:02d}")
                    else:
                        st.markdown(f"**알림 시간:** {alarm_time}")
                else:
                    start, end = details["random_time_window"]
                    st.markdown(
                        f"**랜덤 알림 범위:** {start.strftime('%H:%M')} – {end.strftime('%H:%M')}"
                    )
                    count = details.get("random_alarm_count", 1)
                    st.markdown(f"**랜덤 알림 횟수:** {count}회")
                    if details.get("random_alarm_times"):
                        times_list = details["random_alarm_times"]
                        if isinstance(times_list, list):
                            st.markdown(f"**예상 통보 시간:** {', '.join(times_list)}")
                        else:
                            st.markdown(f"**예상 통보 시간:** {details.get('random_alarm_time', '미정')}")
                    else:
                        st.markdown(
                            f"**예상 통보 시간:** {details.get('random_alarm_time', '미정')}"
                        )
                # 취침시간은 랜덤시간일 때만 표시
                if details.get("time_mode") == "랜덤시간" and "sleep_window" in details:
                    sleep_start, sleep_end = details["sleep_window"]
                    st.markdown(
                        f"**취침시간:** {sleep_start.strftime('%H:%M')} – {sleep_end.strftime('%H:%M')}"
                    )
                
                # 수정 및 삭제 버튼
                st.divider()
                button_cols = st.columns(2)
                with button_cols[0]:
                    if st.button("✏️ 수정", key=f"edit_{iso_date}", type="primary"):
                        # 해당 날짜의 데이터를 로드하고 모달 열기
                        edit_date = datetime.fromisoformat(iso_date).date()
                        open_modal(edit_date)
                        # 수정 시에는 2단계(알림 설정)로 바로 이동
                        st.session_state.modal_step = 2
                        save_data(st.session_state.assessments)
                        st.rerun()
                with button_cols[1]:
                    if st.button("🗑️ 삭제", key=f"delete_{iso_date}", type="secondary"):
                        if iso_date in st.session_state.assessments:
                            del st.session_state.assessments[iso_date]
                            if iso_date in st.session_state.completed_alarms:
                                del st.session_state.completed_alarms[iso_date]
                                save_completed_alarms(st.session_state.completed_alarms)
                            save_data(st.session_state.assessments)
                            st.success(f"{display_date}의 수행평가가 삭제되었습니다.")
                            st.rerun()
    
    # 완료된 알림 섹션
    if completed_assessments:
        st.divider()
        st.subheader("✅ 알림이 완료됨")
        for iso_date, details in sorted(completed_assessments.items()):
            display_date = datetime.fromisoformat(iso_date).strftime("%Y년 %m월 %d일")
            completed_times = st.session_state.completed_alarms.get(iso_date, [])
            with st.expander(f"✅ {display_date} · {details['title'] or '제목 없음'}"):
                st.markdown(f"**제목:** {details['title'] or '제목 없음'}")
                st.markdown(f"**내용:** {details['description'] or '내용 없음'}")
                st.markdown(f"**점수:** {details['score']} 점")
                if completed_times:
                    st.markdown(f"**완료된 알림 시간:** {', '.join(completed_times)}")
                
                # 삭제 버튼만 표시
                if st.button("🗑️ 삭제", key=f"delete_completed_{iso_date}", type="secondary"):
                    if iso_date in st.session_state.assessments:
                        del st.session_state.assessments[iso_date]
                        if iso_date in st.session_state.completed_alarms:
                            del st.session_state.completed_alarms[iso_date]
                        save_data(st.session_state.assessments)
                        save_completed_alarms(st.session_state.completed_alarms)
                        st.success(f"{display_date}의 수행평가가 삭제되었습니다.")
                        st.rerun()


def render_modal() -> None:
    if not st.session_state.modal_open or st.session_state.current_date is None:
        return

    selected_iso = st.session_state.current_date.isoformat()
    formatted_date = st.session_state.current_date.strftime("%Y년 %m월 %d일")

    # 모달 대신 컨테이너와 구분선을 사용
    st.divider()
    st.subheader(f"수행평가 설정 · {formatted_date}")
    
    cols = st.columns([0.1, 0.9])
    with cols[0]:
        if st.button("X", key="modal_close"):
            reset_modal()
            st.rerun()
    st.write("")

    render_step_one(selected_iso)


def render_step_one(selected_iso: str) -> None:
    st.header("수행평가 정보 입력")

    # 현재 값 가져오기
    current_title = st.session_state.form_values.get("title", "")
    current_description = st.session_state.form_values.get("description", "")
    current_score = st.session_state.form_values.get("score", 0)
    
    # 입력 필드
    title = st.text_input(
        "수행평가 제목을 입력하세요.",
        value=current_title if isinstance(current_title, str) else "",
        key="form_title",
    )
    description = st.text_area(
        "수행평가의 내용을 입력해주세요.",
        value=current_description if isinstance(current_description, str) else "",
        key="form_description",
    )
    
    # 점수 입력
    score_value = int(current_score) if isinstance(current_score, (int, float)) else 0
    score = st.number_input(
        "점수",
        min_value=0,
        max_value=100,
        value=score_value,
        step=1,
        key="form_score",
        help="점수 입력 후 우측에 '점'은 고정됩니다.",
    )
    st.text("점")

    # 저장 버튼
    cols = st.columns([0.6, 0.4])
    with cols[1]:
        if st.button("저장", type="primary", key="step_one_save"):
            # 값 저장
            form_data = {
                "title": title.strip() if title else "",
                "description": description.strip() if description else "",
                "score": int(score),
                # 기본 알림 설정 (기존 코드와의 호환성을 위해)
                "alert_mode": "무음",
                "time_mode": "지정시간",
                "alarm_time": time(18, 0),
            }
            
            st.session_state.assessments[selected_iso] = form_data
            save_data(st.session_state.assessments)
            
            st.success("수행평가가 저장되었습니다.")
            reset_modal()
            st.rerun()


def render_clock_picker(selected_iso: str, current_hour: int, current_minute: int) -> None:
    """시계 UI로 시간 선택 - 클릭만으로 작동 (JavaScript 최소화)"""
    # 12시간 형식으로 변환
    hour_12 = current_hour % 12
    if hour_12 == 0:
        hour_12 = 12
    
    # 시침 각도 계산 (시침은 분에 따라 조금씩 움직임)
    hour_angle = (hour_12 * 30 + current_minute * 0.5) % 360
    minute_angle = current_minute * 6
    
    # URL 파라미터에서 클릭된 위치 확인
    query_params = st.query_params
    clock_click_key = f'clock_click_{selected_iso}'
    
    if clock_click_key in query_params:
        click_data = query_params.get(clock_click_key, '').split(',')
        if len(click_data) == 2:
            try:
                click_x = float(click_data[0])
                click_y = float(click_data[1])
                
                # 클릭 위치를 각도로 변환
                center_x, center_y = 150, 150
                dx = click_x - center_x
                dy = click_y - center_y
                distance = (dx**2 + dy**2)**0.5
                radius = 140
                
                angle = (math.atan2(dy, dx) * 180 / math.pi + 90 + 360) % 360
                
                # 중심에서 70% 이상 떨어진 곳은 분침, 그렇지 않으면 시침
                if distance > radius * 0.7:
                    # 분침 조정
                    new_minute = round(angle / 6) % 60
                    new_hour = current_hour
                else:
                    # 시침 조정
                    hour_12_click = round(angle / 30) % 12
                    if hour_12_click == 0:
                        hour_12_click = 12
                    
                    isPM = current_hour >= 12
                    if isPM:
                        if hour_12_click == 12:
                            new_hour = 12
                        else:
                            new_hour = hour_12_click + 12
                    else:
                        if hour_12_click == 12:
                            new_hour = 0
                        else:
                            new_hour = hour_12_click
                    new_minute = current_minute
                
                # form_values 업데이트
                current_alarm_time = st.session_state.form_values.get("alarm_time", time(18, 0))
                if isinstance(current_alarm_time, time):
                    new_time = time(new_hour, new_minute, current_alarm_time.second)
                else:
                    new_time = time(new_hour, new_minute, 0)
                
                st.session_state.form_values["alarm_time"] = new_time
                
                # URL 파라미터 제거
                if clock_click_key in query_params:
                    del query_params[clock_click_key]
                st.rerun()
            except (ValueError, TypeError):
                pass
    
    # 시계 UI HTML (JavaScript 최소화 - 클릭만)
    clock_html = f"""
    <style>
        .clock-wrapper-{selected_iso} {{
            display: flex;
            flex-direction: column;
            align-items: center;
            padding: 20px;
            background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
            border-radius: 15px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }}
        .clock-container-{selected_iso} {{
            position: relative;
            width: 300px;
            height: 300px;
            margin: 20px auto;
        }}
        .clock-svg-{selected_iso} {{
            display: block;
            width: 300px;
            height: 300px;
            position: relative;
            z-index: 1;
        }}
        .clock-overlay-{selected_iso} {{
            position: absolute;
            top: 0;
            left: 0;
            width: 300px;
            height: 300px;
            border-radius: 50%;
            cursor: pointer;
            touch-action: none;
            z-index: 2;
            background: transparent;
        }}
    </style>
    <div class="clock-wrapper-{selected_iso}">
        <div class="clock-container-{selected_iso}">
            <svg class="clock-svg-{selected_iso}" viewBox="0 0 300 300" xmlns="http://www.w3.org/2000/svg">
                <circle cx="150" cy="150" r="145" fill="white" stroke="#ddd" stroke-width="2"/>
                <circle cx="150" cy="150" r="140" fill="white" stroke="#333" stroke-width="3"/>
                <text x="150" y="40" text-anchor="middle" font-size="22" font-weight="bold" fill="#333">12</text>
                <text x="150" y="40" text-anchor="middle" font-size="22" font-weight="bold" fill="#333" transform="rotate(30 150 150)">1</text>
                <text x="150" y="40" text-anchor="middle" font-size="22" font-weight="bold" fill="#333" transform="rotate(60 150 150)">2</text>
                <text x="150" y="40" text-anchor="middle" font-size="22" font-weight="bold" fill="#333" transform="rotate(90 150 150)">3</text>
                <text x="150" y="40" text-anchor="middle" font-size="22" font-weight="bold" fill="#333" transform="rotate(120 150 150)">4</text>
                <text x="150" y="40" text-anchor="middle" font-size="22" font-weight="bold" fill="#333" transform="rotate(150 150 150)">5</text>
                <text x="150" y="40" text-anchor="middle" font-size="22" font-weight="bold" fill="#333" transform="rotate(180 150 150)">6</text>
                <text x="150" y="40" text-anchor="middle" font-size="22" font-weight="bold" fill="#333" transform="rotate(210 150 150)">7</text>
                <text x="150" y="40" text-anchor="middle" font-size="22" font-weight="bold" fill="#333" transform="rotate(240 150 150)">8</text>
                <text x="150" y="40" text-anchor="middle" font-size="22" font-weight="bold" fill="#333" transform="rotate(270 150 150)">9</text>
                <text x="150" y="40" text-anchor="middle" font-size="22" font-weight="bold" fill="#333" transform="rotate(300 150 150)">10</text>
                <text x="150" y="40" text-anchor="middle" font-size="22" font-weight="bold" fill="#333" transform="rotate(330 150 150)">11</text>
                {''.join([f'<circle cx="150" cy="30" r="3" fill="#666" transform="rotate({i*30} 150 150)"/>' if i % 3 == 0 else f'<circle cx="150" cy="30" r="1.5" fill="#999" transform="rotate({i*30} 150 150)"/>' for i in range(12)])}
                <line id="hour-hand-{selected_iso}" x1="150" y1="150" x2="150" y2="100" stroke="#1a1a1a" stroke-width="6" stroke-linecap="round" transform="rotate({hour_angle} 150 150)"/>
                <line id="minute-hand-{selected_iso}" x1="150" y1="150" x2="150" y2="65" stroke="#4a4a4a" stroke-width="5" stroke-linecap="round" transform="rotate({minute_angle} 150 150)"/>
                <circle cx="150" cy="150" r="12" fill="#1a1a1a"/>
                <circle cx="150" cy="150" r="8" fill="white"/>
            </svg>
            <div class="clock-overlay-{selected_iso}" onclick="handleClockClick_{selected_iso}(event)"></div>
        </div>
        <div style="text-align: center; margin-top: 20px;">
            <p style="font-size: 28px; font-weight: bold; margin: 10px 0; color: #1a1a1a; letter-spacing: 2px;">{current_hour:02d}:{current_minute:02d}</p>
            <p style="font-size: 13px; color: #666; margin: 8px 0;">시계를 클릭하여 시간을 설정하세요</p>
            <p style="font-size: 12px; color: #999; margin: 5px 0;">바깥쪽 클릭: 분침 조정 | 안쪽 클릭: 시침 조정</p>
        </div>
    </div>
    
    <script>
        function handleClockClick_{selected_iso}(event) {{
            const overlay = event.currentTarget;
            const rect = overlay.getBoundingClientRect();
            const centerX = rect.left + rect.width / 2;
            const centerY = rect.top + rect.height / 2;
            
            const clickX = event.clientX - centerX + 150;
            const clickY = event.clientY - centerY + 150;
            
            const params = new URLSearchParams(window.location.search);
            params.set('clock_click_{selected_iso}', clickX + ',' + clickY);
            window.location.search = params.toString();
        }}
    </script>
    """
    
    st.markdown(clock_html, unsafe_allow_html=True)


def render_step_two(selected_iso: str) -> None:
    st.header("알림 설정")

    # 현재 값 가져오기
    current_alert_mode = st.session_state.form_values.get("alert_mode", "무음")
    current_time_mode = st.session_state.form_values.get("time_mode", "지정시간")
    
    alert_mode = st.radio(
        "알림 방식 선택",
        options=["무음", "유음"],
        horizontal=True,
        index=0 if current_alert_mode == "무음" else 1,
        key="form_alert_mode",
    )

    time_mode = st.radio(
        "알림 시간 선택",
        options=["지정시간", "랜덤시간"],
        horizontal=True,
        index=0 if current_time_mode == "지정시간" else 1,
        key="form_time_mode",
    )

    # 알림 시간 설정
    if time_mode == "지정시간":
        default_alarm = st.session_state.form_values.get("alarm_time", time(18, 0))
        if isinstance(default_alarm, str):
            default_alarm = time(18, 0)
        
        # 현재 시간으로 빠르게 설정하는 버튼
        current_time_cols = st.columns([0.7, 0.3])
        with current_time_cols[0]:
            st.markdown("**알림 시간 설정 (시:분:초)**")
        with current_time_cols[1]:
            current_korea_time = get_korea_time_only()
            if st.button("⏰ 현재 시간으로 설정", key="set_current_time", use_container_width=True):
                st.session_state.form_values["alarm_time"] = current_korea_time
                st.rerun()
        
        # 시간, 분, 초를 각각 설정할 수 있도록 개선
        # form_values에서 현재 값을 가져와서 사용 (수정 시 기존 값 유지)
        current_alarm_time = st.session_state.form_values.get("alarm_time", default_alarm)
        if isinstance(current_alarm_time, time):
            current_hour = current_alarm_time.hour
            current_minute = current_alarm_time.minute
            current_second = current_alarm_time.second if hasattr(current_alarm_time, 'second') else 0
        else:
            current_hour = default_alarm.hour
            current_minute = default_alarm.minute
            current_second = default_alarm.second if hasattr(default_alarm, 'second') else 0
        
        # 시계 UI와 숫자 입력을 함께 표시
        clock_cols = st.columns([1, 1])
        
        with clock_cols[0]:
            st.markdown("**시계로 시간 설정**")
            # 시계 UI
            render_clock_picker(selected_iso, current_hour, current_minute)
        
        with clock_cols[1]:
            st.markdown("**숫자로 직접 입력**")
            time_cols = st.columns(3)
            with time_cols[0]:
                alarm_hour = st.number_input(
                    "시",
                    min_value=0,
                    max_value=23,
                    value=current_hour,
                    step=1,
                    key=f"form_alarm_hour_{selected_iso}",
                    help="0~23시"
                )
            with time_cols[1]:
                alarm_minute = st.number_input(
                    "분",
                    min_value=0,
                    max_value=59,
                    value=current_minute,
                    step=1,
                    key=f"form_alarm_minute_{selected_iso}",
                    help="0~59분"
                )
            with time_cols[2]:
                alarm_second = st.number_input(
                    "초",
                    min_value=0,
                    max_value=59,
                    value=current_second,
                    step=1,
                    key=f"form_alarm_second_{selected_iso}",
                    help="0~59초"
                )
        
        # time 객체 생성 (실제 시간으로 저장)
        alarm_time = time(alarm_hour, alarm_minute, alarm_second)
        random_window = None
        random_count = None
    else:
        default_random = st.session_state.form_values.get("random_time_window", (time(9, 0), time(21, 0)))
        if isinstance(default_random, tuple) and len(default_random) == 2:
            default_start, default_end = default_random
        else:
            default_start, default_end = time(9, 0), time(21, 0)
        
        # 랜덤 알림 시작 시간 (분 단위)
        st.markdown("**랜덤 알림 시작 시간**")
        start_cols = st.columns(2)
        with start_cols[0]:
            start_hour = st.number_input(
                "시작 시간 (시)",
                min_value=0,
                max_value=23,
                value=default_start.hour,
                step=1,
                key="form_random_start_hour",
            )
        with start_cols[1]:
            start_minute = st.number_input(
                "시작 시간 (분)",
                min_value=0,
                max_value=59,
                value=default_start.minute,
                step=1,
                key="form_random_start_minute",
            )
        start_time = time(start_hour, start_minute)
        
        # 랜덤 알림 종료 시간 (분 단위)
        st.markdown("**랜덤 알림 종료 시간**")
        end_cols = st.columns(2)
        with end_cols[0]:
            end_hour = st.number_input(
                "종료 시간 (시)",
                min_value=0,
                max_value=23,
                value=default_end.hour,
                step=1,
                key="form_random_end_hour",
            )
        with end_cols[1]:
            end_minute = st.number_input(
                "종료 시간 (분)",
                min_value=0,
                max_value=59,
                value=default_end.minute,
                step=1,
                key="form_random_end_minute",
            )
        end_time = time(end_hour, end_minute)
        
        # 랜덤 알림 횟수 설정
        default_count = st.session_state.form_values.get("random_alarm_count", 1)
        random_count = st.number_input(
            "랜덤 알림 횟수",
            min_value=1,
            max_value=10,
            value=int(default_count) if isinstance(default_count, (int, float)) else 1,
            step=1,
            key="form_random_count",
            help="설정한 시간 범위 내에서 랜덤으로 알림이 울릴 횟수를 설정하세요.",
        )
        
        if start_time >= end_time:
            st.error("랜덤 알림 종료 시간은 시작 시간보다 늦어야 합니다.")
            random_window = None
        else:
            random_window = (start_time, end_time)
        alarm_time = None

    # 취침시간 설정 (랜덤시간일 때만 표시)
    if time_mode == "랜덤시간":
        default_sleep = st.session_state.form_values.get("sleep_window", (time(22, 0), time(7, 0)))
        if isinstance(default_sleep, tuple) and len(default_sleep) == 2:
            default_sleep_start, default_sleep_end = default_sleep
        else:
            default_sleep_start, default_sleep_end = time(22, 0), time(7, 0)
        
        st.subheader("취침시간")
        st.markdown("**취침 시작 시간**")
        sleep_start_cols = st.columns(2)
        with sleep_start_cols[0]:
            sleep_start_hour = st.number_input(
                "취침 시작 (시)",
                min_value=0,
                max_value=23,
                value=default_sleep_start.hour,
                step=1,
                key="form_sleep_start_hour",
            )
        with sleep_start_cols[1]:
            sleep_start_minute = st.number_input(
                "취침 시작 (분)",
                min_value=0,
                max_value=59,
                value=default_sleep_start.minute,
                step=1,
                key="form_sleep_start_minute",
            )
        sleep_start = time(sleep_start_hour, sleep_start_minute)
        
        st.markdown("**취침 종료 시간**")
        sleep_end_cols = st.columns(2)
        with sleep_end_cols[0]:
            sleep_end_hour = st.number_input(
                "취침 종료 (시)",
                min_value=0,
                max_value=23,
                value=default_sleep_end.hour,
                step=1,
                key="form_sleep_end_hour",
            )
        with sleep_end_cols[1]:
            sleep_end_minute = st.number_input(
                "취침 종료 (분)",
                min_value=0,
                max_value=59,
                value=default_sleep_end.minute,
                step=1,
                key="form_sleep_end_minute",
            )
        sleep_end = time(sleep_end_hour, sleep_end_minute)
    else:
        # 지정시간일 때는 취침시간 기본값 설정 (표시하지 않음)
        sleep_start = time(22, 0)
        sleep_end = time(7, 0)

    # 버튼 배치
    button_cols = st.columns([0.7, 0.15, 0.15])
    with button_cols[1]:
        if st.button("이전", key="step_two_back"):
            st.session_state.modal_step = 1
            st.rerun()
    
    with button_cols[2]:
        if st.button("저장", type="primary", key="save_assessment"):
            # 값 검증
            if time_mode == "랜덤시간" and random_window is None:
                st.error("랜덤 알림 시간을 올바르게 설정해주세요.")
            else:
                # form_values 업데이트
                st.session_state.form_values.update(
                    {
                        "alert_mode": alert_mode,
                        "time_mode": time_mode,
                    }
                )

                if time_mode == "지정시간":
                    if alarm_time is not None:
                        # time 객체를 그대로 저장 (실제 시간으로 저장)
                        st.session_state.form_values["alarm_time"] = alarm_time
                        # 디버깅: 저장되는 시간 확인
                        st.session_state[f"debug_alarm_time_{selected_iso}"] = f"{alarm_time.hour}:{alarm_time.minute}:{alarm_time.second}"
                    st.session_state.form_values.pop("random_time_window", None)
                    st.session_state.form_values.pop("random_alarm_time", None)
                    st.session_state.form_values.pop("random_alarm_times", None)
                    st.session_state.form_values.pop("random_alarm_count", None)
                    st.session_state.form_values.pop("sleep_window", None)  # 지정시간일 때 취침시간 제거
                else:
                    if random_window is not None:
                        st.session_state.form_values["random_time_window"] = random_window
                        st.session_state.form_values["random_alarm_count"] = random_count
                        # 랜덤 알림 시간 여러 개 생성
                        random_times = random_times_between(
                            *random_window, 
                            (sleep_start, sleep_end),
                            random_count
                        )
                        if random_times:
                            st.session_state.form_values["random_alarm_times"] = [
                                t.strftime("%H:%M") for t in random_times
                            ]
                            st.session_state.form_values["random_alarm_time"] = ", ".join(
                                [t.strftime("%H:%M") for t in random_times]
                            )
                        else:
                            st.session_state.form_values["random_alarm_time"] = "취침시간과 겹쳐 제외"
                            st.session_state.form_values["random_alarm_times"] = []
                    st.session_state.form_values.pop("alarm_time", None)

                # 저장
                st.session_state.assessments[selected_iso] = st.session_state.form_values.copy()
                save_data(st.session_state.assessments)
                
                # 저장된 알림 시간 정보 표시
                if time_mode == "지정시간" and alarm_time is not None:
                    alarm_time_str = f"{alarm_time.hour:02d}:{alarm_time.minute:02d}:{alarm_time.second:02d}"
                    st.success(f"수행평가가 저장되었습니다. 알림 시간: {alarm_time_str}")
                else:
                    st.success("수행평가가 저장되었습니다.")
                
                reset_modal()
                st.rerun()


def random_time_between(start: time, end: time, sleep_window: tuple[time, time]) -> time | None:
    """단일 랜덤 시간 생성 (하위 호환성 유지)"""
    times = random_times_between(start, end, sleep_window, 1)
    return times[0] if times else None


def random_times_between(
    start: time, 
    end: time, 
    sleep_window: tuple[time, time],
    count: int
) -> list[time]:
    """여러 개의 랜덤 시간 생성"""
    start_dt = datetime.combine(get_korea_date(), start)
    end_dt = datetime.combine(get_korea_date(), end)

    if start_dt >= end_dt:
        return []

    candidate_times = []
    total_minutes = int((end_dt - start_dt).total_seconds() // 60)
    for offset in range(total_minutes + 1):
        candidate = (start_dt + timedelta(minutes=offset)).time()
        if not is_within_sleep(candidate, sleep_window):
            candidate_times.append(candidate)

    if not candidate_times:
        return []

    # 요청한 횟수만큼 랜덤으로 선택 (중복 허용)
    if count >= len(candidate_times):
        return candidate_times
    else:
        return random.sample(candidate_times, min(count, len(candidate_times)))


def is_within_sleep(candidate: time, sleep_window: tuple[time, time]) -> bool:
    start_sleep, end_sleep = sleep_window
    if start_sleep <= end_sleep:
        return start_sleep <= candidate < end_sleep

    return candidate >= start_sleep or candidate < end_sleep


def check_alarms() -> None:
    """현재 시간에 알림이 울려야 하는지 확인하고 알림 표시"""
    now = get_korea_time()
    today = now.date()
    current_time = now.time()
    
    for iso_date, details in st.session_state.assessments.items():
        assessment_date = datetime.fromisoformat(iso_date).date()
        
        # 날짜가 오늘이 아니면 스킵
        if assessment_date != today:
            continue
        
        if details.get("time_mode") == "지정시간":
            # 이미 표시된 알림은 스킵
            if iso_date in st.session_state.active_alarms:
                continue
            
            # 완료된 알림은 스킵
            completed = st.session_state.completed_alarms.get(iso_date, [])
            if completed:
                continue
                
            alarm_time = details.get("alarm_time")
            if alarm_time:
                if isinstance(alarm_time, str):
                    try:
                        hour, minute = map(int, alarm_time.split(":"))
                        alarm_time = time(hour, minute)
                    except:
                        continue
                
                # 알림 시간과 현재 시간 비교 (초 단위로 정확히 일치)
                # 현재 시간이 알림 시간과 같거나 지났는지 확인
                alarm_seconds = alarm_time.hour * 3600 + alarm_time.minute * 60 + (alarm_time.second if hasattr(alarm_time, 'second') else 0)
                current_seconds = current_time.hour * 3600 + current_time.minute * 60 + current_time.second
                
                if current_seconds >= alarm_seconds:
                    # 아직 표시되지 않은 알림만 추가
                    if iso_date not in st.session_state.active_alarms:
                        st.session_state.active_alarms[iso_date] = details
                        # JavaScript에 알림 트리거 신호 전달
                        st.session_state[f"trigger_alarm_{iso_date}"] = True
        else:
            # 랜덤시간
            random_times = details.get("random_alarm_times", [])
            triggered = st.session_state.triggered_random_times.get(iso_date, [])
            
            # 완료된 알림 확인
            completed = st.session_state.completed_alarms.get(iso_date, [])
            
            for alarm_time_str in random_times:
                if alarm_time_str in triggered:
                    continue
                
                # 완료된 알림 시간은 스킵
                if alarm_time_str in completed:
                    continue
                
                try:
                    # 시간 문자열 파싱 (HH:MM 또는 HH:MM:SS 형식 지원)
                    time_parts = alarm_time_str.split(":")
                    hour = int(time_parts[0])
                    minute = int(time_parts[1])
                    second = int(time_parts[2]) if len(time_parts) > 2 else 0
                    alarm_time = time(hour, minute, second)
                    
                    # 알림 시간과 현재 시간 비교 (초 단위로 정확히 일치)
                    alarm_seconds = alarm_time.hour * 3600 + alarm_time.minute * 60 + alarm_time.second
                    current_seconds = current_time.hour * 3600 + current_time.minute * 60 + current_time.second
                    
                    if current_seconds >= alarm_seconds:
                        # 트리거된 시간 기록
                        if iso_date not in st.session_state.triggered_random_times:
                            st.session_state.triggered_random_times[iso_date] = []
                        st.session_state.triggered_random_times[iso_date].append(alarm_time_str)
                        
                        # 알림 표시
                        alarm_key = f"{iso_date}_{alarm_time_str}"
                        if alarm_key not in st.session_state.active_alarms:
                            st.session_state.active_alarms[alarm_key] = {
                                **details,
                                "alarm_time_str": alarm_time_str
                            }
                except:
                    continue


def render_alarm_notification() -> None:
    """알림 화면 표시"""
    # 새 창으로 열린 경우 전체 화면으로 알림 표시
    query_params = st.query_params
    is_alarm_window = query_params.get("alarm", None) is not None
    
    if is_alarm_window:
        # 새 창에서는 전체 화면으로 알림 표시하고 다른 내용 숨기기
        st.markdown(
            """
            <style>
                .main .block-container {
                    padding-top: 2rem;
                    max-width: 100%;
                }
                /* 새 창에서는 헤더 등 숨기기 */
                header[data-testid="stHeader"] {
                    display: none;
                }
                #MainMenu {
                    display: none;
                }
            </style>
            """,
            unsafe_allow_html=True
        )
    
    if not st.session_state.active_alarms:
        if is_alarm_window:
            # 새 창인데 알림이 없으면 닫기
            st.markdown(
                """
                <script>
                    setTimeout(function() {
                        window.close();
                    }, 1000);
                </script>
                """,
                unsafe_allow_html=True
            )
            st.info("알림이 없습니다. 창이 곧 닫힙니다.")
        return
    
    # 알림이 있으면 모달처럼 표시
    for alarm_key, details in list(st.session_state.active_alarms.items()):
        # 알림 시간 정보
        if "alarm_time_str" in details:
            # 랜덤시간
            alarm_time_display = details["alarm_time_str"]
        else:
            # 지정시간
            alarm_time = details.get("alarm_time")
            if isinstance(alarm_time, str):
                alarm_time_display = alarm_time
            elif isinstance(alarm_time, time):
                # 12시간 형식으로 표시 (초 포함)
                hour_12 = alarm_time.hour % 12
                if hour_12 == 0:
                    hour_12 = 12
                ampm = "오전" if alarm_time.hour < 12 else "오후"
                second = alarm_time.second if hasattr(alarm_time, 'second') else 0
                alarm_time_display = f"{ampm} {hour_12:02d}:{alarm_time.minute:02d}:{second:02d}"
            else:
                alarm_time_display = str(alarm_time)
        
        # 알림 날짜
        iso_date = alarm_key.split("_")[0] if "_" in alarm_key else alarm_key
        assessment_date = datetime.fromisoformat(iso_date).date()
        formatted_date = assessment_date.strftime("%Y년 %m월 %d일")
        
        # 알림 화면 표시
        with st.container():
            st.markdown("---")
            st.markdown(
                f"""
                <div style="
                    background-color: #ff6b6b;
                    color: white;
                    padding: 2rem;
                    border-radius: 10px;
                    text-align: center;
                    margin: 1rem 0;
                    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
                ">
                    <h1 style="color: white; margin-bottom: 1rem;">🔔 수행평가 알림</h1>
                    <h2 style="color: white; margin-bottom: 0.5rem;">{details.get('title', '제목 없음')}</h2>
                    <p style="color: white; font-size: 1.2rem; margin-bottom: 0.5rem;">{formatted_date} {alarm_time_display}</p>
                    <p style="color: white; font-size: 1rem;">{details.get('description', '내용 없음')}</p>
                </div>
                """,
                unsafe_allow_html=True
            )
            
            # 유음인 경우 오디오 재생
            if details.get("alert_mode") == "유음":
                # 탁상시계 알림 소리 (Web Audio API 사용)
                st.markdown(
                    f"""
                    <script>
                        (function() {{
                            var alarmKey = '{alarm_key}';
                            var soundInterval = null;
                            
                            function playAlarmSound() {{
                                try {{
                                    var context = new (window.AudioContext || window.webkitAudioContext)();
                                    
                                    // 탁상시계 같은 알림 소리 생성 (두 번의 beep)
                                    function playBeep() {{
                                        var oscillator = context.createOscillator();
                                        var gainNode = context.createGain();
                                        
                                        oscillator.connect(gainNode);
                                        gainNode.connect(context.destination);
                                        
                                        // 800Hz 주파수 (탁상시계 소리와 유사)
                                        oscillator.frequency.value = 800;
                                        oscillator.type = 'sine';
                                        
                                        gainNode.gain.setValueAtTime(0.5, context.currentTime);
                                        gainNode.gain.exponentialRampToValueAtTime(0.01, context.currentTime + 0.4);
                                        
                                        oscillator.start(context.currentTime);
                                        oscillator.stop(context.currentTime + 0.4);
                                    }}
                                    
                                    // 첫 번째 beep
                                    playBeep();
                                    
                                    // 0.5초 후 두 번째 beep
                                    setTimeout(function() {{
                                        playBeep();
                                    }}, 600);
                                    
                                    // 2초마다 반복
                                    soundInterval = setInterval(function() {{
                                        playBeep();
                                        setTimeout(function() {{
                                            playBeep();
                                        }}, 600);
                                    }}, 2500);
                                    
                                }} catch (error) {{
                                    console.log('Audio play failed:', error);
                                }}
                            }}
                            
                            // 즉시 재생 시도
                            playAlarmSound();
                            
                            // 페이지 로드 후에도 재생
                            if (document.readyState === 'loading') {{
                                document.addEventListener('DOMContentLoaded', playAlarmSound);
                            }}
                            
                            // 확인 버튼 클릭 시 소리 중지
                            window.addEventListener('click', function(e) {{
                                if (e.target && e.target.textContent && e.target.textContent.includes('확인')) {{
                                    if (soundInterval) {{
                                        clearInterval(soundInterval);
                                        soundInterval = null;
                                    }}
                                }}
                            }});
                        }})();
                    </script>
                    """,
                    unsafe_allow_html=True
                )
            
            # 확인 버튼
            col1, col2, col3 = st.columns([1, 1, 1])
            with col2:
                if st.button("확인", key=f"alarm_confirm_{alarm_key}", type="primary", use_container_width=True):
                    # 알림 제거
                    if alarm_key in st.session_state.active_alarms:
                        del st.session_state.active_alarms[alarm_key]
                    
                    # 완료된 알림으로 표시
                    iso_date = alarm_key.split("_")[0] if "_" in alarm_key else alarm_key
                    if iso_date not in st.session_state.completed_alarms:
                        st.session_state.completed_alarms[iso_date] = []
                    
                    # 알림 시간 문자열 추출
                    if "_" in alarm_key:
                        alarm_time_str = "_".join(alarm_key.split("_")[1:])
                    else:
                        # 지정시간인 경우
                        if iso_date in st.session_state.assessments:
                            alarm_time = st.session_state.assessments[iso_date].get("alarm_time")
                            if isinstance(alarm_time, time):
                                alarm_time_str = f"{alarm_time.hour:02d}:{alarm_time.minute:02d}:{alarm_time.second:02d}"
                            else:
                                alarm_time_str = str(alarm_time)
                        else:
                            alarm_time_str = "알림 시간"
                    
                    if alarm_time_str not in st.session_state.completed_alarms[iso_date]:
                        st.session_state.completed_alarms[iso_date].append(alarm_time_str)
                    
                    save_completed_alarms(st.session_state.completed_alarms)
                    
                    # 소리 중지 및 창 닫기 스크립트
                    st.markdown(
                        f"""
                        <script>
                            // 알림 확인 플래그 설정
                            window.alarmConfirmed = true;
                            sessionStorage.setItem('alarm_confirmed_{alarm_key}', 'true');
                            sessionStorage.removeItem('alarm_sound_{alarm_key}');
                            sessionStorage.setItem('alarm_stop_{alarm_key}', 'true');
                            
                            // 새 창으로 열린 경우 창 닫기
                            if (window.opener || window.name.startsWith('alarm_')) {{
                                // beforeunload 이벤트 제거
                                window.onbeforeunload = null;
                                
                                // 창 닫기
                                setTimeout(function() {{
                                    window.close();
                                }}, 100);
                            }} else {{
                                // 일반 페이지인 경우 새로고침
                                window.location.href = window.location.href.split('?')[0];
                            }}
                        </script>
                        """,
                        unsafe_allow_html=True
                    )
                    # 새 창이면 닫기, 아니면 새로고침
                    if is_alarm_window:
                        st.markdown(
                            """
                            <script>
                                // beforeunload 이벤트 제거하여 창 닫기 허용
                                window.onbeforeunload = null;
                                window.removeEventListener('beforeunload', arguments.callee);
                                
                                setTimeout(function() {
                                    window.close();
                                }, 200);
                            </script>
                            """,
                            unsafe_allow_html=True
                        )
                    else:
                        st.rerun()
            
            st.markdown("---")
            
            # 새 창으로 열린 경우 창이 닫히지 않도록 스크립트 추가
            if is_alarm_window:
                st.markdown(
                    f"""
                    <script>
                        (function() {{
                            var alarmConfirmed = false;
                            
                            // 확인 버튼 클릭 시 플래그 설정
                            document.addEventListener('click', function(e) {{
                                if (e.target && (
                                    e.target.textContent && e.target.textContent.includes('확인') ||
                                    e.target.closest('button') && e.target.closest('button').textContent.includes('확인')
                                )) {{
                                    alarmConfirmed = true;
                                }}
                            }});
                            
                            // 창이 닫히지 않도록 강력하게 방지
                            window.addEventListener('beforeunload', function(e) {{
                                if (!alarmConfirmed) {{
                                    e.preventDefault();
                                    e.returnValue = '알림을 확인하셨나요? 확인 버튼을 눌러주세요.';
                                    return e.returnValue;
                                }}
                            }});
                            
                            // 창 닫기 시도 차단
                            window.onbeforeunload = function(e) {{
                                if (!alarmConfirmed) {{
                                    e.preventDefault();
                                    e.returnValue = '알림을 확인하셨나요? 확인 버튼을 눌러주세요.';
                                    return e.returnValue;
                                }}
                            }};
                            
                            // 창 포커스 유지 및 항상 최상단에 표시
                            var focusInterval = setInterval(function() {{
                                if (!alarmConfirmed) {{
                                    try {{
                                        window.focus();
                                        // 창을 최상단으로 이동
                                        if (window.blur) {{
                                            window.blur();
                                        }}
                                        window.focus();
                                    }} catch(e) {{
                                        // 오류 무시
                                    }}
                                }} else {{
                                    clearInterval(focusInterval);
                                }}
                            }}, 1000);
                            
                            // 키보드 단축키로 창 닫기 방지 (Ctrl+W, Alt+F4 등)
                            document.addEventListener('keydown', function(e) {{
                                if (!alarmConfirmed) {{
                                    // Ctrl+W, Ctrl+F4, Alt+F4 등 차단
                                    if ((e.ctrlKey && (e.key === 'w' || e.key === 'W' || e.key === 'F4')) ||
                                        (e.altKey && e.key === 'F4')) {{
                                        e.preventDefault();
                                        e.stopPropagation();
                                        alert('알림을 확인하셨나요? 확인 버튼을 눌러주세요.');
                                        return false;
                                    }}
                                }}
                            }}, true);
                            
                            // 페이지 로드 시 즉시 포커스
                            window.onload = function() {{
                                window.focus();
                            }};
                            
                            // 창이 포커스를 잃으면 다시 포커스
                            window.addEventListener('blur', function() {{
                                if (!alarmConfirmed) {{
                                    setTimeout(function() {{
                                        window.focus();
                                    }}, 100);
                                }}
                            }});
                        }})();
                    </script>
                    """,
                    unsafe_allow_html=True
                )


def main() -> None:
    init_state()
    
    # URL 파라미터에서 알림 키 확인 (새 창으로 열린 경우)
    query_params = st.query_params
    alarm_key_from_url = query_params.get("alarm", None)
    
    # 알림 확인
    check_alarms()
    
    # URL에서 알림 키가 있으면 해당 알림을 활성화
    if alarm_key_from_url:
        # 알림 키를 파싱하여 알림 활성화
        try:
            # alarm_key 형식: iso_date 또는 iso_date_alarm_time_str
            parts = alarm_key_from_url.split('_')
            iso_date = parts[0]
            if len(parts) > 1:
                alarm_time_str = '_'.join(parts[1:])
                alarm_key = f"{iso_date}_{alarm_time_str}"
            else:
                alarm_key = iso_date
            
            # 해당 알림이 있으면 활성화
            if iso_date in st.session_state.assessments:
                details = st.session_state.assessments[iso_date]
                if alarm_key not in st.session_state.active_alarms:
                    if len(parts) > 1:
                        # 랜덤시간
                        st.session_state.active_alarms[alarm_key] = {
                            **details,
                            "alarm_time_str": alarm_time_str
                        }
                    else:
                        # 지정시간
                        st.session_state.active_alarms[alarm_key] = details
        except:
            pass
    
    # 새 창으로 열린 경우 알림 화면만 표시
    query_params = st.query_params
    is_alarm_window = query_params.get("alarm", None) is not None
    
    # 알림 화면을 먼저 표시 (상단에)
    render_alarm_notification()
    
    # Python에서 트리거된 알림 처리 (JavaScript 없이)
    # 알림이 활성화되면 render_alarm_notification에서 표시됨
    
    # 새 창이 아닌 경우에만 일반 UI 표시
    if not is_alarm_window:
        render_header()

        selected_date = render_calendar()
        if st.button("수행평가 설정하기", type="primary"):
            # 지난 날짜인지 확인
            if selected_date < get_korea_date():
                st.error("이미 지난 날짜는 선택할 수 없습니다.")
            else:
                open_modal(selected_date)

        render_modal()
        render_assessment_list()


if __name__ == "__main__":
    main()

