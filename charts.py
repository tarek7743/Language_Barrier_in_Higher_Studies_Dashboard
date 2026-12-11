import pandas as pd
import plotly.graph_objects as go

DASHBOARD_BUILD = "9"

NAVY = "#142C43"
MUTED = "#53677E"
BLUE = "#245C9A"
TEAL = "#147C76"
SCORES = [1, 2, 3, 4, 5]
RATING_COLORS = ["#AD4938", "#E5AA85", "#E3E8F0", "#82B8B2", "#206F67"]
DONUT_COLORS = ["#B96944", "#82ACD0", "#2B6599", "#268378", "#735AA3", "#8895A5", "#C7D4E2"]

def styled(fig, height=320, legend=False):
    return fig.update_layout(
        template="plotly_white", height=height, showlegend=legend,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Arial, sans-serif", "color": NAVY, "size": 12},
        margin={"l": 6, "r": 10, "t": 16, "b": 28},
        legend={"orientation": "h", "y": -0.12, "x": .5, "xanchor": "center"},
        hoverlabel={"font_size": 13},
    )

def mention_table(series, labels):
    answered = series.map(lambda values: values != ["Unanswered"])
    count = int(answered.sum())
    totals = series[answered].explode().value_counts().reindex(labels, fill_value=0)
    result = totals.rename("Count").rename_axis("Option").reset_index()
    result["Share"] = result["Count"] / count if count else 0.0
    return result.sort_values(["Count", "Option"], ascending=[False, True]), count

def challenge_bar(table):
    rows = table.sort_values(["Count", "Option"], ascending=[True, False])
    fig = go.Figure(go.Bar(
        x=rows["Share"] * 100, y=rows["Option"], orientation="h", marker_color=BLUE,
        text=[f"{n} · {p:.0%}" for n, p in zip(rows["Count"], rows["Share"])],
        textposition="outside", cliponaxis=False, customdata=rows["Count"],
        hovertemplate="%{y}<br>%{customdata} students · %{x:.1f}%<extra></extra>",
    ))
    fig.update_xaxes(range=[0, 119], tickvals=[0, 25, 50, 75, 100], ticksuffix="%",
                     gridcolor="#E4EBF2", fixedrange=True)
    fig.update_yaxes(automargin=True, fixedrange=True)
    return styled(fig, height=322).update_layout(margin_r=14)

def proficiency_donut(series, ordered):
    counts = series.value_counts().reindex(ordered, fill_value=0)
    colors = dict(zip(ordered, DONUT_COLORS))
    counts = counts[counts.gt(0)]
    fig = go.Figure(go.Pie(
        labels=counts.index, values=counts.values, hole=.67, sort=False, textinfo="none",
        marker={"colors": [colors[label] for label in counts.index],
                "line": {"color": "#FFFFFF", "width": 2}},
        hovertemplate="%{label}<br>%{value} students · %{percent}<extra></extra>",
    ))
    fig.add_annotation(x=.5, y=.5, xref="paper", yref="paper", showarrow=False,
                       text=f"<b>{counts.sum()}</b><br>students", font={"size": 17})
    return styled(fig, height=322, legend=True)

def profile_pie(series, ordered):
    counts = series.value_counts().reindex(ordered, fill_value=0)
    counts = counts[counts.gt(0)]
    if counts.empty:
        return None

    palette = ["#245C87", "#25766E", "#536A9D", "#A56132", "#6E5796", "#546B81", "#5E7287"]
    colors = {label: palette[i % len(palette)] for i, label in enumerate(ordered)}
    shares = counts / counts.sum()
    fig = go.Figure(go.Pie(
        labels=[f"{label} · {count:,}" for label, count in counts.items()],
        values=counts.tolist(),
        customdata=counts.index.tolist(),
        sort=False,
        direction="clockwise",
        rotation=14,
        marker={"colors": [colors[label] for label in counts.index],
                "line": {"color": "#FFFFFF", "width": 2}},
        text=[f"{share:.0%}" if share >= 0.08 else "" for share in shares],
        textinfo="text",
        textposition="inside",
        insidetextorientation="horizontal",
        textfont={"color": "white", "size": 14},
        hovertemplate="<b>%{customdata}</b><br>%{value:,d} students · %{percent:.1%}<extra></extra>",
    ))
    return styled(fig, height=288, legend=True).update_layout(
        margin={"l": 6, "r": 6, "t": 6, "b": 58},
        legend={"orientation": "h", "x": 0.5, "xanchor": "center", "y": -0.05,
                "yanchor": "top", "font": {"size": 11}, "itemsizing": "constant",
                "itemclick": False, "itemdoubleclick": False},
    )


