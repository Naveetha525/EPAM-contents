# -*- coding: utf-8 -*-
"""
SmartPark Chatbot - Streamlit UI
Main entry point for the web application.
"""

import hashlib
import hmac
import os
import sys
import streamlit as st
from pathlib import Path
from dotenv import load_dotenv

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

load_dotenv()

# ── Page Configuration ────────────────────────────────────────────────────────
st.set_page_config(
    page_title="SmartPark Assistant",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* Import Google Font */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
    color: #1f2d3d;
}

/* Contrast-aware text/cursor tokens */
:root {
    --text-on-light: #1f2d3d;
    --text-on-dark: #f4f8ff;
    --input-bg: #ffffff;
    --input-border: #c9ddf0;
    --input-text: var(--text-on-light);
    --input-caret: var(--text-on-light);
    --input-placeholder: #7d93a8;
}

/* White backgrounds should always use dark text for readability */
[style*="background: #ffffff"],
[style*="background:#ffffff"],
[style*="background: white"],
[style*="background:white"] {
    color: #1f2d3d !important;
}

/* Ensure readable text on light backgrounds across Streamlit components */
.stMarkdown,
.stMarkdown p,
.stMarkdown li,
.stMarkdown span,
[data-testid="stMarkdownContainer"],
[data-testid="stMarkdownContainer"] *,
label,
.stCaption,
.stSelectbox label,
.stDateInput label,
.stTimeInput label,
.stTextInput label,
.stRadio label {
    color: #1f2d3d !important;
}

/* Keep chat/button foreground contrast intentional */
.user-bubble,
.stButton > button,
.bot-avatar {
    color: #ffffff !important;
}

/* Bright form controls with dark text */
div[data-baseweb="select"] > div {
    background: #ffffff !important;
    border: 1px solid #c9ddf0 !important;
    color: #1f2d3d !important;
}

div[data-baseweb="select"] span,
div[data-baseweb="select"] input {
    color: #1f2d3d !important;
}

/* Main background */
.stApp {
    background: linear-gradient(140deg, #f5fffb 0%, #eef8ff 55%, #fff8ef 100%);
    min-height: 100vh;
}

/* Header */
.main-header {
    background: #ffffff;
    padding: 1.4rem 2rem;
    border-radius: 10px;
    margin-bottom: 1.5rem;
    border: 1px solid #d9e8f6;
    box-shadow: 0 10px 26px rgba(26, 75, 129, 0.08);
}

.main-header h1 {
    color: #0f3554;
    font-size: 1.85rem;
    font-weight: 600;
    margin: 0;
}

.main-header p {
    color: #3e6488;
    margin: 0.3rem 0 0;
    font-size: 0.9rem;
}

/* Chat container */
.chat-container {
    background: rgba(255,255,255,0.82);
    border-radius: 10px;
    border: 1px solid #dceaf7;
    padding: 1rem;
    margin-bottom: 1rem;
}

/* User message */
.user-message {
    display: flex;
    justify-content: flex-end;
    margin: 0.75rem 0;
}

.user-bubble {
    background: #138a7d;
    color: #ffffff;
    padding: 0.8rem 1.15rem;
    border-radius: 14px 14px 4px 14px;
    max-width: 70%;
    font-size: 0.93rem;
    box-shadow: 0 2px 8px rgba(0,0,0,0.2);
    line-height: 1.55;
}

/* Bot message */
.bot-message {
    display: flex;
    justify-content: flex-start;
    margin: 0.75rem 0;
    align-items: flex-start;
    gap: 0.75rem;
}

.bot-avatar {
    width: 34px;
    height: 34px;
    background: #0f6fb2;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1rem;
    flex-shrink: 0;
}

.bot-bubble {
    background: #ffffff;
    color: #1f2d3d;
    padding: 0.8rem 1.15rem;
    border-radius: 14px 14px 14px 4px;
    max-width: 75%;
    font-size: 0.93rem;
    border: 1px solid #d9e8f6;
    line-height: 1.6;
}

.bot-bubble strong {
    color: #0f6fb2;
}

/* Sidebar styling */
section[data-testid="stSidebar"] {
    background: #ffffff !important;
    border-right: 1px solid #d9e8f6;
}

section[data-testid="stSidebar"] .stMarkdown {
    color: #294a66;
}

/* Input box */
.stTextInput > div > div > input {
    background: var(--input-bg) !important;
    border: 1px solid var(--input-border) !important;
    border-radius: 8px !important;
    color: var(--input-text) !important;
    caret-color: var(--input-caret) !important;
    padding: 0.7rem 1rem !important;
    font-size: 0.93rem !important;
}

.stTextInput > div > div > input::placeholder {
    color: var(--input-placeholder) !important;
}

/* Keep text/cursor readable for other editable controls too */
.stTextArea textarea,
[data-baseweb="input"] input,
div[data-baseweb="select"] input {
    color: var(--input-text) !important;
    caret-color: var(--input-caret) !important;
}

/* Date/time fields: force visible text on dark controls */
.stDateInput input,
.stTimeInput input,
input[type="date"],
input[type="time"] {
    color: #ffffff !important;
    caret-color: #ffffff !important;
}

input[type="date"]::-webkit-calendar-picker-indicator,
input[type="time"]::-webkit-calendar-picker-indicator {
    filter: invert(1);
}

.stTextInput > div > div > input:focus {
    border-color: #0f6fb2 !important;
    box-shadow: 0 0 0 2px rgba(15,111,178,0.18) !important;
}

/* Buttons */
.stButton > button {
    background: #000000 !important;
    color: #ffffff !important;
    border: 1px solid #000000 !important;
    border-radius: 8px !important;
    padding: 0.55rem 1.2rem !important;
    font-weight: 500 !important;
    font-size: 0.88rem !important;
    transition: background 0.2s ease !important;
    box-shadow: none !important;
}

.stButton > button *,
.stFormSubmitButton > button *,
.stDownloadButton > button * {
    color: #ffffff !important;
    fill: #ffffff !important;
}

.stButton > button:hover {
    background: #111111 !important;
    color: #ffffff !important;
    box-shadow: none !important;
}

.stButton > button:focus,
.stButton > button:active,
.stFormSubmitButton > button,
.stFormSubmitButton > button:hover,
.stFormSubmitButton > button:focus,
.stFormSubmitButton > button:active,
.stDownloadButton > button,
.stDownloadButton > button:hover,
.stDownloadButton > button:focus,
.stDownloadButton > button:active {
    background: #000000 !important;
    color: #ffffff !important;
    border: 1px solid #000000 !important;
}

.stButton > button:hover *,
.stButton > button:focus *,
.stButton > button:active *,
.stFormSubmitButton > button:hover *,
.stFormSubmitButton > button:focus *,
.stFormSubmitButton > button:active *,
.stDownloadButton > button:hover *,
.stDownloadButton > button:focus *,
.stDownloadButton > button:active * {
    color: #ffffff !important;
    fill: #ffffff !important;
}

/* Quick action buttons */
.quick-btn {
    display: inline-block;
    background: #000000;
    color: #ffffff;
    padding: 0.4rem 0.9rem;
    border-radius: 6px;
    font-size: 0.82rem;
    margin: 0.25rem;
    cursor: pointer;
    border: 1px solid #000000;
    transition: all 0.2s;
}

.quick-btn:hover {
    background: #111111;
    color: #ffffff;
}

/* Status badge */
.status-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 0.3rem 0.75rem;
    border-radius: 6px;
    font-size: 0.8rem;
    font-weight: 600;
}

