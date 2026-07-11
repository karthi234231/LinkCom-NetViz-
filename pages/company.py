###############################################################################
# pages/company.py
# Company Details Page - Shows all connections from a specific company
###############################################################################

from __future__ import annotations

import streamlit as st

from app import engine

###############################################################################
# PAGE
###############################################################################

st.set_page_config(
    page_title="Company Connections",
    page_icon="🏢",
    layout="wide"
)

# Redirect to main page with query params
company = st.query_params.get("company", "")

if company:
    # Navigate back to main with company param
    st.query_params["company"] = company
    st.query_params["view"] = "company"
    st.switch_page("streamlit.py")
else:
    st.warning("No company selected. Redirecting...")
    st.switch_page("streamlit.py")

###############################################################################
# CSS
###############################################################################

st.markdown(
"""
<style>

.block-container{
    max-width:95%;
    padding-top:1rem;
}

.person-card{
    border:1px solid #E5E7EB;
    border-radius:14px;
    padding:18px;
    background:white;
    margin-bottom:18px;
}

.role{
    color:#0A66C2;
    font-weight:600;
}

.small{
    color:#666;
    font-size:13px;
}

</style>
""",
unsafe_allow_html=True
)

###############################################################################
# COMPANY
###############################################################################

company = st.query_params.get(
    "company",
    ""
)

if not company:
    st.warning(
        "No company selected."
    )
    st.stop()

###############################################################################
# PEOPLE
###############################################################################

PAGE_SIZE = 50

page = int(
    st.query_params.get(
        "page",
        1
    )
)

data = engine.get_company_people_paginated(
    company,
    page=page,
    page_size=PAGE_SIZE
)

people = data["items"]

###############################################################################
# HEADER
###############################################################################

left,right = st.columns([8,2])

with left:
    st.title(company)
    st.caption(
        f"{data['total']} Connections"
    )

with right:
    st.write("")
    st.write("")
    if st.button(
        "⬅ Back",
        use_container_width=True
    ):
        st.switch_page(
            "streamlit.py"
        )

###############################################################################
# SORT
###############################################################################

sort = st.selectbox(
    "Sort",
    [
        "Seniority",
        "Name",
        "Role",
        "Connected Date"
    ]
)

if sort == "Name":
    people = engine.sort_people(
        people,
        by="name",
        reverse=False
    )

elif sort == "Role":
    people = engine.sort_people(
        people,
        by="role",
        reverse=False
    )

elif sort == "Connected Date":
    people = engine.sort_people(
        people,
        by="date"
    )

else:
    people = engine.sort_people(
        people,
        by="score"
    )

###############################################################################
# PEOPLE
###############################################################################

for i, person in enumerate(people):

    with st.container(border=True):

        top1, top2 = st.columns([8,2])

        with top1:
            st.subheader(
                person.full_name
            )
            st.markdown(
                f"<div class='role'>{person.role}</div>",
                unsafe_allow_html=True
            )
            st.caption(
                person.company
            )

        with top2:
            st.metric(
                "Score",
                person.seniority_score
            )

        c1,c2,c3,c4 = st.columns(4)

        with c1:
            st.caption("Normalized Role")
            st.write(
                person.normalized_role
            )

        with c2:
            st.caption("Connected")
            if person.connected_on:
                st.write(
                    person.connected_on.strftime(
                        "%d %b %Y"
                    )
                )
            else:
                st.write("-")

        with c3:
            st.caption("Email")
            st.write(
                person.email if person.email else "-"
            )

        with c4:
            st.caption("Company")
            st.write(
                person.normalized_company
            )

        b1,b2,b3 = st.columns(3)

        with b1:
            st.link_button(
                "🔗 Open Profile",
                person.profile_url,
                use_container_width=True
            )

        with b2:
            st.link_button(
                "💬 Message",
                person.profile_url,
                use_container_width=True
            )

        with b3:
            if st.button(
                "📋 Copy URL",
                key=f"copy_{i}"
            ):
                st.code(
                    person.profile_url
                )

###############################################################################
# PAGINATION
###############################################################################

st.divider()

left,mid,right = st.columns([1,2,1])

with left:
    if page > 1:
        if st.button(
            "⬅ Previous",
            use_container_width=True
        ):
            st.query_params["company"] = company
            st.query_params["page"] = str(page-1)
            st.rerun()

with mid:
    st.markdown(
        f"<h4 style='text-align:center;'>Page {page} / {data['pages']}</h4>",
        unsafe_allow_html=True
    )

with right:
    if page < data["pages"]:
        if st.button(
            "Next ➜",
            use_container_width=True
        ):
            st.query_params["company"] = company
            st.query_params["page"] = str(page+1)
            st.rerun()