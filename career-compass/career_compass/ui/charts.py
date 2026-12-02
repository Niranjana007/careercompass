"""Plotly figure builders used by the Streamlit pages."""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from ..matching import MatchResult
from .theme import AMBER, BLUE, BLUE_LIGHT, GREEN, NAVY, RED

STATUS_COLORS = {"matched": GREEN, "inferred": "#6AA88A", "partial": AMBER, "missing": RED}
BAND_COLORS = [(75, GREEN), (55, BLUE), (35, AMBER), (0, RED)]
PRIMARY = BLUE
FONT = dict(family="Inter, Segoe UI, sans-serif", size=13)


def _layout(fig: go.Figure, height: int = 320, **kw) -> go.Figure:
    """Apply shared layout defaults; keyword arguments override them."""
    layout = dict(height=height, margin=dict(l=10, r=10, t=40, b=10), font=FONT, title_font_color=NAVY,
                  paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    layout.update(kw)
    fig.update_layout(**layout)
    return fig


def band_color(score: float) -> str:
    for threshold, color in BAND_COLORS:
        if score >= threshold:
            return color
    return BAND_COLORS[-1][1]


def score_gauge(score: float, band: str) -> go.Figure:
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=score, number={"suffix": "/100", "font": {"size": 40, "color": NAVY}},
        title={"text": band, "font": {"size": 16}},
        gauge={
            "axis": {"range": [0, 100], "tickvals": [0, 35, 55, 75, 100]},
            "bar": {"color": band_color(score), "thickness": 0.3},
            "steps": [{"range": [0, 35], "color": "rgba(214,40,57,0.12)"},
                      {"range": [35, 55], "color": "rgba(224,165,38,0.12)"},
                      {"range": [55, 75], "color": "rgba(29,95,168,0.12)"},
                      {"range": [75, 100], "color": "rgba(46,125,91,0.15)"}],
        },
    ))
    return _layout(fig, height=270, margin=dict(l=40, r=45, t=50, b=10))


def component_bars(result: MatchResult) -> go.Figure:
    rows = []
    for c in result.components:
        rows.append({"Component": c.label, "Value": c.value if c.value is not None else 0,
                     "Weight": f"{c.weight:.0%}" if c.value is not None else "n/a",
                     "Contribution": c.contribution, "applicable": c.value is not None})
    df = pd.DataFrame(rows)[::-1]
    fig = go.Figure()
    fig.add_bar(y=df["Component"] + "  (" + df["Weight"] + ")", x=df["Value"], orientation="h",
                marker_color=[PRIMARY if a else "#c9c9c9" for a in df["applicable"]],
                text=[f"{v:.0f}" if a else "n/a" for v, a in zip(df["Value"], df["applicable"])],
                textposition="outside", hovertemplate="%{y}: %{x:.1f}<extra></extra>")
    fig.update_xaxes(range=[0, 110], title="Component value (0-100)")
    return _layout(fig, height=280, title="Score components (weight used)")


def skill_status_bars(result: MatchResult) -> go.Figure:
    df = pd.DataFrame([{"importance": m.importance.title(), "status": m.status} for m in result.skill_matches])
    if df.empty:
        return _layout(go.Figure(), height=200)
    counts = df.groupby(["importance", "status"]).size().reset_index(name="count")
    fig = px.bar(counts, x="count", y="importance", color="status", orientation="h",
                 color_discrete_map=STATUS_COLORS,
                 category_orders={"status": ["matched", "inferred", "partial", "missing"],
                                  "importance": ["Required", "Preferred"]})
    fig.update_layout(legend_title_text="", legend=dict(orientation="h", y=-0.3), xaxis_title="Number of skills",
                      yaxis_title="")
    return _layout(fig, height=230, title="Job-description skills by match status")


def skills_by_category(skill_rows: pd.DataFrame) -> go.Figure:
    """skill_rows: columns category, skill, evidence ('Demonstrated in experience/projects' | 'Listed only')."""
    counts = skill_rows.groupby(["category", "evidence"]).size().reset_index(name="skills")
    order = counts.groupby("category")["skills"].sum().sort_values().index.tolist()
    fig = px.bar(counts, x="skills", y="category", color="evidence", orientation="h",
                 category_orders={"category": order[::-1]},
                 color_discrete_map={"Demonstrated in experience/projects": PRIMARY, "Listed only": BLUE_LIGHT})
    fig.update_layout(legend_title_text="", legend=dict(orientation="h", y=-0.25), yaxis_title="", xaxis_title="Skills")
    return _layout(fig, height=max(260, 34 * len(order) + 90), title="Skills by category")