.status-online {
    background: #e8fbf3;
    color: #127a67;
    border: 1px solid #a8e8d8;
}

.status-reservation {
    background: #fff5e8;
    color: #9b5a00;
    border: 1px solid #f5c37c;
}

/* Metric cards */
.metric-card {
    background: #ffffff;
    border: 1px solid #d9e8f6;
    border-radius: 8px;
    padding: 0.9rem;
    text-align: center;
}

.metric-card .value {
    font-size: 1.5rem;
    font-weight: 700;
    color: #0f6fb2;
}

.metric-card .label {
    font-size: 0.75rem;
    color: #5d7691;
    margin-top: 0.2rem;
}

/* Scrollable chat history */
.chat-history-scroll {
    max-height: 520px;
    overflow-y: auto;
    padding-right: 4px;
}

.chat-history-scroll::-webkit-scrollbar {
    width: 4px;
}

.chat-history-scroll::-webkit-scrollbar-thumb {
    background: rgba(67, 111, 153, 0.35);
    border-radius: 2px;
}

/* Warning / info boxes */
.info-box {
    background: #ecf7ff;
    border: 1px solid #b8dcf7;
    border-radius: 8px;
    padding: 0.7rem 1rem;
    color: #1c4f75;
    font-size: 0.87rem;
    margin: 0.5rem 0;
}

.warning-box {
    background: #fff7ea;
    border: 1px solid #f4cf8e;
    border-radius: 8px;
    padding: 0.7rem 1rem;
    color: #9b5a00;
    font-size: 0.87rem;
    margin: 0.5rem 0;
}

/* Divider */
hr {
    border-color: #d9e8f6 !important;
}

/* Expander */
.streamlit-expanderHeader {
    background: #f3f9ff !important;
    border-radius: 6px !important;
    color: #294a66 !important;
}

