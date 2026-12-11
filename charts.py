import plotly.graph_objects as go

TEAL = "#087E79"
NAVY = "#132D46"
SCALE_COLORS = ["#BD4F3C", "#E59073", "#DDD9CD", "#4BA49B", "#08645D"]

def style(figure, height, left=15):
    return figure.update_layout(
        template="plotly_white",
        height=height,
        font={"family": "Arial, sans-serif", "color": NAVY},
        margin={"l": left, "r": 25, "t": 15, "b": 45},
        legend_title_text="Rating",
    )

def proficiency_donut(summary):
    counts = {label: count for label, count in summary["proficiency"].items() if count}
    if not counts:
        return None

    palette = {
        "Beginner": "#ECAB68",
        "Elementary": "#76A8CE",
        "Intermediate": "#245B94",
        "Upper-Intermediate": "#328D8B",
        "Advanced": "#814F96",
        "Other": "#8A94A5",
        "Unanswered": "#CDD5E0",
    }
    figure = go.Figure(go.Pie(
        labels=list(counts),
        values=list(counts.values()),
        hole=0.62,
        sort=False,
        marker={"colors": [palette.get(label, "#8A94A5") for label in counts],
                "line": {"color": "#F5F8FC", "width": 2}},
        textinfo="none",
        hovertemplate="%{label}<br>%{value} respondents (%{percent})<extra></extra>",
    ))
    figure.add_annotation(text=f"<b>{sum(counts.values()):,}</b>", showarrow=False,
                          x=0.5, y=0.5, xref="paper", yref="paper", font={"size": 26, "color": NAVY})
    style(figure, 340)
    return figure.update_layout(
        legend={"title": {"text": ""}, "orientation": "h", "y": -0.08,
                "x": 0.5, "xanchor": "center"},
        margin={"l": 10, "r": 10, "t": 10, "b": 65},
        paper_bgcolor="rgba(0,0,0,0)",
    )

def challenge_chart(summary):
    answered = summary["challenge_answered"]
    if answered == 0:
        return None

    ranked = sorted(summary["challenges"].items(), key=lambda item: item[1])
    labels = [label for label, _ in ranked]
    counts = [count for _, count in ranked]
    percentages = [count / answered * 100 for count in counts]

    figure = go.Figure(go.Bar(
        y=labels, x=percentages, orientation="h", marker_color=TEAL,
        customdata=counts, text=[f"{value:.1f}%" for value in percentages],
        textposition="auto",
        hovertemplate="%{y}<br>%{customdata} of " + str(answered)
                      + " respondents (%{x:.1f}%)<extra></extra>",
    ))
    figure.update_xaxes(title="Share of respondents who answered", range=[0, 105],
                        tickvals=[0, 25, 50, 75, 100], ticksuffix="%")
    figure.update_yaxes(automargin=True)
    return style(figure, 350)

def rating_chart(summary, questions):
    valid = {
        key: sum(summary["ratings"][key].values())
        for key in questions
    }
    figure = go.Figure()

    for score, color in zip(["1", "2", "3", "4", "5"], SCALE_COLORS):
        keys = [key for key in questions if valid[key]]
        percentages = [summary["ratings"][key][score] / valid[key] * 100 for key in keys]
        figure.add_bar(
            name=score,
            y=[f"{questions[key]} (n={valid[key]})" for key in keys],
            x=percentages,
            customdata=[summary["ratings"][key][score] for key in keys],
            orientation="h",
            marker_color=color,
            hovertemplate="%{y}<br>%{customdata} responses (%{x:.1f}%)",
        )

    if not any(valid.values()):
        return None

    figure.update_layout(barmode="stack", legend={"orientation": "h", "y": 1.18})
    figure.update_xaxes(title="Share of valid answers", range=[0, 100], ticksuffix="%")
    figure.update_yaxes(autorange="reversed", automargin=True)
    height = 240 if len(questions) == 1 else max(300, 35 * len(questions) + 110)
    return style(figure, height)

def high_rating(counts):
    answered = sum(counts.values())
    high = counts["4"] + counts["5"]
    return high, answered

def comparison_chart(groups, question):
    labels, percentages, details = [], [], []
    for label, summary in groups.items():
        high, answered = high_rating(summary["ratings"][question])
        if answered:
            labels.append(f"{label} (n={answered})")
            percentages.append(high / answered * 100)
            details.append([high, answered])

    if not labels:
        return None

    figure = go.Figure(go.Bar(
        x=percentages, y=labels, orientation="h", marker_color=TEAL,
        customdata=details, text=[f"{value:.1f}%" for value in percentages],
        textposition="auto",
        hovertemplate="%{y}<br>%{customdata[0]}/%{customdata[1]} gave a 4 or 5<extra></extra>",
    ))
    figure.update_xaxes(title="Share of valid answers rated 4 or 5", range=[0, 105],
                        tickvals=[0, 25, 50, 75, 100], ticksuffix="%")
    figure.update_yaxes(autorange="reversed", automargin=True)
    return style(figure, 300)
