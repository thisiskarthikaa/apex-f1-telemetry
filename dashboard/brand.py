
import re
import streamlit as st

from f1dna import config as C
from . import ui


# ============================================================
# HOME
# ============================================================

def home():
    ui.md(
        '<div class="bleed hero">'
        '<div class="shade"></div>'
        '<i class="streak"></i>'
        '<i class="streak"></i>'
        '<div class="copy">'
        f'{ui.LIGHTS}'
        '<h1>APEX</h1>'
        '<p>FORMULA 1 Â· DATA INTELLIGENCE<br>'
        'EVERY LAP LEAVES A TRACE.</p>'
        '</div></div>'
    )

    if st.button("ENTER THE LAB", type="primary"):
        st.switch_page(st.session_state.lab)


# ============================================================
# THE GRID
# ============================================================

def grid():
    ui.band("The grid", "grid", "circuit_Silverstone")

    st.caption("FORMULA 1 Â· 2024 DRIVER LINEUP")

    st.markdown(
        "Explore the drivers, teams and telemetry profiles "
        "behind the 2024 season."
    )

    team_options = ["All teams"] + list(C.TEAMS.keys())

    selected_team = st.selectbox(
        "FILTER BY TEAM",
        team_options,
        key="grid_team_filter"
    )

    driver_codes = [
        code for code in C.DRIVERS
        if selected_team == "All teams"
        or C.team_of(code) == selected_team
    ]

    code = st.selectbox(
        "SELECT DRIVER",
        driver_codes,
        format_func=lambda k: C.DRIVERS[k]["name"],
        key="grid_driver_select"
    )

    d = C.DRIVERS[code]
    team = C.team_of(code)

    st.divider()

    left, right = st.columns([2, 3], gap="large")

    with left:
        ui.driver_card(code)

    with right:
        st.subheader("DRIVER PROFILE")

        ui.tag(
            code,
            team,
            f"{d['nationality']} Â· {d['team']}"
        )

        ui.car_card(team)

        st.markdown("### TELEMETRY RECORD")

        X, meta = ui.laps()

        if X is not None:
            g = meta.index[meta["Driver"] == code]

            if len(g) > 0:
                driver_meta = meta.loc[g]

                average_top_speed = round(
                    float(X[g, 0, :].max(axis=1).mean())
                )

                ui.stats([
                    ("Valid laps", len(g)),
                    ("Race weekends", driver_meta["round"].nunique()),
                    ("Sessions", driver_meta["session"].nunique()),
                    ("Average top speed", f"{average_top_speed} km/h")
                ])

                st.caption(
                    "Statistics calculated from available processed "
                    "telemetry. These are not official season-wide records."
                )

            else:
                st.info(
                    "No processed telemetry is available for this driver yet."
                )

        else:
            st.info(
                "Telemetry data has not been downloaded yet. "
                "Driver statistics will appear here once data is available."
            )

    st.divider()

    st.markdown("## THE 2024 GRID")
    st.caption("THE TEAMS AND DRIVERS")

    teams_to_show = (
        [selected_team]
        if selected_team != "All teams"
        else list(C.TEAMS.keys())
    )

    for team_name in teams_to_show:
        codes = [
            k for k in C.DRIVERS
            if C.team_of(k) == team_name
        ]

        colour = ui.colour(team_name)

        ui.md(
            f'<div class="tag" style="--c:{colour}">'
            f'<i></i><div>{ui.esc(team_name)}'
            f'<small>{len(codes)} DRIVER(S) Â· 2024 SEASON</small>'
            f'</div></div>'
        )

        columns = st.columns(2, gap="medium")

        for col, driver_code in zip(columns, codes):
            with col:
                ui.driver_card(driver_code, team_name)


# ============================================================
# GARAGE HELPERS
# ============================================================

def power_unit_manufacturer(team):
    name = team.lower()

    if "alpine" in name:
        return "Renault"

    if "ferrari" in name or "haas" in name or "sauber" in name:
        return "Ferrari"

    if "red bull" in name or name.strip() in ("rb", "visa cash app rb"):
        return "Honda RBPT"

    if any(
        item in name
        for item in ("mercedes", "mclaren", "aston", "williams")
    ):
        return "Mercedes"

    return "See team technical records"


def team_drivers(team):
    return [
        driver["name"]
        for code, driver in C.DRIVERS.items()
        if C.team_of(code) == team
    ]


def specification_metric(label, value, description=None):
    st.metric(label, value)

    if description:
        st.caption(description)


# ============================================================
# CIRCUIT EXPLORER DATA
# ============================================================

