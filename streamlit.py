###############################################################################
# streamlit.py
# NetViz - LinkedIn Network Visualizer (Refactored & UI Optimized)
###############################################################################

from __future__ import annotations

import streamlit as st
import pandas as pd

from pathlib import Path
from datetime import datetime
from typing import List, Optional

from app import engine, Person

###############################################################################
# PAGE CONFIG
###############################################################################

st.set_page_config(
    page_title="NetViz - LinkedIn Network Visualizer",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded"
)

###############################################################################
# SESSION STATE
###############################################################################

if "loaded" not in st.session_state:
    st.session_state.loaded = False

if "csv_loaded" not in st.session_state:
    st.session_state.csv_loaded = False

if "search_text" not in st.session_state:
    st.session_state.search_text = ""

###############################################################################
# QUERY PARAMS
###############################################################################

selected_company = st.query_params.get("company", "")
current_page = int(st.query_params.get("page", 1))
show_detail = st.query_params.get("view", "") == "company"

###############################################################################
# CUSTOM CSS - NATIVE STREAMLIT THEMING
###############################################################################

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

    :root {
        --nv-primary: #6C5CE7;
        --nv-primary-dark: #5A4BD1;
        --nv-primary-light: #A29BFE;
        --nv-secondary: #00CEC9;
        --nv-accent: #FD79A8;
        --nv-bg: #0A0A0F;
        --nv-bg-card: #14141D;
        --nv-bg-card-hover: #1C1C2A;
        --nv-text: #FFFFFF;
        --nv-text-secondary: #A0A0B8;
        --nv-text-muted: #6C6C8A;
        --nv-border: #2A2A3E;
        --nv-border-hover: #6C5CE7;
        --nv-glow: rgba(108, 92, 231, 0.15);
        --nv-radius: 16px;
        --nv-radius-sm: 10px;
        --nv-transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }

    /* Global App Styles */
    .stApp {
        background: var(--nv-bg);
        color: var(--nv-text);
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    .block-container {
        padding-top: 1.5rem !important;
        padding-bottom: 2.5rem !important;
        max-width: 100% !important;
    }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background: var(--nv-bg-card);
        border-right: 1px solid var(--nv-border);
    }

    /* ============================================
       CARDS (Using Streamlit's native containers)
       ============================================ */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background: var(--nv-bg-card);
        border: 1px solid var(--nv-border);
        border-radius: var(--nv-radius);
        padding: 1.25rem;
        transition: var(--nv-transition);
        position: relative;
        overflow: hidden;
        min-height: 320px;
        display: flex;
        flex-direction: column;
        animation: cardFadeIn 0.4s ease-out forwards;
    }

    div[data-testid="stVerticalBlockBorderWrapper"]:hover {
        border-color: var(--nv-border-hover);
        transform: translateY(-6px);
        box-shadow: 0 12px 40px var(--nv-glow);
    }

    @keyframes cardFadeIn {
        from { opacity: 0; transform: translateY(20px); }
        to { opacity: 1; transform: translateY(0); }
    }

    /* ============================================
       BUTTONS & LINKS
       ============================================ */
    .stButton > button {
        background: var(--nv-bg);
        color: var(--nv-text-secondary);
        border: 1px solid var(--nv-border);
        border-radius: var(--nv-radius-sm);
        padding: 0.5rem 1rem;
        font-weight: 500;
        transition: var(--nv-transition);
        width: 100%;
        min-height: 38px;
    }

    .stButton > button:hover {
        border-color: var(--nv-primary);
        color: var(--nv-text);
        background: var(--nv-bg-card-hover);
        transform: translateY(-2px);
        box-shadow: 0 4px 15px var(--nv-glow);
    }

    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, var(--nv-primary), var(--nv-primary-dark));
        color: white;
        border: none;
    }

    .stButton > button[kind="primary"]:hover {
        box-shadow: 0 6px 20px var(--nv-glow);
        transform: translateY(-2px);
    }

    .stLinkButton > a {
        background: var(--nv-bg);
        color: var(--nv-text-secondary);
        border: 1px solid var(--nv-border);
        border-radius: var(--nv-radius-sm);
        padding: 0.5rem 1rem;
        font-weight: 500;
        transition: var(--nv-transition);
        text-decoration: none;
        display: inline-block;
        width: 100%;
        text-align: center;
        box-sizing: border-box;
        min-height: 38px;
        line-height: 1.2;
    }

    .stLinkButton > a:hover {
        border-color: var(--nv-primary);
        color: var(--nv-text);
        background: var(--nv-bg-card-hover);
        transform: translateY(-2px);
        box-shadow: 0 4px 15px var(--nv-glow);
    }

    /* ============================================
       METRICS & INPUTS
       ============================================ */
    div[data-testid="stMetric"] {
        background: var(--nv-bg);
        border-radius: var(--nv-radius-sm);
        padding: 0.75rem;
        border: 1px solid var(--nv-border);
    }

    div[data-testid="stMetric"] label {
        color: var(--nv-text-muted) !important;
        font-size: 0.7rem !important;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }

    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
        color: var(--nv-text) !important;
        font-size: 1.2rem !important;
        font-weight: 700;
    }

    .stTextInput > div > div > input {
        background: var(--nv-bg) !important;
        border: 1px solid var(--nv-border) !important;
        border-radius: var(--nv-radius-sm) !important;
        color: var(--nv-text) !important;
    }

    .stTextInput > div > div > input:focus {
        border-color: var(--nv-primary) !important;
        box-shadow: 0 0 0 3px var(--nv-glow) !important;
    }

    .stSelectbox > div > div {
        background: var(--nv-bg-card) !important;
        border: 1px solid var(--nv-border) !important;
        border-radius: var(--nv-radius-sm) !important;
        color: var(--nv-text) !important;
    }

    .stCheckbox label span {
        background: var(--nv-bg) !important;
        border-color: var(--nv-border) !important;
    }
    
    .stCheckbox label {
        color: var(--nv-text-secondary) !important;
    }

    hr {
        border-color: var(--nv-border) !important;
        opacity: 0.5;
    }

    /* Scrollbar */
    ::-webkit-scrollbar { width: 6px; height: 6px; }
    ::-webkit-scrollbar-track { background: var(--nv-bg); }
    ::-webkit-scrollbar-thumb { background: var(--nv-border); border-radius: 10px; }
    ::-webkit-scrollbar-thumb:hover { background: var(--nv-primary); }

    /* ============================================
       STATS BAR (Pure HTML Grid)
       ============================================ */
    .nv-stats-bar {
        display: grid;
        grid-template-columns: repeat(6, 1fr);
        gap: 1rem;
        background: var(--nv-bg-card);
        border-radius: var(--nv-radius);
        padding: 1.25rem 1.5rem;
        border: 1px solid var(--nv-border);
        margin-bottom: 1.5rem;
    }

    .nv-stat { text-align: center; }
    .nv-stat-value {
        font-size: 1.5rem;
        font-weight: 700;
        color: var(--nv-text);
        line-height: 1.2;
    }
    .nv-stat-value.accent {
        background: linear-gradient(135deg, #6C5CE7, #A29BFE);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    .nv-stat-label {
        font-size: 0.7rem;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        color: var(--nv-text-muted);
        font-weight: 500;
        margin-top: 0.1rem;
    }

    @media (max-width: 768px) {
        .nv-stats-bar { grid-template-columns: repeat(3, 1fr); gap: 0.5rem; padding: 0.75rem; }
        .nv-stat-value { font-size: 1.1rem; }
    }
</style>
""", unsafe_allow_html=True)

###############################################################################
# HEADER
###############################################################################

st.markdown(f"""
<div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:1.5rem; flex-wrap:wrap; gap:1rem;">
    <div>
        <div style="display:flex; align-items:center; gap:0.75rem;">
            <span style="font-size:2.2rem;">🌐</span>
            <span style="font-size:2rem; font-weight:800; background:linear-gradient(135deg, #6C5CE7 0%, #00CEC9 100%); -webkit-background-clip:text; -webkit-text-fill-color:transparent; background-clip:text; letter-spacing:-0.5px;">NetViz</span>
            <span style="font-size:0.65rem; font-weight:600; text-transform:uppercase; letter-spacing:1px; color:var(--nv-text-secondary); background:var(--nv-bg-card); padding:0.2rem 0.7rem; border-radius:20px; border:1px solid var(--nv-border);">Beta</span>
        </div>
        <div style="color:var(--nv-text-secondary); font-size:0.95rem; margin-top:0.25rem;">
            Visualize your LinkedIn network · {datetime.now().strftime('%B %Y')}
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

###############################################################################
# SIDEBAR
###############################################################################

with st.sidebar:
    st.markdown("""
    <div style="font-size:1.2rem; font-weight:700; color:var(--nv-text); margin-bottom:0.25rem;">📊 Network Controls</div>
    <div style="color:var(--nv-text-secondary); font-size:0.85rem; margin-bottom:1rem;">Upload and explore your connections</div>
    """, unsafe_allow_html=True)

    st.divider()

    uploaded = st.file_uploader(
        "📁 Upload CSV",
        type=["csv"],
        help="Export your LinkedIn connections as CSV and upload here"
    )

    if st.button("🚀 Load Network", use_container_width=True, type="primary"):
        if uploaded is None:
            st.error("⚠️ Please select a CSV file first")
        else:
            with st.spinner("🔄 Analyzing your network..."):
                try:
                    temp_file = Path("connections.csv")
                    temp_file.write_bytes(uploaded.getvalue())
                    engine.initialize(temp_file)
                    st.session_state.loaded = True
                    st.session_state.csv_loaded = True
                    st.success("✅ Network loaded successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Error loading file: {str(e)}")

    st.divider()

    # Search
    st.session_state.search_text = st.text_input(
        "🔍 Search companies",
        placeholder="Type company name...",
        value=st.session_state.search_text,
        key="search_input"
    )

    st.divider()

    # Filters (Now supports multiple selections)
    st.markdown("""
    <div style="font-size:0.8rem; color:var(--nv-text-muted); font-weight:500; text-transform:uppercase; letter-spacing:0.5px; margin-bottom:0.5rem;">
    🎯 Quick Filters
    </div>
    """, unsafe_allow_html=True)

    st.checkbox("👤 Recruiters", key="filter_recruiter")
    st.checkbox("📋 Managers", key="filter_manager")
    st.checkbox("🚀 Founders", key="filter_founder")
    st.checkbox("👔 Executives", key="filter_executive")
    st.checkbox("💻 Engineers", key="filter_engineer")
    st.checkbox("🎓 Interns", key="filter_intern")

    st.divider()
    st.caption("⚡ Powered by NetViz Engine")

###############################################################################
# LOAD CHECK
###############################################################################

if not st.session_state.loaded:
    st.markdown("""
    <div style="text-align:center; padding:4rem 1rem;">
        <div style="font-size:4rem; margin-bottom:1rem; opacity:0.5;">🌐</div>
        <div style="font-size:1.5rem; font-weight:600; color:var(--nv-text);">No Network Loaded</div>
        <div style="color:var(--nv-text-secondary); font-size:1rem; margin-top:0.5rem;">Upload your LinkedIn connections CSV from the sidebar to get started.</div>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

###############################################################################
# STATS BAR
###############################################################################

summary = engine.dashboard_summary()

st.markdown(f"""
<div class="nv-stats-bar">
    <div class="nv-stat">
        <div class="nv-stat-value accent">{summary['connections']:,}</div>
        <div class="nv-stat-label">Connections</div>
    </div>
    <div class="nv-stat">
        <div class="nv-stat-value">{summary['companies']:,}</div>
        <div class="nv-stat-label">Companies</div>
    </div>
    <div class="nv-stat">
        <div class="nv-stat-value">{summary['recruiters']:,}</div>
        <div class="nv-stat-label">Recruiters</div>
    </div>
    <div class="nv-stat">
        <div class="nv-stat-value">{summary['managers']:,}</div>
        <div class="nv-stat-label">Managers</div>
    </div>
    <div class="nv-stat">
        <div class="nv-stat-value">{summary['founders']:,}</div>
        <div class="nv-stat-label">Founders</div>
    </div>
    <div class="nv-stat">
        <div class="nv-stat-value">{summary['engineers']:,}</div>
        <div class="nv-stat-label">Engineers</div>
    </div>
</div>
""", unsafe_allow_html=True)

###############################################################################
# RENDER FUNCTIONS
###############################################################################

def render_person_card(person: Person, idx: int):
    """Render a person card using native Streamlit components."""
    connected_date = person.connected_on.strftime("%d %b %Y") if person.connected_on else "—"
    
    # st.container(border=True) creates a beautifully styled card automatically via our CSS
    with st.container(border=True):
        # Header
        st.markdown(f"""
        <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:0.5rem; margin-bottom:0.5rem;">
            <div style="flex:1; min-width:0;">
                <div style="font-size:1.1rem; font-weight:600; color:var(--nv-text); word-break:break-word; line-height:1.3;">{person.full_name}</div>
                <div style="color:var(--nv-primary-light); font-weight:500; font-size:0.85rem; word-break:break-word; line-height:1.3; margin-top:0.1rem;">{person.role}</div>
                <div style="color:var(--nv-text-secondary); font-size:0.8rem; word-break:break-word; margin-top:0.1rem;">{person.company}</div>
            </div>
            <div style="background:var(--nv-bg); border-radius:12px; padding:0.25rem 0.6rem; text-align:center; border:1px solid var(--nv-border); min-width:50px; flex-shrink:0;">
                <div style="font-size:1.2rem; font-weight:700; background:linear-gradient(135deg, #6C5CE7, #00CEC9); -webkit-background-clip:text; -webkit-text-fill-color:transparent; line-height:1.2;">{person.seniority_score}</div>
                <div style="font-size:0.5rem; text-transform:uppercase; color:var(--nv-text-muted); letter-spacing:0.5px;">Score</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        st.divider()
        
        # Details Grid
        c1, c2 = st.columns(2)
        c1.markdown(f"<small style='color:var(--nv-text-secondary);'>📍 {person.normalized_company}</small>", unsafe_allow_html=True)
        c2.markdown(f"<small style='color:var(--nv-text-secondary);'>💼 {person.normalized_role}</small>", unsafe_allow_html=True)
        c1.markdown(f"<small style='color:var(--nv-text-secondary);'>📅 {connected_date}</small>", unsafe_allow_html=True)
        c2.markdown(f"<small style='color:var(--nv-text-secondary);'>📧 {person.email or '—'}</small>", unsafe_allow_html=True)
        
        st.divider()
        
        # Actions
        col1, col2, col3 = st.columns(3)
        with col1:
            if person.profile_url:
                st.link_button("🔗 Profile", person.profile_url, use_container_width=True, key=f"profile_{idx}")
        with col2:
            if person.profile_url:
                msg_url = f"{person.profile_url.rstrip('/')}/overlay/contact-info/"
                st.link_button("💬 Message", msg_url, use_container_width=True, key=f"msg_{idx}")
        with col3:
            if person.profile_url:
                # Pure JS/HTML button that actually copies to clipboard!
                st.markdown(f"""
                <button onclick="navigator.clipboard.writeText('{person.profile_url}'); this.innerText='✅ Copied!'; setTimeout(() => this.innerText='📋 Copy', 2000);" 
                        style="width:100%; background:var(--nv-bg); color:var(--nv-text-secondary); border:1px solid var(--nv-border); border-radius:var(--nv-radius-sm); padding:0.5rem; font-weight:500; cursor:pointer; transition:var(--nv-transition); font-size:0.85rem; min-height:38px;">
                    📋 Copy
                </button>
                """, unsafe_allow_html=True)

def render_company_card(company: dict, rank: int):
    """Render a company card using native Streamlit components."""
    
    with st.container(border=True):
        # Header
        st.markdown(f"""
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.75rem;">
            <h3 style="margin:0; font-size:1.1rem; font-weight:600; color:var(--nv-text); word-break:break-word; flex:1;">{company['company']}</h3>
            <span style="background:var(--nv-bg); color:var(--nv-text-muted); padding:0.2rem 0.6rem; border-radius:12px; font-size:0.7rem; font-weight:700; border:1px solid var(--nv-border); white-space:nowrap; margin-left:0.5rem;">#{rank}</span>
        </div>
        """, unsafe_allow_html=True)
        
        # Metrics
        c1, c2 = st.columns(2)
        c1.metric("Connections", f"{company['count']:,}")
        c2.metric("Top Score", company['top_score'])
        
        st.caption(f"🏆 Top Role: {company['top_role']}")
        
        st.markdown("<div style='flex:1;'></div>", unsafe_allow_html=True) # Spacer
        
        # Action Button
        if st.button("👁️ View Network", key=f"view_{rank}", use_container_width=True, type="primary"):
            st.query_params["company"] = company["company"]
            st.query_params["page"] = "1"
            st.query_params["view"] = "company"
            st.rerun()

def render_company_detail(company_name: str, page_num: int):
    """Render company detail view with grid layout."""
    
    data = engine.get_company_people_paginated(company_name, page=page_num, page_size=30)
    people = data["items"]

    # Header
    col1, col2 = st.columns([4, 1])
    with col1:
        st.markdown(f"""
        <div style="font-size:1.5rem; font-weight:700; color:var(--nv-text);">🏢 {company_name}</div>
        <div style="color:var(--nv-text-secondary); font-size:0.9rem;">
            {data['total']:,} connections · Page {page_num} of {data['pages']}
        </div>
        """, unsafe_allow_html=True)
    with col2:
        if st.button("⬅ Back to Network", key="back_to_network", use_container_width=True):
            st.query_params.clear()
            st.rerun()

    st.divider()

    # Sort
    sort_options = ["Seniority", "Name", "Role", "Connected Date"]
    sort_choice = st.selectbox("Sort by", sort_options, key="detail_sort")

    if sort_choice == "Name":
        people = engine.sort_people(people, by="name", reverse=False)
    elif sort_choice == "Role":
        people = engine.sort_people(people, by="role", reverse=False)
    elif sort_choice == "Connected Date":
        people = engine.sort_people(people, by="date")
    else:
        people = engine.sort_people(people, by="score")

    # Render people in grid
    if people:
        cols = st.columns(4, gap="medium")
        for idx, person in enumerate(people):
            with cols[idx % 4]:
                render_person_card(person, idx)
    else:
        st.markdown("""
        <div style="text-align:center; padding:3rem 1rem;">
            <div style="font-size:3rem; margin-bottom:1rem; opacity:0.5;">👤</div>
            <div style="font-size:1.2rem; font-weight:600; color:var(--nv-text);">No connections found</div>
            <div style="color:var(--nv-text-secondary); font-size:0.95rem; margin-top:0.25rem;">This company has no connections in your network.</div>
        </div>
        """, unsafe_allow_html=True)

    # Pagination
    if data["pages"] > 1:
        st.divider()
        col1, col2, col3 = st.columns([1, 2, 1])
        with col1:
            if page_num > 1:
                if st.button("⬅ Previous", use_container_width=True, key="detail_prev"):
                    st.query_params["page"] = str(page_num - 1)
                    st.rerun()
        with col2:
            st.markdown(f"<div style='text-align:center; padding-top:0.5rem; color:var(--nv-text-secondary); font-weight:500;'>Page {page_num} of {data['pages']}</div>", unsafe_allow_html=True)
        with col3:
            if page_num < data["pages"]:
                if st.button("Next ➜", use_container_width=True, key="detail_next"):
                    st.query_params["page"] = str(page_num + 1)
                    st.rerun()

###############################################################################
# MAIN VIEW LOGIC
###############################################################################

# Show company detail if selected
if selected_company and show_detail:
    render_company_detail(selected_company, current_page)
    st.stop()

###############################################################################
# GET COMPANIES & FILTERS
###############################################################################

companies = engine.get_companies()

# Apply search
if st.session_state.search_text:
    companies = engine.search_companies(st.session_state.search_text)

# Apply filters (Supports multiple now!)
filter_states = {
    "recruiter": st.session_state.get("filter_recruiter", False),
    "manager": st.session_state.get("filter_manager", False),
    "founder": st.session_state.get("filter_founder", False),
    "executive": st.session_state.get("filter_executive", False),
    "engineer": st.session_state.get("filter_engineer", False),
    "intern": st.session_state.get("filter_intern", False)
}

active_filters = [k for k, v in filter_states.items() if v]
filtered_people = None

if active_filters:
    filtered_people = []
    seen = set()
    for f in active_filters:
        method = getattr(engine, f"{f}s", None)
        if method:
            for p in method():
                uid = p.profile_url or p.full_name
                if uid not in seen:
                    filtered_people.append(p)
                    seen.add(uid)
    companies = []

###############################################################################
# FILTERED PEOPLE VIEW
###############################################################################

if filtered_people is not None:
    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown(f"<h3 style='color:var(--nv-text); font-weight:600; font-size:1.2rem; margin:0;'>🎯 Results ({len(filtered_people)} people)</h3>", unsafe_allow_html=True)
    with col2:
        if st.button("⬅ Clear Filters", key="clear_filters", use_container_width=True):
            for k in filter_states.keys():
                if f"filter_{k}" in st.session_state:
                    st.session_state[f"filter_{k}"] = False
            st.session_state.search_text = ""
            st.query_params.clear()
            st.rerun()

    st.divider()

    if filtered_people:
        cols = st.columns(4, gap="medium")
        for idx, person in enumerate(filtered_people):
            with cols[idx % 4]:
                render_person_card(person, idx)
    else:
        st.markdown("""
        <div style="text-align:center; padding:3rem 1rem;">
            <div style="font-size:3rem; margin-bottom:1rem; opacity:0.5;">🔍</div>
            <div style="font-size:1.2rem; font-weight:600; color:var(--nv-text);">No results found</div>
            <div style="color:var(--nv-text-secondary); font-size:0.95rem; margin-top:0.25rem;">Try adjusting your filters or search terms.</div>
        </div>
        """, unsafe_allow_html=True)
    
    st.stop()

###############################################################################
# COMPANY GRID VIEW
###############################################################################

st.markdown(f"<h3 style='color:var(--nv-text); font-weight:600; font-size:1.2rem; margin-bottom:1rem;'>🏢 Companies ({len(companies)})</h3>", unsafe_allow_html=True)

if not companies:
    st.markdown("""
    <div style="text-align:center; padding:3rem 1rem;">
        <div style="font-size:3rem; margin-bottom:1rem; opacity:0.5;">🏢</div>
        <div style="font-size:1.2rem; font-weight:600; color:var(--nv-text);">No companies found</div>
        <div style="color:var(--nv-text-secondary); font-size:0.95rem; margin-top:0.25rem;">Try adjusting your search or filters.</div>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

PAGE_SIZE = 20
total = len(companies)
pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)

if current_page > pages:
    current_page = pages

start = (current_page - 1) * PAGE_SIZE
end = start + PAGE_SIZE
visible = companies[start:end]

# Render grid using native Streamlit columns
cols = st.columns(4, gap="medium")
for idx, company in enumerate(visible):
    with cols[idx % 4]:
        render_company_card(company, start + idx + 1)

# Pagination
if pages > 1:
    st.divider()
    col1, col2, col3 = st.columns([1, 2, 1])
    with col1:
        if current_page > 1:
            if st.button("⬅ Previous", use_container_width=True, key="main_prev"):
                st.query_params["page"] = str(current_page - 1)
                st.rerun()
    with col2:
        st.markdown(f"<div style='text-align:center; padding-top:0.5rem; color:var(--nv-text-secondary); font-weight:500;'>Page {current_page} of {pages}</div>", unsafe_allow_html=True)
    with col3:
        if current_page < pages:
            if st.button("Next ➜", use_container_width=True, key="main_next"):
                st.query_params["page"] = str(current_page + 1)
                st.rerun()