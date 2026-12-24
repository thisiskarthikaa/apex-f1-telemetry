import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from f1dna import config as C
from f1dna.model import predict
from . import ui


INK = ("#e10600", "#ffffff")


# ============================================================
# TELEMETRY LAB
# ============================================================

def telemetry():
    ui.band("Telemetry lab", "telemetry")

    X, meta = ui.laps()

    if X is None:
        return ui.need_data()

    i = ui.pick(X, meta, "t")

    driver = meta.iloc[i]["Driver"]
    team = meta.iloc[i]["Team"]

    ui.tag(
        driver,
        team,
        f"{meta.iloc[i]['event']}, session "
        f"{meta.iloc[i]['session']}, lap {meta.iloc[i]['lap']}"
    )

    st.subheader("Lap performance")
    ui.stats(ui.lap_stats(X[i]).items())

    st.subheader("Telemetry traces")

    st.caption(
        "Explore the driver's speed, throttle, braking, "
        "gear selection and engine RPM across the lap."
    )

    ui.traces([
        (driver, ui.colour(team), X[i])
    ])


# ============================================================
# DRIVER IDENTIFICATION
# ============================================================

def identify():
    ui.band("Who drove it?", "identify")

    X, meta = ui.laps()
    ck = ui.checkpoint()

    if X is None:
        return ui.need_data()

    if ck is None:
        ui.need_model()
        return

    # --------------------------------------------------------
    # SESSION SCORE INITIALISATION
    # --------------------------------------------------------

    if "identify_stats" not in st.session_state:
        st.session_state["identify_stats"] = {
            "attempts": 0,
            "correct": 0,
            "streak": 0,
            "best_streak": 0,
            "history": []
        }

    stats = st.session_state["identify_stats"]

    # --------------------------------------------------------
    # HEADER
    # --------------------------------------------------------

    st.subheader("APEX · Driver identification")

    st.caption(
        "How well can APEX identify a driver from telemetry alone? "
        "The model receives an anonymous lap, makes its prediction, "
        "and only then is the actual driver revealed."
    )

    # --------------------------------------------------------
    # LIVE SCOREBOARD
    # --------------------------------------------------------

    accuracy = (
        stats["correct"] / stats["attempts"] * 100
        if stats["attempts"] > 0
        else 0
    )

    st.divider()
    st.subheader("APEX performance · This session")

    score_cols = st.columns(5)

    score_cols[0].metric("Attempts", stats["attempts"])
    score_cols[1].metric("Correct identifications", stats["correct"])
    score_cols[2].metric("Session accuracy", f"{accuracy:.1f}%")
    score_cols[3].metric("Current correct streak", f"{stats['streak']} 🔥")
    score_cols[4].metric("Best correct streak", f"{stats['best_streak']} 🏆")

    if stats["attempts"] > 0:
        st.progress(
            accuracy / 100,
            text="APEX session accuracy"
        )
    else:
        st.caption(
            "APEX's session results will appear here after its first "
            "prediction has been evaluated."
        )

    if st.button("RESET SESSION RESULTS", key="identify_reset_stats"):
        st.session_state["identify_stats"] = {
            "attempts": 0,
            "correct": 0,
            "streak": 0,
            "best_streak": 0,
            "history": []
        }
        st.rerun()

    # --------------------------------------------------------
    # EVENT AND SESSION SELECTION
    # --------------------------------------------------------

    st.divider()
    st.subheader("Select a telemetry sample")

    event_col, session_col = st.columns(2)

    events = sorted(meta["event"].dropna().unique())

    event = event_col.selectbox(
        "Grand Prix",
        events,
        key="identify_event"
    )

    event_data = meta[meta["event"] == event]

    sessions = sorted(event_data["session"].dropna().unique())

    session = session_col.selectbox(
        "Session",
        sessions,
        key="identify_session"
    )

    # --------------------------------------------------------
    # DRAW MYSTERY LAP
    # --------------------------------------------------------

    st.divider()

    if st.button(
        "DRAW A MYSTERY LAP",
        type="primary",
        use_container_width=True
    ):
        candidates = np.flatnonzero(
            (
                (meta["event"] == event)
                & (meta["session"] == session)
            ).to_numpy()
        )

        if len(candidates) == 0:
            st.warning(
                "No valid laps are available for this selection."
            )
            return

        mystery_index = int(np.random.choice(candidates))

        st.session_state["identify_mystery_index"] = mystery_index
        st.session_state["identify_mystery_event"] = event
        st.session_state["identify_mystery_session"] = session
        st.session_state["identify_prediction"] = None
        st.session_state["identify_revealed"] = False
        st.session_state["identify_recorded"] = False

        st.rerun()

    # --------------------------------------------------------
    # CHECK ACTIVE MYSTERY LAP
    # --------------------------------------------------------

    active = (
        st.session_state.get("identify_mystery_event") == event
        and st.session_state.get("identify_mystery_session") == session
        and st.session_state.get("identify_mystery_index") is not None
    )

    if not active:
        st.info(
            "Select a Grand Prix and session, then draw a mystery lap."
        )
        return

    i = st.session_state["identify_mystery_index"]

    st.subheader("Mystery lap")

    st.write(
        f"**{event}** · {session} · Lap {meta.iloc[i]['lap']}"
    )

    st.caption(
        "Driver identity hidden. APEX receives telemetry only."
    )

    ui.traces([
        ("Mystery lap", INK[0], X[i])
    ])

    # --------------------------------------------------------
    # IDENTIFICATION
    # --------------------------------------------------------

    if st.session_state.get("identify_prediction") is None:

        if st.button(
            "IDENTIFY THIS DRIVER",
            type="primary",
            use_container_width=True
        ):
            probabilities = predict(ck, X[[i]])[0]

            predicted_index = int(probabilities.argmax())
            guess = ck["classes"][predicted_index]

            st.session_state["identify_prediction"] = {
                "guess": guess,
                "probabilities": probabilities.tolist()
            }

            st.rerun()

        return

    # --------------------------------------------------------
    # PREDICTION RESULT
    # --------------------------------------------------------

    prediction = st.session_state["identify_prediction"]

    guess = prediction["guess"]
    probabilities = np.asarray(prediction["probabilities"])

    team = C.team_of(guess)

    ui.md(
        f'{ui.LIGHTS}'
        f'<div class="reveal" style="--c:{ui.colour(team)}">'
        f'{ui.esc(C.DRIVERS[guess]["name"])}'
        f'</div>'
    )

    st.success("APEX has submitted its prediction.")

    # --------------------------------------------------------
    # DRIVER PROFILE
    # --------------------------------------------------------

    st.subheader("Predicted driver profile")

    left, right = st.columns([2, 3], gap="large")

    with left:
        ui.driver_card(guess, team)

    with right:
        ui.tag(guess, team, team)
        ui.car_card(team)

        st.subheader("Prediction score")

        ui.stats([
            (
                "Maximum softmax score — not calibrated confidence",
                f"{probabilities.max():.1%}"
            )
        ])

    # --------------------------------------------------------
    # TOP PREDICTIONS
    # --------------------------------------------------------

    st.subheader("Top driver predictions")

    st.caption(
        "Scores are model softmax outputs, not calibrated probabilities."
    )

    for k in probabilities.argsort()[::-1][:5]:
        driver_code = ck["classes"][k]
        driver_name = C.DRIVERS[driver_code]["name"]

        st.progress(
            float(probabilities[k]),
            text=f"{driver_name} · {probabilities[k]:.1%}"
        )

    # --------------------------------------------------------
    # REVEAL ACTUAL DRIVER AND RECORD SCORE
    # --------------------------------------------------------

    st.divider()

    if not st.session_state.get("identify_revealed", False):

        st.subheader("Reveal ground truth")

        st.caption(
            "Reveal the actual driver to evaluate whether APEX "
            "identified the lap correctly."
        )

        if st.button(
            "REVEAL ACTUAL DRIVER",
            use_container_width=True
        ):
            actual = meta.iloc[i]["Driver"]
            correct = guess == actual

            if not st.session_state.get("identify_recorded", False):
                stats = dict(st.session_state["identify_stats"])

                stats["attempts"] += 1

                if correct:
                    stats["correct"] += 1
                    stats["streak"] += 1
                    stats["best_streak"] = max(
                        stats["best_streak"],
                        stats["streak"]
                    )
                else:
                    stats["streak"] = 0

                stats["history"] = (
                    stats["history"]
                    + [{
                        "Grand Prix": event,
                        "Session": session,
                        "Lap": int(meta.iloc[i]["lap"]),
                        "APEX prediction": C.DRIVERS[guess]["name"],
                        "Actual driver": C.DRIVERS[actual]["name"],
                        "Result": "Correct" if correct else "Incorrect"
                    }]
                )

                st.session_state["identify_stats"] = stats
                st.session_state["identify_recorded"] = True

            st.session_state["identify_revealed"] = True
            st.rerun()

    else:
        actual = meta.iloc[i]["Driver"]
        correct = guess == actual

        st.subheader("Ground truth")

        if correct:
            st.success(
                f"APEX IDENTIFIED THE DRIVER CORRECTLY — "
                f"{C.DRIVERS[actual]['name']} 🏁"
            )
        else:
            st.error(
                f"APEX MISIDENTIFIED THIS LAP — "
                f"Actual driver: {C.DRIVERS[actual]['name']}"
            )

        # ----------------------------------------------------
        # MODEL SESSION RESULT
        # ----------------------------------------------------

        stats = st.session_state["identify_stats"]

        st.subheader("APEX session result")

        if correct:
            st.markdown(
                f"🔥 **APEX has {stats['streak']} correct "
                f"identifications in a row.**"
            )
        else:
            st.write(
                "APEX's correct-identification streak has ended."
            )

        new_accuracy = stats["correct"] / stats["attempts"] * 100

        st.metric(
            "Overall session accuracy",
            f"{new_accuracy:.1f}%"
        )

        st.caption(
            "This is the interactive session score, not the model's "
            "official held-out test accuracy."
        )

    # --------------------------------------------------------
    # RECENT PREDICTIONS
    # --------------------------------------------------------

    stats = st.session_state["identify_stats"]

    if stats["history"]:
        st.divider()
        st.subheader("Recent predictions")

        history = pd.DataFrame(stats["history"][::-1])

        st.dataframe(
            history,
            use_container_width=True,
            hide_index=True
        )

    # --------------------------------------------------------
    # NEXT MYSTERY LAP
    # --------------------------------------------------------

    st.divider()

    if st.button("NEXT MYSTERY LAP", use_container_width=True):
        candidates = np.flatnonzero(
            (
                (meta["event"] == event)
                & (meta["session"] == session)
            ).to_numpy()
        )

        if len(candidates) > 1:
            candidates = candidates[candidates != i]

        if len(candidates) == 0:
            st.warning("No other mystery laps are available.")
        else:
            new_index = int(np.random.choice(candidates))

            st.session_state["identify_mystery_index"] = new_index
            st.session_state["identify_mystery_event"] = event
            st.session_state["identify_mystery_session"] = session
            st.session_state["identify_prediction"] = None
            st.session_state["identify_revealed"] = False
            st.session_state["identify_recorded"] = False

            st.rerun()