CIRCUIT_FACTS = {
    "bahrain": {
        "length": "5.412 km",
        "laps": "57",
        "location": "Sakhir, Bahrain",
        "type": "Permanent race circuit",
        "fact": "The Bahrain Grand Prix is one of Formula 1's "
                "established night races, held under floodlights "
                "in the desert."
    },
    "jeddah": {
        "length": "6.174 km",
        "laps": "50",
        "location": "Jeddah, Saudi Arabia",
        "type": "Street circuit",
        "fact": "One of the fastest street circuits in Formula 1, "
                "known for its flowing corners and close barriers."
    },
    "australia": {
        "length": "5.278 km",
        "laps": "58",
        "location": "Melbourne, Australia",
        "type": "Parkland circuit",
        "fact": "The circuit winds around Albert Park using roads "
                "that are open to the public outside race events."
    },
    "japan": {
        "length": "5.807 km",
        "laps": "53",
        "location": "Suzuka, Japan",
        "type": "Permanent race circuit",
        "fact": "Its distinctive figure-eight layout features the "
                "famous Esses, Degner curves and 130R."
    },
    "china": {
        "length": "5.451 km",
        "laps": "56",
        "location": "Shanghai, China",
        "type": "Permanent race circuit",
        "fact": "The circuit's aerial outline resembles the Chinese "
                "character ä¸Š (shÃ ng), meaning above or up."
    },
    "miami": {
        "length": "5.412 km",
        "laps": "57",
        "location": "Miami Gardens, Florida, USA",
        "type": "Purpose-built circuit",
        "fact": "Built around the Hard Rock Stadium complex, "
                "the circuit was developed through extensive "
                "layout simulations."
    },
    "imola": {
        "length": "4.909 km",
        "laps": "63",
        "location": "Imola, Italy",
        "type": "Permanent race circuit",
        "fact": "A classic, narrow circuit with elevation changes "
                "and a long history in international motorsport."
    },
    "monaco": {
        "length": "3.337 km",
        "laps": "78",
        "location": "Monte Carlo, Monaco",
        "type": "Street circuit",
        "fact": "A precision challenge through public streets, "
                "including the famous tunnel and the tight "
                "Fairmont hairpin."
    },
    "canada": {
        "length": "4.361 km",
        "laps": "70",
        "location": "Montreal, Canada",
        "type": "Semi-permanent circuit",
        "fact": "Set on ÃŽle Notre-Dame, the circuit is known for "
                "heavy braking zones and the Wall of Champions."
    },
    "spain": {
        "length": "4.657 km",
        "laps": "66",
        "location": "MontmelÃ³, Spain",
        "type": "Permanent race circuit",
        "fact": "Its mixture of slow, medium and fast corners "
                "makes it a useful test of overall car balance."
    },
    "austria": {
        "length": "4.318 km",
        "laps": "71",
        "location": "Spielberg, Austria",
        "type": "Permanent race circuit",
        "fact": "A short lap with dramatic elevation changes "
                "and long uphill braking zones."
    },
    "great britain": {
        "length": "5.891 km",
        "laps": "52",
        "location": "Silverstone, United Kingdom",
        "type": "Permanent race circuit",
        "fact": "The venue of the first Formula 1 World "
                "Championship Grand Prix in 1950. Maggotts "
                "and Becketts form a famous high-speed sequence."
    },
    "hungary": {
        "length": "4.381 km",
        "laps": "70",
        "location": "MogyorÃ³d, Hungary",
        "type": "Permanent race circuit",
        "fact": "A twisty layout with relatively few long straights, "
                "often making track position especially important."
    },
    "belgium": {
        "length": "7.004 km",
        "laps": "44",
        "location": "Stavelot, Belgium",
        "type": "Permanent race circuit",
        "fact": "Spa-Francorchamps is the longest circuit on the "
                "2024 calendar, famous for Eau Rouge and Raidillon."
    },
    "netherlands": {
        "length": "4.259 km",
        "laps": "72",
        "location": "Zandvoort, Netherlands",
        "type": "Permanent race circuit",
        "fact": "Its banked corners and compact layout make "
                "Zandvoort visually distinctive and technically demanding."
    },
    "italy": {
        "length": "5.793 km",
        "laps": "53",
        "location": "Monza, Italy",
        "type": "Permanent race circuit",
        "fact": "Known as the Temple of Speed, Monza is defined "
                "by long straights, heavy braking and historic "
                "high-speed sections."
    },
    "azerbaijan": {
        "length": "6.003 km",
        "laps": "51",
        "location": "Baku, Azerbaijan",
        "type": "Street circuit",
        "fact": "Combines a long full-throttle section with a "
                "remarkably narrow passage beside Baku's old city walls."
    },
    "singapore": {
        "length": "4.940 km",
        "laps": "62",
        "location": "Marina Bay, Singapore",
        "type": "Street circuit",
        "fact": "A demanding night race through the city, with "
                "close barriers and a physically challenging "
                "sequence of corners."
    },
    "united states": {
        "length": "5.513 km",
        "laps": "56",
        "location": "Austin, Texas, USA",
        "type": "Permanent race circuit",
        "fact": "Circuit of The Americas features a dramatic "
                "uphill approach to Turn 1 and sections inspired "
                "by famous corners elsewhere."
    },
    "mexico": {
        "length": "4.304 km",
        "laps": "71",
        "location": "Mexico City, Mexico",
        "type": "Permanent race circuit",
        "fact": "The high-altitude setting affects cooling and "
                "aerodynamic performance. The stadium section "
                "creates a unique atmosphere."
    },
    "sao paulo": {
        "length": "4.309 km",
        "laps": "71",
        "location": "SÃ£o Paulo, Brazil",
        "type": "Permanent race circuit",
        "fact": "Interlagos runs anti-clockwise and is known for "
                "elevation changes, a short lap and unpredictable weather."
    },
    "las vegas": {
        "length": "6.201 km",
        "laps": "50",
        "location": "Las Vegas, Nevada, USA",
        "type": "Street circuit",
        "fact": "The night-time street layout runs along the "
                "Las Vegas Strip, combining long straights "
                "with tight braking zones."
    },
    "qatar": {
        "length": "5.419 km",
        "laps": "57",
        "location": "Lusail, Qatar",
        "type": "Permanent race circuit",
        "fact": "Originally built for motorcycle racing, Lusail "
                "is a fast, flowing circuit with a long main straight."
    },
    "abu dhabi": {
        "length": "5.281 km",
        "laps": "58",
        "location": "Yas Island, Abu Dhabi, UAE",
        "type": "Permanent race circuit",
        "fact": "The season finale is famous for its twilight-to-night "
                "transition and the long straight between Turns 5 and 6."
    }
}


