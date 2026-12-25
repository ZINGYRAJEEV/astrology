"""Shared Streamlit UI for life-prediction results (Horoscope + Life Prediction pages)."""

from __future__ import annotations

from .reference import ordinal
from typing import Optional

import streamlit as st

from .prediction import prediction_markdown

_VERDICT_CHIP = {
    "default": {
        "Supported": "chip-ok", "Mixed": "chip-mix", "Challenged": "chip-bad",
        "Auspicious": "chip-ok", "Strong": "chip-ok",
    },
    "horoscope": {
        "Supported": "#6fcf97", "Mixed": "#f2c94c", "Challenged": "#ef6b6b",
        "Auspicious": "#6fcf97",
    },
}


def _chip_class(verdict: str, theme: str) -> str:
    if theme == "horoscope":
        return _VERDICT_CHIP["horoscope"].get(verdict, "#f2c94c")
    return _VERDICT_CHIP["default"].get(verdict, "chip-mix")


def _wrap(theme: str, inner: str, *, border: str = "", muted: bool = False) -> str:
    if theme == "horoscope":
        style = f"border-color:{border};" if border else ""
        if muted:
            style += "font-size:13px;color:#9aa3b8;margin-top:8px;"
        return f"<div class='card' style='{style}'>{inner}</div>"
    cls = "pcard"
    style = "font-size:13px;color:#9aa3b8;margin-top:8px;" if muted else ""
    return f"<div class='{cls}' style='{style}'>{inner}</div>"