/* Keep inline code/read-only IDs bright and readable in admin views */
.stMarkdown code,
.stMarkdown pre code {
    background: #ffffff !important;
    color: #1f2d3d !important;
    border: 1px solid #d9e8f6 !important;
    border-radius: 6px !important;
}
</style>
""", unsafe_allow_html=True)


# ── Session State Initialization ──────────────────────────────────────────────
def init_session_state():
    chatbot_file = Path(__file__).parent / "src" / "chatbot.py"
    current_chatbot_build = str(chatbot_file.stat().st_mtime) if chatbot_file.exists() else "unknown"

    if "chatbot" not in st.session_state:
        st.session_state.chatbot = None
    if "chatbot_build" not in st.session_state:
        st.session_state.chatbot_build = current_chatbot_build
    elif st.session_state.chatbot_build != current_chatbot_build:
        st.session_state.chatbot = None
        st.session_state.chatbot_build = current_chatbot_build
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "reservation_active" not in st.session_state:
        st.session_state.reservation_active = False
    if "api_key_set" not in st.session_state:
        st.session_state.api_key_set = True  # Ollama — no key needed
    if "total_messages" not in st.session_state:
        st.session_state.total_messages = 0
    if "quick_action" not in st.session_state:
        st.session_state.quick_action = None
    if "show_reservations" not in st.session_state:
        st.session_state.show_reservations = False
    if "show_reservation_form" not in st.session_state:
        st.session_state.show_reservation_form = False
    if "show_modify_form" not in st.session_state:
        st.session_state.show_modify_form = False
    if "show_cancel_form" not in st.session_state:
        st.session_state.show_cancel_form = False
    if "show_status_form" not in st.session_state:
        st.session_state.show_status_form = False
    if "modify_res_data" not in st.session_state:
        st.session_state.modify_res_data = None
    if "admin_logged_in" not in st.session_state:
        st.session_state.admin_logged_in = False
    if "admin_filter" not in st.session_state:
        st.session_state.admin_filter = "All"
    if "run_eval" not in st.session_state:
        st.session_state.run_eval = False


def load_chatbot():
    """Lazy-load the chatbot (expensive: builds vector store on first load)."""
    if st.session_state.chatbot is None:
        with st.spinner("Loading SmartPark knowledge base..."):
            try:
                from src.chatbot import ParkingChatbot
                st.session_state.chatbot = ParkingChatbot()
            except Exception as e:
                st.error(f"Failed to initialize chatbot: {e}")
                return False
    return True


def render_message(role: str, content: str):
    """Render a single chat message with custom styling."""
    if role == "user":
        st.markdown(
            f'<div class="user-message">'
            f'<div class="user-bubble">{content}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    else:
        import re
        # Convert markdown bold (**text**) for HTML display
        html_content = re.sub(r"\*\*(.*?)\*\*", r"<strong>\1</strong>", content)
        html_content = html_content.replace("\n", "<br>")
        st.markdown(
            f'<div class="bot-message">'
            f'<div class="bot-avatar">SP</div>'
            f'<div class="bot-bubble">{html_content}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )


def process_message(user_input: str):
    """Process user message and get bot response."""
    if not user_input.strip():
        return

    from src.chatbot import detect_reservation_action

    st.session_state.messages.append({"role": "user", "content": user_input})
    st.session_state.total_messages += 1

    action = detect_reservation_action(user_input)
    lower_input = user_input.lower()
    status_query_markers = (
        "reservation status",
        "booking status",
        "check status",
        "track reservation",
        "track booking",
        "status of my reservation",
    )
    wants_status_check = any(marker in lower_input for marker in status_query_markers)
    if action == "modify":
        st.session_state.messages.append({
            "role": "assistant",
            "content": (
                "Sure, I can help modify your booking. "
                "Please use the form below with your Reservation ID."
            ),
        })
        st.session_state.show_modify_form = True
        st.session_state.show_reservation_form = False
        st.session_state.show_cancel_form = False
        st.session_state.show_status_form = False
        st.session_state.modify_res_data = None
        st.rerun()
        return

    if action == "cancel":
        st.session_state.messages.append({
            "role": "assistant",
            "content": (
                "I can help you cancel your booking. "
                "Please complete the cancellation form below."
            ),
        })
        st.session_state.show_cancel_form = True
        st.session_state.show_reservation_form = False
        st.session_state.show_modify_form = False
        st.session_state.show_status_form = False
        st.session_state.modify_res_data = None
        st.rerun()
        return

    if action == "reserve":
        st.session_state.messages.append({
            "role": "assistant",
            "content": (
                "Sure! Please fill in the reservation form below. "
                "All fields are required."
            ),
        })
        st.session_state.show_reservation_form = True
        st.session_state.show_modify_form = False
        st.session_state.show_cancel_form = False
        st.session_state.show_status_form = False
        st.session_state.modify_res_data = None
        st.rerun()
        return

    if wants_status_check:
        st.session_state.messages.append({
            "role": "assistant",
            "content": (
                "I can help you check your reservation status. "
                "Please complete the status form below with your Reservation ID and vehicle number."
            ),
        })
        st.session_state.show_status_form = True
        st.session_state.show_reservation_form = False
        st.session_state.show_modify_form = False
        st.session_state.show_cancel_form = False
        st.session_state.modify_res_data = None
        st.rerun()
        return

    chatbot = st.session_state.chatbot
    response, show_form = chatbot.chat(user_input)

    st.session_state.messages.append({"role": "assistant", "content": response})
    st.session_state.reservation_active = False
    if show_form:
        st.session_state.show_reservation_form = True
        st.session_state.show_status_form = False
    st.rerun()


# ── Admin auth ───────────────────────────────────────────────────────────────
def _check_admin_creds(username: str, password: str) -> bool:
    expected_user = os.getenv("ADMIN_USERNAME", "admin")
    expected_pass = os.getenv("ADMIN_PASSWORD", "smartpark2024")
    user_ok = hmac.compare_digest(username.strip(), expected_user)
    pass_ok = hmac.compare_digest(password.strip(), expected_pass)
    return user_ok and pass_ok


# ── Sidebar ───────────────────────────────────────────────────────────────────
def render_sidebar():
    with st.sidebar:
        st.markdown("## SmartPark")

        if st.session_state.admin_logged_in:
            # Admin sidebar
            st.markdown("**Admin Panel**")
            st.markdown("---")
            st.markdown(
                '<div class="status-badge status-reservation">Admin Mode</div>',
                unsafe_allow_html=True,
            )
            st.markdown("---")

            try:
                from src.storage import load_reservations
                records = load_reservations()
                total = len(records)
                pending = sum(1 for r in records if "pending" in r.get("status", ""))
                confirmed = sum(1 for r in records if r.get("status") == "confirmed")
                rejected = sum(1 for r in records if r.get("status") == "rejected")
            except Exception:
                total = pending = confirmed = rejected = 0

            st.markdown("### Overview")
            c1, c2 = st.columns(2)
            with c1:
                st.markdown(f'<div class="metric-card"><div class="value">{total}</div><div class="label">Total</div></div>', unsafe_allow_html=True)
                st.markdown(f'<div class="metric-card"><div class="value">{confirmed}</div><div class="label">Confirmed</div></div>', unsafe_allow_html=True)
            with c2:
                st.markdown(f'<div class="metric-card"><div class="value">{pending}</div><div class="label">Pending</div></div>', unsafe_allow_html=True)
                st.markdown(f'<div class="metric-card"><div class="value">{rejected}</div><div class="label">Rejected</div></div>', unsafe_allow_html=True)

            st.markdown("---")
            st.markdown("### Filter")
            st.session_state.admin_filter = st.selectbox(
                "Show status",
                [
                    "All",
                    "pending_admin_approval",
                    "confirmed",
                    "rejected",
                    "cancelled",
                    "cancellation_accepted_by_admin",
                ],
                label_visibility="collapsed",
            )
            st.markdown("---")
            if st.button("Logout Admin", use_container_width=True):
                st.session_state.admin_logged_in = False
                st.rerun()

        else:
            # Customer sidebar
            st.markdown("**Intelligent Parking Assistant**")
            st.markdown("---")

            if st.session_state.show_reservation_form:
                st.markdown(
                    '<div class="status-badge status-reservation">Reservation Form Open</div>',
                    unsafe_allow_html=True,
                )
            elif st.session_state.show_modify_form:
                st.markdown(
                    '<div class="status-badge status-reservation">Modifying Reservation</div>',
                    unsafe_allow_html=True,
                )
            elif st.session_state.show_cancel_form:
                st.markdown(
                    '<div class="status-badge status-reservation">Cancellation In Progress</div>',
                    unsafe_allow_html=True,
                )
            elif st.session_state.show_status_form:
                st.markdown(
                    '<div class="status-badge status-reservation">Status Check Open</div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    '<div class="status-badge status-online">Online and Ready</div>',
                    unsafe_allow_html=True,
                )

            st.markdown("---")

            st.markdown("### Session Stats")
            col1, col2 = st.columns(2)
            with col1:
                st.markdown(
                    f'<div class="metric-card"><div class="value">{len(st.session_state.messages)}</div>'
                    f'<div class="label">Messages</div></div>',
                    unsafe_allow_html=True,
                )
            with col2:
                st.markdown(
                    f'<div class="metric-card"><div class="value">{st.session_state.total_messages}</div>'
                    f'<div class="label">Queries</div></div>',
                    unsafe_allow_html=True,
                )

            st.markdown("---")

            st.markdown("### Quick Actions")
            quick_actions = [
                ("Working Hours", "What are the working hours?"),
                ("Pricing", "What are the parking rates?"),
                ("Location", "Where is SmartPark located?"),
                ("Reserve a Spot", "I want to reserve a parking space"),
                ("Check Reservation Status", "Check my reservation status"),
            ]
            for label, query in quick_actions:
                if st.button(label, key=f"qa_{label}", use_container_width=True):
                    st.session_state.quick_action = query

            st.markdown("---")

            st.markdown("### Controls")
            if st.button("New Conversation", use_container_width=True):
                if st.session_state.chatbot:
                    st.session_state.chatbot.reset_conversation()
                st.session_state.messages = []
                st.session_state.show_reservation_form = False
                st.session_state.show_modify_form = False
                st.session_state.show_cancel_form = False
                st.session_state.show_status_form = False
                st.session_state.total_messages = 0
                st.rerun()

            if st.button("Run RAG Evaluation", use_container_width=True):
                st.session_state.run_eval = True

            st.markdown("---")

            with st.expander("About SmartPark"):
                st.markdown("""
**SmartPark Assistant** uses AI-powered RAG (Retrieval-Augmented Generation) to provide accurate parking information.

**Features:**
- Intelligent Q&A
- Space Reservation
- Data Protection
- Performance Metrics