def rating_distribution(frame, questions):
    counts = {q: frame[q].value_counts().reindex(SCORES, fill_value=0) for q in questions}
    eligible = [q for q in questions if counts[q].sum()]
    if not eligible:
        return None
    valid = [int(counts[q].sum()) for q in eligible]
    labels = [f"{q.upper()} · {questions[q]} (n={n})" for q, n in zip(eligible, valid)]
    fig = go.Figure()
    for score, color in zip(SCORES, RATING_COLORS):
        values = [int(counts[q].loc[score]) for q in eligible]
        shares = [count / n * 100 for count, n in zip(values, valid)]
        fig.add_bar(name=str(score), y=labels, x=shares, orientation="h", marker_color=color,
                    text=[f"{p:.0f}%" if p >= 13 else "" for p in shares],
                    textfont={"color": NAVY if score in (2, 3, 4) else "white"},
                    customdata=values,
                    hovertemplate="%{y}<br>%{customdata} responses · %{x:.1f}%")
    fig.update_layout(barmode="stack")
    fig.update_yaxes(autorange="reversed", automargin=True)
    fig.update_xaxes(range=[0, 100], dtick=25, ticksuffix="%", gridcolor="#E4EBF2")
    return styled(fig, height=88 + max(3, len(eligible)) * 33, legend=True)

def challenge_heatmap(frame, group_key, labels, options, min_group_size):
    names, matrix, detail = [], [], []
    for label in options:
        table, n = mention_table(frame.loc[frame[group_key].eq(label), "q6"], labels)
        if n >= min_group_size:
            table = table.set_index("Option").reindex(labels)
            names.append(f"{label} (n={n})")
            matrix.append((table["Share"] * 100).tolist())
            detail.append(table["Count"].tolist())
    if not matrix:
        return None
    notes = [[f"{share:.0f}%" for share in row] for row in matrix]
    fig = go.Figure(go.Heatmap(
        x=labels, y=names, z=matrix, text=notes, texttemplate="%{text}",
        textfont={"color": NAVY}, zmin=0, zmax=100, customdata=detail,
        colorscale=[[0, "#F2F5FB"], [.48, "#ABD0EA"], [1, "#6A9DC8"]],
        colorbar={"ticksuffix": "%", "outlinewidth": 0},
        hovertemplate="%{y}<br>%{x}: %{customdata} students · %{z:.1f}%<extra></extra>",
    ))
    fig.update_yaxes(autorange="reversed", automargin=True)
    fig.update_xaxes(tickangle=-25, automargin=True)
    return styled(fig, height=150 + 36 * len(names))

def theme_lollipop(table):
    rows = table.loc[table["Count"].gt(0)].sort_values(["Count", "Option"], ascending=[True, False])
    if rows.empty:
        return None
    fig = go.Figure()
    for row in rows.itertuples(index=False):
        fig.add_scatter(x=[0, row.Count], y=[row.Option, row.Option], mode="lines",
                        line={"color": "#AECFCB", "width": 3}, hoverinfo="skip")
    fig.add_scatter(
        x=rows["Count"], y=rows["Option"], mode="markers+text", marker={"size": 11, "color": TEAL},
        text=rows["Count"], textposition="middle right", customdata=rows["Share"],
        hovertemplate="%{y}<br>%{x} mentions · %{customdata:.1%}<extra></extra>",
    )
    fig.update_xaxes(rangemode="tozero", range=[0, max(2, rows["Count"].max() * 1.21)],
                     gridcolor="#E4EBF2", title="Students mentioning the theme")
    fig.update_yaxes(automargin=True)
    return styled(fig, height=max(255, len(rows) * 38 + 65))


def proficiency_flow(frame, medium_order, proficiency_order):
    pairs = frame.loc[
        frame["q4"].isin(medium_order) & frame["q5"].isin(proficiency_order),
        ["q4", "q5"],
    ]
    if pairs.empty:
        return None

    counts = pd.crosstab(pairs["q4"], pairs["q5"]).reindex(
        index=medium_order, columns=proficiency_order, fill_value=0
    )
    counts = counts.loc[counts.sum(axis=1).gt(0), counts.sum(axis=0).gt(0)]
    left, right = counts.index.tolist(), counts.columns.tolist()
    row_totals = counts.sum(axis=1)
    node_colors = {
        label: DONUT_COLORS[index % len(DONUT_COLORS)]
        for index, label in enumerate(proficiency_order)
    }
    source, target, values, detail = [], [], [], []
    for i, medium in enumerate(left):
        for j, level in enumerate(right):
            count = int(counts.loc[medium, level])
            if count:
                source.append(i)
                target.append(len(left) + j)
                values.append(count)
                detail.append([medium, level, count / int(row_totals.loc[medium])])

    labels = ([f"{label} · {int(row_totals.loc[label])}" for label in left] +
              [f"{label} · {int(counts[label].sum())}" for label in right])
    fig = go.Figure(go.Sankey(
        arrangement="snap",
        node={"label": labels, "pad": 18, "thickness": 15,
              "color": [BLUE] * len(left) + [node_colors[label] for label in right],
              "hovertemplate": "%{label} students<extra></extra>"},
        link={"source": source, "target": target, "value": values,
              "color": "rgba(36,92,154,0.24)", "customdata": detail,
              "hovertemplate": ("%{customdata[0]} → %{customdata[1]}<br>%{value} students"
                                "<br>%{customdata[2]:.1%} of this medium<extra></extra>")},
    ))
    fig.add_annotation(x=0, y=1.04, xref="paper", yref="paper", xanchor="left",
                       text="Previous medium", showarrow=False, font={"color": MUTED})
    fig.add_annotation(x=1, y=1.04, xref="paper", yref="paper", xanchor="right",
                       text="Self-rated proficiency", showarrow=False, font={"color": MUTED})
    return styled(fig, height=max(280, 45 * max(len(left), len(right)) + 52)).update_layout(
        margin={"l": 8, "r": 8, "t": 32, "b": 10},
        font={"size": 11, "color": NAVY},
    )