def circuit_slug(name):
    return re.sub(
        r"[^a-z0-9]+",
        "-",
        name.lower()
    ).strip("-")


def circuit_facts(name, full):
    searchable = f"{name} {full}".lower()

    aliases = {
        "bahrain": ("bahrain", "sakhir"),
        "jeddah": ("jeddah", "saudi"),
        "australia": ("australia", "melbourne", "albert park"),
        "japan": ("japan", "suzuka"),
        "china": ("china", "shanghai"),
        "miami": ("miami",),
        "imola": ("imola", "emilia", "enzo e dino ferrari"),
        "monaco": ("monaco", "monte carlo"),
        "canada": ("canada", "montreal", "gilles villeneuve"),
        "spain": ("spain", "barcelona", "montmelo"),
        "austria": ("austria", "spielberg", "red bull ring"),
        "great britain": ("great britain", "silverstone", "british"),
        "hungary": ("hungary", "hungaroring"),
        "belgium": ("belgium", "spa", "francorchamps"),
        "netherlands": ("netherlands", "zandvoort", "dutch"),
        "italy": ("italy", "monza", "italian"),
        "azerbaijan": ("azerbaijan", "baku"),
        "singapore": ("singapore", "marina bay"),
        "united states": (
            "united states", "cota",
            "circuit of the americas", "austin"
        ),
        "mexico": ("mexico", "hermanos rodriguez"),
        "sao paulo": ("sÃ£o paulo", "sao paulo", "interlagos", "brazil"),
        "las vegas": ("las vegas", "vegas"),
        "qatar": ("qatar", "lusail"),
        "abu dhabi": ("abu dhabi", "yas marina"),
    }

    for key, terms in aliases.items():
        if any(term in searchable for term in terms):
            return CIRCUIT_FACTS[key]

    return {
        "length": "Data unavailable",
        "laps": "Data unavailable",
        "location": full,
        "type": "Formula 1 circuit",
        "fact": "Explore this circuit's layout and its place "
                "in the 2024 Formula 1 calendar."
    }


# ============================================================
# CIRCUIT MODAL
# ============================================================