def _step_heading(n: int, title: str, theme: str) -> None:
    """Numbered section heading so the report reads top-to-bottom."""
    if theme == "horoscope":
        st.markdown(
            f"<div style='margin:22px 0 10px 0;display:flex;align-items:center;gap:12px'>"
            f"<span style='display:inline-flex;align-items:center;justify-content:center;"
            f"width:28px;height:28px;border-radius:999px;background:rgba(167,139,250,0.22);"
            f"border:1px solid rgba(167,139,250,0.45);color:#e4defe;font-weight:700;"
            f"font-size:13px'>{n}</span>"
            f"<span style='font-family:Cormorant Garamond,serif;font-size:26px;"
            f"color:#a78bfa;font-weight:700'>{title}</span></div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(f"### {n}. {title}")


def _render_life_block(lp: dict, theme: str) -> None:
    chip = _chip_class(lp["verdict"], theme)
    title = lp.get("title", lp["area"])
    plain = lp.get("plain", lp.get("prediction", ""))
    technical = lp.get("technical", lp.get("technical_basis", ""))
    if theme == "horoscope":
        st.markdown(
            _wrap(
                theme,
                f"<span class='pill' style='background:{chip};color:#0b0e1a;border:none'>"
                f"{lp['verdict']}</span>"
                f"<b style='font-size:17px;color:#fff;display:block;margin-top:8px'>{title}</b>"
                f"<div style='margin-top:8px;line-height:1.5'>{plain}</div>",
            ),
            unsafe_allow_html=True,
        )
    else:
        st.markdown(f"**{title}** · <span class='{chip}'>{lp['verdict']}</span>",
                    unsafe_allow_html=True)
        st.markdown(plain)
    if technical:
        with st.expander("Technical basis", expanded=False):
            st.caption(technical)


def _render_birth_profile(pred: dict, theme: str) -> None:
    """Structured birth description: who/when/where, core signs, Panchang, current period."""
    from .birth_profile import profile_markdown_table, profile_sections, takeaways

    take = takeaways(pred)
    if take:
        st.markdown("**Key takeaways**")
        for line in take:
            st.markdown(f"- {line}")

    st.markdown("#### Your birth profile")
    sections = [(t, rows) for t, rows in profile_sections(pred) if rows]
    for i in range(0, len(sections), 2):
        cols = st.columns(2)
        for col, (title, rows) in zip(cols, sections[i:i + 2]):
            with col:
                st.markdown(f"**{title}**")
                st.markdown(profile_markdown_table(rows))
    st.caption("Birth time and place drive the Ascendant and dasha. If either is approximate, "
               "treat those two as approximate too.")


def _render_position_brief(pred: dict, theme: str) -> None:
    """Copilot-style clear bullets from planetary positions — not a paragraph wall."""
    brief = pred.get("position_brief")
    if not brief:
        return

    st.markdown("**Lahiri chart interpretation**")
    st.markdown(brief.get("insight", ""))

    dasha = brief.get("dasha") or {}
    if dasha.get("title"):
        st.markdown(f"#### 🪐 {dasha['title']}")
        if dasha.get("subtitle"):
            st.caption(dasha["subtitle"])
        for b in dasha.get("bullets", []):
            line = f"- **{b['lead']}**"
            if b.get("detail"):
                line += f": {b['detail']}"
            st.markdown(line)

    positions = brief.get("key_positions") or []
    if positions:
        st.markdown("**Key planetary positions**")
        for p in positions:
            st.markdown(f"- {p['text']}")

    for area in brief.get("areas", []):
        tone = area.get("tone", "mixed")
        mark = {"supported": "✅", "challenged": "⚠️", "mixed": "•"}.get(tone, "•")
        st.markdown(f"#### {mark} {area['name']}")
        for b in area.get("bullets", []):
            if b.get("detail"):
                st.markdown(f"- **{b['lead']}** — {b['detail']}")
            else:
                st.markdown(f"- **{b['lead']}**")

    gochara = brief.get("gochara") or []
    if gochara:
        st.markdown("#### Gochara (transit) overlay")
        for g in gochara:
            st.markdown(f"- **{g['line']}**")
            for eff in g.get("effects", []):
                st.markdown(f"  - {eff}")

    if brief.get("summary"):
        st.markdown("#### Summary")
        if theme == "horoscope":
            st.markdown(
                _wrap(theme, brief["summary"], border="rgba(167,139,250,0.35)"),
                unsafe_allow_html=True,
            )
        else:
            st.markdown(brief["summary"])


def _render_nature_profile(pred: dict, theme: str) -> None:
    """Portrait of nature & behaviour from planet-in-house placements."""
    profile = pred.get("nature_profile")
    if not profile:
        return
    st.caption(
        "Planet names include Hindi (e.g. Sun / सूर्य) for bilingual readers. "
        "Behaviour notes come from each planet’s house placement in your chart."
    )
    if theme == "horoscope":
        st.markdown(
            _wrap(
                theme,
                f"<b style='color:#e4defe'>Who you are</b>"
                f"<div style='margin-top:8px;line-height:1.65'>{profile['portrait']}</div>",
                border="rgba(167,139,250,0.35)",
            ),
            unsafe_allow_html=True,
        )
    else:
        st.markdown(profile["portrait"])

    if profile.get("traits"):
        st.markdown("**Key nature traits**")
        for t in profile["traits"]:
            st.markdown(f"- {t}")

    st.markdown("**How each planet shapes your behaviour**")
    for pl in profile.get("placements", []):
        title = (
            f"{pl['label']} · {ordinal(pl['house'])} house · {pl['sign_label']}"
            + (" · retrograde" if pl.get("retrograde") else "")
        )
        with st.expander(title, expanded=False):
            st.markdown(pl["nature"])
            if pl.get("behaviour_strengths"):
                st.markdown(f"**Behavioural strengths:** {pl['behaviour_strengths']}")
            if pl.get("behaviour_cautions"):
                st.markdown(f"**Watch for:** {pl['behaviour_cautions']}")
            st.caption(f"Dignity: {pl['dignity']} · Influences {pl['house_theme']}")


def _render_narrative(pred: dict, theme: str) -> None:
    narrative = pred.get("narrative")
    if not narrative:
        return
    _shown_elsewhere = {
        "Your foundational placements", "What's working in your favour",
        "What needs more conscious effort", "Where you are right now (timing)",
        "The planets to watch",
    }
    for sub_heading, text in narrative["overview"]:
        if sub_heading in _shown_elsewhere:
            continue
        if theme == "horoscope":
            st.markdown(
                _wrap(
                    theme,
                    f"<b style='font-size:16px;color:#e4defe'>{sub_heading}</b>"
                    f"<div style='margin-top:8px;line-height:1.6'>{text}</div>",
                ),
                unsafe_allow_html=True,
            )
        else:
            st.markdown(f"**{sub_heading}**")
            st.markdown(text)

    deep = narrative.get("deep_dives", {})
    if deep:
        with st.expander("Go deeper on one life area", expanded=False):
            area = st.selectbox(
                "Choose an area",
                list(deep.keys()),
                key=f"narrative_area_{theme}",
            )
            if theme == "horoscope":
                st.markdown(_wrap(theme, deep[area]), unsafe_allow_html=True)
            else:
                st.markdown(deep[area])
    if narrative.get("disclaimer"):
        st.caption(narrative["disclaimer"])


_YOGA_TONE = {
    "benefic": ("#6fcf97", "chip-ok"),
    "mixed": ("#f2c94c", "chip-mix"),
    "malefic": ("#ef6b6b", "chip-bad"),
}


def _render_yogas(pred: dict, theme: str) -> None:
    yogas = pred.get("yogas")
    if not yogas:
        return
    st.caption("Classical combinations that shape potentials (they unfold through Dasha & transits).")
    for y in yogas:
        colour, cls = _YOGA_TONE.get(y["tone"], ("#f2c94c", "chip-mix"))
        if theme == "horoscope":
            st.markdown(
                _wrap(
                    theme,
                    f"<span class='pill' style='background:{colour};color:#0b0e1a;border:none'>"
                    f"{y['category']}</span>"
                    f"<b style='font-size:16px;color:#fff;display:block;margin-top:6px'>{y['name']}</b>"
                    f"<div style='margin-top:6px;line-height:1.5'>{y['detail']}</div>",
                    border=f"rgba({'111,207,151' if y['tone']=='benefic' else '239,107,107' if y['tone']=='malefic' else '242,201,76'},0.3)",
                ),
                unsafe_allow_html=True,
            )
        else:
            st.markdown(f"<span class='{cls}'>{y['category']}</span> **{y['name']}**",
                        unsafe_allow_html=True)
            st.markdown(y["detail"])


def _render_divisional(pred: dict, theme: str) -> None:
    divisional = pred.get("divisional")
    if not divisional:
        return
    st.caption("Finer charts that zoom into specific life areas — D-9 marriage, "
               "D-10 career, D-7 children.")
    for d in divisional:
        vg = (f" &middot; Vargottama: {', '.join(d['vargottama'])}"
              if d["vargottama"] else "")
        if theme == "horoscope":
            st.markdown(
                _wrap(
                    theme,
                    f"<b style='font-size:16px;color:#e4defe;display:block'>{d['name']}</b>"
                    f"<div class='subtle' style='margin-top:2px'>{d['theme']}</div>"
                    f"<div style='margin-top:6px;line-height:1.5'>Ascendant "
                    f"<b>{d['lagna_sign']}</b>{vg}.<br>{d['note']}</div>",
                    border="rgba(167,139,250,0.25)",
                ),
                unsafe_allow_html=True,
            )
        else:
            st.markdown(f"**{d['name']}** — {d['theme']}")
            st.markdown(f"Ascendant {d['lagna_sign']}{vg}. {d['note']}")


def _render_combinations_reading(pred: dict, theme: str) -> None:
    combos = pred.get("combinations_reading")
    if not combos:
        return
    nutshell = combos.get("nutshell", "") if isinstance(combos, dict) else ""
    areas = combos.get("areas", []) if isinstance(combos, dict) else combos

    if isinstance(combos, dict):
        from .combinations import outcome_balance
        bal = outcome_balance(combos)
        st.progress(bal["score"] / 100.0)
        st.caption(f"Positivity balance: {bal['score']}% \u00b7 "
                   f"\u2705 {bal['good']} strengths \u00b7 \u26a0\ufe0f {bal['caution']} cautions "
                   f"\u00b7 \u2022 {bal['neutral']} to note")

    if nutshell:
        st.markdown(
            _wrap(theme, f"<b style='color:#e4defe'>In a nutshell</b><br>{nutshell}",
                  border="rgba(167,139,250,0.4)") if theme == "horoscope"
            else f"> {nutshell}",
            unsafe_allow_html=(theme == "horoscope"),
        )

    tone_colour = {"good": "#6fcf97", "caution": "#eb5757", "neutral": "#f2c94c"}
    tone_mark = {"good": "\u2705", "caution": "\u26a0\ufe0f", "neutral": "\u2022"}
    for block in areas:
        with st.expander(block["area"], expanded=False):
            for ln in block["lines"]:
                colour = tone_colour.get(ln["tone"], "#f2c94c")
                mark = tone_mark.get(ln["tone"], "\u2022")
                if theme == "horoscope":
                    st.markdown(
                        _wrap(theme,
                              f"<span style='color:{colour}'>{mark}</span> {ln['text']}",
                              border="rgba(167,139,250,0.18)"),
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(f"<div style='margin:2px 0'><span style='color:{colour}'>"
                                f"{mark}</span> {ln['text']}</div>", unsafe_allow_html=True)
                reason = ln.get("reason")
                if reason:
                    st.caption(f"Why: {reason}")


def _render_dashboard(pred: dict, theme: str) -> None:
    """FlowTest-style metric strip + spiderweb before the written reading."""
    from .report_viz import (
        dashboard_metrics, score_table_rows, spiderweb_figure, spiderweb_svg,
    )

    metrics = dashboard_metrics(pred)
    name = pred.get("name") or "Native"

    st.markdown(
        """
        <style>
          .journey-shell { font-family: Inter, system-ui, sans-serif; }
          .journey-header {
            display:flex; align-items:flex-end; justify-content:space-between;
            gap:20px; margin:4px 0 14px 0;
          }
          .journey-brand { display:flex; align-items:center; gap:10px; }
          .journey-lotus { font-size:34px; color:#5ea6a0; }
          .journey-title {
            font-family:'Cormorant Garamond',Georgia,serif; font-size:34px;
            line-height:1; color:#11213a !important; font-weight:800;
          }
          .journey-subtitle { color:#66758a; font-size:13px; margin-top:5px; }
          .journey-score {
            min-width:92px; text-align:center; padding:8px 10px;
            border:1px solid #d9e2ec; border-radius:12px; background:white;
          }
          .journey-score strong { display:block; font-size:21px; color:#1f6e67; }
          .journey-score span { font-size:10px; color:#66758a; }
          .journey-grid {
            display:grid; grid-template-columns:repeat(4,minmax(0,1fr));
            gap:10px; margin:8px 0 14px 0;
          }
          .journey-card {
            min-height:154px; background:#fff; border:1px solid #dde5ed;
            border-radius:14px; padding:14px 14px 12px;
            box-shadow:0 8px 22px rgba(32,49,77,.07);
            color:#1d2a3a;
          }
          .journey-card.wide { grid-column:span 2; }
          .journey-card h3 {
            margin:0 0 8px 0 !important; color:#17243a !important;
            font-family:'Cormorant Garamond',Georgia,serif !important;
            font-size:19px !important; line-height:1.05 !important;
          }
          .journey-card h3 span {
            display:inline-flex; width:24px; height:24px; border-radius:50%;
            align-items:center; justify-content:center; margin-right:7px;
            background:#1f6e67; color:white !important; font:700 13px Inter;
          }
          .journey-card p, .journey-card li { color:#445268; font-size:12.5px; line-height:1.42; }
          .journey-card ul { margin:7px 0 0 0; padding-left:17px; }
          .journey-tag {
            display:inline-block; padding:3px 8px; border-radius:999px;
            font-size:10.5px; font-weight:700; margin:2px 3px 2px 0;
            background:#edf7f4; color:#236a62;
          }
          .journey-tag.warn { background:#fff4d8; color:#9a6811; }
          .journey-tag.bad { background:#fde7e7; color:#a74747; }
          @media (max-width: 900px) {
            .journey-grid { grid-template-columns:repeat(2,minmax(0,1fr)); }
          }
          @media (max-width: 560px) {
            .journey-grid { grid-template-columns:1fr; }
            .journey-card.wide { grid-column:auto; }
            .journey-header { align-items:flex-start; }
          }
        </style>
        """,
        unsafe_allow_html=True,
    )

    birth = pred.get("birth", {})
    birth_line = (
        f"{birth.get('date','')} · {birth.get('time','')} · {birth.get('place','')}"
    )
    st.markdown(
        f"""
        <div class="journey-shell">
          <div class="journey-header">
            <div class="journey-brand">
              <div class="journey-lotus">❀</div>
              <div>
                <div class="journey-title">{name} — Your Life Journey</div>
                <div class="journey-subtitle">A snapshot of your birth chart and overall life picture</div>
              </div>
            </div>
            <div class="journey-score"><strong>{metrics['birth_quality']}%</strong>
              <span>{metrics['birth_verdict']}<br>Birth quality</span></div>
          </div>
          <div class="journey-subtitle" style="margin:-8px 0 10px 43px">{birth_line}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    life = pred.get("life_predictions", [])
    life_by_area = {row.get("area"): row for row in life}
    snapshot = (
        life_by_area.get("Personality", {}).get("plain")
        or pred.get("summary", "")
    )
    personality = pred.get("nature_profile", {}).get("portrait", "")
    brief = pred.get("position_brief", {})
    dasha = brief.get("dasha", {})
    timing = pred.get("timing", {})
    rk = pred.get("rishikesh", {})
    nav = rk.get("navaratna", {})
    av = rk.get("avakhada", {})

    team = []
    for lp in life[:6]:
        team.append(
            f"<span class='journey-tag'>{lp.get('area','Life')} · {lp.get('verdict','Mixed')}</span>"
        )
    team_html = "".join(team)

    career = life_by_area.get("Career", {})
    wealth = life_by_area.get("Wealth", {})
    family = life_by_area.get("Family / Marriage", {}) or life_by_area.get("Marriage", {})
    health = life_by_area.get("Health", {})

    chapter = dasha.get("title", timing.get("current_maha", "Current") + " period")
    chapter_note = dasha.get("subtitle", timing.get("year_ahead", ""))
    strengths = brief.get("areas", [])[:4]
    strength_tags = "".join(
        f"<span class='journey-tag'>{row.get('name','Area')} · {row.get('tone','mixed').title()}</span>"
        for row in strengths
    )

    cautions = pred.get("cautions", [])[:4]
    caution_html = "".join(f"<li>{item}</li>" for item in cautions)
    lucky = pred.get("lucky", {})
    focus_items = pred.get("focus_friendly", [])[:3]
    focus_html = "".join(
        f"<li>{item.get('plain', item) if isinstance(item, dict) else item}</li>"
        for item in focus_items
    )

    st.markdown(
        f"""
        <div class="journey-shell">
          <div class="journey-grid">
            <div class="journey-card">
              <h3><span>1</span>Your Life at a Glance</h3>
              <p>{snapshot[:230]}</p>
              <span class="journey-tag">{metrics['area_avg']}/100 area strength</span>
              <span class="journey-tag">{metrics['supported']} supported</span>
              <span class="journey-tag warn">{metrics['challenged']} challenged</span>
            </div>
            <div class="journey-card">
              <h3><span>2</span>Your Life Compass</h3>
              <p><b>Personality &amp; Nature</b><br>{personality[:130] or 'A distinct blend of instinct, skill and inner direction.'}</p>
              <p><b>Career &amp; Status</b><br>{career.get('plain','Build skill and steady authority.')[:115]}</p>
              <p><b>Wealth &amp; Stability</b><br>{wealth.get('plain','Plan carefully and grow through consistency.')[:115]}</p>
            </div>
            <div class="journey-card">
              <h3><span>3</span>Your Planetary Team</h3>
              {team_html}
              <p style="margin-top:8px"><b>{pred.get('moon_sign','')}</b> Moon · <b>{pred.get('birth',{}).get('lagna','')}</b> Lagna</p>
            </div>
            <div class="journey-card">
              <h3><span>4</span>Your Current Life Chapter</h3>
              <p><b>{chapter}</b></p>
              <p>{chapter_note[:180]}</p>
              <p><b>Sade Sati:</b> {timing.get('sade_sati','Check current phase')}</p>
            </div>
            <div class="journey-card wide">
              <h3><span>5</span>Your Next Chapters</h3>
              {strength_tags}
              <p><b>Focus:</b> {pred.get('focus_intent','General reading')}</p>
              <ul>{focus_html}</ul>
            </div>
            <div class="journey-card">
              <h3><span>6</span>Your Strengths &amp; Challenges</h3>
              <ul>{caution_html or '<li>Balance effort with rest and reflection.</li>'}</ul>
            </div>
            <div class="journey-card">
              <h3><span>7</span>Five Times to Focus Now</h3>
              <ul>
                <li>Career: {career.get('verdict','Mixed')}</li>
                <li>Wealth: {wealth.get('verdict','Mixed')}</li>
                <li>Family: {family.get('verdict','Mixed') if family else 'Mixed'}</li>
                <li>Health: {health.get('verdict','Mixed')}</li>
                <li>{pred.get('focus_intent','General reading')}: Take steady action</li>
              </ul>
            </div>
            <div class="journey-card">
              <h3><span>8</span>Your Lucky Supports</h3>
              <span class="journey-tag">Week: {lucky.get('day','—')}</span>
              <span class="journey-tag">Birth star: {lucky.get('nakshatra','—')}</span>
              <span class="journey-tag">Birth quality: {nav.get('percent',metrics['birth_quality'])}%</span>
              <p style="margin-top:10px">Nakshatra lord: <b>{lucky.get('nakshatra_lord','—')}</b><br>
              Lucky direction: <b>{lucky.get('lucky_direction','—')}</b></p>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_prediction_results(
    pred: dict,
    *,
    theme: str = "default",
    show_header: bool = True,
    show_download: bool = True,
    show_technical_panchang: bool = False,
    download_label: str = "Download prediction report (Markdown)",
    footer_caption: Optional[str] = None,
) -> None:
    """Render a guided, top-to-bottom prediction report for a layman reader."""
    rk = pred.get("rishikesh", {})

    # ---- Visual dashboard (spiderweb + KPIs) ----
    if show_header:
        _render_dashboard(pred, theme)

    # ---- One compact help box (replaces roadmap + legend + names boxes) ----
    with st.expander("Reading help: verdict meanings, Hindi planet names", expanded=False):
        st.markdown(pred.get("verdict_legend", ""))
        from . import reference as _ref
        st.markdown("**Planet names** (English / \u0939\u093f\u0902\u0926\u0940 / Sanskrit)")
        st.markdown(" \u00b7 ".join(
            f"{eng} {_ref.PLANET_HINDI[eng]}" for eng in _ref.PLANETS
        ))
        if pred.get("scope_note"):
            st.caption(pred["scope_note"])

    # ---- 1. At a glance ----
    _step_heading(1, "At a glance", theme)
    st.markdown(pred.get("summary", pred.get("opening", "")))
    _render_birth_profile(pred, theme)

    # ---- 2. Clear planetary brief (Career / Wealth / Family / Health) ----
    if pred.get("position_brief"):
        _step_heading(2, "Clear picture by life area", theme)
        st.caption(
            "Short bullets from planetary positions — scan by Career, Wealth, Family, Health. "
            "Technical depth is later if you want it."
        )
        _render_position_brief(pred, theme)

    # ---- 3. Nature & behaviour ----
    if pred.get("nature_profile"):
        _step_heading(3, "Your nature & behaviour", theme)
        _render_nature_profile(pred, theme)

    # ---- 4. Plain-language story ----
    if pred.get("narrative"):
        _step_heading(4, "Read more about one life area", theme)
        _render_narrative(pred, theme)

    # ---- 6. Focus + timing + cautions ----
    _step_heading(5, "Right now \u2014 focus, timing & watch points", theme)
    st.markdown(f"**Your focus:** {pred['focus_intent']}")
    for fl in pred.get("focus_friendly", pred.get("focus_detail", [])):
        if isinstance(fl, dict):
            st.markdown(f"- {fl['plain']}")
            if fl.get("technical"):
                st.caption(f"  Technical: {fl['technical']}")
        else:
            st.markdown(f"- {fl}")

    tf = pred.get("timing_friendly", {})
    st.markdown("**What's happening now**")
    st.markdown(tf.get("plain", ""))
    if tf.get("technical"):
        with st.expander("Timing technical basis", expanded=False):
            st.caption(tf["technical"])

    # Visual timing map (D3) — graph-first, short notes on hover / year cards.
    if pred.get("timing_summary"):
        st.markdown("**Timing map — impact by Antardasha**")
        st.caption(
            "Scan the timeline and impact lines first (green = favourable, amber = mixed, "
            "red = challenged). Open a year card for short watch / lean-into notes."
        )
        from .timing_viz import render_timing_viz
        render_timing_viz(pred["timing_summary"], height=820)
        if pred.get("chart_explain"):
            st.markdown("**Why these periods behave this way**")
            st.caption(
                "Open the current chapter for phase-by-phase Career / Wealth / Family "
                "detail and the Mahadasha → Antardasha → transit explanation."
            )
            from .explain_ui import render_chart_explain
            render_chart_explain(
                pred["chart_explain"], theme=theme, show_summary=False, show_timing=True,
            )
        with st.expander("Antardasha score table (optional)", expanded=False):
            rows = []
            for ch in pred["timing_summary"].get("chapters", []):
                row = {
                    "Period": ch["label"],
                    "From": ch["start_label"],
                    "To": ch["end_label"],
                }
                for area, sc in ch["scores"].items():
                    row[area] = f"{sc['score']} ({sc['label']})"
                rows.append(row)
            if rows:
                st.dataframe(rows, hide_index=True, use_container_width=True)

    if pred.get("cautions"):
        st.markdown("**Watch points**")
        for c in pred["cautions"]:
            if theme == "horoscope":
                st.markdown(_wrap(theme, c, border="rgba(239,107,107,0.3)"),
                            unsafe_allow_html=True)
            else:
                st.warning(c)

    # ---- 7. Deeper signals (collapsed) ----
    _step_heading(6, "Go deeper (optional)", theme)
    
    groups = pred.get("groups", {})
    group_titles = [
        ("Who you are", groups.get("who_you_are", [])),
        ("What's working well", groups.get("working_well", [])),
        ("What needs effort & attention", groups.get("needs_effort", [])),
    ]
    if any(items for _, items in group_titles):
        with st.expander("Detailed card for every life area", expanded=False):
            for gtitle, items in group_titles:
                if not items:
                    continue
                st.markdown(f"**{gtitle}**")
                for lp in items:
                    _render_life_block(lp, theme)

    with st.expander("Notable yogas", expanded=False):
        if pred.get("yogas"):
            _render_yogas(pred, theme)
        else:
            st.caption("No notable yogas flagged for this chart.")

    with st.expander("Divisional charts (Vargas)", expanded=False):
        if pred.get("divisional"):
            _render_divisional(pred, theme)
        else:
            st.caption("No divisional highlights available.")

    with st.expander("What your planetary combinations mean", expanded=False):
        if pred.get("combinations_reading"):
            _render_combinations_reading(pred, theme)
        else:
            st.caption("No combination reading available.")

    if rk and show_technical_panchang:
        with st.expander("Birth quality (Panchang)", expanded=False):
            nav = rk["navaratna"]
            st.caption(
                f"{nav['verdict']} — {nav['percent']}% "
                f"(scores above 70% are strongly favorable). "
                f"Ishtakal: {rk['ishtakal']['formatted']} after sunrise."
            )

    # ---- 8. Favourable + remedies + download ----
    _step_heading(7, "Simple next steps", theme)
    lk = pred["lucky"]
    st.markdown(
        f"Supportive day **{lk['day']}** \u00b7 Birth star **{lk['nakshatra']}** "
        f"(lord {lk['nakshatra_lord']})"
        + (f" \u00b7 Mantra: *{lk['mantra_hint']}*" if lk.get("mantra_hint") else "")
    )
    rem = pred.get("remedies_summary") or []
    if rem:
        st.markdown("**Planets worth supporting**")
        for r in rem:
            st.markdown(f"- **{r['planet']}** \u2014 {r['rationale']}")
    st.caption(pred.get("remedies_note", ""))

    if show_download:
        st.download_button(
            download_label,
            prediction_markdown(pred),
            file_name=f"prediction_{(pred['name'] or 'chart').replace(' ', '_')}.md",
            mime="text/markdown",
            use_container_width=True,
        )

    st.caption(footer_caption or (
        "Hrishikesh Panchang tradition · plain language first, technical details optional."
    ))