**Contact:** +1-800-SMARTPARK
**Email:** info@smartpark.com
                """)

            st.markdown("---")
            with st.expander("Admin Login"):
                with st.form("admin_login_form", clear_on_submit=True):
                    uname = st.text_input("Username")
                    pwd = st.text_input("Password", type="password")
                    login_btn = st.form_submit_button("Login", use_container_width=True)
                if login_btn:
                    if _check_admin_creds(uname, pwd):
                        st.session_state.admin_logged_in = True
                        st.rerun()
                    else:
                        st.error("Invalid credentials.")

# ── Reservation Form ─────────────────────────────────────────────────────────
def _render_reservation_form():
    import re
    import datetime
    from src.storage import (
        save_reservation,
        find_duplicate_slot_booking,
        find_duplicate_vehicle_identity,
    )
    from src.reservation import ReservationData, VEHICLE_TYPES, ZONES, PARKING_SLOTS_BY_ZONE
    from src.pricing import calculate_reservation_price

    st.markdown("### Reserve a Parking Space")
    st.markdown("Fill in all fields and click **Submit** to send your reservation request.")

    st.markdown("#### Personal & Vehicle Details")
    col1, col2, col3 = st.columns(3)
    with col1:
        name = st.text_input("First Name \u2731", placeholder="e.g. John", key="res_name")
    with col2:
        surname = st.text_input("Surname \u2731", placeholder="e.g. Doe", key="res_surname")
    with col3:
        car_number = st.text_input("Vehicle Registration No. \u2731", placeholder="e.g. ABC-1234", key="res_car_number")

    st.markdown("#### Zone & Parking Slot")
    zone_options = [
        ZONES["A"],
        ZONES["B"],
        ZONES["C"],
        ZONES["D"],
        ZONES["E"],
    ]
    if st.session_state.get("res_form_zone") not in zone_options:
        st.session_state.res_form_zone = zone_options[0]
    zone = st.selectbox("Preferred Zone", zone_options, key="res_form_zone")

    slot_options = PARKING_SLOTS_BY_ZONE.get(zone, [])
    if st.session_state.get("res_form_slot") not in slot_options:
        st.session_state.res_form_slot = slot_options[0] if slot_options else ""
    parking_slot = st.selectbox("Parking Slot ✱", slot_options, key="res_form_slot")

    with st.form("reservation_form", clear_on_submit=False):
        col3, _ = st.columns(2)
        with col3:
            vehicle_type = st.selectbox("Vehicle Type \u2731", list(VEHICLE_TYPES.values()))

        # ── Reservation period ────────────────────────────────────────────────
        st.markdown("#### Reservation Period")
        col5, col6 = st.columns(2)
        with col5:
            st.markdown("**Start**")
            start_date = st.date_input(
                "Start Date \u2731",
                value=datetime.date.today(),
                min_value=datetime.date.today(),
                key="res_start_date",
            )
            start_time = st.time_input(
                "Start Time \u2731",
                value=datetime.time(9, 0),
                step=1800,
                key="res_start_time",
            )
        with col6:
            st.markdown("**End**")
            end_date = st.date_input(
                "End Date \u2731",
                value=datetime.date.today(),
                min_value=datetime.date.today(),
                key="res_end_date",
            )
            end_time = st.time_input(
                "End Time \u2731",
                value=datetime.time(18, 0),
                step=1800,
                key="res_end_time",
            )

        st.markdown("")
        col_submit, col_cancel = st.columns([3, 1])
        with col_submit:
            submitted = st.form_submit_button(
                "Submit Reservation", use_container_width=True
            )
        with col_cancel:
            cancelled = st.form_submit_button(
                "Cancel", use_container_width=True
            )

    # ── Handle cancel ─────────────────────────────────────────────────────────
    if cancelled:
        st.session_state.show_reservation_form = False
        st.rerun()

    # ── Handle submit ─────────────────────────────────────────────────────────
    if submitted:
        errors = []
        if not name or len(name.strip()) < 2:
            errors.append("Please enter your first name (at least 2 characters).")
        elif not re.match(r"^[A-Za-z\s\-'\.]+$", name.strip()):
            errors.append("First name should contain only letters, spaces, hyphens, or apostrophes.")
        if not surname or len(surname.strip()) < 2:
            errors.append("Please enter your surname (at least 2 characters).")
        elif not re.match(r"^[A-Za-z\s\-'\.]+$", surname.strip()):
            errors.append("Surname should contain only letters, spaces, hyphens, or apostrophes.")
        if not car_number or not re.match(r"^[A-Za-z0-9\s\-]{3,15}$", car_number.strip()):
            errors.append("Please enter a valid vehicle registration number (3-15 alphanumeric characters).")
        if end_date < start_date:
            errors.append("End date cannot be before start date.")
        if end_date == start_date and end_time <= start_time:
            errors.append("End time must be after start time on the same day.")

        if errors:
            for err in errors:
                st.error(err)
        else:
            # Calculate price before creating reservation
            total_price, price_breakdown = calculate_reservation_price(
                zone=zone,
                vehicle_type=vehicle_type,
                start_date=str(start_date),
                start_time=start_time.strftime("%H:%M"),
                end_date=str(end_date),
                end_time=end_time.strftime("%H:%M"),
            )

            data = ReservationData(
                name=name.strip(),
                surname=surname.strip(),
                car_number=car_number.strip().upper(),
                vehicle_type=vehicle_type,
                zone=zone,
                parking_slot=parking_slot,
                start_date=str(start_date),
                start_time=start_time.strftime("%H:%M"),
                end_date=str(end_date),
                end_time=end_time.strftime("%H:%M"),
                price=total_price,
            )

            conflict = find_duplicate_slot_booking(data.to_dict())
            if conflict:
                st.warning(
                    "This exact slot is already reserved for the same duration. "
                    "Please change zone, slot, or reservation timing."
                )
                return

            vehicle_conflict = find_duplicate_vehicle_identity(data.to_dict())
            if vehicle_conflict:
                st.warning(
                    "A reservation already exists with the same vehicle registration and vehicle type. "
                    "Please verify and use the correct vehicle details."
                )
                return

            try:
                res_id = save_reservation(data.to_dict())
            except ValueError as err:
                st.warning(str(err))
                return

            # Add confirmation to chat history
            st.session_state.messages.append({
                "role": "assistant",
                "content": (
                    f"Your reservation has been **submitted successfully!**\n\n"
                    f"{data.summary()}\n"
                    f"**Reservation ID:** `{res_id}`\n\n"
                    f"**Price Breakdown:**\n{price_breakdown}\n\n"
                    "An administrator will confirm within **30 minutes**. "
                    "For urgent help call **+1-800-SMARTPARK**."
                ),
            })
            st.session_state.show_reservation_form = False
            st.rerun()


# ── Modify Reservation Form ───────────────────────────────────────────────────
def _render_modify_form():
    import re
    import datetime as dt
    from src.storage import get_reservation_by_id, update_reservation, find_duplicate_slot_booking
    from src.reservation import VEHICLE_TYPES, ZONES, PARKING_SLOTS_BY_ZONE

    st.markdown("### Modify Reservation")

    # ── Phase 1: Reservation ID lookup ────────────────────────────────────────
    if st.session_state.modify_res_data is None:
        st.markdown("Enter your **Reservation ID** to retrieve your booking details.")

        with st.form("modify_lookup_form"):
            res_id_input = st.text_input(
                "Reservation ID ✱",
                placeholder="e.g. RES-0001",
            )
            col_look, col_cancel = st.columns([3, 1])
            with col_look:
                look_btn = st.form_submit_button("Look Up Reservation", use_container_width=True)
            with col_cancel:
                cancel_btn = st.form_submit_button("Cancel", use_container_width=True)

        if cancel_btn:
            st.session_state.show_modify_form = False
            st.session_state.modify_res_data = None
            st.rerun()

        if look_btn:
            rid = res_id_input.strip().upper()
            if not rid:
                st.error("Please enter a Reservation ID.")
            else:
                record = get_reservation_by_id(rid)
                if record is None:
                    st.error(f"No reservation found with ID **{rid}**. Please check and try again.")
                else:
                    st.session_state.modify_res_data = record
                    st.rerun()
        return

    # ── Phase 2: Pre-filled modification form ─────────────────────────────────
    rec = st.session_state.modify_res_data
    res_id = rec.get("id", "")

    st.markdown(f"Editing reservation **`{res_id}`** — update the fields below and click **Update Reservation**.")

    # Parse existing dates/times safely
    try:
        init_start_date = dt.date.fromisoformat(rec.get("start_date", str(dt.date.today())))
    except ValueError:
        init_start_date = dt.date.today()
    try:
        init_end_date = dt.date.fromisoformat(rec.get("end_date", str(dt.date.today())))
    except ValueError:
        init_end_date = dt.date.today()
    try:
        st_h, st_m = map(int, rec.get("start_time", "09:00").split(":"))
        init_start_time = dt.time(st_h, st_m)
    except Exception:
        init_start_time = dt.time(9, 0)
    try:
        en_h, en_m = map(int, rec.get("end_time", "18:00").split(":"))
        init_end_time = dt.time(en_h, en_m)
    except Exception:
        init_end_time = dt.time(18, 0)

    vehicle_type_list = list(VEHICLE_TYPES.values())
    zone_list = [
        ZONES["A"],
        ZONES["B"],
        ZONES["C"],
        ZONES["D"],
        ZONES["E"],
    ]
    cur_vt_idx = vehicle_type_list.index(rec["vehicle_type"]) if rec.get("vehicle_type") in vehicle_type_list else 0

    if st.session_state.get("mod_zone_seed_id") != res_id:
        st.session_state.mod_zone_seed_id = res_id
        st.session_state.mod_zone_select = rec.get("zone") if rec.get("zone") in zone_list else zone_list[0]

    zone = st.selectbox("Preferred Zone", zone_list, key="mod_zone_select")
    slot_list = PARKING_SLOTS_BY_ZONE.get(zone, [])

    if st.session_state.get("mod_slot_seed_id") != res_id:
        st.session_state.mod_slot_seed_id = res_id
        default_slot = rec.get("parking_slot") if rec.get("parking_slot") in slot_list else (slot_list[0] if slot_list else "")
        st.session_state.mod_slot_select = default_slot
    elif st.session_state.get("mod_slot_select") not in slot_list:
        st.session_state.mod_slot_select = slot_list[0] if slot_list else ""

    parking_slot = st.selectbox("Parking Slot ✱", slot_list, key="mod_slot_select")

    with st.form("modify_reservation_form", clear_on_submit=False):
        st.markdown("#### Personal & Vehicle Details")
        col1, col2, col3 = st.columns(3)
        with col1:
            name = st.text_input("First Name ✱", value=rec.get("name", ""))
        with col2:
            surname = st.text_input("Surname ✱", value=rec.get("surname", ""))
        with col3:
            car_number = st.text_input("Vehicle Registration No. ✱", value=rec.get("car_number", ""))

        col3, _ = st.columns(2)
        with col3:
            vehicle_type = st.selectbox("Vehicle Type ✱", vehicle_type_list, index=cur_vt_idx)

        st.markdown("#### Reservation Period")
        col5, col6 = st.columns(2)
        with col5:
            st.markdown("**Start**")
            start_date = st.date_input("Start Date ✱", value=init_start_date, key="mod_start_date")
            start_time = st.time_input("Start Time ✱", value=init_start_time, step=1800, key="mod_start_time")
        with col6:
            st.markdown("**End**")
            end_date = st.date_input("End Date ✱", value=init_end_date, key="mod_end_date")
            end_time = st.time_input("End Time ✱", value=init_end_time, step=1800, key="mod_end_time")

        st.markdown("")
        col_upd, col_back, col_cancel = st.columns([3, 1, 1])
        with col_upd:
            update_btn = st.form_submit_button("Update Reservation", use_container_width=True)
        with col_back:
            back_btn = st.form_submit_button("Back", use_container_width=True)
        with col_cancel:
            cancel_btn = st.form_submit_button("Cancel", use_container_width=True)

    if back_btn:
        st.session_state.modify_res_data = None
        st.session_state.pop("mod_zone_seed_id", None)
        st.session_state.pop("mod_slot_seed_id", None)
        st.session_state.pop("mod_zone_select", None)
        st.session_state.pop("mod_slot_select", None)
        st.rerun()

    if cancel_btn:
        st.session_state.show_modify_form = False
        st.session_state.modify_res_data = None
        st.session_state.pop("mod_zone_seed_id", None)
        st.session_state.pop("mod_slot_seed_id", None)
        st.session_state.pop("mod_zone_select", None)
        st.session_state.pop("mod_slot_select", None)
        st.rerun()

    if update_btn:
        errors = []
        if not name or len(name.strip()) < 2:
            errors.append("Please enter your first name (at least 2 characters).")
        elif not re.match(r"^[A-Za-z\s\-'\.]+$", name.strip()):
            errors.append("First name should contain only letters, spaces, hyphens, or apostrophes.")
        if not surname or len(surname.strip()) < 2:
            errors.append("Please enter your surname (at least 2 characters).")
        elif not re.match(r"^[A-Za-z\s\-'\.]+$", surname.strip()):
            errors.append("Surname should contain only letters, spaces, hyphens, or apostrophes.")
        if not car_number or not re.match(r"^[A-Za-z0-9\s\-]{3,15}$", car_number.strip()):
            errors.append("Please enter a valid vehicle registration number (3–15 alphanumeric characters).")
        if end_date < start_date:
            errors.append("End date cannot be before start date.")
        if end_date == start_date and end_time <= start_time:
            errors.append("End time must be after start time on the same day.")

        if errors:
            for err in errors:
                st.error(err)
        else:
            from src.pricing import calculate_reservation_price
            
            # Calculate new price for updated reservation
            total_price, price_breakdown = calculate_reservation_price(
                zone=zone,
                vehicle_type=vehicle_type,
                start_date=str(start_date),
                start_time=start_time.strftime("%H:%M"),
                end_date=str(end_date),
                end_time=end_time.strftime("%H:%M"),
            )
            
            updated_fields = {
                "name": name.strip(),
                "surname": surname.strip(),
                "car_number": car_number.strip().upper(),
                "vehicle_type": vehicle_type,
                "zone": zone,
                "parking_slot": parking_slot,
                "start_date": str(start_date),
                "start_time": start_time.strftime("%H:%M"),
                "end_date": str(end_date),
                "end_time": end_time.strftime("%H:%M"),
                "price": total_price,
            }
            candidate = {**rec, **updated_fields}
            conflict = find_duplicate_slot_booking(candidate, exclude_id=res_id)
            if conflict:
                st.warning(
                    "Another reservation already uses this zone and parking slot for the same duration. "
                    "Please select a different slot or time."
                )
                return

            from src.storage import find_duplicate_vehicle_identity

            vehicle_conflict = find_duplicate_vehicle_identity(candidate, exclude_id=res_id)
            if vehicle_conflict:
                st.warning(
                    "Another reservation already uses this vehicle registration and vehicle type. "
                    "Please verify vehicle details before updating."
                )
                return

            if update_reservation(res_id, updated_fields):
                summary = (
                    f"Reservation **`{res_id}`** has been **updated successfully!**\n\n"
                    f"- **Name:** {updated_fields['name']} {updated_fields['surname']}\n"
                    f"- **Vehicle:** {updated_fields['car_number']} ({updated_fields['vehicle_type']})\n"
                    f"- **Zone:** {updated_fields['zone']}\n"
                    f"- **Parking Slot:** {updated_fields['parking_slot']}\n"
                    f"- **Start:** {updated_fields['start_date']} at {updated_fields['start_time']}\n"
                    f"- **End:** {updated_fields['end_date']} at {updated_fields['end_time']}\n"
                    f"- **New Price:** ₹{int(updated_fields['price']):,}\n\n"
                    "This updated request has been sent for **admin review** again. "
                    "An admin must **accept** or **reject** this modified reservation."
                )
                st.session_state.messages.append({"role": "assistant", "content": summary})
                st.session_state.show_modify_form = False
                st.session_state.modify_res_data = None
                st.session_state.pop("mod_zone_seed_id", None)
                st.session_state.pop("mod_slot_seed_id", None)
                st.session_state.pop("mod_zone_select", None)
                st.session_state.pop("mod_slot_select", None)
                st.rerun()
            else:
                st.error("Failed to update reservation. Please try again.")


def _render_cancel_form():
    from src.storage import cancel_reservation

    st.markdown("### Cancel Reservation")
    st.markdown("Enter your reservation details to cancel your booking.")

    with st.form("cancel_reservation_form", clear_on_submit=False):
        col1, col2 = st.columns(2)
        with col1:
            res_id = st.text_input("Reservation ID ✱", placeholder="e.g. RES-0004")
        with col2:
            car_number = st.text_input("Vehicle Registration No. ✱", placeholder="e.g. ABC-1234")

        col_cancel, col_back = st.columns([3, 1])
        with col_cancel:
            submit_cancel = st.form_submit_button("Cancel Reservation", use_container_width=True)
        with col_back:
            back_btn = st.form_submit_button("Back", use_container_width=True)

    if back_btn:
        st.session_state.show_cancel_form = False
        st.rerun()

    if submit_cancel:
        if not res_id.strip() or not car_number.strip():
            st.error("Please provide both Reservation ID and Vehicle Registration Number.")
            return
        ok, message = cancel_reservation(res_id.strip().upper(), car_number.strip().upper())
        if ok:
            fee_summary = message
            success_prefix = "Reservation cancelled successfully. "
            if fee_summary.startswith(success_prefix):
                fee_summary = fee_summary[len(success_prefix):]

            st.session_state.messages.append({
                "role": "assistant",
                "content": (
                    f"Reservation **{res_id.strip().upper()}** has been cancelled successfully.\n\n"
                    f"{fee_summary}\n\n"
                    "If needed, you can make a new booking with a different slot or timing."
                ),
            })
            st.session_state.show_cancel_form = False
            st.success(message)
            st.rerun()
        else:
            st.error(message)


def _render_status_form():
    from src.storage import get_reservation_by_id

    st.markdown("### Check Reservation Status")
    st.markdown("Enter your reservation details to view current booking status.")

    with st.form("status_check_form", clear_on_submit=False):
        col1, col2 = st.columns(2)
        with col1:
            res_id = st.text_input("Reservation ID ✱", placeholder="e.g. RES-0004")
        with col2:
            car_number = st.text_input("Vehicle Registration No. ✱", placeholder="e.g. ABC-1234")

        col_check, col_back = st.columns([3, 1])
        with col_check:
            check_btn = st.form_submit_button("Check Status", use_container_width=True)
        with col_back:
            back_btn = st.form_submit_button("Back", use_container_width=True)

    if back_btn:
        st.session_state.show_status_form = False
        st.rerun()

    if check_btn:
        rid = res_id.strip().upper()
        reg_no = car_number.strip().upper()

        if not rid or not reg_no:
            st.error("Please provide both Reservation ID and Vehicle Registration Number.")
            return

        record = get_reservation_by_id(rid)
        if record is None:
            st.error(f"No reservation found with ID **{rid}**.")
            return

        stored_car = str(record.get("car_number", "")).strip().upper()
        if stored_car != reg_no:
            st.error("Vehicle registration number does not match this reservation ID.")
            return

        status = str(record.get("status", "unknown")).strip()
        full_name = f"{record.get('name', '')} {record.get('surname', '')}".strip()
        price = record.get("price", 0)

        st.success("Reservation located.")
        st.markdown(f"""
