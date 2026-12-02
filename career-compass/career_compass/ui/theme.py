"""Compass colour palette and small CSS refinements on top of .streamlit/config.toml."""
import base64

NAVY = "#0B2545"
NAVY_2 = "#13315C"
BLUE = "#1D5FA8"
BLUE_LIGHT = "#A9C4E6"
RED = "#D62839"
RED_LIGHT = "#F28C8C"
GREEN = "#2E7D5B"
AMBER = "#E0A526"
BG = "#F6F9FD"

GLOBAL_CSS = f"""
<style>
/* Page titles: navy with a red "needle" underline */
h1 {{ color: {NAVY} !important; }}
h1::after {{
  content: ""; display: block; width: 64px; height: 4px; margin-top: .35rem;
  border-radius: 2px; background: linear-gradient(90deg, {RED} 0 50%, {BLUE} 50% 100%);
}}
h2, h3, h4, h5 {{ color: {NAVY_2}; }}

/* Metric tiles as white cards with a red accent */
[data-testid="stMetric"] {{
  background: #FFFFFF; border: 1px solid #D5E1F0; border-left: 5px solid {RED};
  border-radius: .6rem; padding: .7rem 1rem; box-shadow: 0 1px 3px rgba(11,37,69,.06);
}}
[data-testid="stMetricLabel"] {{ color: {BLUE}; font-weight: 600; }}

/* Bordered containers as soft white cards */
[data-testid="stVerticalBlockBorderWrapper"] {{ background: #FFFFFF; }}

/* Tabs: active tab in compass red */
.stTabs [aria-selected="true"] {{ color: {RED} !important; }}
</style>
"""

def _svg_uri(svg: str) -> str:
    # Streamlit's HTML sanitiser strips inline <svg>; data-URI images are kept.
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


_ICON_URI = _svg_uri(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
    f'<circle cx="32" cy="32" r="30" fill="{NAVY}" stroke="{RED}" stroke-width="3"/>'
    '<circle cx="32" cy="32" r="23.5" fill="none" stroke="#5B8BD0" stroke-width="1.2" stroke-dasharray="2 3"/>'
    f'<g transform="rotate(28 32 32)"><polygon points="32,10 37.5,32 26.5,32" fill="{RED}"/>'
    '<polygon points="32,54 37.5,32 26.5,32" fill="#FFFFFF"/></g>'
    f'<circle cx="32" cy="32" r="3.6" fill="{NAVY}" stroke="#FFFFFF" stroke-width="1.6"/></svg>')
_ROSE_URI = _svg_uri(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">'
    '<circle cx="100" cy="100" r="90" fill="none" stroke="#FFFFFF" stroke-width="3"/>'
    '<polygon points="100,15 112,100 88,100" fill="#FFFFFF"/><polygon points="100,185 112,100 88,100" fill="#FFFFFF"/>'
    '<polygon points="15,100 100,88 100,112" fill="#FFFFFF"/><polygon points="185,100 100,88 100,112" fill="#FFFFFF"/>'
    '</svg>')

HERO_HTML = f"""<div style="background: linear-gradient(120deg, {NAVY} 0%, {NAVY_2} 55%, {BLUE} 100%);
            border-radius: 18px; padding: 28px 32px; color: #FFFFFF; position: relative; overflow: hidden;
            border-bottom: 5px solid {RED}; box-shadow: 0 6px 18px rgba(11,37,69,.18);">
  <div style="display:flex; align-items:center; gap:22px; flex-wrap:wrap;">
    <img src="{_ICON_URI}" width="84" height="84" alt="" />
    <div style="flex:1; min-width:240px;">
      <div style="font-size:2.3rem; font-weight:800; line-height:1.1;">
        Career <span style="color:#FF5A64;">Compass</span>
      </div>
      <div style="font-size:1.08rem; margin-top:8px; color:#DCE7F5;">
        Understand how your resume aligns with a role &mdash; and what to learn next.
      </div>
    </div>
  </div>
  <img src="{_ROSE_URI}" width="260" height="260" alt=""
       style="position:absolute; right:-60px; top:-70px; opacity:.10;" />
</div>
"""
