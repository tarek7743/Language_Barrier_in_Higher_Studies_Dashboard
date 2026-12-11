import json
from pathlib import Path

import streamlit as st

from charts import challenge_chart, comparison_chart, high_rating, proficiency_donut, rating_chart

st.set_page_config(
    page_title="Language Barriers in Higher Education",
    page_icon="📊",
    layout="wide",
)

@st.cache_data
def load_summary():
    path = Path(__file__).with_name("survey_summary.json")
    return json.loads(path.read_text(encoding="utf-8"))

data = load_summary()
questions = data["questions"]
groups = data["groups"]

st.sidebar.header("Survey filters")
dimension = st.sidebar.selectbox("Filter by", ["All responses", *groups], key="filter_dimension")
if dimension == "All responses":
    summary = data["overall"]
    cohort = "All responses"
else:
    selected_group = st.sidebar.selectbox(
        "Group", list(groups[dimension]), key=f"filter_group_{dimension}"
    )
    summary = groups[dimension][selected_group]
    cohort = f"{dimension} · {selected_group}"

st.title("Language Barriers in Higher Education")
st.caption(f"Student survey on English in university · {cohort}")

n = summary["n"]
challenge_n = summary["challenge_answered"]
top_count = max(summary["challenges"].values(), default=0)
top_challenges = [label for label, count in summary["challenges"].items()
                  if count == top_count and count > 0]
practice_high, practice_n = high_rating(summary["ratings"]["q18"])
top_label = ", ".join(top_challenges) if len(top_challenges) <= 2 else f"{len(top_challenges)} tied"
challenge_label = "Most selected challenge"
if top_challenges:
    challenge_label += f" · {top_count} selected"
first, second, third = st.columns(3)
first.metric("Survey responses", f"{n:,}", border=True)
second.metric(challenge_label, top_label or "—", border=True)
third.metric("More practice would help · rated 4–5",
             f"{practice_high / practice_n:.1%}" if practice_n else "—", border=True)

def show_chart(figure, empty_message):
    if figure is None:
        st.info(empty_message)
    else:
        figure.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(figure, width="stretch", config={"displaylogo": False})

overview, ratings, compare = st.tabs(["Overview", "Academic experience", "Compare groups"])

with overview:
    left, right = st.columns([1.7, 1])
    with left.container(border=True):
        st.subheader("Most reported English challenges")
        show_chart(challenge_chart(summary), "No challenge answers for this group.")
        if challenge_n:
            st.caption(f"{challenge_n} answered. Students could select multiple options.")
    with right.container(border=True):
        st.subheader("Self-rated English proficiency")
        show_chart(proficiency_donut(summary), "No proficiency answers for this group.")

    if challenge_n:
        with st.container(border=True):
            st.subheader("Challenge breakdown")
            ranked = sorted(summary["challenges"].items(), key=lambda item: (-item[1], item[0]))
            rows = [
                {"Challenge": label, "Students": count, "Share of respondents": count / challenge_n}
                for label, count in ranked
            ]
            st.dataframe(
                rows, hide_index=True, width="stretch",
                column_config={"Share of respondents": st.column_config.NumberColumn(format="percent")},
            )

with ratings:
    st.subheader("Academic experience ratings")
    question = st.selectbox("Survey statement", list(questions), format_func=questions.get,
                            key="rating_question")
    show_chart(rating_chart(summary, {question: questions[question]}),
               "No valid ratings for this statement in the selected group.")
    st.caption("Percentages are based on the valid 1–5 answers to the selected statement.")

with compare:
    st.subheader("Ratings by student group")
    st.caption("This tab uses the full survey. Choose a grouping and a statement to compare.")
    if not groups:
        st.info("There are too few responses to compare groups.")
    else:
        left, right = st.columns(2)
        group_by = left.selectbox("Group by", list(groups), key="comparison_group")
        question = right.selectbox("Survey statement", list(questions),
                                   format_func=questions.get, index=8,
                                   key="comparison_question")
        min_answers = data["minimum_group_size"]
        comparable = {
            label: values for label, values in groups[group_by].items()
            if sum(values["ratings"][question].values()) >= min_answers
        }
        if len(comparable) < 2:
            st.info(f"Comparison needs two groups with at least {min_answers} valid answers each.")
        else:
            show_chart(comparison_chart(comparable, question), "No valid ratings to compare.")
            st.caption(f"Each group shown has at least {min_answers} valid answers. "
                       "The chart shows patterns in this sample.")