| Field | Value |
|---|---|
| **Reservation ID** | `{rid}` |
| **Name** | {full_name or 'N/A'} |
| **Vehicle Reg.** | {stored_car or 'N/A'} |
| **Zone** | {record.get('zone', 'N/A')} |
| **Parking Slot** | {record.get('parking_slot', 'N/A')} |
| **Start** | {record.get('start_date', '')} at {record.get('start_time', '')} |
| **End** | {record.get('end_date', '')} at {record.get('end_time', '')} |
| **Price** | ₹{int(float(price)):,} |
| **Current Status** | {status} |
| **Submitted At** | {record.get('submitted_at', 'N/A')} |
        """)


# ── Reservations View ─────────────────────────────────────────────────────────
def _render_reservations():
    from src.storage import load_reservations, update_reservation_status, delete_reservation
    import pandas as pd

    st.markdown("### Reservation Records")

    records = load_reservations()

    if not records:
        st.markdown("""
        <div class="info-box">
            No reservations found yet. Complete a reservation through the chatbot to see data here.
        </div>
        """, unsafe_allow_html=True)
        return

    # Summary metrics
    total = len(records)
    pending = sum(1 for r in records if "pending" in r.get("status", ""))
    confirmed = sum(1 for r in records if r.get("status") == "confirmed")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(f'<div class="metric-card"><div class="value">{total}</div><div class="label">Total</div></div>', unsafe_allow_html=True)
    with col2:
        st.markdown(f'<div class="metric-card"><div class="value">{pending}</div><div class="label">Pending</div></div>', unsafe_allow_html=True)
    with col3:
        st.markdown(f'<div class="metric-card"><div class="value">{confirmed}</div><div class="label">Confirmed</div></div>', unsafe_allow_html=True)

    st.markdown("---")

    # Table view
    df = pd.DataFrame(records)
    display_cols = [c for c in ["id", "name", "surname", "car_number", "vehicle_type", "zone", "parking_slot",
                                "start_date", "start_time", "end_date", "end_time",
                                "status", "submitted_at"] if c in df.columns]
    st.dataframe(df[display_cols], use_container_width=True, hide_index=True)

    st.markdown("---")

    # Detail + status update per reservation
    st.markdown("#### Update Reservation Status")
    ids = [r.get("id", "") for r in records]
    selected_id = st.selectbox("Select Reservation ID", ids)
    new_status = st.selectbox(
        "New Status",
        [
            "pending_admin_approval",
            "confirmed",
            "rejected",
            "cancelled",
            "cancellation_accepted_by_admin",
        ],
    )
    if st.button("Update Status"):
        if update_reservation_status(selected_id, new_status):
            st.success(f"Reservation {selected_id} updated to **{new_status}**.")
            st.rerun()
        else:
            st.error("Update failed.")

    st.markdown("---")
    st.markdown("#### Delete Reservation")
    delete_id = st.selectbox("Select Reservation ID to Delete", ids, key="delete_reservation_id")
    confirm_delete = st.checkbox(
        "I understand this permanently deletes the reservation record.",
        key="confirm_delete_reservation",
    )
    if st.button("Delete Reservation", type="secondary"):
        if not confirm_delete:
            st.error("Please confirm permanent deletion before continuing.")
        else:
            ok, message = delete_reservation(delete_id)
            if ok:
                st.success(f"{message} ({delete_id})")
                st.rerun()
            else:
                st.error(message)

    # Raw JSON expander
    with st.expander("View raw JSON"):
        st.json(records)

    # File paths
    from src.storage import JSON_FILE, CSV_FILE
    st.markdown(f"""
    <div class="info-box">
        <strong>Data files:</strong><br>
        JSON: <code>{JSON_FILE}</code><br>
        CSV: <code>{CSV_FILE}</code>
    </div>
    """, unsafe_allow_html=True)


# ── Main Content ──────────────────────────────────────────────────────────────
def render_main():
    # Header
    st.markdown("""
    <div class="main-header">
        <h1>SmartPark Assistant</h1>
        <p>Your AI-powered parking companion powered by Ollama (local LLM)</p>
    </div>
    """, unsafe_allow_html=True)

    if not st.session_state.api_key_set:
        st.markdown("""
        <div class="warning-box">
            <strong>Ollama not reachable</strong>. Make sure Ollama is running: <code>ollama serve</code>
        </div>
        """, unsafe_allow_html=True)
        return

    # Handle eval first so this action works independently from chatbot initialization.
    if st.session_state.get("run_eval"):
        st.session_state.run_eval = False
        with st.spinner("Running RAG evaluation..."):
            try:
                from src.evaluation import run_evaluation, print_evaluation_report
                from src.rag import get_retriever
                retriever = get_retriever()
                results = run_evaluation(retriever)
                report = print_evaluation_report(results)
                st.markdown("### RAG Evaluation Report")
                st.code(report, language="text")
            except Exception as e:
                st.error(f"Evaluation failed: {e}")
        return

    # Load chatbot
    if not load_chatbot():
        return

    # Handle quick actions
    if st.session_state.quick_action:
        action = st.session_state.quick_action
        st.session_state.quick_action = None
        process_message(action)
        return

    # Handle reservations view
    if st.session_state.get("show_reservations"):
        st.session_state.show_reservations = False
        _render_reservations()
        return

    # Welcome message
    if not st.session_state.messages:
        st.markdown("""
        <div class="info-box">
            Welcome to <strong>SmartPark Assistant</strong>. I can help you with parking information,
            prices, availability, and reservations. Use the quick actions on the left or type your question below.
        </div>
        """, unsafe_allow_html=True)

        # Suggested questions grid
        st.markdown("#### Try asking:")
        cols = st.columns(3)
        suggestions = [
            "What are the parking rates?",
            "Is parking available this weekend?",
            "How do I make a reservation?",
            "Where is the parking located?",
            "Do you have EV charging?",
            "What are your working hours?",
        ]
        for i, suggestion in enumerate(suggestions):
            with cols[i % 3]:
                if st.button(suggestion, key=f"sug_{i}", use_container_width=True):
                    process_message(suggestion)

    # Chat history
    if st.session_state.messages:
        st.markdown('<div class="chat-history-scroll">', unsafe_allow_html=True)
        for msg in st.session_state.messages:
            render_message(msg["role"], msg["content"])
        st.markdown('</div>', unsafe_allow_html=True)

    # Inline reservation form
    if st.session_state.show_reservation_form:
        st.markdown("---")
        _render_reservation_form()
        return

    # Inline modify form
    if st.session_state.show_modify_form:
        st.markdown("---")
        _render_modify_form()
        return

    # Inline cancel form
    if st.session_state.show_cancel_form:
        st.markdown("---")
        _render_cancel_form()
        return

    # Inline status form
    if st.session_state.show_status_form:
        st.markdown("---")
        _render_status_form()
        return

    # Input area
    st.markdown("---")
    with st.form("chat_form", clear_on_submit=True):
        col1, col2 = st.columns([5, 1])
        with col1:
            placeholder = "Ask me anything about SmartPark parking..."
            user_input = st.text_input(
                "Message",
                placeholder=placeholder,
                label_visibility="collapsed",
            )
        with col2:
            submitted = st.form_submit_button("Send", use_container_width=True)

        if submitted and user_input:
            process_message(user_input)


# ── Admin Panel ──────────────────────────────────────────────────────────────
def _render_admin_panel():
    import pandas as pd
    from src.storage import load_reservations, update_reservation_status

    st.markdown("""
    <div class="main-header">
        <h1>SmartPark Admin Panel</h1>
        <p>Manage reservation requests and monitor parking activity</p>
    </div>
    """, unsafe_allow_html=True)

    records = load_reservations()

    # Apply sidebar filter
    status_filter = st.session_state.get("admin_filter", "All")
    filtered = records if status_filter == "All" else [
        r for r in records if r.get("status") == status_filter
    ]

    if not records:
        st.info("No reservations yet. Customers can submit via the chatbot.")
        return

    # ── Summary metrics ───────────────────────────────────────────────────────
    total = len(records)
    pending = sum(1 for r in records if "pending" in r.get("status", ""))
    confirmed = sum(1 for r in records if r.get("status") == "confirmed")
    rejected = sum(1 for r in records if r.get("status") == "rejected")

    c1, c2, c3, c4 = st.columns(4)
    for col, val, label in zip(
        [c1, c2, c3, c4],
        [total, pending, confirmed, rejected],
        ["Total", "Pending", "Confirmed", "Rejected"],
    ):
        with col:
            st.markdown(
                f'<div class="metric-card"><div class="value">{val}</div>'
                f'<div class="label">{label}</div></div>',
                unsafe_allow_html=True,
            )

    st.markdown("---")

    # ── Reservation cards ─────────────────────────────────────────────────────
    if not filtered:
        st.info(f"No reservations with status: **{status_filter}**")
    else:
        st.markdown(f"### Reservations ({len(filtered)} shown)")

        status_styles = {
            "pending_admin_approval": ("Pending", "#fff7e6", "#7a5600"),
            "confirmed": ("Accepted", "#eafaf2", "#16603d"),
            "rejected": ("Rejected", "#ffeded", "#8a2323"),
            "cancelled": ("Cancellation Requested", "#fff1e0", "#8a4f00"),
            "cancellation_accepted_by_admin": (
                "Cancellation Accepted by Admin",
                "#eaf4ff",
                "#1f4f7a",
            ),
        }

        legend = []
        for _, (label, bg, fg) in status_styles.items():
            legend.append(
                f'<span style="display:inline-block;padding:0.2rem 0.55rem;border-radius:6px;'
                f'background:{bg};color:{fg};border:1px solid {fg};font-size:0.78rem;font-weight:600;margin-right:0.4rem;">{label}</span>'
            )
        st.markdown("".join(legend), unsafe_allow_html=True)

        for r in filtered:
            res_id = r.get("id", "N/A")
            status = r.get("status", "unknown")
            status_text, bg_color, fg_color = status_styles.get(
                status,
                (status.upper(), "#f3f4f6", "#374151"),
            )

            badge_col, detail_col = st.columns([1, 8])
            with badge_col:
                st.markdown(
                    f'<span style="display:inline-block;padding:0.25rem 0.65rem;border-radius:6px;'
                    f'background:{bg_color};color:{fg_color};border:1px solid {fg_color};font-size:0.78rem;font-weight:700;">'
                    f'{status_text.upper()}</span>',
                    unsafe_allow_html=True,
                )

            with detail_col:
                with st.expander(
                    f"{res_id} - {r.get('name','?')} {r.get('surname','')} | {r.get('start_date','')} {r.get('start_time','')} to {r.get('end_date','')} {r.get('end_time','')} | {status.upper()}",
                    expanded=(status == "pending_admin_approval"),
                ):
                    col_info, col_action = st.columns([3, 1])
                    with col_info:
                        st.markdown(
                            f'<span style="display:inline-block;padding:0.25rem 0.7rem;border-radius:6px;'
                            f'background:{bg_color};color:{fg_color};border:1px solid {fg_color};font-size:0.8rem;font-weight:600;">'
                            f'Status: {status_text}</span>',
                            unsafe_allow_html=True,
                        )
                        st.markdown(f"""