# ============================================================
# TEAMMATE SHOWDOWN
# ============================================================

def showdown():
    ui.band(
        "Teammate showdown",
        "showdown",
        "circuit_Silverstone"
    )

    X, meta = ui.laps()

    if X is None:
        return ui.need_data()

    meta = meta.reset_index(drop=True)

    st.subheader("The teammate battle")

    st.caption(
        "Two drivers. One team. Compare their actual lap telemetry "
        "from the same Grand Prix and session. APEX also evaluates "
        "each lap independently."
    )

    # --------------------------------------------------------
    # EVENT, SESSION AND TEAM SELECTION
    # --------------------------------------------------------

    event_col, session_col, team_col = st.columns(3)

    events = sorted(meta["event"].dropna().unique())

    if not events:
        st.info("No events are available in the telemetry dataset.")
        return

    event = event_col.selectbox(
        "Grand Prix",
        events,
        key="showdown_event"
    )

    event_data = meta[meta["event"] == event]

    sessions = sorted(event_data["session"].dropna().unique())

    if not sessions:
        st.info("No sessions are available for this event.")
        return

    session = session_col.selectbox(
        "Session",
        sessions,
        key="showdown_session"
    )

    session_data = event_data[event_data["session"] == session]

    teams = sorted([
        team
        for team, group in session_data.groupby("Team")
        if group["Driver"].nunique() == 2
        and team in C.TEAMS
    ])

    if not teams:
        st.info(
            "No team has two drivers with valid laps in this "
            "session. Try another Grand Prix or session."
        )
        return

    team = team_col.selectbox(
        "Constructor",
        teams,
        key="showdown_team"
    )

    team_data = session_data[session_data["Team"] == team]

    drivers = sorted(team_data["Driver"].unique())

    if len(drivers) != 2:
        st.warning(
            "This comparison requires exactly two drivers."
        )
        return

    # --------------------------------------------------------
    # DRIVER FACE-OFF
    # --------------------------------------------------------

    st.divider()
    st.header(f"{team} · Driver face-off")

    st.caption(f"{event} · {session} · {team}")

    columns = st.columns(2, gap="large")

    items = []
    selected_laps = []
    selected_indices = []

    colours = [
        ui.colour(team),
        "#ffffff"
    ]

    for j, (col, driver) in enumerate(zip(columns, drivers)):
        with col:
            driver_data = team_data[team_data["Driver"] == driver]

            ui.driver_card(driver, team)

            lap_options = sorted(
                driver_data["lap"].dropna().unique()
            )

            if not lap_options:
                st.warning(f"No valid laps available for {driver}.")
                return

            selected_lap = st.selectbox(
                f"{driver} · Select lap",
                lap_options,
                key=f"showdown_lap_{driver}"
            )

            selected_row = driver_data[
                driver_data["lap"] == selected_lap
            ].iloc[0]

            lap_index = int(selected_row.name)
            lap_data = X[lap_index]

            selected_laps.append(lap_data)
            selected_indices.append(lap_index)

            items.append((driver, colours[j], lap_data))

            st.caption(f"Selected lap: {selected_lap}")

    lap1, lap2 = selected_laps
    name1, name2 = drivers

    # --------------------------------------------------------
    # HEAD-TO-HEAD SCOREBOARD
    # --------------------------------------------------------

    st.divider()
    st.header("Head-to-head scoreboard")

    stats1 = ui.lap_stats(lap1)
    stats2 = ui.lap_stats(lap2)

    rows = []

    for key in stats1:
        value1 = float(stats1[key])
        value2 = float(stats2[key])

        rows.append({
            "Metric": key,
            name1: value1,
            name2: value2,
            "Difference (second − first)": value2 - value1
        })

    comparison = pd.DataFrame(rows)
    display = comparison.copy()

    for column in [name1, name2]:
        display[column] = display[column].map(
            lambda value: f"{value:.1f}"
        )

    display["Difference (second − first)"] = (
        comparison["Difference (second − first)"]
        .map(lambda value: f"{value:+.1f}")
    )

    st.dataframe(
        display,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Differences are calculated as second driver minus first "
        "driver. Higher values are not automatically better: "
        "minimum speed, braking and RPM depend on driving context."
    )

    # --------------------------------------------------------
    # PERFORMANCE SNAPSHOT
    # --------------------------------------------------------

    st.subheader("Performance snapshot")

    snapshot_cols = st.columns(3)

    snapshot_metrics = [
        ("Top speed, km/h", "Maximum recorded speed"),
        (
            "Full throttle, % of lap",
            "Percentage of samples at 98% throttle or above"
        ),
        (
            "Braking, % of lap",
            "Percentage of samples with braking applied"
        )
    ]

    for col, (key, description) in zip(snapshot_cols, snapshot_metrics):
        with col:
            value1 = float(stats1[key])
            value2 = float(stats2[key])

            st.metric(
                key,
                f"{value1:.1f}",
                help=(
                    f"{name1}: {value1:.1f} · "
                    f"{name2}: {value2:.1f}. {description}."
                )
            )

            st.caption(
                f"{name2} − {name1}: {value2 - value1:+.1f}"
            )

    # --------------------------------------------------------
    # SECTOR ANALYSIS
    # --------------------------------------------------------

    st.divider()
    st.header("Lap sector analysis")

    st.caption(
        "The lap is divided into three equal-distance sections. "
        "These are analytical sections, not official FIA timing sectors."
    )

    sector_rows = []

    sector_ranges = np.array_split(np.arange(len(lap1[0])), 3)

    for sector_number, indices in enumerate(sector_ranges, start=1):
        speed1 = float(np.mean(lap1[0][indices]))
        speed2 = float(np.mean(lap2[0][indices]))

        sector_rows.append({
            "Section": f"Section {sector_number}",
            name1: speed1,
            name2: speed2,
            "Difference (second − first)": speed2 - speed1
        })

    sector_frame = pd.DataFrame(sector_rows)
    sector_display = sector_frame.copy()

    for column in [name1, name2]:
        sector_display[column] = sector_display[column].map(
            lambda value: f"{value:.1f} km/h"
        )

    sector_display["Difference (second − first)"] = (
        sector_frame["Difference (second − first)"]
        .map(lambda value: f"{value:+.1f} km/h")
    )

    st.dataframe(
        sector_display,
        use_container_width=True,
        hide_index=True
    )

    sector_figure = go.Figure()

    sector_figure.add_trace(
        go.Bar(
            x=sector_frame["Section"],
            y=sector_frame[name1],
            name=name1,
            marker_color=colours[0]
        )
    )

    sector_figure.add_trace(
        go.Bar(
            x=sector_frame["Section"],
            y=sector_frame[name2],
            name=name2,
            marker_color=colours[1]
        )
    )

    sector_figure.update_layout(
        barmode="group",
        yaxis_title="Average speed (km/h)",
        xaxis_title="Equal-distance lap section",
        hovermode="x unified"
    )

    ui.style(sector_figure, 320)

    # --------------------------------------------------------
    # SPEED DIFFERENCE
    # --------------------------------------------------------

    st.divider()
    st.header("Where does the speed advantage change?")

    st.caption(
        "Positive values mean the first driver has higher speed "
        "at that point. Negative values mean the second driver "
        "has higher speed. This is not cumulative lap-time gain."
    )

    distance = np.linspace(0, 100, len(lap1[0]))
    speed_difference = lap1[0] - lap2[0]

    figure = go.Figure()

    figure.add_trace(
        go.Scatter(
            x=distance,
            y=speed_difference,
            mode="lines",
            fill="tozeroy",
            line=dict(color=colours[0], width=2.5),
            name=f"{name1} − {name2}"
        )
    )

    figure.add_hline(
        y=0,
        line_dash="dash",
        line_color="#ffffff88"
    )

    figure.update_layout(
        xaxis_title="Lap distance (%)",
        yaxis_title="Speed difference (km/h)",
        hovermode="x unified"
    )

    ui.style(figure, 350)

    # --------------------------------------------------------
    # TELEMETRY BATTLE
    # --------------------------------------------------------

    st.divider()
    st.header("Telemetry battle")

    st.caption(
        "Overlay both laps to compare how the drivers use "
        "speed, throttle, braking, gears and engine RPM."
    )

    ui.traces(items)

    # --------------------------------------------------------
    # APEX DRIVER RECOGNITION
    # --------------------------------------------------------

    st.divider()
    st.header("APEX · Driver recognition test")

    st.caption(
        "Can the CNN distinguish the two teammates using "
        "their telemetry? Each selected lap is classified separately."
    )

    ck = ui.checkpoint()

    if ck is None:
        ui.need_model()
        return

    prediction_cols = st.columns(2, gap="large")

    for col, driver, lap_index in zip(
        prediction_cols,
        drivers,
        selected_indices
    ):
        with col:
            st.subheader(driver)

            probabilities = predict(ck, X[[lap_index]])[0]

            predicted_index = int(probabilities.argmax())
            predicted_driver = ck["classes"][predicted_index]
            score = float(probabilities[predicted_index])

            if predicted_driver == driver:
                st.success(
                    f"Correct identification · {predicted_driver}"
                )
            else:
                st.error(
                    f"Misidentified · Predicted {predicted_driver}"
                )

            st.metric("Maximum softmax score", f"{score:.1%}")

            st.caption("Softmax score, not calibrated confidence.")

            top_indices = probabilities.argsort()[::-1][:3]

            st.write("Top predictions")

            for index in top_indices:
                code = ck["classes"][index]
                driver_name = C.DRIVERS[code]["name"]

                st.progress(
                    float(probabilities[index]),
                    text=f"{driver_name} · {probabilities[index]:.1%}"
                )

    # --------------------------------------------------------
    # CHRONOLOGICAL TEAMMATE RESULTS
    # --------------------------------------------------------

    st.divider()
    st.header("Research · Teammate generalisation")

    results = ui.results()

    if results is None:
        ui.need_model()
    else:
        chronological = (
            results.get("experiments", {})
            .get("chronological", {})
        )

        if chronological:
            overall = chronological.get("teammate_accuracy")

            team_accuracy = (
                chronological.get("teammate_by_team", {})
                .get(team)
            )

            result_cols = st.columns(2)

            with result_cols[0]:
                st.metric(
                    "Overall teammate accuracy",
                    "N/A" if overall is None else f"{overall:.1%}"
                )

            with result_cols[1]:
                st.metric(
                    f"{team} teammate accuracy",
                    "N/A" if team_accuracy is None
                    else f"{team_accuracy:.1%}"
                )

            st.caption(
                "These are stored chronological test-set results. "
                "They are separate from the two individual laps "
                "selected above."
            )
        else:
            st.info(
                "Chronological teammate results are unavailable."
            )

    # --------------------------------------------------------
    # INTERPRETATION
    # --------------------------------------------------------

    st.divider()
    st.header("Reading the data")

    st.write(
        "A higher top speed or greater full-throttle percentage "
        "does not automatically indicate a better lap. Braking, "
        "minimum speed and gear changes must be interpreted in "
        "the context of circuit layout, corners and driving strategy."
    )

    st.write(
        "The speed-difference graph describes instantaneous "
        "speed differences, not time gained or lost. The sector "
        "comparison uses equal-distance sections rather than "
        "official FIA timing-sector boundaries."
    )