@st.dialog("CIRCUIT INTELLIGENCE", width="large")
def show_circuit_dialog(name, full):
    facts = circuit_facts(name, full)
    image = ui.uri(f"circuit_{name}")

    left, right = st.columns([1.4, 1], gap="large")

    with left:
        if image:
            ui.md(
                '<div style="position:relative;'
                'width:100%;height:390px;'
                'overflow:hidden;background:#101216;'
                'border:1px solid #ffffff22;">'
                f'{ui.shot(image, "center center")}'
                '</div>'
            )
        else:
            st.warning("Circuit image unavailable.")

        st.caption("2024 FORMULA 1 CIRCUIT ARCHIVE")

    with right:
        ui.md(
            '<div style="margin-bottom:18px;">'
            '<div style="font-size:10px;letter-spacing:3px;'
            'color:#e10600;font-weight:800;">TRACK PROFILE</div>'
            f'<div style="font-size:30px;font-weight:900;'
            f'letter-spacing:1px;margin-top:6px;">'
            f'{ui.esc(name.upper())}</div>'
            f'<div style="font-size:12px;color:#aaa;">'
            f'{ui.esc(full)}</div>'
            '</div>'
        )

        st.markdown("#### TRACK SPECIFICATIONS")

        st.metric("CIRCUIT LENGTH", facts["length"])
        st.metric("GRAND PRIX LAPS", facts["laps"])

        st.caption(f"LOCATION Â· {facts['location']}")

        st.divider()

        st.caption("CIRCUIT TYPE")
        st.markdown(f"**{facts['type']}**")

        st.divider()

        ui.md(
            '<div style="font-size:10px;letter-spacing:2px;'
            'color:#e10600;font-weight:800;margin-bottom:8px;">'
            'DID YOU KNOW?</div>'
            f'<div style="font-size:14px;line-height:1.7;'
            f'color:#ddd;">{ui.esc(facts["fact"])}</div>'
        )

    st.caption(
        "Circuit lengths and Grand Prix lap counts refer to "
        "the 2024 Formula 1 calendar."
    )


# ============================================================
# CIRCUIT GALLERY
# ============================================================

def circuit_gallery():
    st.divider()

    st.markdown("## THE CIRCUITS")
    st.caption("THE TRACKS THAT DEFINE THE 2024 SEASON")

    st.markdown(
        "Select a circuit to explore its characteristics, "
        "race statistics and history."
    )

    circuit_items = list(C.CIRCUITS.items())

    # Each native button receives its own real circuit image.
    # The image is applied as a CSS background, keeping the
    # entire image card clickable.

    for start in range(0, len(circuit_items), 3):

        columns = st.columns(3, gap="medium")

        for col, (name, full) in zip(
            columns,
            circuit_items[start:start + 3]
        ):
            with col:
                slug = circuit_slug(name)
                image = ui.uri(f"circuit_{name}")
                key = f"circuit-{slug}"

                if image:
                    ui.md(
                        f"""
                        <style>
                        div.st-key-{key} button {{
                            width: 100%;
                            height: 220px;
                            min-height: 220px;
                            border-radius: 0;
                            border: 1px solid #ffffff30;
                            background-image:
                                linear-gradient(
                                    0deg,
                                    rgba(0,0,0,.95) 0%,
                                    rgba(0,0,0,.48) 38%,
                                    rgba(0,0,0,.05) 100%
                                ),
                                url("{image}");
                            background-size: cover;
                            background-position: center;
                            background-repeat: no-repeat;
                            color: white;
                            display: flex;
                            align-items: flex-end;
                            justify-content: flex-start;
                            text-align: left;
                            white-space: pre-wrap;
                            padding: 16px;
                            font-size: 17px;
                            font-weight: 800;
                            letter-spacing: 1px;
                            transition: .25s ease;
                        }}

                        div.st-key-{key} button:hover {{
                            border-color: #e10600;
                            color: white;
                            transform: translateY(-4px);
                            filter: brightness(1.12);
                        }}

                        div.st-key-{key} button:focus {{
                            border-color: #e10600;
                            color: white;
                            box-shadow: 0 0 0 1px #e10600;
                        }}
                        </style>
                        """
                    )
                else:
                    ui.md(
                        f"""
                        <style>
                        div.st-key-{key} button {{
                            height: 220px;
                            width: 100%;
                            border-radius: 0;
                            background: #101216;
                            color: white;
                            border: 1px solid #ffffff30;
                        }}
                        </style>
                        """
                    )

                if st.button(
                    f"{name.upper()}\n{full}\nâ†— EXPLORE CIRCUIT",
                    key=key,
                    use_container_width=True
                ):
                    show_circuit_dialog(name, full)


# ============================================================
# THE GARAGE
# ============================================================

