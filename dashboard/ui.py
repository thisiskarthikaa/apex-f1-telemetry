
import base64
import json
import html

import numpy as np
import streamlit as st
import plotly.graph_objects as go

from plotly.subplots import make_subplots
from f1dna import config as C, data, model


# ============================================================
# APEX — CINEMATIC VISUAL SYSTEM
# ============================================================

CSS = """
<style>

@import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:ital,wght@0,500;0,700;1,800;1,900&family=Titillium+Web:wght@400;600;700&display=swap');

:root {
    --red: #e10600;
    --d: 'Barlow Condensed', 'Arial Narrow', sans-serif;
    --bg: #050506;
    --panel: #101216;
    --muted: #aeb3bc;
}

/* GLOBAL */

.stApp {
    background:
        radial-gradient(ellipse at 50% -20%, #291010 0%, transparent 55%),
        repeating-linear-gradient(45deg, #ffffff05 0 2px, transparent 2px 6px),
        var(--bg);
    color: #eceef1;
    font-family: 'Titillium Web', sans-serif;
    overflow-x: hidden;
}

header[data-testid="stHeader"] {
    background: #050506ee;
    border-bottom: 1px solid #e1060066;
    backdrop-filter: blur(14px);
}

.block-container {
    max-width: 1440px;
    padding: 4.5rem 2rem 5rem;
}

h1, h2, h3 {
    font-family: var(--d) !important;
    font-style: italic;
    font-weight: 900 !important;
    text-transform: uppercase;
    letter-spacing: -.025em;
}

/* FULL-BLEED SECTIONS */

.bleed {
    width: 100vw;
    margin-left: calc(50% - 50vw);
    position: relative;
    overflow: hidden;
    isolation: isolate;
    background: #08090b;
}

.hero {
    height: calc(100vh - 9rem);
    min-height: 540px;
}

.band {
    height: 42vh;
    min-height: 300px;
    margin-bottom: 2.5rem;
}

/* IMAGE LAYER */

.shot {
    position: absolute;
    inset: 0;
    z-index: 0;
    background-repeat: no-repeat;
    background-size: cover;
    background-position: center 35%;
    opacity: .95;
    transform: scale(1.04);
    animation: cinematicZoom 18s cubic-bezier(.15,.6,.25,1) both;
    will-change: transform;
}

.shot::after {
    content: "";
    position: absolute;
    inset: 0;
    background:
        linear-gradient(
            0deg,
            #050506 0%,
            #05050655 28%,
            transparent 68%
        ),
        linear-gradient(
            90deg,
            #05050688 0%,
            transparent 75%
        );
    pointer-events: none;
}

.hero .shot {
    opacity: .88;
    filter: saturate(.95) contrast(1.08);
}

.band .shot {
    opacity: .84;
    filter: saturate(.9) contrast(1.1);
}

.shade {
    position: absolute;
    inset: 0;
    z-index: 1;
    background:
        linear-gradient(
            0deg,
            #050506 0%,
            #05050644 22%,
            transparent 70%
        ),
        linear-gradient(
            90deg,
            #050506aa 0%,
            transparent 78%
        );
    pointer-events: none;
}

/* TEXT */

.copy {
    position: absolute;
    z-index: 3;
    left: 6vw;
    bottom: 9%;
    right: 6vw;
}

.copy h1 {
    font-size: clamp(3.5rem, 13vw, 12rem);
    line-height: .8;
    margin: 0;
    padding: 0;
    text-shadow: 0 8px 35px #000b;
    animation: titleReveal 1.2s .2s both cubic-bezier(.2,.8,.2,1);
}

.band h1 {
    font-size: clamp(3rem, 8vw, 7rem);
}

.copy p {
    font: 700 clamp(1.1rem, 2.2vw, 1.9rem) var(--d);
    letter-spacing: .06em;
    margin: 1rem 0 0;
    color: #e6e6e6;
    animation: fadeUp 1s .5s both;
}

/* RACING LIGHTS */

.lights {
    display: flex;
    gap: 12px;
    margin-bottom: 1.2rem;
    animation: fadeUp .8s both;
}

.lights i {
    width: 22px;
    height: 22px;
    border-radius: 50%;
    background: #2a0d0d;
    border: 1px solid #ffffff22;
    animation: lightSequence 2s both;
}

.lights i:nth-child(2) { animation-delay: .2s; }
.lights i:nth-child(3) { animation-delay: .4s; }
.lights i:nth-child(4) { animation-delay: .6s; }
.lights i:nth-child(5) { animation-delay: .8s; }

/* MOVING LIGHT STREAKS */

.streak {
    position: absolute;
    z-index: 2;
    height: 2px;
    width: 45vw;
    background: linear-gradient(
        90deg,
        transparent,
        #e1060066,
        var(--red)
    );
    animation: streakRun 5s linear infinite;
    top: 22%;
    opacity: .75;
    pointer-events: none;
}

.streak + .streak {
    top: 34%;
    animation-delay: 1.7s;
    height: 1px;
    opacity: .4;
}

/* ============================================================
   DRIVER AND CAR CARDS
   ============================================================ */

.card {
    position: relative;
    isolation: isolate;
    height: 520px;
    margin-bottom: .5rem;
    overflow: hidden;
    background: #090a0d;
    border-bottom: 4px solid var(--c);
    box-shadow: 0 12px 35px #0007;
    transition:
        transform .45s ease,
        box-shadow .45s ease;
    animation: cardReveal .9s both;
}

/* CARD IMAGE */

.card .shot {
    position: absolute;
    inset: 0;
    z-index: 0;
    background-size: cover;
    background-repeat: no-repeat;
    background-position: center center;
    animation: none;
    transform: none;
    will-change: auto;
    opacity: 1;
    filter: none;
    transition: transform .7s ease;
}

/* DRIVER PORTRAITS */

.card.driver {
    height: 520px;
    overflow: hidden;
    background: #090a0d;
}

.card.driver .shot {
    position: absolute;
    inset: 0;
    background-size: contain;
    background-position: center center;
    background-repeat: no-repeat;
    opacity: 1;
    filter: none;
}

/* CAR IMAGES — SIMPLE LANDSCAPE FRAME */

.card.car {
    height: 420px;
    background: #090a0d;
    border-bottom: 3px solid var(--c);
}

.card.car .shot {
    display: block;
    position: absolute;
    inset: 0;
    background-size: cover;
    background-position: center center;
    background-repeat: no-repeat;
    opacity: 1;
    filter: none;
    transform: none;
    animation: none;
}

.card.car .shot::after {
    display: none;
}

/* CIRCUIT IMAGES — SHOW THE COMPLETE IMAGE */

.card.circuit {
    background: #090a0d;
}

.card.circuit .shot {
    background-size: contain;
    background-position: center center;
    background-repeat: no-repeat;
    background-color: #090a0d;
    filter: saturate(.95) contrast(1.08);
}

/* PREVENT CIRCUIT IMAGE CROPPING ON HOVER */

.card.circuit:hover .shot {
    transform: none;
}

/* IMAGE OVERLAY */

.card .shot::after {
    content: "";
    position: absolute;
    inset: 0;
    background:
        linear-gradient(
            0deg,
            #050506 0%,
            #050506cc 12%,
            #05050655 42%,
            transparent 76%
        ),
        linear-gradient(
            90deg,
            #05050633,
            transparent 65%
        );
    pointer-events: none;
}

/* HOVER */

.card:hover {
    transform: translateY(-6px);
    box-shadow: 0 24px 55px #000c;
}

.card:hover .shot {
    transform: scale(1.035);
}

.card.car:hover .shot {
    transform: scale(1.025);
}

/* WIDE CARDS */

.card.wide {
    height: 420px;
}

/* DRIVER NUMBER */

.card .no {
    position: absolute;
    z-index: 2;
    right: 1rem;
    top: .5rem;
    font: italic 900 8rem var(--d);
    color: #ffffff24;
    line-height: 1;
    pointer-events: none;
    text-shadow: 0 5px 25px #0008;
}

/* CARD TEXT */

.card .t {
    position: absolute;
    z-index: 3;
    left: 0;
    right: 0;
    bottom: 0;
    padding: 4rem 1.5rem 1.4rem;
    background: linear-gradient(
        transparent,
        #050506cc 40%,
        #050506 100%
    );
    color: #c6c8cc;
}

.card.car .t {
    padding: 4rem 1.5rem 1.4rem;
}

.card b {
    display: block;
    font: italic 900 2.8rem/.95 var(--d);
    text-transform: uppercase;
    letter-spacing: -.02em;
    text-shadow: 0 3px 15px #000;
}

/* TEAM TAGS */

.tag {
    display: flex;
    align-items: stretch;
    gap: 1rem;
    background: linear-gradient(90deg, #181b21, #0b0c0f00);
    margin: .6rem 0;
    padding: .35rem 0;
    border-bottom: 1px solid #ffffff0d;
}

.tag i {
    width: 8px;
    flex-shrink: 0;
    background: var(--c);
    transform: skewX(-14deg);
}

.tag em {
    font: italic 900 3.6rem var(--d);
    color: var(--c);
}

.tag div {
    align-self: center;
    font: italic 900 2.2rem/1 var(--d);
    text-transform: uppercase;
}

.tag small {
    display: block;
    font: 400 .9rem 'Titillium Web';
    color: #aeb3bc;
    margin-top: .25rem;
}

/* STATISTICS */

.stats {
    display: flex;
    flex-wrap: wrap;
    gap: 2px;
    margin: .5rem 0 1rem;
}

.stats div {
    flex: 1 1 150px;
    padding: .7rem 1rem;
    background: linear-gradient(145deg, #171a20, #0d0f13);
    border-top: 3px solid var(--red);
}

.stats b {
    display: block;
    font: italic 900 2.6rem var(--d);
}

.stats span {
    color: #aeb3bc;
}

/* REVEAL SECTIONS */

.reveal {
    animation: wipe .9s 1.1s both cubic-bezier(.7,0,.2,1);
    font: italic 900 clamp(3rem,9vw,8rem)/.9 var(--d);
    text-transform: uppercase;
    border-bottom: 8px solid var(--c);
    padding-bottom: .5rem;
}

/* BUTTONS */

.stButton button {
    font: italic 900 1.4rem var(--d);
    border-radius: 0;
    padding: .5rem 2.5rem;
    text-transform: uppercase;
    border: 1px solid var(--red);
    transition: all .25s ease;
}

.stButton button:hover {
    transform: translateY(-2px);
    box-shadow: 0 5px 25px #e1060044;
}

/* COMPARISON ROWS */

.row {
    display: grid;
    grid-template-columns: 1fr 1.4fr 1fr;
    gap: 1rem;
    align-items: center;
    margin: .5rem 0;
    font: 700 1.4rem var(--d);
}

.row > span:last-child {
    text-align: right;
}

.row label {
    text-align: center;
    color: #aeb3bc;
    font: 400 .9rem 'Titillium Web';
}

.bar {
    display: flex;
    height: 8px;
    gap: 3px;
}

.bar i {
    display: block;
    transition: width 1s;
}

/* ANIMATIONS */

@keyframes cinematicZoom {
    from { transform: scale(1.13); }
    to { transform: scale(1); }
}

@keyframes titleReveal {
    from {
        opacity: 0;
        transform: translateX(-65px);
        filter: blur(8px);
    }
    to {
        opacity: 1;
        transform: translateX(0);
        filter: blur(0);
    }
}

@keyframes fadeUp {
    from {
        opacity: 0;
        transform: translateY(20px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

@keyframes cardReveal {
    from {
        opacity: 0;
        transform: translateY(18px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

@keyframes lightSequence {
    5%, 85% {
        background: var(--red);
        box-shadow: 0 0 24px var(--red);
    }
}

@keyframes streakRun {
    from { left: -50vw; }
    to { left: 110vw; }
}

@keyframes wipe {
    from { clip-path: inset(0 100% 0 0); }
    to { clip-path: inset(0); }
}

/* RESPONSIVE */

@media (max-width: 900px) {
    .hero {
        height: 75vh;
        min-height: 480px;
    }

    .card {
        height: 450px;
    }

    .card.wide {
        height: 350px;
    }

    .card.car {
        height: 350px;
    }
}

@media (max-width: 640px) {
    .card {
        height: 410px;
    }

    .card.wide {
        height: 300px;
    }

    .card.car {
        height: 300px;
    }

    .block-container {
        padding-inline: 1rem;
    }

    .bleed {
        margin-left: -1rem;
    }

    .copy {
        left: 5vw;
        right: 5vw;
    }

    .band {
        height: 32vh;
        min-height: 240px;
    }

    .card .no {
        font-size: 6rem;
    }

    .card b {
        font-size: 2.2rem;
    }
}

/* ACCESSIBILITY */

@media (prefers-reduced-motion: reduce) {
    *,
    *::before,
    *::after {
        animation: none !important;
        transition: none !important;
        scroll-behavior: auto !important;
    }
}

/* FALLBACK IMAGES */

.hero:not(:has(.shot)) {
    background: linear-gradient(
        112deg,
        #0000 58%,
        #4a0503 58% 70%,
        var(--red) 70% 71%,
        #0000 71% 73%,
        #171a20 73%
    );
}

.band:not(:has(.shot)) {
    height: 240px;
    min-height: 0;
    border-bottom: 1px solid #ffffff1f;
}

</style>
"""


