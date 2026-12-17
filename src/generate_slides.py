"""Generate the 8-slide Executive Presentation (PPTX) for CarryBee Express Ltd."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
CHART_DIR = ROOT / "reports" / "charts"
OUT_PPTX = ROOT / "reports" / "CarryBee_Executive_Presentation.pptx"

NAVY = RGBColor(0x0F, 0x17, 0x2A)
SLATE = RGBColor(0x33, 0x41, 0x55)
MUTED = RGBColor(0x64, 0x74, 0x8B)
AMBER = RGBColor(0xF5, 0x9E, 0x0B)
EMERALD = RGBColor(0x10, 0xB9, 0x81)
DARK_GREEN = RGBColor(0x06, 0x5F, 0x46)
RED = RGBColor(0xDC, 0x26, 0x26)
DARK_RED = RGBColor(0x99, 0x1B, 0x1B)
BLUE = RGBColor(0x25, 0x63, 0xEB)
LIGHT_BG = RGBColor(0xF8, 0xFA, 0xFC)
CARD_BG = RGBColor(0xFF, 0xFF, 0xFF)
BORDER = RGBColor(0xCB, 0xD5, 0xE1)
SOFT_RED = RGBColor(0xFE, 0xE2, 0xE2)
SOFT_GREEN = RGBColor(0xDC, 0xFC, 0xE7)
SOFT_AMBER = RGBColor(0xFE, 0xF3, 0xC7)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)


def new_slide(prs: Presentation, title: str, subtitle: str, slide_num: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
    # Background
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = LIGHT_BG

    # Top header bar
    hdr = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.95))
    hdr.fill.solid()
    hdr.fill.fore_color.rgb = NAVY
    hdr.line.fill.background()

    # Amber left accent stripe on header
    acc = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.14), Inches(0.95))
    acc.fill.solid()
    acc.fill.fore_color.rgb = AMBER
    acc.line.fill.background()

    # Title & subtitle
    tb = slide.shapes.add_textbox(Inches(0.35), Inches(0.10), Inches(11.8), Inches(0.8))
    tf = tb.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    p1.text = title
    p1.font.size = Pt(22)
    p1.font.bold = True
    p1.font.color.rgb = WHITE
    p2 = tf.add_paragraph()
    p2.text = subtitle
    p2.font.size = Pt(11.5)
    p2.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)

    # Footer
    ft = slide.shapes.add_textbox(Inches(0.35), Inches(7.12), Inches(12.6), Inches(0.3))
    fp = ft.text_frame.paragraphs[0]
    fp.text = f"Delivery - On The Go (CarryBee Express Ltd)  |  Head of Operations Review  |  Slide {slide_num} of 8"
    fp.font.size = Pt(9.5)
    fp.font.color.rgb = MUTED
    fp.alignment = PP_ALIGN.RIGHT
    return slide


def add_card(slide, x, y, w, h, title, body_lines, accent=NAVY, bg=CARD_BG, title_color=NAVY):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    card.adjustments[0] = 0.03
    card.fill.solid()
    card.fill.fore_color.rgb = bg
    card.line.color.rgb = BORDER
    card.line.width = Pt(1)

    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(0.07))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(x + 0.14), Inches(y + 0.12), Inches(w - 0.28), Inches(h - 0.2))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(12.5)
    p.font.bold = True
    p.font.color.rgb = title_color
    p.space_after = Pt(4)

    for line in body_lines:
        lp = tf.add_paragraph()
        lp.text = line
        lp.font.size = Pt(10.5)
        lp.font.color.rgb = SLATE
        lp.space_after = Pt(3)


def add_kpi(slide, x, y, w, h, label, value, sub, accent=NAVY, bg=CARD_BG):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    card.adjustments[0] = 0.04
    card.fill.solid()
    card.fill.fore_color.rgb = bg
    card.line.color.rgb = BORDER
    card.line.width = Pt(1)

    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(0.06))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(x + 0.12), Inches(y + 0.10), Inches(w - 0.24), Inches(h - 0.16))
    tf = tb.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    p1.text = label.upper()
    p1.font.size = Pt(9)
    p1.font.bold = True
    p1.font.color.rgb = MUTED
    p2 = tf.add_paragraph()
    p2.text = value
    p2.font.size = Pt(20)
    p2.font.bold = True
    p2.font.color.rgb = NAVY
    p3 = tf.add_paragraph()
    p3.text = sub
    p3.font.size = Pt(9)
    p3.font.color.rgb = SLATE


def style_table(tbl, col_widths, font_size=9.5, highlight_rows=None):
    highlight_rows = highlight_rows or {}
    for i, w in enumerate(col_widths):
        tbl.columns[i].width = Inches(w)
    for r_idx, row in enumerate(tbl.rows):
        for c_idx, cell in enumerate(row.cells):
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if r_idx == 0:
                cell.fill.fore_color.rgb = NAVY
            elif r_idx in highlight_rows:
                cell.fill.fore_color.rgb = highlight_rows[r_idx]
            else:
                cell.fill.fore_color.rgb = WHITE if r_idx % 2 == 1 else RGBColor(0xF1, 0xF5, 0xF9)
            for p in cell.text_frame.paragraphs:
                p.font.size = Pt(font_size)
                if r_idx == 0:
                    p.font.bold = True
                    p.font.color.rgb = WHITE
                else:
                    p.font.color.rgb = NAVY


def main() -> None:
    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # ------------------------------------------------------------------
    # SLIDE 1: EXECUTIVE SUMMARY
    # ------------------------------------------------------------------
    s1 = new_slide(
        prs,
        "Executive Summary: Reject 8-Hire Request; Fix Imbalance for BDT 62,800",
        "Data-driven staffing, process improvement & BDT 70,000 budget recommendation for Delivery - On The Go",
        1,
    )
    add_kpi(s1, 0.4, 1.15, 2.95, 1.15, "8-Hire Request", "REJECT", "BDT 175.2k (2.5x budget)", RED, SOFT_RED)
    add_kpi(s1, 3.55, 1.15, 2.95, 1.15, "Recommended Spend", "BDT 62,800", "90% of BDT 70k cap (7.2k reserve)", EMERALD, SOFT_GREEN)
    add_kpi(s1, 6.7, 1.15, 2.95, 1.15, "Headcount Change", "+2 Hires / 2 Moves", "62 -> 64 active agents total", BLUE)
    add_kpi(s1, 9.85, 1.15, 3.08, 1.15, "H03 Programme Payback", "< 1 Month", "Saves BDT 16.4k-24.5k holds in Mo 1", AMBER, SOFT_AMBER)

    add_card(
        s1, 0.4, 2.55, 6.15, 4.35,
        "Core Diagnosis (Oct 13–26 Operational Data + 4-Week Forecast)",
        [
            "• Surge Concentrated, Not Uniform: Week 2 orders rose +16.3% (10,534 -> 12,255), pushing H04 (95.9%), H03 (90.8%), and H01 (88.6%) above the 85% target.",
            "• Hidden Intra-Cluster Slack: H02 Lakeview sits at 56.2% utilisation (-3 to -4 surplus) inside Cluster A; H05 Brookside sits at 71.5% (-1 to -2 surplus) inside Cluster C.",
            "• H03 Is a Process Bottleneck, Not a Headcount Shortage: 64.4% of H03's 874 W2 holds are agent-side (Late Dispatch 312, Not Attempted 132), inflating workload to 1.35x attempts/order.",
            "• H05 Is a Quality Outlier: 4 agents (>15% return ratio) drive 72.9% (333/457) of H05 returns, pushing cost/delivery to BDT 37.33.",
        ],
        accent=NAVY,
    )
    add_card(
        s1, 6.78, 2.55, 6.15, 4.35,
        "Recommended BDT 62,800 Action Plan (vs BDT 70,000 Budget)",
        [
            "1. Transfer 2 Agents H02 -> H01 (Cluster A): BDT 4,000 one-time. Solves H01's +2 gap; avoids BDT 39,800 in Month-1 hiring costs.",
            "2. Hire 2 Fixed Agents at H04 Hillcrest (Cluster B): BDT 43,800 (BDT 10k hiring + BDT 33.8k salary). Fixed beats Variable above 25 deliveries/day (H04 averages 30.9/day).",
            "3. Launch Hold Reduction Programme at H03 Riverside: BDT 15,000 one-time. Cuts agent-side holds 50%, reducing H03 demand from 13 to 12 agents in Weeks 3-4.",
            "4. Coach 4 High-Return Agents at H05 (A1045, A1046, A1047, A1050): BDT 0 cost; ~BDT 20k+/month return-penalty upside.",
            "5. Hold BDT 7,200 Contingency Reserve for Week 1-2 ramp or demand spikes.",
        ],
        accent=EMERALD,
        bg=SOFT_GREEN,
        title_color=DARK_GREEN,
    )

    # ------------------------------------------------------------------
    # SLIDE 2: CURRENT OPERATIONAL PERFORMANCE
    # ------------------------------------------------------------------
    s2 = new_slide(
        prs,
        "Current Operational Performance (13–26 October 2026)",
        "Network handled 22,789 orders and 25,595 attempts across 14 days, with a sharp +16.3% order jump in Week 2",
        2,
    )
    add_kpi(s2, 0.4, 1.12, 2.0, 1.05, "Total Orders", "22,789", "W1: 10,534 | W2: 12,255", NAVY)
    add_kpi(s2, 2.52, 1.12, 2.0, 1.05, "Delivery Attempts", "25,595", "1.12 attempts/order", AMBER)
    add_kpi(s2, 4.64, 1.12, 2.0, 1.05, "Delivered", "21,078", "82.4% attempt success", EMERALD)
    add_kpi(s2, 6.76, 1.12, 2.0, 1.05, "Hold Rate", "11.89%", "3,042 holds (BDT 91.3k)", RED)
    add_kpi(s2, 8.88, 1.12, 2.0, 1.05, "Return Rate", "5.76%", "1,475 returns (BDT 81.1k)", RED)
    add_kpi(s2, 11.0, 1.12, 1.93, 1.05, "Cost / Delivery", "BDT 34.72", "Total Op Cost: BDT 731.9k", BLUE)

    s2.shapes.add_picture(str(CHART_DIR / "01_daily_trend.png"), Inches(0.4), Inches(2.35), width=Inches(8.25))
    add_card(
        s2, 8.85, 2.35, 4.08, 4.45,
        "Key Operational Takeaways",
        [
            "• Week 2 Volume Step-Change: Daily orders jumped from ~1,505/day in Week 1 to ~1,751/day in Week 2 (+16.3%), while attempts rose +19.0% (11,689 -> 13,906).",
            "• Workforce Attrition Compounded Pressure: 2 Fixed agents left at end of Week 1 (A1011 in H01, A1064 in H06), dropping active headcount from 64 to 62.",
            "• Cost Dispersion Across Hubs (W2):",
            "  - H01 Greenfield: BDT 26.56 / delivery (lowest)",
            "  - H06 Westwood: BDT 27.07 / delivery",
            "  - H04 Hillcrest: BDT 27.62 / delivery",
            "  - H02 Lakeview: BDT 36.16 (under-utilised fixed base)",
            "  - H05 Brookside: BDT 37.33 (high returns)",
            "  - H03 Riverside: BDT 45.67 (heavy hold & retry cost)",
        ],
        accent=AMBER,
    )

    # ------------------------------------------------------------------
    # SLIDE 3: HUB UTILISATION & STAFFING PROBLEMS
    # ------------------------------------------------------------------
    s3 = new_slide(
        prs,
        "Hub Utilisation & Structural Staffing Imbalance",
        "Three hubs breached the 85% target in Week 2 while H02 (56.2%) and H05 (71.5%) remained under-utilised",
        3,
    )
    s3.shapes.add_picture(str(CHART_DIR / "02_w1_w2_utilisation.png"), Inches(0.4), Inches(1.20), width=Inches(8.1))

    # Table on right
    tbl_shape = s3.shapes.add_table(7, 5, Inches(8.65), Inches(1.22), Inches(4.3), Inches(3.25))
    t3 = tbl_shape.table
    headers3 = ["Hub (Cluster)", "W2 Ag", "W1%", "W2%", "Flag"]
    rows3 = [
        ["H01 Greenfield (A)", "10", "62.5", "88.6%", "Over (>85%)"],
        ["H02 Lakeview (A)", "11", "53.5", "56.2%", "Donor (<75%)"],
        ["H03 Riverside (B)", "12", "67.9", "90.8%", "Over (>85%)"],
        ["H04 Hillcrest (B)", "9", "77.1", "95.9%", "Over (>85%)"],
        ["H05 Brookside (C)", "11", "65.7", "71.5%", "Donor (<75%)"],
        ["H06 Westwood (C)", "9", "66.8", "80.4%", "OK (<=85%)"],
    ]
    for c, h in enumerate(headers3):
        t3.cell(0, c).text = h
    for r_i, row in enumerate(rows3, 1):
        for c_i, val in enumerate(row):
            t3.cell(r_i, c_i).text = val
    style_table(t3, [1.55, 0.55, 0.58, 0.65, 0.97], font_size=8.8, highlight_rows={1: SOFT_RED, 2: SOFT_GREEN, 3: SOFT_RED, 4: SOFT_RED, 5: SOFT_GREEN})

    add_card(
        s3, 8.65, 4.65, 4.3, 2.25,
        "Transfer Rules Check (Cluster Policy)",
        [
            "• Moves allowed ONLY within same cluster & ONLY out of hubs <75% W2 util.",
            "• Cluster A: H02 (56.2%) CAN transfer to H01 (88.6%).",
            "• Cluster B: Neither H03 (90.8%) nor H04 (95.9%) can donate -> requires external fix.",
            "• Cluster C: H05 (71.5%) eligible, H06 (80.4%) within target.",
        ],
        accent=BLUE,
    )

    # ------------------------------------------------------------------
    # SLIDE 4: HOLD REASONS & RETURN ANALYSIS
    # ------------------------------------------------------------------
    s4 = new_slide(
        prs,
        "Root-Cause Diagnosis: H03 Agent-Side Holds & H05 Return Outliers",
        "Operational waste is concentrated in two hubs: H03 drives 52% of W2 holds; 4 H05 agents drive 73% of H05 returns",
        4,
    )
    s4.shapes.add_picture(str(CHART_DIR / "03_w2_hold_reasons.png"), Inches(0.4), Inches(1.2), width=Inches(6.2))
    s4.shapes.add_picture(str(CHART_DIR / "04_h05_agent_returns.png"), Inches(6.75), Inches(1.2), width=Inches(6.2))

    add_card(
        s4, 0.4, 5.45, 6.2, 1.48,
        "H03 Riverside Hold Failure (874 W2 Holds = BDT 26,220/wk)",
        [
            "• 64.4% (563/874) are agent-side: Late Dispatch (312), Not Attempted (132), Agent Time Shortage (119).",
            "• Only 76.3% of H03 held orders are finally delivered (13.9% returned vs 2.6%–4.8% at H01/H02/H04/H06).",
        ],
        accent=RED, bg=SOFT_RED, title_color=DARK_RED,
    )
    add_card(
        s4, 6.75, 5.45, 6.2, 1.48,
        "H05 Brookside Return Anomaly (BDT 12,980/wk in W2)",
        [
            "• 3 veteran agents (>30d tenure: A1045 26.9%, A1046 22.0%, A1047 17.4%) + new hire A1050 (22.8%) = 333 returns.",
            "• Remaining 7 agents at H05 average 4.57% return rate — proving this is agent execution, not geography.",
        ],
        accent=AMBER, bg=SOFT_AMBER,
    )

    # ------------------------------------------------------------------
    # SLIDE 5: FOUR-WEEK DEMAND FORECAST
    # ------------------------------------------------------------------
    s5 = new_slide(
        prs,
        "Four-Week Demand Forecast & Staffing Gap (27 Oct – 23 Nov 2026)",
        "Demand peaks in F-Wk3 (Nov 10–16) at 11,740 orders; gross hub shortage is +5 agents (net +1) before interventions",
        5,
    )
    s5.shapes.add_picture(str(CHART_DIR / "05_forecast_and_gap.png"), Inches(0.4), Inches(1.2), width=Inches(12.5))

    add_card(
        s5, 0.4, 5.38, 12.53, 1.55,
        "Why Attempt-Adjusted Forecasting Matters (85% Planning Target = 238 Attempts / Agent / Week)",
        [
            "• Active headcount is 62 (after A1011 & A1064 departed at end of Week 1). Normal hubs average 1.07–1.08 attempts/order; H03 averages 1.3509 due to repeated hold retries.",
            "• Under Status Quo: H01 needs 12 (gap +2), H04 needs 11 (gap +2), H03 needs 13 (gap +1) -> +5 gross shortage, while H02 (-3) and H05 (-1) carry 4 surplus FTEs.",
            "• Without fixing H03's holds, H04 hits 100.8% of max workload and H01 hits 98.5% in Peak Week (F-Wk3), risking severe SLA collapse.",
        ],
        accent=NAVY,
    )

    # ------------------------------------------------------------------
    # SLIDE 6: HIRING RECOMMENDATION & BDT 70,000 BUDGET
    # ------------------------------------------------------------------
    s6 = new_slide(
        prs,
        "Hiring Recommendation & BDT 70,000 Budget Allocation",
        "Recommended Strategy A spends BDT 62,800 (saving BDT 7,200 reserve) and fixes every overloaded hub",
        6,
    )
    s6.shapes.add_picture(str(CHART_DIR / "06_budget_comparison.png"), Inches(0.4), Inches(1.2), width=Inches(6.05))

    # Action Table
    tbl6 = s6.shapes.add_table(7, 5, Inches(6.6), Inches(1.22), Inches(6.33), Inches(3.25)).table
    h6 = ["Item / Action", "Hub(s)", "Qty", "One-Time", "Mo-1 Total"]
    r6 = [
        ["Intra-Cluster Transfer (BDT 2k)", "H02 -> H01", "2", "BDT 4,000", "BDT 4,000"],
        ["New Fixed Hires (BDT 5k + 16.9k)", "H04 Hillcrest", "2", "BDT 10,000", "BDT 43,800"],
        ["Hold Reduction Programme", "H03 Riverside", "1", "BDT 15,000", "BDT 15,000"],
        ["Return Audit & Coaching", "H05 (4 agents)", "4", "BDT 0", "BDT 0"],
        ["TOTAL RECOMMENDED PLAN", "All Network", "-", "BDT 29,000", "BDT 62,800"],
        ["Unallocated Reserve (vs 70k)", "Contingency", "-", "-", "BDT 7,200"],
    ]
    for c, h in enumerate(h6):
        tbl6.cell(0, c).text = h
    for ri, row in enumerate(r6, 1):
        for ci, val in enumerate(row):
            tbl6.cell(ri, ci).text = val
    style_table(tbl6, [2.15, 1.15, 0.5, 1.2, 1.33], font_size=8.8, highlight_rows={5: SOFT_GREEN, 6: SOFT_AMBER})

    add_card(
        s6, 6.6, 4.65, 6.33, 2.25,
        "Why Fixed Hires at H04 & Hold Programme at H03?",
        [
            "• Fixed vs Variable at H04: Break-even is (16,900 - 7,800) / 14 = 650 deliveries/mo (25.0/day). H04 averages 30.9 deliveries/agent/day -> Fixed saves ~BDT 2,141/agent/month.",
            "• Hold Programme vs 3rd Hire (Strategy B): Hiring 1 extra agent at H03 costs BDT 21,900 in Mo 1 (leaving BDT 300 buffer) and leaves BDT 26k/wk in hold penalties unaddressed.",
        ],
        accent=EMERALD,
    )

    # ------------------------------------------------------------------
    # SLIDE 7: EXPECTED BUSINESS IMPACT & RISKS
    # ------------------------------------------------------------------
    s7 = new_slide(
        prs,
        "Expected Business Impact & Execution Risk Controls",
        "Brings every hub below 85% steady-state utilisation with <1-month payback on H03 Hold Programme",
        7,
    )
    s7.shapes.add_picture(str(CHART_DIR / "07_pre_post_util.png"), Inches(0.4), Inches(1.2), width=Inches(6.55))

    add_card(
        s7, 0.4, 5.15, 6.55, 1.78,
        "Quantified Financial & Operational Returns (Month 1 & Ongoing)",
        [
            "• CapEx & Payroll Avoided: BDT 39,800 saved in Mo 1 via H02->H01 moves + BDT 50,700/mo ongoing payroll avoided vs hiring 3 extra Fixed agents.",
            "• H03 Hold Savings: BDT 16,369 (W3-W4 conservative) to BDT 24,471 (linear ramp) in Mo 1; BDT 32,572/mo steady state + ~BDT 2.7k-5.4k/mo return savings.",
            "• H05 Coaching Upside: Halving top-4 agents' excess returns saves ~BDT 20,000+/month.",
        ],
        accent=EMERALD, bg=SOFT_GREEN, title_color=DARK_GREEN,
    )

    # Risk Table on right
    tbl7 = s7.shapes.add_table(6, 3, Inches(7.1), Inches(1.22), Inches(5.83), Inches(5.7)).table
    h7 = ["Key Risk", "2-Week Early Warning", "Mitigation"]
    r7 = [
        ["H03 Hold Prog Lag\n(<50% drop / >14d)", "Agent holds not down >=15% by Day 7 or >=35% by Day 14", "Daily 08:30 dispatch SLA audit; deploy BDT 7.2k reserve if >90%"],
        ["Forecast Demand Surge\n(H01/H04/H06 >+5%)", "3-day rolling orders >+5% above forecast", "Temp Variable support from BDT 7.2k reserve; H05->H06 move (2k)"],
        ["Agent Absenteeism\n(~13 agents work 6/7d)", "Daily active agents <90% of roster by 09:00", "Stagger off-days evenly across Mon-Sun (max 1 off/hub/day)"],
        ["H04 Ramp & Transfer\nFriction (Wk1 = 60%)", "New/moved agent <20 attempts/day by Day 4", "Pair H04 hires with top mentors; lock H02 volunteers pre-Oct 27"],
        ["H05 Return Escalation\n& Cost Overrun", "Weekly agent return >12% or Cost/Deliv +10%", "Mandatory verification calls & ride-along audits for A1045-47, A1050"],
    ]
    for c, h in enumerate(h7):
        tbl7.cell(0, c).text = h
    for ri, row in enumerate(r7, 1):
        for ci, val in enumerate(row):
            tbl7.cell(ri, ci).text = val
    style_table(tbl7, [1.65, 2.0, 2.18], font_size=8.6)

    # ------------------------------------------------------------------
    # SLIDE 8: FINAL RECOMMENDATIONS & ACTION PLAN
    # ------------------------------------------------------------------
    s8 = new_slide(
        prs,
        "Final Recommendations & 4-Week Implementation Roadmap",
        "Sequenced execution plan with clear ownership, Day 7 / Day 14 checkpoints, and measurable KPI targets",
        8,
    )
    add_card(
        s8, 0.4, 1.22, 4.0, 3.65,
        "Immediate (Before Oct 27 Launch)",
        [
            "1. Approve BDT 62,800 budget (retain BDT 7,200 reserve); formally decline 8-hire request.",
            "2. Finalize 2 voluntary transfers H02 -> H01 (BDT 4,000) and route handover.",
            "3. Onboard 2 Fixed agents at H04 Hillcrest (BDT 43,800) with top-agent buddy pairing.",
            "4. Kick off H03 Hold Reduction Programme (BDT 15,000): enforce 08:30 dispatch cutoff & pre-assignment balancing.",
            "5. Initiate return audit on H05 agents A1045, A1046, A1047, A1050.",
        ],
        accent=NAVY,
    )
    add_card(
        s8, 4.65, 1.22, 4.0, 3.65,
        "Weeks 1–2 (Oct 27 – Nov 09 Gates)",
        [
            "• Track H04 Week-1 ramp: target >=24 attempts/day (60% speed -> 85.4% hub util) in Wk1, full 40/day in Wk2.",
            "• Day 7 Gate (Nov 02): Verify H03 agent-side holds drop >=15% (from 563/wk baseline).",
            "• Day 14 Gate (Nov 09): Verify H03 agent-side holds drop >=35–50%; if lagging, activate Variable overflow from BDT 7,200 reserve.",
            "• Enforce staggered 6-day rosters to prevent single-day staffing dips.",
        ],
        accent=AMBER,
    )
    add_card(
        s8, 8.9, 1.22, 4.03, 3.65,
        "Weeks 3–4 (Nov 10 – Nov 23 Steady State)",
        [
            "• Peak Demand Readiness (Nov 10–16): All 6 hubs operate between 68.4% and 82.4% utilisation — zero hubs above 85% target.",
            "• Target KPIs by Nov 23:",
            "  - H03 Cost/Delivered Order: BDT 45.67 -> <BDT 35",
            "  - H03 Hold Rate: 28.6% -> <19%",
            "  - H05 Return Rate: 10.8% -> <6.5%",
            "  - Network Delivery Success: 82.4% -> >86%",
        ],
        accent=EMERALD,
    )

    add_card(
        s8, 0.4, 5.10, 12.53, 1.80,
        "Summary Decision for Head of Operations",
        [
            "Approve BDT 62,800 (2 intra-cluster transfers H02->H01 + 2 Fixed hires at H04 + H03 Hold Reduction Programme), coach H05's 4 high-return agents at zero cost, and keep BDT 7,200 in reserve. This resolves all forecast capacity gaps within Finance's BDT 70,000 cap while structurally cutting hold and return waste.",
        ],
        accent=EMERALD, bg=SOFT_GREEN, title_color=DARK_GREEN,
    )

    prs.save(OUT_PPTX)
    print(f"Generated 8-slide presentation: {OUT_PPTX} ({OUT_PPTX.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
