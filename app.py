import plotly.express as px
import streamlit as st
import analytics as an
import ai_summary

st.set_page_config(page_title="Conference Analytics", layout="wide")
st.title("Conference Analytics Dashboard")
st.caption("Built on synthetic data. No real participants.")

year = st.sidebar.selectbox("Year", [0] + an.years(), format_func=lambda y: "All years" if y == 0 else str(y))

# ---- AI-generated summary (Gemini) ----
st.subheader("AI summary")
if st.button("Generate AI summary"):
    with st.spinner("Writing summary..."):
        text, source = ai_summary.generate_summary(year)
    st.session_state["summary"] = (text, source, year)
if "summary" in st.session_state:
    text, source, y = st.session_state["summary"]
    st.info(text)
    st.caption(f"Source: {source}. Period: {'all years' if y == 0 else y}. "
               "AI text can be wrong, so check it against the charts below.")

k = an.kpis(year)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Registrations", int(k.registered))
c2.metric("Authors submitted", int(k.submitted))
c3.metric("Authors accepted", int(k.accepted))
c4.metric("Acceptance rate", f"{k.accepted / k.submitted * 100:.1f}%" if k.submitted else "-")

reg = an.registrations_by_month(year)
st.plotly_chart(px.line(reg, x="month", y=["registrations", "cumulative"], title="Registrations per month"),
                use_container_width=True)

left, right = st.columns(2)
left.plotly_chart(px.pie(an.delegate_types(year), names="delegate_type", values="total",
                         title="Delegate types"), use_container_width=True)
right.plotly_chart(px.bar(an.top_countries(year), x="country", y="total", title="Top countries"),
                   use_container_width=True)

left, right = st.columns(2)
left.plotly_chart(px.pie(an.abstract_status(year), names="status", values="total",
                         title="Abstract status"), use_container_width=True)
right.plotly_chart(px.bar(an.acceptance_by_subtheme(year), x="sub_theme", y="acceptance_rate_%",
                          title="Acceptance rate by sub-theme"), use_container_width=True)

st.subheader("Reviewer workload")
st.dataframe(an.reviewer_workload(year), use_container_width=True)
st.subheader("Pre-conference / workshop demand")
st.dataframe(an.course_demand(year), use_container_width=True)