def garage():
    ui.band("The garage", "garage", "car_McLaren")

    st.caption("FORMULA 1 Â· 2024 MACHINE ARCHIVE")

    st.markdown(
        "Ten teams. Ten machines. A closer look at the engineering "
        "behind the 2024 Formula 1 grid."
    )

    teams = list(C.TEAMS.keys())

    for index, team in enumerate(teams, start=1):

        colour = ui.colour(team)
        car_name = C.TEAMS[team][1]
        drivers = team_drivers(team)
        engine = power_unit_manufacturer(team)

        st.divider()

        # TEAM HEADER

        ui.md(
            '<div style="display:flex;'
            'align-items:center;'
            'gap:14px;'
            'margin:22px 0 12px 0;">'
            f'<span style="font-family:monospace;'
            f'font-size:14px;color:{colour};">'
            f'{index:02d}'
            '</span>'
            f'<span style="font-size:22px;'
            f'font-weight:800;letter-spacing:1.5px;">'
            f'{ui.esc(team).upper()}'
            '</span>'
            f'<span style="flex:1;height:1px;'
            f'background:linear-gradient(90deg,{colour},transparent);">'
            '</span>'
            '</div>'
        )

        st.caption(
            f"2024 SEASON  Â·  {car_name.upper()}  Â·  "
            f"{' / '.join(drivers)}"
        )

        # CAR IMAGE

        ui.car_card(team, wide=True)

        # MACHINE SPECIFICATIONS

        st.markdown("### MACHINE SPECIFICATIONS")

        st.caption(
            "2024 FIA REGULATIONS Â· POWER UNIT AND VEHICLE DATA"
        )

        col1, col2, col3 = st.columns(3, gap="medium")

        with col1:
            specification_metric(
                "ENGINE", "1.6 L", "Turbocharged V6"
            )

        with col2:
            specification_metric(
                "CONFIGURATION", "90Â° V6",
                "Six-cylinder combustion engine"
            )

        with col3:
            specification_metric(
                "POWER UNIT", "Hybrid",
                "Internal combustion + energy recovery"
            )

        col4, col5, col6 = st.columns(3, gap="medium")

        with col4:
            specification_metric(
                "COMBINED POWER", "~1,000 hp",
                "Industry estimate, not an official team figure"
            )

        with col5:
            specification_metric(
                "MGU-K OUTPUT", "120 kW",
                "Maximum permitted electrical power"
            )

        with col6:
            specification_metric(
                "MGU-K TORQUE", "200 Nm",
                "Maximum permitted MGU-K torque"
            )

        st.divider()

        # TRANSMISSION AND PERFORMANCE

        st.markdown("### TRANSMISSION & PERFORMANCE")

        col1, col2, col3 = st.columns(3, gap="medium")

        with col1:
            specification_metric(
                "GEARBOX", "8-speed", "Sequential transmission"
            )

        with col2:
            specification_metric(
                "ENGINE LIMIT", "15,000", "Maximum permitted RPM"
            )

        with col3:
            specification_metric(
                "DRIVETRAIN", "RWD", "Rear-wheel drive"
            )

        st.divider()

        # POWER UNIT INFORMATION

        st.markdown("### POWER UNIT")

        left, right = st.columns([1, 2], gap="large")

        with left:
            ui.md(
                '<div style="padding:20px;'
                f'border-left:3px solid {colour};'
                'background:rgba(255,255,255,0.035);">'
                '<div style="font-size:11px;'
                'letter-spacing:2px;opacity:0.65;">'
                'ENGINE MANUFACTURER'
                '</div>'
                '<div style="font-size:25px;'
                'font-weight:800;margin-top:8px;">'
                f'{ui.esc(engine).upper()}'
                '</div>'
                '</div>'
            )

        with right:
            st.markdown(
                f"**{ui.esc(team)}** used a "
                f"**{ui.esc(engine)}** power unit during the 2024 season."
            )

            st.caption(
                "Power-unit specifications are shared by teams using "
                "the same manufacturer's engine architecture. "
                "Individual engine maps and exact output figures "
                "are not publicly disclosed."
            )

        # DRIVER LINEUP

        st.markdown("### DRIVER LINEUP")

        if drivers:
            driver_columns = st.columns(len(drivers), gap="medium")

            for col, driver_name in zip(driver_columns, drivers):
                with col:
                    st.markdown(f"**{driver_name}**")

        # TECHNICAL DATA NOTES

        with st.expander("TECHNICAL DATA & SOURCES"):

            st.markdown(
                """
                **Verified regulatory specifications**

                - 1.6-litre turbocharged V6 power unit.
                - Maximum MGU-K output: 120 kW.
                - Maximum MGU-K torque: 200 Nm.
                - Maximum permitted engine speed: 15,000 rpm.
                - Eight forward gears.

                **Estimated performance figure**

                - Approximately 1,000 hp combined output is a
                  commonly reported industry estimate.
                - Individual team horsepower and total power-unit
                  torque figures are not officially published.

                **Data interpretation**

                Regulatory limits are not measurements of a team's
                actual engine output. Estimated values must not be
                treated as verified dyno measurements.
                """
            )

            st.markdown(
                "[FIA 2024 Technical Regulations]"
                "(https://api.fia.com/sites/default/files/"
                "fia_2024_formula_1_technical_regulations_-"
                "_issue_7_-_2024-07-31.pdf)"
            )

            st.markdown(
                "[Honda: F1 Hybrid Powertrain Technology]"
                "(https://global.honda/en/tech/motorsports/"
                "Formula-1/Powertrain_MGU-H_MGU-K/)"
            )

        st.markdown("")

    # CIRCUITS

    circuit_gallery()