| Field | Value |
|---|---|
| **Reservation ID** | `{res_id}` |
| **First Name** | {r.get('name','N/A')} |
| **Surname** | {r.get('surname','N/A')} |
| **Vehicle Reg.** | {r.get('car_number','N/A')} |
| **Vehicle Type** | {r.get('vehicle_type','N/A')} |
| **Zone** | {r.get('zone','N/A')} |
| **Parking Slot** | {r.get('parking_slot','N/A')} |
| **Start** | {r.get('start_date','')} at {r.get('start_time','')} |
| **End** | {r.get('end_date','')} at {r.get('end_time','')} |
| **Submitted** | {r.get('submitted_at','N/A')} |
| **Status** | {status} |
                        """)
                    with col_action:
                        st.markdown("**Actions**")
                        if status == "cancelled":
                            if st.button("Accept Cancellation", key=f"cancel_accept_{res_id}", use_container_width=True):
                                if update_reservation_status(res_id, "cancellation_accepted_by_admin"):
                                    st.rerun()
                                st.error("Update failed.")
                        elif status == "cancellation_accepted_by_admin":
                            st.caption("No further action required.")
                        else:
                            if status != "confirmed":
                                if st.button("Approve", key=f"approve_{res_id}", use_container_width=True):
                                    if update_reservation_status(res_id, "confirmed"):
                                        st.rerun()
                                    st.error("Update failed.")
                            if status != "rejected":
                                if st.button("Reject", key=f"reject_{res_id}", use_container_width=True):
                                    if update_reservation_status(res_id, "rejected"):
                                        st.rerun()
                                    st.error("Update failed.")
                            if status != "cancelled":
                                if st.button("Cancel", key=f"cancel_{res_id}", use_container_width=True):
                                    if update_reservation_status(res_id, "cancelled"):
                                        st.rerun()
                                    st.error("Update failed.")

    st.markdown("---")

    # ── Full table ────────────────────────────────────────────────────────────
    with st.expander("Full Reservations Table"):
        if records:
            df = pd.DataFrame(records)
            display_cols = [c for c in ["id", "name", "surname", "car_number", "vehicle_type", "zone", "parking_slot",
                                        "start_date", "start_time", "end_date", "end_time",
                                        "status", "submitted_at"] if c in df.columns]
            st.dataframe(df[display_cols], use_container_width=True, hide_index=True)

    with st.expander("Raw JSON"):
        st.json(records)


# ── Entry Point ───────────────────────────────────────────────────────────────
def main():
    init_session_state()
    render_sidebar()
    if st.session_state.admin_logged_in:
        _render_admin_panel()
    else:
        render_main()


if __name__ == "__main__":
    main()