def comparison_bars(df: pd.DataFrame) -> go.Figure:
    """df: columns Job, Score, Band."""
    df = df.sort_values("Score")
    fig = go.Figure(go.Bar(x=df["Score"], y=df["Job"], orientation="h",
                           marker_color=[band_color(s) for s in df["Score"]],
                           text=[f"{s:.0f}" for s in df["Score"]], textposition="outside",
                           hovertemplate="%{y}: %{x:.1f}<extra></extra>"))
    fig.update_xaxes(range=[0, 108], title="Compatibility score")
    return _layout(fig, height=max(260, 38 * len(df) + 80), title="Compatibility by job description")


def coverage_heatmap(matrix: pd.DataFrame) -> go.Figure:
    """matrix: rows = skills, columns = jobs, values = credit (NaN when not requested)."""
    z = matrix.values
    text = [["" if pd.isna(v) else {1.0: "✓", 0.5: "~", 0.0: "✗"}.get(float(v), f"{v:.1f}") for v in row] for row in z]
    fig = go.Figure(go.Heatmap(
        z=z, x=list(matrix.columns), y=list(matrix.index), text=text, texttemplate="%{text}",
        colorscale=[[0, STATUS_COLORS["missing"]], [0.5, STATUS_COLORS["partial"]], [1, STATUS_COLORS["matched"]]],
        zmin=0, zmax=1, showscale=False, hoverongaps=False,
        hovertemplate="%{y} in %{x}: credit %{z}<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(tickangle=-30)
    return _layout(fig, height=max(320, 22 * len(matrix) + 140), title="Skill coverage (✓ have · ~ related · ✗ missing · blank = not requested)")


def score_history(df: pd.DataFrame) -> go.Figure:
    fig = px.scatter(df, x="created_at", y="score", color="job_title", hover_data=["label", "band"],
                     labels={"created_at": "Saved", "score": "Score", "job_title": "Job"})
    fig.update_traces(marker=dict(size=11))
    fig.update_yaxes(range=[0, 100])
    return _layout(fig, height=300, title="Saved analyses over time", legend=dict(orientation="h", y=-0.3))


def share_bars(df: pd.DataFrame, highlight: set[str] | None = None, title: str = "Share of postings") -> go.Figure:
    df = df.sort_values("share")
    colors = [PRIMARY if (highlight and s in highlight) else BLUE_LIGHT for s in df["skill"]] if highlight is not None \
        else [PRIMARY] * len(df)
    fig = go.Figure(go.Bar(x=df["share"], y=df["skill"], orientation="h", marker_color=colors,
                           text=[f"{v:.0%}" for v in df["share"]], textposition="outside",
                           hovertemplate="%{y}: %{x:.1%}<extra></extra>"))
    fig.update_xaxes(tickformat=".0%", range=[0, min(1.0, df["share"].max() * 1.2 + 0.02)])
    return _layout(fig, height=max(300, 24 * len(df) + 80), title=title)


def trend_lines(df: pd.DataFrame) -> go.Figure:
    fig = px.line(df, x="period", y="share", color="skill", markers=True,
                  labels={"period": "Quarter", "share": "Share of postings", "skill": "Skill"})
    fig.update_yaxes(tickformat=".0%")
    return _layout(fig, height=360, title="Quarterly share of postings mentioning each skill",
                   legend=dict(orientation="h", y=-0.25))


def cooccurrence_heatmap(co: pd.DataFrame) -> go.Figure:
    fig = go.Figure(go.Heatmap(z=co.values, x=list(co.columns), y=list(co.index), colorscale=[[0, "#FFFFFF"], [0.5, BLUE_LIGHT], [1, NAVY]], zmin=0, zmax=1,
                               text=[[f"{v:.0%}" if pd.notna(v) else "" for v in row] for row in co.values],
                               texttemplate="%{text}",
                               hovertemplate="Postings with %{y} that also mention %{x}: %{z:.0%}<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(tickangle=-35)
    return _layout(fig, height=520, title="Skill co-occurrence: P(column | row)")


def silhouette_line(sil: dict, best_k: int) -> go.Figure:
    fig = go.Figure(go.Scatter(x=list(sil), y=list(sil.values()), mode="lines+markers", line_color=PRIMARY))
    fig.add_vline(x=best_k, line_dash="dash", line_color=RED, annotation_text=f"chosen k={best_k}")
    fig.update_xaxes(title="Number of clusters (k)", dtick=1)
    fig.update_yaxes(title="Silhouette score")
    return _layout(fig, height=280, title="Choosing k (higher silhouette = better separated)")