# ============================================================
# RESEARCH LAB
# ============================================================

def research():
    # No circuit image behind the Research Lab banner.
    ui.band("Research lab", "research")

    results = ui.results()

    # --------------------------------------------------------
    # EXPERIMENT VALIDATION
    # --------------------------------------------------------

    st.header("01 / Experimental overview")

    st.caption(
        "A research environment for evaluating APEX's ability "
        "to identify Formula 1 drivers from telemetry."
    )

    if results is None:
        ui.need_model()

        st.info(
            "Train the model to populate experimental results."
        )
        return

    experiments = results.get("experiments", {})
    metrics = experiments.get("chronological")

    if metrics is None:
        st.warning(
            "The saved results do not contain the chronological "
            "experiment required by this dashboard."
        )
        return

    classes = results.get("classes", [])
    ablation = results.get("ablation", {})
    history = results.get("history", {}).get("chronological", [])

    # --------------------------------------------------------
    # EXPERIMENT DESIGN
    # --------------------------------------------------------

    st.caption(
        "Chronological evaluation · temporal separation "
        "between training, validation and testing."
    )

    train_rounds = results.get("train_rounds", [])
    validation_rounds = results.get("validation_rounds", [])
    test_rounds = results.get("test_rounds", [])

    split_cols = st.columns(3, gap="large")

    split_data = [
        (
            split_cols[0],
            "TRAINING",
            train_rounds,
            metrics.get("train_laps", "N/A"),
            "Model parameter learning"
        ),
        (
            split_cols[1],
            "VALIDATION",
            validation_rounds,
            "N/A",
            "Model selection and monitoring"
        ),
        (
            split_cols[2],
            "TEST",
            test_rounds,
            metrics.get("test_laps", "N/A"),
            "Final evaluation"
        )
    ]

    for col, label, rounds, laps, description in split_data:
        with col:
            st.markdown(f"**{label}**")

            st.metric(
                "Grand Prix rounds",
                ", ".join(map(str, rounds)) if rounds else "N/A"
            )

            st.caption(f"{laps} laps · {description}")

    st.divider()

    # --------------------------------------------------------
    # MODEL ARCHITECTURE
    # --------------------------------------------------------

    st.header("02 / Network architecture")

    st.caption(
        "One-dimensional convolutional neural network "
        "operating on five-channel, 200-point telemetry sequences."
    )

    architecture = [
        ("INPUT", "5 × 200", "Telemetry channels × resampled points"),
        ("CONV BLOCK 01", "32 filters · k7", "Conv1D → BatchNorm → ReLU → MaxPool"),
        ("CONV BLOCK 02", "64 filters · k5", "Conv1D → BatchNorm → ReLU → MaxPool"),
        ("CONV BLOCK 03", "128 filters · k5", "Conv1D → BatchNorm → ReLU → MaxPool"),
        ("CONV BLOCK 04", "128 filters · k3", "Conv1D → BatchNorm → ReLU → MaxPool"),
        ("FEATURE POOL", "8 positions", "Adaptive average pooling"),
        ("CLASSIFIER", "1024 → 128", "Flatten → Dropout 0.4 → Linear → ReLU"),
        ("OUTPUT", f"{len(classes)} classes", "Final linear driver classifier")
    ]

    for index, (label, value, description) in enumerate(architecture):
        col1, col2, col3 = st.columns([1.2, 1, 2.5])

        with col1:
            st.caption(label)

        with col2:
            st.markdown(f"**{value}**")

        with col3:
            st.caption(description)

        if index != len(architecture) - 1:
            st.divider()

    st.caption(
        "All four convolutional blocks include max pooling. "
        "The final classifier produces one logit per driver class."
    )

    st.divider()

    # --------------------------------------------------------
    # PRIMARY MODEL PERFORMANCE
    # --------------------------------------------------------

    st.header("03 / Primary model performance")

    accuracy = float(metrics["accuracy"])
    balanced_accuracy = float(metrics["balanced_accuracy"])
    macro_f1 = float(metrics["macro_f1"])
    precision = float(metrics["precision"])
    recall = float(metrics["recall"])
    teammate_accuracy = metrics.get("teammate_accuracy")

    ci = metrics.get("ci95", [0, 0])
    ci_low, ci_high = float(ci[0]), float(ci[1])

    primary_cols = st.columns(4, gap="large")

    primary_metrics = [
        ("Accuracy", accuracy, "Overall correct predictions"),
        ("Balanced accuracy", balanced_accuracy, "Mean class recall"),
        ("Macro F1", macro_f1, "Unweighted class-level F1"),
        ("Teammate accuracy", teammate_accuracy, "Same-team discrimination")
    ]

    for col, (label, value, description) in zip(primary_cols, primary_metrics):
        with col:
            st.metric(
                label,
                "N/A" if value is None else f"{float(value):.1%}"
            )

            st.caption(description)

    st.subheader("Accuracy uncertainty")

    st.metric(
        "95% cluster-bootstrap confidence interval",
        f"{ci_low:.1%} – {ci_high:.1%}"
    )

    st.caption(
        "The confidence interval is estimated using bootstrap "
        "resampling clustered by Grand Prix round and driver."
    )

    # --------------------------------------------------------
    # PERFORMANCE METRICS
    # --------------------------------------------------------

    st.divider()
    st.header("04 / Classification metrics")

    metric_frame = pd.DataFrame([
        {
            "Metric": "Accuracy",
            "Score": accuracy,
            "Interpretation": "Overall fraction of correct predictions"
        },
        {
            "Metric": "Balanced accuracy",
            "Score": balanced_accuracy,
            "Interpretation": "Average recall across driver classes"
        },
        {
            "Metric": "Macro precision",
            "Score": precision,
            "Interpretation": "Average precision across driver classes"
        },
        {
            "Metric": "Macro recall",
            "Score": recall,
            "Interpretation": "Average recall across driver classes"
        },
        {
            "Metric": "Macro F1",
            "Score": macro_f1,
            "Interpretation": "Harmonic mean of macro precision and recall"
        },
        {
            "Metric": "Chance baseline",
            "Score": float(metrics["chance"]),
            "Interpretation": "Uniform random classification baseline"
        },
        {
            "Metric": "Majority baseline",
            "Score": float(metrics["majority_baseline"]),
            "Interpretation": "Always predict the most common class"
        }
    ])

    metric_display = metric_frame.copy()
    metric_display["Score"] = metric_display["Score"].map(
        lambda value: f"{value:.2%}"
    )

    st.dataframe(
        metric_display,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Macro metrics give every driver equal weight, "
        "rather than allowing drivers with more test laps "
        "to dominate the result."
    )

    # --------------------------------------------------------
    # CONFUSION MATRIX
    # --------------------------------------------------------

    st.divider()
    st.header("05 / Confusion matrix")

    st.caption(
        "A 20 × 20 comparison of actual driver identities "
        "against the CNN's predicted identities."
    )

    confusion = np.asarray(metrics["confusion"])

    if confusion.shape == (len(classes), len(classes)):

        confusion_mode = st.radio(
            "Matrix display",
            ["Raw lap counts", "Normalised by actual driver"],
            horizontal=True,
            key="research_confusion_mode"
        )

        if confusion_mode == "Raw lap counts":
            matrix_data = confusion
            colour_title = "Test laps"
        else:
            row_totals = confusion.sum(axis=1, keepdims=True)

            matrix_data = np.divide(
                confusion,
                row_totals,
                out=np.zeros_like(confusion, dtype=float),
                where=row_totals != 0
            )

            colour_title = "Recall"

        figure = px.imshow(
            matrix_data,
            x=classes,
            y=classes,
            labels={
                "x": "Predicted driver",
                "y": "Actual driver",
                "color": colour_title
            },
            color_continuous_scale=[
                "#0c0e12",
                "#e10600",
                "#ffffff"
            ],
            aspect="auto"
        )

        figure.update_layout(
            height=700,
            xaxis_side="bottom",
            hovermode="closest"
        )

        ui.style(figure, 700)

        st.caption(
            "The diagonal represents correct classifications. "
            "Off-diagonal cells represent driver misidentifications."
        )

        st.subheader("Inspect an individual driver")

        selected_code = st.selectbox(
            "Actual driver",
            classes,
            format_func=lambda code: (
                f"{code} · {C.DRIVERS[code]['name']}"
                if code in C.DRIVERS else code
            ),
            key="research_confusion_driver"
        )

        driver_index = classes.index(selected_code)
        driver_counts = confusion[driver_index]

        driver_total = int(driver_counts.sum())
        correct = int(driver_counts[driver_index])

        driver_precision_data = metrics["per_class"].get(
            selected_code, {}
        )

        prediction_frame = pd.DataFrame({
            "Predicted driver": classes,
            "Laps": driver_counts.astype(int)
        })

        prediction_frame = prediction_frame[
            prediction_frame["Laps"] > 0
        ].sort_values("Laps", ascending=False)

        prediction_frame["Share of actual driver's laps"] = (
            prediction_frame["Laps"] / driver_total
            if driver_total else 0
        )

        driver_cols = st.columns(3)

        with driver_cols[0]:
            st.metric("Test laps", driver_total)

        with driver_cols[1]:
            st.metric("Correct predictions", correct)

        with driver_cols[2]:
            st.metric(
                "Driver recall",
                f"{correct / driver_total:.1%}"
                if driver_total else "N/A"
            )

        st.dataframe(
            prediction_frame,
            use_container_width=True,
            hide_index=True
        )

        if driver_precision_data:
            st.caption(
                f"Precision: {driver_precision_data.get('precision', 0):.1%} "
                f"· Recall: {driver_precision_data.get('recall', 0):.1%} "
                f"· F1: {driver_precision_data.get('f1-score', 0):.1%}"
            )

    else:
        st.warning(
            "The confusion matrix dimensions do not match "
            "the saved driver classes."
        )

    # --------------------------------------------------------
    # DRIVER-LEVEL PERFORMANCE
    # --------------------------------------------------------

    st.divider()
    st.header("06 / Driver-level performance")

    st.caption(
        "Classification performance varies between drivers. "
        "These results help identify which identities the model "
        "recognises reliably and which remain difficult."
    )

    per_class = metrics.get("per_class", {})
    driver_rows = []

    for code in classes:
        values = per_class.get(code)

        if not isinstance(values, dict):
            continue

        if "f1-score" not in values:
            continue

        driver_name = (
            C.DRIVERS[code]["name"]
            if code in C.DRIVERS
            else code
        )

        driver_rows.append({
            "Code": code,
            "Driver": driver_name,
            "Precision": float(values["precision"]),
            "Recall": float(values["recall"]),
            "F1-score": float(values["f1-score"]),
            "Test laps": int(values["support"])
        })

    if driver_rows:
        driver_frame = pd.DataFrame(driver_rows)

        driver_frame = driver_frame.sort_values(
            "F1-score",
            ascending=False
        )

        best_driver = driver_frame.iloc[0]
        weakest_driver = driver_frame.iloc[-1]

        best_cols = st.columns(2)

        with best_cols[0]:
            st.metric(
                "Highest driver F1",
                f"{best_driver['F1-score']:.1%}"
            )
            st.caption(
                f"{best_driver['Driver']} · {best_driver['Code']}"
            )

        with best_cols[1]:
            st.metric(
                "Lowest driver F1",
                f"{weakest_driver['F1-score']:.1%}"
            )
            st.caption(
                f"{weakest_driver['Driver']} · {weakest_driver['Code']}"
            )

        figure = go.Figure()

        figure.add_trace(
            go.Bar(
                x=driver_frame["Code"],
                y=driver_frame["F1-score"],
                name="F1-score",
                marker_color="#e10600",
                hovertemplate="%{x}<br>F1: %{y:.1%}<extra></extra>"
            )
        )

        figure.update_layout(
            height=400,
            xaxis_title="Driver",
            yaxis_title="F1-score",
            yaxis=dict(range=[0, 1]),
            hovermode="x"
        )

        ui.style(figure, 400)

        st.subheader("Complete driver classification report")

        driver_display = driver_frame.copy()

        for column in ["Precision", "Recall", "F1-score"]:
            driver_display[column] = driver_display[column].map(
                lambda value: f"{value:.1%}"
            )

        st.dataframe(
            driver_display,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("Per-driver classification results are unavailable.")

    # --------------------------------------------------------
    # EVENT-LEVEL PERFORMANCE
    # --------------------------------------------------------

    st.divider()
    st.header("07 / Performance across circuits")

    per_event = metrics.get("per_event", {})

    if per_event:
        event_frame = pd.DataFrame([
            {
                "Grand Prix round": str(event),
                "Accuracy": float(score)
            }
            for event, score in per_event.items()
        ])

        event_frame = event_frame.sort_values("Grand Prix round")

        figure = px.bar(
            event_frame,
            x="Grand Prix round",
            y="Accuracy",
            text=event_frame["Accuracy"].map(
                lambda value: f"{value:.1%}"
            ),
            color_discrete_sequence=["#e10600"]
        )

        figure.update_layout(
            height=380,
            yaxis_title="Accuracy",
            xaxis_title="Test event",
            yaxis=dict(range=[0, 1])
        )

        ui.style(figure, 380)

        st.dataframe(
            event_frame,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("Per-event results are not available.")

    # --------------------------------------------------------
    # TEAMMATE GENERALISATION
    # --------------------------------------------------------

    st.divider()
    st.header("08 / Teammate discrimination")

    st.caption(
        "Can the network distinguish between two drivers "
        "who share the same constructor?"
    )

    teammate_by_team = metrics.get("teammate_by_team", {})

    if teammate_by_team:
        team_rows = []

        for team, score in teammate_by_team.items():
            if score is not None:
                team_rows.append({
                    "Constructor": team,
                    "Teammate accuracy": float(score),
                    "Chance baseline": 0.5,
                    "Difference from chance": float(score) - 0.5
                })

        if team_rows:
            team_frame = pd.DataFrame(team_rows)

            team_frame = team_frame.sort_values(
                "Teammate accuracy",
                ascending=False
            )

            figure = go.Figure()

            figure.add_trace(
                go.Bar(
                    x=team_frame["Constructor"],
                    y=team_frame["Teammate accuracy"],
                    name="Teammate accuracy",
                    marker_color="#e10600"
                )
            )

            figure.add_hline(
                y=0.5,
                line_dash="dash",
                line_color="#ffffff88",
                annotation_text="50% chance baseline"
            )

            figure.update_layout(
                height=400,
                yaxis_title="Accuracy",
                yaxis=dict(range=[0, 1]),
                xaxis_title="Constructor"
            )

            ui.style(figure, 400)

            team_display = team_frame.copy()

            for column in [
                "Teammate accuracy",
                "Chance baseline",
                "Difference from chance"
            ]:
                team_display[column] = team_display[column].map(
                    lambda value: (
                        f"{value:+.1%}"
                        if column == "Difference from chance"
                        else f"{value:.1%}"
                    )
                )

            st.dataframe(
                team_display,
                use_container_width=True,
                hide_index=True
            )

    else:
        st.info("Team-level teammate results are unavailable.")

    st.caption(
        "The 50% baseline assumes a balanced two-driver "
        "classification task. This metric is distinct from "
        "the overall 20-class driver identification accuracy."
    )

    # --------------------------------------------------------
    # TRAINING DYNAMICS
    # --------------------------------------------------------

    st.divider()
    st.header("09 / Training dynamics")

    st.caption(
        "Track how the model learned during training "
        "and how its validation performance evolved."
    )

    if history:
        history_frame = pd.DataFrame(history)

        if "epoch" not in history_frame.columns:
            history_frame["epoch"] = np.arange(
                1, len(history_frame) + 1
            )

        if "loss" in history_frame.columns:
            loss_figure = px.line(
                history_frame,
                x="epoch",
                y="loss",
                markers=True,
                color_discrete_sequence=["#e10600"]
            )

            loss_figure.update_layout(
                height=330,
                xaxis_title="Epoch",
                yaxis_title="Training loss"
            )

            st.subheader("Training loss")
            ui.style(loss_figure, 330)

        if "val_balanced_accuracy" in history_frame.columns:
            validation_figure = px.line(
                history_frame,
                x="epoch",
                y="val_balanced_accuracy",
                markers=True,
                color_discrete_sequence=["#ffffff"]
            )

            validation_figure.update_layout(
                height=330,
                xaxis_title="Epoch",
                yaxis_title="Validation balanced accuracy",
                yaxis=dict(range=[0, 1])
            )

            st.subheader("Validation balanced accuracy")
            ui.style(validation_figure, 330)

    else:
        st.info("Training history is not available.")

    # --------------------------------------------------------
    # FEATURE ABLATION
    # --------------------------------------------------------

    st.divider()
    st.header("10 / Telemetry feature ablation")

    st.caption(
        "Leave-one-channel-out experiment: each channel is "
        "removed individually, and a new model is trained "
        "using the remaining channels."
    )

    if ablation:
        baseline_metrics = {
            "Accuracy": accuracy,
            "Balanced accuracy": balanced_accuracy,
            "Macro F1": macro_f1,
            "Teammate accuracy": teammate_accuracy
        }

        ablation_rows = []

        for channel, values in ablation.items():
            row = {"Removed channel": channel}

            for label, key in [
                ("Accuracy", "accuracy"),
                ("Balanced accuracy", "balanced_accuracy"),
                ("Macro F1", "macro_f1"),
                ("Teammate accuracy", "teammate_accuracy")
            ]:
                score = values.get(key)
                baseline = baseline_metrics[label]

                row[label] = (
                    float(score)
                    if score is not None
                    else np.nan
                )

                row[f"{label} change (pp)"] = (
                    (float(score) - float(baseline)) * 100
                    if score is not None and baseline is not None
                    else np.nan
                )

            ablation_rows.append(row)

        ablation_frame = pd.DataFrame(ablation_rows)

        st.subheader("Effect of removing each channel")

        st.caption(
            "Negative changes indicate performance degradation "
            "relative to the full five-channel model."
        )

        ablation_display = ablation_frame[
            [
                "Removed channel",
                "Accuracy",
                "Accuracy change (pp)",
                "Balanced accuracy",
                "Macro F1",
                "Teammate accuracy"
            ]
        ].copy()

        for column in [
            "Accuracy",
            "Balanced accuracy",
            "Macro F1",
            "Teammate accuracy"
        ]:
            ablation_display[column] = ablation_display[column].map(
                lambda value: (
                    f"{value:.1%}" if pd.notna(value) else "N/A"
                )
            )

        ablation_display["Accuracy change (pp)"] = (
            ablation_display["Accuracy change (pp)"].map(
                lambda value: (
                    f"{value:+.2f}"
                    if pd.notna(value)
                    else "N/A"
                )
            )
        )

        st.dataframe(
            ablation_display,
            use_container_width=True,
            hide_index=True
        )

        st.subheader("Accuracy change against full model")

        figure = go.Figure()

        figure.add_trace(
            go.Bar(
                x=ablation_frame["Removed channel"],
                y=ablation_frame["Accuracy change (pp)"],
                marker_color="#e10600",
                name="Accuracy change",
                hovertemplate=(
                    "%{x}<br>%{y:+.2f} percentage points"
                    "<extra></extra>"
                )
            )
        )

        figure.add_hline(
            y=0,
            line_dash="dash",
            line_color="#ffffff88"
        )

        figure.update_layout(
            height=380,
            xaxis_title="Removed telemetry channel",
            yaxis_title="Accuracy change (percentage points)",
            showlegend=False
        )

        ui.style(figure, 380)

        st.subheader("Comparison across evaluation metrics")

        metric_comparison = go.Figure()

        for label in [
            "Accuracy",
            "Balanced accuracy",
            "Macro F1",
            "Teammate accuracy"
        ]:
            metric_comparison.add_trace(
                go.Bar(
                    x=ablation_frame["Removed channel"],
                    y=ablation_frame[label],
                    name=label
                )
            )

        metric_comparison.update_layout(
            barmode="group",
            height=420,
            yaxis_title="Score",
            yaxis=dict(range=[0, 1]),
            xaxis_title="Removed channel"
        )

        ui.style(metric_comparison, 420)

        st.caption(
            "Each ablation model was retrained with the same "
            "training and validation split and the same random "
            "seed as the primary model. These are single-run "
            "comparisons, not multi-seed estimates."
        )

    else:
        st.info("No feature ablation results are available.")

    # --------------------------------------------------------
    # METHODOLOGY AND LIMITATIONS
    # --------------------------------------------------------

    st.divider()
    st.header("11 / Methodology and limitations")

    with st.expander("Dataset and evaluation protocol"):
        st.write(
            "The experiment uses chronological separation of "
            "Grand Prix rounds. Training, validation and test "
            "data are separated by event rather than randomly "
            "mixing laps across the entire dataset."
        )

        st.write(
            "This makes the evaluation more informative about "
            "performance on later events than a random-lap split, "
            "although it does not establish generalisation to "
            "other seasons or all circuit conditions."
        )

    with st.expander("Potential confounding factors"):
        st.write(
            "Driver identity may be associated with car "
            "performance, constructor characteristics, circuit "
            "layout, weather, tyre condition, fuel load and "
            "race strategy."
        )

        st.write(
            "Consequently, high classification performance "
            "does not independently prove that the CNN has "
            "learned a driver's unique driving style."
        )

    with st.expander("Experimental limitations"):
        st.write(
            "The current saved experiment uses a single random "
            "seed. Results may vary with different initial "
            "weights and training conditions."
        )

        st.write(
            "The ablation experiment also uses a single seed. "
            "Repeated runs and uncertainty estimates are needed "
            "before drawing strong conclusions about the "
            "relative importance of individual channels."
        )

    with st.expander("Future research directions"):
        st.write(
            "Potential extensions include multi-seed evaluation, "
            "additional seasons, independent circuit testing, "
            "driver-level error analysis and controlled "
            "investigation of car and team confounding."
        )

    st.caption(
        "APEX RESEARCH · CHRONOLOGICAL DRIVER IDENTIFICATION"
    )