# ============================================================
# ABOUT
# ============================================================


# ============================================================
# ABOUT
# ============================================================




def about():
    from textwrap import dedent

    # About page: no circuit image in the banner.
    ui.band("About")

    st.html(dedent("""
    <style>
    .ap {
        color: #d0d0d0;
        line-height: 1.65;
    }

    .ap .kicker {
        color: #e10600;
        font-size: 10px;
        font-weight: 800;
        letter-spacing: 2.2px;
        text-transform: uppercase;
        margin-bottom: 8px;
    }

    /* HERO */
      .ap .hero {
    height: auto !important;
    min-height: 0 !important;
    padding: 30px 32px;
    margin: 0 0 18px;
    background: linear-gradient(120deg, #171717, #101010 65%, #250909);
    border: 1px solid #303030;
    border-left: 3px solid #e10600;
    border-radius: 4px;
}

    .ap .hero h1 {
        color: #fff;
        font-size: clamp(34px, 5vw, 58px);
        line-height: 1.02;
        letter-spacing: -2px;
        font-weight: 900;
        margin: 0 0 10px;
    }

    .ap .hero p {
        color: #bdbdbd;
        max-width: 720px;
        font-size: 15px;
        margin: 0;
    }

    /* SECTIONS */
    .ap .section {
        margin: 22px 0;
    }

    .ap h3 {
        color: #fff;
        font-size: 21px;
        font-weight: 800;
        margin: 0 0 10px;
    }

    .ap p {
        margin: 0 0 11px;
    }

    /* STATISTICS */
    .ap .stats {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 10px;
        margin: 16px 0 22px;
    }

    .ap .stat {
        background: #151515;
        border: 1px solid #303030;
        border-top: 2px solid #e10600;
        padding: 17px 14px;
        border-radius: 3px;
    }

    .ap .stat strong {
        display: block;
        color: #fff;
        font-size: 29px;
        line-height: 1.2;
        font-weight: 900;
    }

    .ap .stat span {
        display: block;
        color: #999;
        font-size: 10px;
        letter-spacing: 1.2px;
        margin-top: 7px;
        text-transform: uppercase;
    }

    /* TELEMETRY CHANNELS */
    .ap .grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
        gap: 10px;
        margin-top: 14px;
    }

    .ap .item {
        background: #151515;
        border: 1px solid #303030;
        padding: 15px;
        border-radius: 3px;
        font-size: 13px;
    }

    .ap .item strong {
        display: block;
        color: #fff;
        font-size: 12px;
        margin-bottom: 5px;
    }

    /* PIPELINE */
    .ap .stage {
        padding: 12px 16px;
        margin: 9px 0;
        background: #151515;
        border-left: 2px solid #e10600;
    }

    .ap .stage strong {
        display: block;
        color: #fff;
        margin-bottom: 3px;
    }

    .ap .stage p {
        font-size: 13px;
        margin: 0;
    }

    /* EXPERIMENT SPLITS */
    .ap .split {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 10px;
        margin: 14px 0 20px;
    }

    .ap .split-card {
        background: #151515;
        border: 1px solid #303030;
        border-top: 3px solid #e10600;
        padding: 16px;
    }

    .ap .split-card strong {
        display: block;
        color: #fff;
        font-size: 20px;
        margin: 7px 0;
    }

    .ap .split-card span {
        color: #e10600;
        font-size: 10px;
        font-weight: 800;
        letter-spacing: 1.5px;
    }

    /* LIMITATIONS */
    .ap .note {
        padding: 18px;
        background: #191313;
        border: 1px solid #482222;
        border-radius: 4px;
    }

    .ap .note p:last-child {
        margin-bottom: 0;
    }

    .ap .note ul {
        margin-top: 5px;
        margin-bottom: 12px;
    }

    .ap .credit {
        border-top: 1px solid #303030;
        margin-top: 28px;
        padding-top: 15px;
        font-size: 11px;
        color: #888;
    }

    @media(max-width: 600px) {
        .ap .stats {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }

        .ap .split {
            grid-template-columns: 1fr;
        }

        .ap .hero {
            padding: 25px 20px;
        }
    }
    </style>

    <div class="ap">

        <div class="hero">
            <div class="kicker">THE PROJECT / 2024 SEASON</div>
            <h1>EVERY LAP<br>LEAVES A TRACE.</h1>
            <p>
                A machine-learning experiment built around real
                Formula 1 telemetry, investigating whether the
                patterns hidden in a single lap can help identify
                the driver behind it.
            </p>
        </div>

        <div class="section">
            <div class="kicker">01 / THE RESEARCH QUESTION</div>
            <h3>Can a driver be identified from the telemetry of one lap?</h3>
            <p>
                Modern Formula 1 cars generate enormous amounts of
                telemetry. Every lap contains information about speed,
                throttle application, braking, gear selection and
                engine behaviour.
            </p>
            <p>
                APEX uses these signals to train a one-dimensional
                Convolutional Neural Network (1D CNN) to recognise
                patterns associated with individual drivers.
            </p>
        </div>

        <div class="section">
            <div class="kicker">02 / THE DATA</div>
            <h3>2024 Formula 1 season · Processed telemetry</h3>

            <div class="stats">
                <div class="stat">
                    <strong>8,150</strong>
                    <span>Processed laps</span>
                </div>
                <div class="stat">
                    <strong>20</strong>
                    <span>Driver classes</span>
                </div>
                <div class="stat">
                    <strong>5</strong>
                    <span>Telemetry channels</span>
                </div>
                <div class="stat">
                    <strong>200</strong>
                    <span>Samples per lap</span>
                </div>
            </div>

            <p>
                The dataset uses 2024 Formula 1 race and qualifying
                car telemetry collected through FastF1, an unofficial
                Python library.
            </p>
            <p>
                Green-flag, accurate, non-pit and non-deleted laps
                within 107% of the session's fastest lap are retained.
                Each driver must have at least 100 valid laps.
            </p>
        </div>

        <div class="section">
            <div class="kicker">THE FIVE TELEMETRY CHANNELS</div>
            <h3>Five signals. One consistent representation.</h3>

            <div class="grid">
                <div class="item">
                    <strong>01 / SPEED</strong>
                    Vehicle speed throughout the lap.
                </div>
                <div class="item">
                    <strong>02 / THROTTLE</strong>
                    Throttle input and acceleration demand.
                </div>
                <div class="item">
                    <strong>03 / BRAKE</strong>
                    Braking behaviour and braking zones.
                </div>
                <div class="item">
                    <strong>04 / GEAR</strong>
                    Gear selection throughout the lap.
                </div>
                <div class="item">
                    <strong>05 / RPM</strong>
                    Engine revolutions per minute.
                </div>
            </div>

            <p style="margin-top:14px">
                Each lap is resampled over distance into a
                five-channel sequence of shape <strong>[5, 200]</strong>.
                This gives the model a consistent input regardless
                of the original number of recorded telemetry samples.
            </p>
        </div>

        <div class="section">
            <div class="kicker">03 / DATA ENGINEERING</div>
            <h3>From raw telemetry to model input</h3>
            <p>THE DATA PROCESSING PIPELINE</p>

            <div class="stage">
                <strong>01 / DATA COLLECTION</strong>
                <p>Retrieve 2024 Formula 1 telemetry using FastF1.</p>
            </div>
            <div class="stage">
                <strong>02 / LAP FILTERING</strong>
                <p>Remove unsuitable laps, including pit, deleted,
                inaccurate and non-green-flag laps.</p>
            </div>
            <div class="stage">
                <strong>03 / RESAMPLING</strong>
                <p>Align the five telemetry channels over 200
                distance-based sample points.</p>
            </div>
            <div class="stage">
                <strong>04 / NORMALISATION</strong>
                <p>Calculate normalisation statistics using
                training data only.</p>
            </div>
            <div class="stage">
                <strong>05 / MODEL TRAINING</strong>
                <p>Train a CNN to learn patterns from labelled
                driver laps.</p>
            </div>
            <div class="stage">
                <strong>06 / EVALUATION</strong>
                <p>Evaluate predictions on later race weekends
                not used for model training.</p>
            </div>
        </div>

        <div class="section">
            <div class="kicker">04 / THE MODEL</div>
            <h3>A deep learning approach to telemetry classification</h3>
            <p>
                APEX uses a four-block one-dimensional CNN.
                Convolutional layers learn local patterns in
                telemetry signals, while deeper layers combine
                these patterns to distinguish between driver classes.
            </p>

            <div class="stage">
                <strong>INPUT</strong>
                <p>5 channels × 200 samples</p>
            </div>
            <div class="stage">
                <strong>FEATURE EXTRACTION</strong>
                <p>Four convolutional blocks</p>
            </div>
            <div class="stage">
                <strong>FEATURE AGGREGATION</strong>
                <p>Adaptive average pooling</p>
            </div>
            <div class="stage">
                <strong>CLASSIFICATION</strong>
                <p>Fully connected layers</p>
            </div>
            <div class="stage">
                <strong>OUTPUT</strong>
                <p>20 driver classes</p>
            </div>

            <p style="margin-top:14px">
                Training incorporates class-weighted loss and early
                stopping based on validation balanced accuracy.
                Normalisation statistics are learned from training
                laps only.
            </p>
        </div>

        <div class="section">
            <div class="kicker">05 / EXPERIMENT DESIGN</div>
            <h3>Testing generalisation across race weekends</h3>
            <p>
                A random split can make a model appear stronger than
                it really is: neighbouring laps from the same event
                may share very similar conditions.
            </p>
            <p>
                APEX therefore uses a chronological evaluation design.
            </p>

            <div class="split">
                <div class="split-card">
                    <span>TRAINING</span>
                    <strong>ROUNDS 1–4</strong>
                    <p>The model learns from earlier race weekends.</p>
                </div>
                <div class="split-card">
                    <span>VALIDATION</span>
                    <strong>ROUND 5</strong>
                    <p>Used to monitor performance and early stopping.</p>
                </div>
                <div class="split-card">
                    <span>TESTING</span>
                    <strong>ROUNDS 6–7</strong>
                    <p>Held-out later weekends used for final evaluation.</p>
                </div>
            </div>

            <h3>What is evaluated?</h3>

            <div class="stage">
                <strong>Driver identification</strong>
                <p>How accurately can the model identify a driver?</p>
            </div>
            <div class="stage">
                <strong>Balanced accuracy</strong>
                <p>How well does the model perform across driver classes?</p>
            </div>
            <div class="stage">
                <strong>Macro F1</strong>
                <p>How does precision and recall balance across classes?</p>
            </div>
            <div class="stage">
                <strong>Teammate discrimination</strong>
                <p>Can the model distinguish between two teammates?
                Random chance is 50%.</p>
            </div>
            <div class="stage">
                <strong>Feature ablation</strong>
                <p>How does performance change when one telemetry
                channel is removed?</p>
            </div>
        </div>

        <div class="section">
            <div class="kicker">06 / INTERPRETATION & LIMITATIONS</div>
            <h3>What the model cannot tell us</h3>

            <div class="note">
                <p>
                    A model's ability to classify telemetry does not
                    automatically mean it has discovered a unique or
                    permanent driving style.
                </p>
                <p>Telemetry is influenced by several interacting factors:</p>
                <ul>
                    <li>Car performance and mechanical characteristics</li>
                    <li>Vehicle setup and aerodynamic configuration</li>
                    <li>Fuel load and tyre condition</li>
                    <li>Weather and track conditions</li>
                    <li>Race strategy and session context</li>
                </ul>
                <p>
                    These factors can be confounded with driver behaviour.
                    Results should therefore be interpreted as evidence
                    of patterns in the available dataset, not proof of
                    a universal driver fingerprint.
                </p>
                <p>
                    The model's softmax outputs are also not calibrated
                    probabilities. A high prediction score should not
                    be interpreted as a guaranteed likelihood of correctness.
                </p>
            </div>
        </div>

        <div class="section">
            <div class="kicker">07 / PROJECT NOTES</div>
            <h3>Independent research project</h3>
            <p>
                APEX is an independent fan and research project
                developed for educational and experimental purposes.
                It is not affiliated with, endorsed by, or associated
                with Formula 1, the FIA, or any Formula 1 team.
            </p>
            <p>
                <strong>DATA SOURCE</strong> · FastF1
                (unofficial Python library)
            </p>
            <p>
                <strong>MODEL</strong> · PyTorch · One-dimensional
                Convolutional Neural Network
            </p>
            <p>
                <strong>SCOPE</strong> · 2024 Formula 1 telemetry ·
                Driver identification
            </p>
        </div>

    </div>
    """))