# ============================================================
# SHARED COMPONENTS
# ============================================================

LIGHTS = """
<div class="lights">
    <i></i><i></i><i></i><i></i><i></i>
</div>
"""

esc = html.escape


def md(s):
    st.markdown(s, unsafe_allow_html=True)


def colour(team):
    return C.TEAMS.get(team, ("#e10600",))[0]


# ============================================================
# IMAGE LOADING
# ============================================================

@st.cache_data
def _uri(path, stamp):
    ext = path.rsplit(".", 1)[1].lower()

    if ext == "jpg":
        ext = "jpeg"

    with open(path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode()

    return f"data:image/{ext};base64,{encoded}"


def uri(*keys):
    for key in keys:
        for extension in ("jpg", "jpeg", "png", "webp"):
            path = C.IMG / f"{key}.{extension}"

            if path.exists():
                return _uri(
                    str(path),
                    path.stat().st_mtime
                )

    return None


def shot(u, position="center 35%"):
    if not u:
        return ""

    return (
        '<div class="shot" '
        f'style="background-image:url({u});'
        f'background-position:{position};">'
        '</div>'
    )


# ============================================================
# IMAGE CREDITS
# ============================================================

def credit(*keys):
    credits_file = C.IMG / "credits.json"

    if not credits_file.exists():
        return

    all_credits = json.loads(
        credits_file.read_text(encoding="utf-8")
    )

    for key in keys:
        if key in all_credits and uri(key):
            item = all_credits[key]

            author = esc(item.get("author", "Unknown"))
            licence = esc(item.get("licence", "Unknown"))
            source = esc(item.get("source", ""))

            st.caption(
                f'Photo: {author}, {licence}, '
                f'[source]({source}) (cropped)'
            )

            return


# ============================================================
# HERO AND BANNER
# ============================================================

def band(title, *keys):
    image = uri(*keys)

    md(
        '<div class="bleed band">'
        f'{shot(image, "center 40%")}'
        '<div class="shade"></div>'
        '<i class="streak"></i>'
        '<i class="streak"></i>'
        '<div class="copy">'
        f'<h1>{esc(title)}</h1>'
        '</div>'
        '</div>'
    )

    credit(*keys)


# ============================================================
# IMAGE CARDS
# ============================================================

def card(
    key,
    title,
    sub,
    c,
    no="",
    wide=False,
    kind="general"
):
    image = uri(key)

    if kind == "driver":
        position = "center 22%"
    elif kind == "car":
        position = "center 50%"
    elif kind == "circuit":
        position = "center 50%"
    else:
        position = "center 35%"

    classes = f"card {kind}"

    if wide:
        classes += " wide"

    md(
        f'<div class="{classes}" style="--c:{esc(c)}">'
        f'{shot(image, position)}'
        f'<div class="no">{esc(str(no))}</div>'
        '<div class="t">'
        f'<b>{esc(title)}</b>'
        f'{esc(sub)}'
        '</div>'
        '</div>'
    )

    credit(key)


# ============================================================
# DRIVER CARDS
# ============================================================

def driver_card(code, team=None):
    driver = C.DRIVERS[code]
    team = team or C.team_of(code)

    card(
        f"driver_{code}",
        driver["name"],
        f"{driver['nationality']}, {team}",
        colour(team),
        driver["number"],
        kind="driver"
    )


# ============================================================
# CAR CARDS
# ============================================================

def car_card(team, wide=True):
    c, car, _ = C.TEAMS[team]

    card(
        f"car_{team}",
        f"{team} {car}",
        "2024 season",
        c,
        wide=wide,
        kind="car"
    )


# ============================================================
# DRIVER TAGS
# ============================================================

def tag(code, team, sub):
    driver = C.DRIVERS[code]

    md(
        f'<div class="tag" style="--c:{colour(team)}">'
        '<i></i>'
        f'<em>{esc(str(driver["number"]))}</em>'
        '<div>'
        f'{esc(driver["name"])}'
        f'<small>{esc(sub)}</small>'
        '</div>'
        '</div>'
    )


# ============================================================
# STATISTICS
# ============================================================

def stats(items):
    md(
        '<div class="stats">'
        + "".join(
            f"<div><b>{v}</b><span>{esc(str(k))}</span></div>"
            for k, v in items
        )
        + "</div>"
    )


def lap_stats(a):
    return {
        "Top speed, km/h": round(float(a[0].max())),
        "Minimum speed, km/h": round(float(a[0].min())),
        "Full throttle, % of lap": round(
            float((a[1] >= 98).mean() * 100)
        ),
        "Braking, % of lap": round(
            float((a[2] > .5).mean() * 100)
        ),
        "Gear changes": int(
            (np.diff(a[3].round()) != 0).sum()
        ),
        "Peak RPM": round(float(a[4].max()))
    }


# ============================================================
# DATA LOADING
# ============================================================

@st.cache_data
def _load(stamp):
    return data.load()


def laps():
    return _load(
        tuple(
            p.stat().st_mtime
            for p in (
                C.PROC / "laps.npz",
                C.ART / "demo_laps.npz"
            )
            if p.exists()
        )
    )


def checkpoint():
    return model.load_checkpoint()


def results():
    path = C.ART / "results.json"

    return (
        json.loads(path.read_text(encoding="utf-8"))
        if path.exists()
        else None
    )


# ============================================================
# DATA AND MODEL MESSAGES
# ============================================================

def need_data():
    st.info(
        "No telemetry yet. Run scripts/download.py, "
        "then scripts/preprocess.py, and this page fills in."
    )


def need_model():
    st.warning(
        "MODEL NOT TRAINED YET — RUN THE TRAINING "
        "PIPELINE TO ENABLE LIVE PREDICTIONS."
    )


# ============================================================
# LAP SELECTION
# ============================================================

def pick(X, meta, key):
    m = meta

    for col, field, label in zip(
        st.columns(4),
        ["event", "session", "Driver", "lap"],
        ["Event", "Session", "Driver", "Lap"]
    ):
        value = col.selectbox(
            label,
            list(dict.fromkeys(m[field])),
            key=key + field
        )

        m = m[m[field] == value]

    return m.index[0]


# ============================================================
# PLOT STYLING
# ============================================================

def style(f, h):
    f.update_layout(
        height=h,
        template="plotly_dark",
        paper_bgcolor="#0000",
        plot_bgcolor="#0c0e12",
        font_family="Titillium Web",
        hovermode="x unified",
        margin=dict(
            l=50,
            r=10,
            t=30,
            b=40
        ),
        legend=dict(
            orientation="h",
            y=1.04
        )
    )

    st.plotly_chart(f)


# ============================================================
# TELEMETRY TRACES
# ============================================================

def traces(items):
    """Stacked, cursor-linked telemetry traces."""

    f = make_subplots(
        rows=5,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=.018,
        row_heights=[
            .36,
            .18,
            .1,
            .16,
            .2
        ]
    )

    for r, label in enumerate(
        ["km/h", "Throttle %", "Brake", "Gear", "RPM"]
    ):

        for j, (name, c, a) in enumerate(items):

            f.add_trace(
                go.Scatter(
                    x=np.linspace(0, 100, C.POINTS),
                    y=a[r],
                    name=name,
                    legendgroup=name,
                    showlegend=(r == 0),
                    line=dict(
                        color=c,
                        width=2.2,
                        dash="dot" if j else "solid",
                        shape="hv" if r in (2, 3) else "linear"
                    )
                ),
                row=r + 1,
                col=1
            )

        f.update_yaxes(
            title_text=label,
            row=r + 1,
            col=1,
            gridcolor="#20242c"
        )

    f.update_xaxes(
        title_text="Lap distance (%)",
        row=5,
        col=1
    )

    style(f, 820)


# ============================================================
# APPLY GLOBAL CSS
# ============================================================

md(CSS)