def rating_bubbles(frame, x_key, y_key, x_label, y_label):
    valid = frame.loc[frame[x_key].isin(SCORES) & frame[y_key].isin(SCORES), [x_key, y_key]]
    counts = valid.value_counts(sort=False).rename("Students").reset_index()
    if counts.empty:
        return None

    peak = int(counts["Students"].max())
    fig = go.Figure(go.Scatter(
        x=counts[x_key].astype(int).tolist(),
        y=counts[y_key].astype(int).tolist(),
        mode="markers+text",
        marker={"size": counts["Students"].tolist(), "sizemode": "area",
                "sizeref": 2 * peak / 42**2, "sizemin": 9, "color": TEAL,
                "line": {"width": 1, "color": "white"}},
        text=counts["Students"].tolist(),
        textposition="middle center",
        textfont={"color": "white", "size": 11},
        hovertemplate=(f"{x_label}: %{{x}}<br>{y_label}: %{{y}}<br>"
                       "%{text} students<extra></extra>"),
    ))
    axis = {"range": [0.55, 5.45], "tickvals": SCORES, "gridcolor": "#E5EDF4",
            "zeroline": False, "fixedrange": True}
    fig.update_xaxes(title=x_label, **axis)
    fig.update_yaxes(title=y_label, **axis)
    return styled(fig, height=328).update_layout(margin={"l": 12, "r": 12, "t": 14, "b": 17})


def support_dumbbell(frame, group_key, group_order, min_group_size):
    paired = frame.loc[frame["q17"].isin(SCORES) & frame["q18"].isin(SCORES)]
    groups = (
        [(label, paired.loc[paired[group_key].eq(label)]) for label in group_order]
        if group_key else [("All students", paired)]
    )
    rows = [
        (f"{label} (n={len(group)})", len(group),
         int(group["q17"].ge(4).sum()), int(group["q18"].ge(4).sum()))
        for label, group in groups if len(group) >= min_group_size
    ]
    if not rows:
        return None

    line_x, line_y = [], []
    for label, n, support, practice in rows:
        line_x.extend([support / n * 100, practice / n * 100, None])
        line_y.extend([label, label, None])
    fig = go.Figure(go.Scatter(
        x=line_x, y=line_y, mode="lines", line={"color": "#B2C2D1", "width": 3},
        showlegend=False, hoverinfo="skip",
    ))
    for name, color, symbol, index in [
        ("University support · Q17", BLUE, "circle-open", 2),
        ("More practice · Q18", TEAL, "diamond", 3),
    ]:
        fig.add_scatter(
            x=[row[index] / row[1] * 100 for row in rows],
            y=[row[0] for row in rows], mode="markers", name=name,
            customdata=[[row[index], row[1]] for row in rows],
            marker={"size": 13 if index == 2 else 8, "color": color, "symbol": symbol,
                    "line": {"width": 2}},
            hovertemplate=("%{y}<br>%{customdata[0]} of %{customdata[1]} rated 4–5"
                           "<br>%{x:.1f}%<extra>%{fullData.name}</extra>"),
        )
    fig.update_xaxes(title="Rated 4 or 5", range=[-3, 103], tickvals=[0, 25, 50, 75, 100],
                     ticksuffix="%", gridcolor="#E5EDF4", zeroline=False, fixedrange=True)
    fig.update_yaxes(autorange="reversed", automargin=True, fixedrange=True)
    return styled(fig, height=328, legend=True).update_layout(
        margin={"l": 10, "r": 10, "t": 14, "b": 60},
        legend={"orientation": "h", "y": -0.24, "x": 0, "xanchor": "left", "font": {"size": 10}},
    )
