"""Compile the Final Professional PDF Report with editable MySQL SQL, verified results, charts, and dashboard screenshots."""

import math
import re
import sqlite3
import textwrap
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path("/home/linux/CarryBee_Data_Analyst")
DB_PATH = ROOT / "data" / "carrybee.db"
SQL_PATH = ROOT / "sql" / "01_analysis_mysql.sql"
CHART_DIR = ROOT / "reports" / "charts"
SHOT_DIR = ROOT / "reports" / "screenshots"
OUT_PDF = ROOT / "reports" / "CarryBee_Data_Analyst_Report.pdf"

NAVY = colors.HexColor("#0F172A")
SLATE = colors.HexColor("#334155")
MUTED = colors.HexColor("#64748B")
AMBER = colors.HexColor("#F59E0B")
EMERALD = colors.HexColor("#10B981")
ROW_ALT = colors.HexColor("#F1F5F9")
BORDER = colors.HexColor("#CBD5E1")
CODE_BG = colors.HexColor("#F1F5F9")
SOFT_GREEN = colors.HexColor("#ECFDF5")
SOFT_RED = colors.HexColor("#FEF2F2")
SOFT_AMBER = colors.HexColor("#FFFBEB")


def extract_mysql_blocks() -> dict[str, str]:
    """Extract clean editable MySQL query blocks Q1A, Q1B, Q2..Q7 directly from sql/01_analysis_mysql.sql."""
    text = SQL_PATH.read_text(encoding="utf-8")
    q1a = re.search(r"(-- Part A:.*?LIMIT 20;)", text, re.S)
    q1b = re.search(r"(-- Part B:.*?ORDER BY h\.hub_id;)", text, re.S)
    q2 = re.search(r"(-- Q2\. Hub Utilisation.*?ORDER BY h\.hub_id;)", text, re.S)
    q3 = re.search(r"(-- Q3\. Hold Reasons.*?ORDER BY h\.hub_id;)", text, re.S)
    q4 = re.search(r"(-- Q4\. What Happens.*?ORDER BY h\.hub_id;)", text, re.S)
    q5 = re.search(r"(-- Q5\. High-Return Agents.*?ORDER BY return_ratio_pct DESC;)", text, re.S)
    q6 = re.search(r"(-- Q6\. Cost per Delivered Order.*?ORDER BY awc\.week_label, h\.hub_id;)", text, re.S)
    q7 = re.search(r"(-- Q7\. Agents Needed.*?ORDER BY vf\.hub_id, vf\.week_start;)", text, re.S)
    sections = {}
    for k, m in [("Q1A", q1a), ("Q1B", q1b), ("Q2", q2), ("Q3", q3), ("Q4", q4), ("Q5", q5), ("Q6", q6), ("Q7", q7)]:
        assert m is not None, f"Could not extract {k} from {SQL_PATH}"
        sections[k] = m.group(1).strip()
    return sections


def wrap_sql(sql_text: str, max_len: int = 104) -> str:
    """Soft-wrap long SQL lines cleanly while keeping indentation readable and copyable."""
    out = []
    for line in sql_text.splitlines():
        if len(line) <= max_len:
            out.append(line)
        else:
            indent = len(line) - len(line.lstrip(" "))
            sub_indent = " " * (indent + 4)
            wrapped = textwrap.wrap(
                line.strip(),
                width=max_len - indent,
                break_long_words=False,
                break_on_hyphens=False,
            )
            out.append(" " * indent + wrapped[0])
            for w in wrapped[1:]:
                out.append(sub_indent + w)
    return "\n".join(out)


def escape_xml(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def make_table(
    data: list[list[str]],
    col_widths=None,
    font_size: float = 7.6,
    highlight_rows=None,
    align_right_cols=None,
    wrap_text: bool = True,
):
    highlight_rows = highlight_rows or {}
    align_right_cols = align_right_cols or set()

    hdr_style = ParagraphStyle("TblHdr", fontName="Helvetica-Bold", fontSize=font_size, leading=font_size + 2, textColor=colors.white)
    cell_style = ParagraphStyle("TblCell", fontName="Helvetica", fontSize=font_size, leading=font_size + 2.2, textColor=NAVY)
    cell_right_style = ParagraphStyle("TblCellR", parent=cell_style, alignment=2)

    formatted = []
    for r_i, row in enumerate(data):
        new_row = []
        for c_i, val in enumerate(row):
            s = str(val)
            if r_i == 0:
                new_row.append(Paragraph(escape_xml(s), hdr_style) if wrap_text else s)
            else:
                if wrap_text and (len(s) > 12 or " " in s):
                    st = cell_right_style if c_i in align_right_cols else cell_style
                    new_row.append(Paragraph(escape_xml(s), st))
                else:
                    new_row.append(s)
        formatted.append(new_row)

    t = Table(formatted, colWidths=col_widths, repeatRows=1)
    cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("LEADING", (0, 0), (-1, -1), font_size + 2.2),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
    ]
    for r_i in range(1, len(formatted)):
        bg = highlight_rows.get(r_i, colors.white if r_i % 2 == 1 else ROW_ALT)
        cmds.append(("BACKGROUND", (0, r_i), (-1, r_i), bg))
    for c_i in align_right_cols:
        cmds.append(("ALIGN", (c_i, 1), (c_i, -1), "RIGHT"))
    t.setStyle(TableStyle(cmds))
    return t


