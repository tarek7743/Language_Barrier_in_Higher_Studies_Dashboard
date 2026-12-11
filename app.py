import json
from pathlib import Path

import streamlit as st

from charts import challenge_chart, comparison_chart, high_rating, proficiency_chart, rating_chart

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
overall = data["overall"]

st.sidebar.header("Explore responses")
dimension = st.sidebar.selectbox("Filter by", ["All responses", *groups], key="filter_dimension")
if dimension == "All responses":
    summary = overall
else:
    selected_group = st.sidebar.selectbox(
        "Group", list(groups[dimension]), key=f"filter_group_{dimension}"
    )
    summary = groups[dimension][selected_group]

st.title("Language Barriers in Higher Education")
st.caption("A survey of students’ experiences with English in university.")

n = summary["n"]
challenge_n = summary["challenge_answered"]
top_challenge = max(summary["challenges"], key=summary["challenges"].get)
top_count = summary["challenges"][top_challenge]
practice_high, practice_n = high_rating(summary["ratings"]["q18"])

first, second, third = st.columns(3)
first.metric("Survey responses", f"{n:,}", border=True)
second.metric("Most selected challenge", top_challenge if top_count else "—", border=True)
third.metric("More practice would help · rated 4–5",
             f"{practice_high / practice_n:.1%}" if practice_n else "—", border=True)

def show_chart(figure, empty_message):
    if figure is None:
        st.info(empty_message)
    else:
        st.plotly_chart(figure, width="stretch", config={"displaylogo": False})

overview, ratings, compare = st.tabs(["Overview", "Academic experience", "Compare groups"])

with overview:
    left, right = st.columns([1, 1.2])
    with left:
        st.subheader("Self-rated English proficiency")
        show_chart(proficiency_chart(summary), "No proficiency answers for this group.")
    with right:
        st.subheader("English challenges")
        show_chart(challenge_chart(summary), "No challenge answers for this group.")
        if challenge_n:
            st.caption(f"{challenge_n} answered this question. Students could choose multiple options.")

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