def sql_box(sql_text: str, code_style: ParagraphStyle):
    wrapped_sql = wrap_sql(sql_text, max_len=104)
    t = Table([[Preformatted(wrapped_sql, code_style)]], colWidths=[7.1 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CODE_BG),
        ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
        ("LINEBEFORE", (0, 0), (0, -1), 3, AMBER),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return t


def callout_box(title: str, body_html: str, styles, bg=SOFT_GREEN, border_col=EMERALD):
    p = Paragraph(f"<b>{title}</b><br/>{body_html}", styles["Body"])
    t = Table([[p]], colWidths=[7.1 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("BOX", (0, 0), (-1, -1), 0.5, border_col),
        ("LINEBEFORE", (0, 0), (0, -1), 3.5, border_col),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return t


def header_footer(canvas, doc):
    canvas.saveState()
    if doc.page > 1:
        canvas.setStrokeColor(BORDER)
        canvas.setLineWidth(0.5)
        canvas.line(0.60 * inch, A4[1] - 0.50 * inch, A4[0] - 0.60 * inch, A4[1] - 0.50 * inch)
        canvas.setFont("Helvetica-Bold", 8)
        canvas.setFillColor(MUTED)
        canvas.drawString(0.60 * inch, A4[1] - 0.42 * inch, "CarryBee Express Ltd (Delivery - On The Go)  |  Data Analyst Technical Assessment")
        canvas.drawRightString(A4[0] - 0.60 * inch, A4[1] - 0.42 * inch, "Operational & Strategic Report")
        canvas.line(0.60 * inch, 0.50 * inch, A4[0] - 0.60 * inch, 0.50 * inch)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(0.60 * inch, 0.36 * inch, "Prepared with MySQL 8.0, SQLite, Python, Plotly & Streamlit")
        canvas.drawRightString(A4[0] - 0.60 * inch, 0.36 * inch, f"Page {doc.page}")
    canvas.restoreState()


def main() -> None:
    OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    sql_blocks = extract_mysql_blocks()

    base_styles = getSampleStyleSheet()
    styles = {
        "H1": ParagraphStyle("H1", parent=base_styles["Heading1"], fontName="Helvetica-Bold", fontSize=14.5, leading=18, textColor=NAVY, spaceBefore=8, spaceAfter=5),
        "H2": ParagraphStyle("H2", parent=base_styles["Heading2"], fontName="Helvetica-Bold", fontSize=11, leading=14.5, textColor=NAVY, spaceBefore=8, spaceAfter=4),
        "Body": ParagraphStyle("Body", parent=base_styles["Normal"], fontName="Helvetica", fontSize=9.0, leading=12.6, textColor=SLATE, spaceAfter=4),
        "Small": ParagraphStyle("Small", parent=base_styles["Normal"], fontName="Helvetica", fontSize=8.0, leading=10.8, textColor=MUTED, spaceAfter=3),
        "Code": ParagraphStyle("Code", parent=base_styles["Code"], fontName="Courier", fontSize=6.1, leading=7.9, textColor=NAVY),
        "CoverTitle": ParagraphStyle("CoverTitle", fontName="Helvetica-Bold", fontSize=25, leading=31, textColor=NAVY, spaceAfter=10),
        "CoverSub": ParagraphStyle("CoverSub", fontName="Helvetica", fontSize=12.5, leading=17, textColor=SLATE, spaceAfter=18),
    }

    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=A4,
        leftMargin=0.58 * inch,
        rightMargin=0.58 * inch,
        topMargin=0.66 * inch,
        bottomMargin=0.64 * inch,
        title="CarryBee Express Ltd - Data Analyst Technical Assessment",
    )

    story = []

    # ==================================================================
    # 1. COVER PAGE
    # ==================================================================
    bar = Table([[""]], colWidths=[7.1 * inch], rowHeights=[0.18 * inch])
    bar.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), NAVY), ("LINEBELOW", (0, 0), (-1, -1), 4, AMBER)]))
    story.append(bar)
    story.append(Spacer(1, 0.55 * inch))
    story.append(Paragraph("CARRYBEE EXPRESS LTD", ParagraphStyle("Tag", fontName="Helvetica-Bold", fontSize=11, textColor=AMBER, spaceAfter=6)))
    story.append(Paragraph("Data Analyst Technical Assessment", styles["CoverTitle"]))
    story.append(Paragraph("Delivery - On The Go: Operational Analytics, MySQL Assessment, Workforce Planning & BDT 70,000 Budget Optimization", styles["CoverSub"]))
    story.append(Spacer(1, 0.25 * inch))

    story.append(make_table([
        ["Assessment Component", "Deliverable Summary", "Weight"],
        ["Task 1: SQL Assessment", "MySQL 8.0 queries (editable text) + verified outputs for Q1–Q7", "15%"],
        ["Task 2: Strategic Analysis", "Hub-by-hub hiring decision (Q8), BDT 70k budget & ROI (Q9), 7-Risk Register (Q10)", "50%"],
        ["Task 3: Dashboard Development", "Interactive Streamlit + Plotly & standalone public HTML dashboard (9 KPIs, 8 charts)", "25%"],
        ["Task 4: Presentation Slides", "8-slide executive presentation deck (CarryBee_Executive_Presentation.pptx)", "10%"],
    ], col_widths=[1.75 * inch, 4.65 * inch, 0.70 * inch], font_size=8.5, align_right_cols={2}))
    story.append(Spacer(1, 0.35 * inch))

    story.append(callout_box(
        "Executive Headline Decision",
        "Reject the 8-agent hiring request (BDT 175,200 — 2.5x budget). Approve the <b>BDT 62,800 Optimal Plan</b>: "
        "transfer <b>2 agents H02 &rarr; H01</b> (BDT 4,000), hire <b>2 Fixed agents at H04</b> (BDT 43,800 incl. Mo-1 salary), "
        "launch the <b>Hold Reduction Programme at H03</b> (BDT 15,000, &lt;1-month payback), coach 4 high-return agents at H05 (BDT 0), "
        "and retain <b>BDT 7,200</b> in contingency reserve.",
        styles,
    ))
    story.append(Spacer(1, 0.35 * inch))
    story.append(Paragraph(
        "<b>Analysis Period:</b> 13–26 October 2026 (Week 1: Oct 13–19; Week 2: Oct 20–26) &nbsp;|&nbsp; "
        "<b>Forecast Horizon:</b> 27 October – 23 November 2026 (4 Weeks)<br/>"
        "<b>Primary SQL Dialect:</b> MySQL 8.0+ (cross-verified 100% against SQLite &amp; Python)<br/>"
        "<b>Public Dashboard URL:</b> https://neyamulhasan.github.io/CarryBee_Data_Analyst/",
        styles["Small"],
    ))
    story.append(PageBreak())

    # ==================================================================
    # 2. EXECUTIVE SUMMARY
    # ==================================================================
    story.append(Paragraph("1. Executive Summary", styles["H1"]))
    story.append(Paragraph(
        "Delivery - On The Go operates six delivery hubs across three clusters in Metro City (64 agents in Week 1; 62 active agents in Week 2 after A1011 in H01 and A1064 in H06 departed at the end of Week 1). Between Week 1 and Week 2, order volume grew <b>+16.3%</b> (10,534 to 12,255 orders) and delivery attempts rose <b>+19.0%</b> (11,689 to 13,906), creating severe workload imbalance rather than a uniform network-wide shortage.",
        styles["Body"],
    ))
    story.append(make_table([
        ["Metric (Oct 13–26)", "Value", "Strategic Implication"],
        ["Total Orders / Attempts / Delivered", "22,789 / 25,595 / 21,078", "82.35% attempt success; 1.123 attempts/order overall"],
        ["Overloaded Hubs in Week 2 (>85%)", "H04 (95.87%), H03 (90.80%), H01 (88.64%)", "H04 & H01 need capacity relief; H03 overload is self-inflicted by holds"],
        ["Surplus Donor Hubs in Week 2 (<75%)", "H02 Lakeview (56.17%), H05 Brookside (71.49%)", "H02 can legally transfer 2 agents to H01 within Cluster A for BDT 4,000"],
        ["H03 Riverside Hold Bottleneck", "874 W2 holds (64.42% agent-side)", "52.1% of all W2 holds; inflates ratio to 1.3509 attempts/order & BDT 45.67/deliv"],
        ["H05 Brookside Return Outlier", "3 tenured + 1 new agent >17% return ratio", "4 agents drive 72.9% (333/457) of H05 returns; remaining 7 average 4.57%"],
        ["Recommended Month-1 Spend", "BDT 62,800 (of BDT 70,000 cap)", "Eliminates all peak capacity gaps; saves BDT 7,200 reserve; <1-mo H03 payback"],
    ], col_widths=[1.95 * inch, 2.05 * inch, 3.10 * inch], font_size=7.9))
    story.append(Spacer(1, 0.14 * inch))
    story.append(Image(str(CHART_DIR / "01_daily_trend.png"), width=6.9 * inch, height=3.05 * inch))

    # ==================================================================
    # 3. DATASET OVERVIEW & DATA DICTIONARY
    # ==================================================================
    story.append(PageBreak())
    story.append(Paragraph("2. Dataset Overview & Data Dictionary", styles["H1"]))
    story.append(Paragraph(
        "All eight CSV tables (sourced from the six assessment files, including the three tabs of <i>cost_sheet.xlsx</i>) were inspected for completeness, formatting, and referential integrity. Zero missing required fields, zero orphan foreign keys, and zero mismatches between <i>orders.final_status</i> and <i>order_logs</i> were found.",
        styles["Body"],
    ))
    story.append(make_table([
        ["Table", "Rows", "Primary Key", "Key Columns & Observed Profile"],
        ["hubs", "6", "hub_id", "hub_name, cluster (Cluster A: H01/H02; B: H03/H04; C: H05/H06)"],
        ["agents", "64", "agent_id", "hub_id (FK), salary_type (Fixed/Variable), joining_date (2024-01-05 to 2026-10-06), active_status (62 Active, 2 Inactive)"],
        ["orders", "22,789", "order_id", "hub_id (FK), created_at (Oct 13–26), final_status (21,078 Delivered, 1,475 Returned, 236 Hold), cod_amount (150–3,450), delivery_charge (60/70/80)"],
        ["order_logs", "51,190", "log_id", "order_id (FK), agent_id (FK), status (25,595 Assigned paired 1:1 with outcomes), hold_reason (3,042 non-null on Hold), event_time, attempt_no (1–3)"],
        ["agent_salary", "2", "salary_type", "Fixed: BDT 16,900/mo (650/day worked); Variable: BDT 300/day worked + BDT 14/delivery"],
        ["costs", "5", "what", "Hold: BDT 30; Return: BDT 55; New hire: BDT 5,000; Hub move: BDT 2,000; Hold programme: BDT 15,000/hub"],
        ["rules", "8", "rule", "40 std attempts/day; 85% target; 26 workdays/mo; 60% Wk-1 new-hire speed; 50% hold reduction in 14d; same-cluster & <75% move rules"],
        ["volume_forecast", "24", "(hub_id, week_start)", "Expected weekly orders per hub for 4 weeks (2026-10-27 to 2026-11-23)"],
    ], col_widths=[1.0 * inch, 0.55 * inch, 1.15 * inch, 4.40 * inch], font_size=7.6, align_right_cols={1}))

    # ==================================================================
    # 4. DATABASE SCHEMA & RELATIONSHIPS
    # ==================================================================
    story.append(Spacer(1, 0.1 * inch))
    story.append(Paragraph("3. Database Schema & Relationships (MySQL 8.0+)", styles["H1"]))
    story.append(Paragraph(
        "The relational model uses <b>hubs</b> as the core location dimension linking <b>agents</b>, <b>orders</b>, and <b>volume_forecast</b>, while <b>order_logs</b> captures attempt-level events linking orders and agents. Empty <i>hold_reason</i> strings are normalized to SQL <i>NULL</i> on non-Hold events. Every <i>Assigned</i> event pairs 1-to-1 with an outcome on the exact same date and <i>attempt_no</i>, so aggregating by <i>(order_id, attempt_no)</i> or conditional sums prevents double-counting.",
        styles["Body"],
    ))
    story.append(sql_box(
        "hubs (hub_id PK)\n"
        "  |--< agents (agent_id PK, hub_id FK, salary_type -> agent_salary)\n"
        "  |--< orders (order_id PK, hub_id FK)\n"
        "  |--< volume_forecast (hub_id FK, week_start PK)\n"
        "  +--< order_logs (log_id PK, order_id FK, agent_id FK, attempt_no IN 1..3)\n"
        "Reference policy tables: agent_salary, costs, rules",
        styles["Code"],
    ))

    # ==================================================================
    # 5. TASK 1: SQL ASSESSMENT (Q1 - Q7)
    # ==================================================================
    story.append(PageBreak())
    story.append(Paragraph("4. Task 1: SQL Assessment (MySQL 8.0 Queries & Verified Results)", styles["H1"]))
    story.append(Paragraph(
        "All queries below are written in standard MySQL 8.0 syntax as selectable, editable text and verified 100% against SQLite and pure Python CSV aggregations (0 discrepancies).",
        styles["Small"],
    ))

    # --- Q1 ---
    story.append(Paragraph("Q1. Daily Agent Productivity", styles["H2"]))
    story.append(Paragraph("<b>Methodology:</b> Group <i>order_logs</i> by <i>DATE(event_time)</i> and <i>agent_id</i> using conditional sums so each attempt's two log rows are counted once per metric. Hub average deliveries per agent-day averages across worked agent-days.", styles["Body"]))
    story.append(sql_box(sql_blocks["Q1A"], styles["Code"]))
    story.append(Spacer(1, 0.06 * inch))
    q1a_rows = conn.execute("""
        SELECT DATE(l.event_time) AS d, a.hub_id, h.hub_name, l.agent_id, a.agent_name, a.salary_type,
               SUM(CASE WHEN l.status='Assigned' THEN 1 ELSE 0 END),
               SUM(CASE WHEN l.status='Delivered' THEN 1 ELSE 0 END),
               SUM(CASE WHEN l.status='Hold' THEN 1 ELSE 0 END),
               SUM(CASE WHEN l.status='Returned' THEN 1 ELSE 0 END)
        FROM order_logs l JOIN agents a ON l.agent_id=a.agent_id JOIN hubs h ON a.hub_id=h.hub_id
        GROUP BY DATE(l.event_time), a.hub_id, h.hub_name, l.agent_id, a.agent_name, a.salary_type
        ORDER BY d, a.hub_id, l.agent_id LIMIT 20
    """).fetchall()
    q1a_tbl = [["Work Date", "Hub", "Agent ID", "Agent Name", "Salary", "Assigned", "Delivered", "Hold", "Returned"]]
    for r in q1a_rows:
        q1a_tbl.append([r[0], f"{r[1]} {r[2]}", r[3], r[4], r[5], str(r[6]), str(r[7]), str(r[8]), str(r[9])])
    story.append(make_table(q1a_tbl, col_widths=[0.8*inch, 1.0*inch, 0.65*inch, 1.35*inch, 0.65*inch, 0.65*inch, 0.70*inch, 0.60*inch, 0.70*inch], font_size=7.3, align_right_cols={5,6,7,8}))

    story.append(Spacer(1, 0.08 * inch))
    story.append(sql_box(sql_blocks["Q1B"], styles["Code"]))
    story.append(Spacer(1, 0.06 * inch))
    q1b_rows = conn.execute("""
        WITH d AS (
            SELECT DATE(l.event_time) AS wd, a.hub_id, l.agent_id,
                   SUM(CASE WHEN l.status='Assigned' THEN 1 ELSE 0 END) AS ass,
                   SUM(CASE WHEN l.status='Delivered' THEN 1 ELSE 0 END) AS del,
                   SUM(CASE WHEN l.status='Hold' THEN 1 ELSE 0 END) AS hld,
                   SUM(CASE WHEN l.status='Returned' THEN 1 ELSE 0 END) AS ret
            FROM order_logs l JOIN agents a ON l.agent_id=a.agent_id GROUP BY wd, a.hub_id, l.agent_id
        )
        SELECT h.hub_id, h.hub_name, h.cluster, COUNT(*), SUM(ass), SUM(del), SUM(hld), SUM(ret),
               ROUND(AVG(del),2), ROUND(AVG(ass),2)
        FROM d JOIN hubs h ON d.hub_id=h.hub_id GROUP BY h.hub_id ORDER BY h.hub_id
    """).fetchall()
    q1b_tbl = [["Hub", "Cluster", "Worked Days", "Assigned", "Delivered", "Hold", "Returned", "Avg Deliv/Day", "Avg Att/Day"]]
    for r in q1b_rows:
        q1b_tbl.append([f"{r[0]} {r[1]}", r[2], str(r[3]), f"{r[4]:,}", f"{r[5]:,}", f"{r[6]:,}", str(r[7]), f"{r[8]:.2f}", f"{r[9]:.2f}"])
    story.append(make_table(q1b_tbl, col_widths=[1.1*inch, 0.8*inch, 0.8*inch, 0.72*inch, 0.72*inch, 0.60*inch, 0.68*inch, 0.84*inch, 0.84*inch], font_size=7.4, align_right_cols={2,3,4,5,6,7,8}))

    # --- Q2 ---
    story.append(PageBreak())
    story.append(Paragraph("Q2. Hub Utilisation in Week 1 and Week 2", styles["H2"]))
    story.append(Paragraph("<b>Utilisation Definition:</b> Utilisation (%) = Weekly Assigned Attempts / (Available Roster Agents x 7 days x 40 standard attempts/day) x 100. Week 1 includes all 64 agents (A1011 and A1064 worked Week 1); Week 2 includes 62 Active agents. Planning target = 85%.", styles["Body"]))
    story.append(sql_box(sql_blocks["Q2"], styles["Code"]))
    story.append(Spacer(1, 0.06 * inch))
    q2_rows = conn.execute("""
        WITH hh AS (SELECT hub_id, COUNT(*) AS w1, SUM(CASE WHEN active_status='Active' THEN 1 ELSE 0 END) AS w2 FROM agents GROUP BY hub_id),
        ha AS (
            SELECT a.hub_id,
                   SUM(CASE WHEN DATE(l.event_time)<='2026-10-19' AND l.status='Assigned' THEN 1 ELSE 0 END) AS w1a,
                   SUM(CASE WHEN DATE(l.event_time)>='2026-10-20' AND l.status='Assigned' THEN 1 ELSE 0 END) AS w2a
            FROM order_logs l JOIN agents a ON l.agent_id=a.agent_id GROUP BY a.hub_id
        )
        SELECT h.hub_id, h.hub_name, h.cluster, hh.w1, ha.w1a, ROUND(ha.w1a*100.0/(hh.w1*280),2),
               hh.w2, ha.w2a, ROUND(ha.w2a*100.0/(hh.w2*280),2),
               ROUND(ha.w2a*100.0/(hh.w2*280) - ha.w1a*100.0/(hh.w1*280),2),
               CASE WHEN ha.w2a*1.0/(hh.w2*280) > 0.85 THEN 'Above Target (>85%)' ELSE 'Within Target (<=85%)' END
        FROM hubs h JOIN hh ON h.hub_id=hh.hub_id JOIN ha ON h.hub_id=ha.hub_id ORDER BY h.hub_id
    """).fetchall()
    q2_tbl = [["Hub", "Cluster", "W1 Ag", "W1 Att", "W1 Util%", "W2 Ag", "W2 Att", "W2 Util%", "Chg (pp)", "W2 Flag"]]
    q2_hi = {}
    for idx, r in enumerate(q2_rows, 1):
        q2_tbl.append([f"{r[0]} {r[1]}", r[2], str(r[3]), f"{r[4]:,}", f"{r[5]:.2f}%", str(r[6]), f"{r[7]:,}", f"{r[8]:.2f}%", f"{r[9]:+.2f}", r[10]])
        if r[8] > 85:
            q2_hi[idx] = SOFT_RED
        elif r[8] < 75:
            q2_hi[idx] = SOFT_GREEN
    story.append(make_table(q2_tbl, col_widths=[1.05*inch, 0.70*inch, 0.48*inch, 0.58*inch, 0.65*inch, 0.48*inch, 0.58*inch, 0.65*inch, 0.62*inch, 1.31*inch], font_size=7.3, highlight_rows=q2_hi, align_right_cols={2,3,4,5,6,7,8}))
    story.append(Spacer(1, 0.08 * inch))
    story.append(Image(str(CHART_DIR / "02_w1_w2_utilisation.png"), width=6.5 * inch, height=2.90 * inch))

    # --- Q3 ---
    story.append(PageBreak())
    story.append(Paragraph("Q3. Week 2 Hold Reasons (20–26 October 2026)", styles["H2"]))
    story.append(sql_box(sql_blocks["Q3"], styles["Code"]))
    story.append(Spacer(1, 0.06 * inch))
    q3_rows = conn.execute("""
        WITH w2h AS (
            SELECT a.hub_id, l.hold_reason,
                   CASE WHEN l.hold_reason IN ('Late Dispatch','Not Attempted','Agent Time Shortage') THEN 1 ELSE 0 END AS ag
            FROM order_logs l JOIN agents a ON l.agent_id=a.agent_id
            WHERE l.status='Hold' AND DATE(l.event_time) BETWEEN '2026-10-20' AND '2026-10-26'
        ),
        tot AS (SELECT hub_id, COUNT(*) AS th, SUM(ag) AS agh, COUNT(*)-SUM(ag) AS ch, ROUND(SUM(ag)*100.0/COUNT(*),2) AS pct FROM w2h GROUP BY hub_id),
        rk AS (SELECT hub_id, hold_reason, COUNT(*) AS c, ROW_NUMBER() OVER (PARTITION BY hub_id ORDER BY COUNT(*) DESC, hold_reason) AS rn FROM w2h GROUP BY hub_id, hold_reason)
        SELECT h.hub_id, h.hub_name, t.th, t.agh, t.ch, t.pct,
               MAX(CASE WHEN r.rn=1 THEN r.hold_reason||' ('||r.c||', '||ROUND(r.c*100.0/t.th,1)||'%)' END),
               MAX(CASE WHEN r.rn=2 THEN r.hold_reason||' ('||r.c||', '||ROUND(r.c*100.0/t.th,1)||'%)' END)
        FROM hubs h JOIN tot t ON h.hub_id=t.hub_id JOIN rk r ON h.hub_id=r.hub_id AND r.rn<=2
        GROUP BY h.hub_id ORDER BY h.hub_id
    """).fetchall()
    q3_tbl = [["Hub", "Total Holds", "Agent-Side", "Cust-Side", "Agent %", "Top 1 Hold Reason", "Top 2 Hold Reason"]]
    for r in q3_rows:
        q3_tbl.append([f"{r[0]} {r[1]}", str(r[2]), str(r[3]), str(r[4]), f"{r[5]:.2f}%", r[6], r[7]])
    story.append(make_table(q3_tbl, col_widths=[1.05*inch, 0.65*inch, 0.68*inch, 0.65*inch, 0.62*inch, 1.75*inch, 1.70*inch], font_size=7.3, highlight_rows={3: SOFT_RED}, align_right_cols={1,2,3,4}))

    # --- Q4 ---
    story.append(PageBreak())
    story.append(Paragraph("Q4. Final Outcome of Orders Held at Least Once", styles["H2"]))
    story.append(sql_box(sql_blocks["Q4"], styles["Code"]))
    story.append(Spacer(1, 0.06 * inch))
    q4_rows = conn.execute("""
        WITH ho AS (SELECT DISTINCT order_id FROM order_logs WHERE status='Hold')
        SELECT h.hub_id, h.hub_name, COUNT(*),
               SUM(CASE WHEN o.final_status='Delivered' THEN 1 ELSE 0 END),
               ROUND(SUM(CASE WHEN o.final_status='Delivered' THEN 1 ELSE 0 END)*100.0/COUNT(*),2),
               SUM(CASE WHEN o.final_status='Returned' THEN 1 ELSE 0 END),
               ROUND(SUM(CASE WHEN o.final_status='Returned' THEN 1 ELSE 0 END)*100.0/COUNT(*),2),
               SUM(CASE WHEN o.final_status='Hold' THEN 1 ELSE 0 END),
               ROUND(SUM(CASE WHEN o.final_status='Hold' THEN 1 ELSE 0 END)*100.0/COUNT(*),2)
        FROM ho JOIN orders o ON ho.order_id=o.order_id JOIN hubs h ON o.hub_id=h.hub_id GROUP BY h.hub_id ORDER BY h.hub_id
    """).fetchall()
    q4_tbl = [["Hub", "Held Orders", "Delivered", "% Delivered", "Returned", "% Returned", "Still Hold", "% Still Hold"]]
    for r in q4_rows:
        q4_tbl.append([f"{r[0]} {r[1]}", f"{r[2]:,}", str(r[3]), f"{r[4]:.2f}%", str(r[5]), f"{r[6]:.2f}%", str(r[7]), f"{r[8]:.2f}%"])
    story.append(make_table(q4_tbl, col_widths=[1.25*inch, 0.85*inch, 0.80*inch, 0.85*inch, 0.80*inch, 0.85*inch, 0.80*inch, 0.90*inch], font_size=7.4, highlight_rows={3: SOFT_RED, 5: SOFT_AMBER}, align_right_cols={1,2,3,4,5,6,7}))

    # --- Q5 ---
    story.append(Spacer(1, 0.14 * inch))
    story.append(Paragraph("Q5. High-Return Agents (Tenure > 30 Days on 26 Oct 2026 & Return Ratio > 15%)", styles["H2"]))
    story.append(Paragraph("<b>Return Ratio Formula:</b> Return Ratio (%) = Returned Attempts / Total Assigned Attempts x 100. Note: A1050 (Orel Pelham, H05, 22.75% return ratio) has 20 days of tenure so is excluded by the >30-day rule and flagged separately for coaching.", styles["Body"]))
    story.append(sql_box(sql_blocks["Q5"], styles["Code"]))
    story.append(Spacer(1, 0.06 * inch))
    q5_rows = conn.execute("""
        SELECT a.agent_id, a.agent_name, a.hub_id, h.hub_name, a.salary_type, a.joining_date,
               CAST(JULIANDAY('2026-10-26')-JULIANDAY(a.joining_date) AS INTEGER) AS ten,
               SUM(CASE WHEN l.status='Assigned' THEN 1 ELSE 0 END) AS ass,
               SUM(CASE WHEN l.status='Delivered' THEN 1 ELSE 0 END) AS del,
               SUM(CASE WHEN l.status='Hold' THEN 1 ELSE 0 END) AS hld,
               SUM(CASE WHEN l.status='Returned' THEN 1 ELSE 0 END) AS ret,
               ROUND(SUM(CASE WHEN l.status='Returned' THEN 1 ELSE 0 END)*100.0/SUM(CASE WHEN l.status='Assigned' THEN 1 ELSE 0 END),2) AS rpct
        FROM agents a JOIN hubs h ON a.hub_id=h.hub_id JOIN order_logs l ON a.agent_id=l.agent_id
        WHERE CAST(JULIANDAY('2026-10-26')-JULIANDAY(a.joining_date) AS INTEGER) > 30
        GROUP BY a.agent_id HAVING rpct > 15 ORDER BY rpct DESC
    """).fetchall()
    q5_tbl = [["Agent ID", "Name", "Hub", "Salary", "Joined", "Tenure", "Assigned", "Delivered", "Hold", "Returned", "Return %"]]
    for r in q5_rows:
        q5_tbl.append([r[0], r[1], f"{r[2]} {r[3]}", r[4], r[5], f"{r[6]}d", str(r[7]), str(r[8]), str(r[9]), str(r[10]), f"{r[11]:.2f}%"])
    story.append(make_table(q5_tbl, col_widths=[0.60*inch, 0.95*inch, 0.90*inch, 0.58*inch, 0.75*inch, 0.48*inch, 0.58*inch, 0.60*inch, 0.45*inch, 0.63*inch, 0.58*inch], font_size=7.3, highlight_rows={1: SOFT_RED, 2: SOFT_RED, 3: SOFT_RED}, align_right_cols={5,6,7,8,9,10}))

    # --- Q6 ---
    story.append(PageBreak())
    story.append(Paragraph("Q6. Cost per Delivered Order (Week 1 vs Week 2)", styles["H2"]))
    story.append(Paragraph("<b>Cost Allocation Methodology:</b> Sliced by <i>order_logs.event_time</i> activity week. Fixed labor = BDT 650/worked day (16,900/26); Variable labor = BDT 300/worked day + BDT 14/delivered order; plus BDT 30/hold and BDT 55/return.", styles["Body"]))
    story.append(sql_box(sql_blocks["Q6"], styles["Code"]))
    story.append(Spacer(1, 0.08 * inch))
    q6_rows = conn.execute("""
        WITH aw AS (
            SELECT a.hub_id, CASE WHEN DATE(l.event_time)<='2026-10-19' THEN 'Week 1 (Oct 13-19)' ELSE 'Week 2 (Oct 20-26)' END AS wk,
                   a.agent_id, a.salary_type, COUNT(DISTINCT DATE(l.event_time)) AS dw,
                   SUM(CASE WHEN l.status='Delivered' THEN 1 ELSE 0 END) AS del,
                   SUM(CASE WHEN l.status='Hold' THEN 1 ELSE 0 END) AS hld,
                   SUM(CASE WHEN l.status='Returned' THEN 1 ELSE 0 END) AS ret
            FROM order_logs l JOIN agents a ON l.agent_id=a.agent_id GROUP BY a.hub_id, wk, a.agent_id, a.salary_type
        ),
        ac AS (
            SELECT hub_id, wk, del,
                   CASE WHEN salary_type='Fixed' THEN dw*650.0 ELSE dw*300.0 + del*14.0 END AS lc,
                   hld*30.0 AS hc, ret*55.0 AS rc
            FROM aw
        )
        SELECT h.hub_id, h.hub_name, ac.wk, SUM(del), ROUND(SUM(lc),0), ROUND(SUM(hc),0), ROUND(SUM(rc),0),
               ROUND(SUM(lc+hc+rc),0), ROUND(SUM(lc+hc+rc)/SUM(del),2)
        FROM ac JOIN hubs h ON ac.hub_id=h.hub_id GROUP BY h.hub_id, ac.wk ORDER BY ac.wk, h.hub_id
    """).fetchall()
    q6_tbl = [["Hub", "Week", "Delivered", "Labor (BDT)", "Hold (BDT)", "Return (BDT)", "Total Cost", "Cost / Delivery"]]
    for r in q6_rows:
        q6_tbl.append([f"{r[0]} {r[1]}", r[2], f"{r[3]:,}", f"{r[4]:,.0f}", f"{r[5]:,.0f}", f"{r[6]:,.0f}", f"{r[7]:,.0f}", f"BDT {r[8]:.2f}"])
    story.append(make_table(q6_tbl, col_widths=[1.05*inch, 1.25*inch, 0.72*inch, 0.80*inch, 0.75*inch, 0.82*inch, 0.82*inch, 0.89*inch], font_size=7.4, highlight_rows={3: SOFT_RED, 9: SOFT_RED}, align_right_cols={2,3,4,5,6,7}))

    # --- Q7 ---
    story.append(PageBreak())
    story.append(Paragraph("Q7. Agents Needed for the Four-Week Forecast (27 Oct – 23 Nov 2026)", styles["H2"]))
    story.append(Paragraph("<b>Methodology:</b> Available agents = 62 Active agents (A1011 &amp; A1064 left at end of W1). Target weekly capacity = 40 x 0.85 x 7 = 238 attempts/agent/week. Expected attempts = Expected Orders x Hub 14-day attempts-per-order ratio (1.3509 at H03 due to holds; 1.0674–1.0847 elsewhere).", styles["Body"]))
    story.append(sql_box(sql_blocks["Q7"], styles["Code"]))
    story.append(Spacer(1, 0.06 * inch))
    q7_rows = conn.execute("""
        WITH ah AS (SELECT hub_id, SUM(CASE WHEN active_status='Active' THEN 1 ELSE 0 END) AS av FROM agents GROUP BY hub_id),
        har AS (SELECT o.hub_id, SUM(CASE WHEN l.status='Assigned' THEN 1 ELSE 0 END)*1.0/COUNT(DISTINCT o.order_id) AS ratio FROM orders o JOIN order_logs l ON o.order_id=l.order_id GROUP BY o.hub_id)
        SELECT vf.hub_id, h.hub_name, vf.week_start, vf.expected_orders, ROUND(har.ratio,4),
               ROUND(vf.expected_orders*har.ratio,0), ROUND(vf.expected_orders*har.ratio/238.0,2), ah.av
        FROM volume_forecast vf JOIN hubs h ON vf.hub_id=h.hub_id JOIN ah ON vf.hub_id=ah.hub_id JOIN har ON vf.hub_id=har.hub_id
        ORDER BY vf.hub_id, vf.week_start
    """).fetchall()
    q7_tbl = [["Hub", "Week Start", "Exp Orders", "Att/Ord Ratio", "Exp Attempts", "Exact Req", "Ceil Req", "Avail", "Gap"]]
    q7_hi = {}
    for idx, r in enumerate(q7_rows, 1):
        c_req = math.ceil(r[6])
        gap = c_req - r[7]
        q7_tbl.append([f"{r[0]} {r[1]}", r[2], f"{r[3]:,}", f"{r[4]:.4f}", f"{int(r[5]):,}", f"{r[6]:.2f}", str(c_req), str(r[7]), f"{gap:+d}"])
        if gap > 0:
            q7_hi[idx] = SOFT_RED
        elif gap < 0:
            q7_hi[idx] = SOFT_GREEN
    story.append(make_table(q7_tbl, col_widths=[1.15*inch, 0.85*inch, 0.78*inch, 0.82*inch, 0.82*inch, 0.72*inch, 0.68*inch, 0.62*inch, 0.66*inch], font_size=7.2, highlight_rows=q7_hi, align_right_cols={2,3,4,5,6,7,8}))

    # ==================================================================
    # 6. TASK 2: STRATEGIC ANALYSIS (Q8 - Q10)
    # ==================================================================
    story.append(PageBreak())
    story.append(Paragraph("5. Task 2: Strategic Analysis (Q8–Q10)", styles["H1"]))

    story.append(Paragraph("Q8. The Hiring Request — Hub-by-Hub Evaluation", styles["H2"]))
    story.append(Paragraph(
        "Hub managers requested 8 new agents. At BDT 5,000 hiring fee + BDT 16,900 monthly salary = <b>BDT 21,900 per Fixed agent</b>, hiring 8 Fixed agents costs <b>BDT 175,200</b> in Month 1 — exceeding Finance's BDT 70,000 budget by BDT 105,200 and worsening overstaffing at surplus hubs. <b>Recommendation: Reject hiring all 8; approve 2 Fixed hires (H04), 2 intra-cluster transfers (H02 &rarr; H01), and 1 Hold Reduction Programme (H03).</b>",
        styles["Body"],
    ))
    story.append(make_table([
        ["Hub (Cluster)", "Avail", "Peak Req", "Gap", "W2 Util", "Action & Cost", "Post-Plan Steady Util"],
        ["H01 Greenfield (A)", "10", "12 (11.59)", "+2", "88.64%", "Receive 2 from H02 (BDT 4,000)", "78.9%–82.1% (12 FTE)"],
        ["H02 Lakeview (A)", "11", "8 (7.24)", "-3", "56.17%", "Transfer 2 to H01 (<75% rule)", "65.8%–68.4% (9 FTE)"],
        ["H03 Riverside (B)", "12", "13 (12.74)", "+1", "90.80%", "Hold Reduction Prog (BDT 15,000)", "80.4%–82.1% Wk3–4 (12 FTE)"],
        ["H04 Hillcrest (B)", "9", "11 (10.67)", "+2", "95.87%", "Hire 2 Fixed (BDT 43,800 Mo-1)", "85.4% Wk1 (@60%), 80.0–82.4% Wk2–4"],
        ["H05 Brookside (C)", "11", "10 (9.27)", "-1", "71.49%", "0 hires; coach 4 high-return agents (BDT 0)", "68.9%–71.7% (11 FTE)"],
        ["H06 Westwood (C)", "9", "9 (8.65)", "0", "80.36%", "0 hires / 0 moves (within 85% target)", "78.5%–81.7% (9 FTE)"],
    ], col_widths=[1.12*inch, 0.42*inch, 0.72*inch, 0.38*inch, 0.56*inch, 1.95*inch, 1.95*inch], font_size=7.3, highlight_rows={1: SOFT_GREEN, 3: SOFT_AMBER, 4: SOFT_GREEN}, align_right_cols={1,3,4}))
    story.append(Spacer(1, 0.06 * inch))
    story.append(Paragraph(
        "<b>Fixed vs. Variable Decision at H04:</b> Monthly break-even is (16,900 - 26 x 300) / 14 = <b>650 deliveries/month (25.0 deliveries/day)</b>. Because H04 averages <b>30.88 deliveries/agent/day</b> (~803/month), a Variable agent costs ~BDT 19,041/month vs. BDT 16,900 Fixed — hiring Fixed saves <b>~BDT 2,141/agent/month</b>.",
        styles["Body"],
    ))

    story.append(Paragraph("Q9. BDT 70,000 Budget Optimization & Expected Returns", styles["H2"]))
    story.append(make_table([
        ["Strategy", "Moves", "Fixed Hires", "Hold Prog", "One-Time", "Mo-1 Salary", "Total Cost", "Remaining / Status"],
        ["Manager Request (8 Fixed)", "0", "8", "0", "BDT 40,000", "BDT 135,200", "BDT 175,200", "-105,200 (Rejected)"],
        ["Strategy B (No Hold Prog)", "2", "3", "0", "BDT 19,000", "BDT 50,700", "BDT 69,700", "+300 (Leaves H03 broken)"],
        ["Recommended Strategy A", "2", "2", "1", "BDT 29,000", "BDT 33,800", "BDT 62,800", "+7,200 Reserve (Optimal)"],
    ], col_widths=[1.45*inch, 0.45*inch, 0.65*inch, 0.60*inch, 0.80*inch, 0.85*inch, 0.85*inch, 1.45*inch], font_size=7.3, highlight_rows={1: SOFT_RED, 3: SOFT_GREEN}, align_right_cols={1,2,3}))
    story.append(Spacer(1, 0.08 * inch))

    chart_pair = Table([[
        Image(str(CHART_DIR / "06_budget_comparison.png"), width=3.35 * inch, height=2.15 * inch),
        Image(str(CHART_DIR / "07_pre_post_util.png"), width=3.65 * inch, height=2.15 * inch),
    ]], colWidths=[3.45 * inch, 3.65 * inch])
    chart_pair.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    story.append(chart_pair)
    story.append(Spacer(1, 0.06 * inch))
    story.append(Paragraph(
        "<b>Expected Financial &amp; Operational Returns:</b> (1) <b>BDT 39,800</b> Month-1 savings from H02&rarr;H01 transfers vs. 2 new hires (+BDT 33,800/mo ongoing); (2) H03 Hold Programme cuts 50% of agent-side holds after 14 days, dropping H03 attempts/order from <b>1.3509 to 1.2281</b> and saving <b>BDT 16,369</b> (conservative Wk 3–4 only) to <b>BDT 24,471</b> (linear ramp) in Month 1 alone — paying back the BDT 15,000 cost in under 1 month, then saving <b>BDT 32,572/month</b> steady-state plus ~BDT 2.7k–5.4k/month in avoided attempt-3 returns; (3) Zero-cost coaching of H05's 4 high-return agents yields <b>~BDT 20,000+/month</b> in saved return penalties.",
        styles["Body"],
    ))

    story.append(PageBreak())
    story.append(Paragraph("Q10. Execution Risks & 2-Week Early Warning System", styles["H2"]))
    story.append(make_table([
        ["Risk", "Potential Business Impact", "Early Warning Indicator", "Monitoring Method", "Recommended Mitigation"],
        ["1. Forecast Inaccuracy (>+5–10% surge)", "H01/H04/H06 breach 95–100% util; SLA misses", "3-day rolling orders >+5% vs forecast", "Daily forecast-vs-actual tracker on Dashboard", "Deploy BDT 7.2k reserve for Variable surge; move 1 H05->H06 (BDT 2k) if H06 >85%"],
        ["2. Agent Absenteeism (~13 work 6/7 days)", "10–15% daily capacity drop; backlog carryover", "Daily active agents <90% of hub roster by 09:00", "Daily 09:00 attendance & log check", "Stagger weekly off-days across Mon–Sun (max 1 agent off/hub/day)"],
        ["3. Customer-Side Hold Spike", "Reattempts push attempts/order >1.10", "Customer-side hold rate >7% for 3 consecutive days", "Daily hold-reason breakdown by hub", "Pre-delivery SMS/IVR confirmation & address check on COD orders"],
        ["4. H03 Hold Programme Delays (<50% / >14d)", "H03 stays ~90% util & BDT 26k+/wk holds", "H03 agent holds not down >=15% Day 7 / >=35% Day 14", "Daily H03 dispatch timestamp & hold audit", "Enforce 08:30 dispatch cutoff SLA; activate Variable overflow from BDT 7.2k reserve"],
        ["5. High Returns (H05 & new hires)", "BDT 55/return penalties; merchant churn", "Weekly agent return >12% or H05 hub >8%", "Weekly agent return ratio leaderboard", "Ride-along audits & mandatory buyer call for A1045, A1046, A1047, A1050"],
        ["6. Cost Overruns vs BDT 70k Cap", "Month-1 budget breach; higher cost/delivery", "Weekly cost/delivered order +10% vs W2", "Weekly P&L cost-per-delivery tracker", "Ring-fence BDT 7.2k reserve; audit Variable dispatch shares weekly"],
        ["7. Transfer / Ramp Friction (H04 Wk1=60%)", "H01/H04 remain >90% in Weeks 1–2", "New/moved agent <20 attempts/day by Day 4", "Daily 0–14 day onboarding curve", "Pair H04 hires with top mentors; lock H02 voluntary transfers before Oct 27"],
    ], col_widths=[1.15*inch, 1.30*inch, 1.40*inch, 1.35*inch, 1.90*inch], font_size=7.4))

    # ==================================================================
    # 7. DASHBOARD SCREENSHOTS & PUBLIC LINK
    # ==================================================================
    story.append(PageBreak())
    story.append(Paragraph("6. Task 3: Operational Dashboard & Public Access", styles["H1"]))
    story.append(callout_box(
        "Dashboard Public Link & Source Files (No Login Required)",
        "<b>Public Interactive Dashboard (GitHub Pages):</b> https://neyamulhasan.github.io/CarryBee_Data_Analyst/<br/>"
        "<b>Streamlit Source App:</b> <i>dashboard/app.py</i> (run via <i>streamlit run dashboard/app.py</i>) &nbsp;|&nbsp; "
        "<b>Standalone HTML Source:</b> <i>docs/index.html</i><br/>"
        "Includes Cluster/Hub/Date/Scenario filters, all 9 KPI cards, all 8 charts, and conditional formatting for overloaded hubs (&gt;85%).",
        styles, bg=SOFT_AMBER, border_col=AMBER,
    ))
    story.append(Spacer(1, 0.1 * inch))
    story.append(KeepTogether([
        Paragraph("<b>Dashboard Page 1 — Operational Performance &amp; Hub Utilisation</b>", styles["Small"]),
        Image(str(SHOT_DIR / "dashboard_page1.png"), width=7.0 * inch, height=4.1 * inch),
    ]))
    story.append(PageBreak())
    story.append(KeepTogether([
        Paragraph("<b>Dashboard Page 2 — Holds, High-Return Watchlist &amp; Cost Breakdown</b>", styles["Small"]),
        Image(str(SHOT_DIR / "dashboard_page2.png"), width=7.0 * inch, height=4.1 * inch),
    ]))
    story.append(Spacer(1, 0.15 * inch))
    story.append(KeepTogether([
        Paragraph("<b>Dashboard Page 3 — 4-Week Demand Forecast &amp; BDT 70,000 Staffing Plan</b>", styles["Small"]),
        Image(str(SHOT_DIR / "dashboard_page3.png"), width=7.0 * inch, height=4.1 * inch),
    ]))

    # ==================================================================
    # 8. ASSUMPTIONS, METHODOLOGY & CONCLUSION
    # ==================================================================
    story.append(PageBreak())
    story.append(Paragraph("7. Key Assumptions & Methodology", styles["H1"]))
    assumptions = [
        "<b>Attempt Grain &amp; Anti-Double-Counting:</b> Each (order_id, attempt_no) generates exactly one Assigned event and one same-day outcome (Delivered, Hold, Returned). Order-level metrics use DISTINCT order_id; attempt metrics aggregate Assigned/outcome rows.",
        "<b>Utilisation Definition:</b> Weekly Assigned Attempts / (Roster Agents x 7 days x 40 standard attempts/day). Roster includes 64 agents in Week 1 and 62 Active agents in Week 2 (after A1011 and A1064 departed at end of Week 1).",
        "<b>Forecast Attempts Multiplier:</b> Expected orders are scaled by each hub's 14-day attempts-per-order ratio (1.3509 at H03; 1.0674–1.0847 elsewhere) to avoid Oct 19/20 boundary spillover bias while capturing reattempt workload.",
        "<b>Cost Allocation:</b> Historical costs are sliced by order_logs.event_time activity week using worked agent-days (BDT 650/day Fixed; BDT 300/day + BDT 14/delivery Variable) plus BDT 30/hold and BDT 55/return.",
        "<b>Ramp-Up &amp; Hold Programme Timing:</b> H04 new hires run at 60% speed in Forecast Week 1 (10.2 effective FTE) and 100% in Weeks 2–4 (11 FTE). H03 Hold Programme removes 50% of agent-side holds at full effect after 14 days (Weeks 3–4).",
    ]
    for a in assumptions:
        story.append(Paragraph(f"&bull; {a}", styles["Body"]))

    story.append(Spacer(1, 0.12 * inch))
    story.append(Paragraph("8. Conclusion", styles["H1"]))
    story.append(Paragraph(
        "CarryBee Express Ltd does not face a network-wide headcount shortage—it faces an <b>allocation and execution bottleneck</b>. Rejecting the BDT 175,200 eight-hire request in favor of the <b>BDT 62,800 Strategy A plan</b> resolves every capacity shortfall before Peak Week (Nov 10–16), keeps all six hubs in the healthy 65.8%–82.4% steady-state utilisation zone, pays back H03's Hold Reduction Programme within its first month, unlocks ~BDT 20,000+/month in zero-cost H05 return savings, and preserves a BDT 7,200 operational reserve.",
        styles["Body"],
    ))

    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    conn.close()
    print(f"Generated Final PDF Report: {OUT_PDF} ({OUT_PDF.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
