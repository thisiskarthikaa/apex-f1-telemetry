
import json
import time
import urllib.parse
import urllib.request
import urllib.error

import numpy as np
import pandas as pd

from . import config as C


# ============================================================
# OPENF1 API
# ============================================================

API = "https://api.openf1.org/v1"
_LAST_REQUEST = 0.0


def api_get(endpoint, params=None, retries=4):
    """Fetch historical OpenF1 data with conservative rate limiting."""
    global _LAST_REQUEST

    query = urllib.parse.urlencode(params or {})
    url = f"{API}/{endpoint}"

    if query:
        url += f"?{query}"

    for attempt in range(retries):
        wait = 2.1 - (time.monotonic() - _LAST_REQUEST)

        if wait > 0:
            time.sleep(wait)

        request = urllib.request.Request(
            url,
            headers={"User-Agent": "APEX-F1-Research/1.0"}
        )

        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                _LAST_REQUEST = time.monotonic()

                return json.loads(
                    response.read().decode("utf-8")
                )

        except urllib.error.HTTPError as exc:
            _LAST_REQUEST = time.monotonic()

            if exc.code == 429:
                delay = min(30 * (attempt + 1), 120)
                print(f"  Rate limited. Waiting {delay}s...")
                time.sleep(delay)
                continue

            if exc.code >= 500 and attempt < retries - 1:
                time.sleep(5 * (attempt + 1))
                continue

            raise

        except Exception:
            if attempt == retries - 1:
                raise

            time.sleep(5 * (attempt + 1))

    return []


# ============================================================
# DATA HELPERS
# ============================================================

def team_name(api_name, driver):
    """Map OpenF1 team names to the names used by APEX."""
    name = str(api_name or "").lower()

    for team in C.TEAMS:
        if team.lower() in name:
            return team

    return C.team_of(driver)


def telemetry_distance(car):
    """
    Estimate cumulative distance from speed and timestamps.

    Speed is in km/h.
    Output distance is in metres.
    """

    if len(car) < 50:
        return None, None

    car = (
        car.sort_values("date")
        .drop_duplicates(subset="date")
        .reset_index(drop=True)
    )

    dates = pd.to_datetime(
        car["date"],
        utc=True,
        errors="coerce"
    ).dt.as_unit("ns")

    times = (
        dates.astype("int64")
        .to_numpy(dtype=np.float64) / 1e9
    )

    speed = pd.to_numeric(
        car["speed"],
        errors="coerce"
    ).to_numpy(dtype=float)

    valid = np.isfinite(times) & np.isfinite(speed)

    times = times[valid]
    speed = speed[valid]

    if len(times) < 50:
        return None, None

    dt = np.diff(times)

    if np.any(dt <= 0) or np.any(dt > 1.5):
        return None, None

    distance = np.zeros(len(speed), dtype=np.float64)

    increments = (
        (speed[:-1] + speed[1:]) / 2
    ) * dt / 3.6

    distance[1:] = np.cumsum(increments)

    return distance, times


# ============================================================
# RESAMPLING
# ============================================================

_RESAMPLE_FAILURES = 0


def resample(distance, values, n=C.POINTS):
    """
    Resample one lap to [channels, n].

    Input:
        distance: [samples]
        values:   [samples, 5]

    Output:
        [5, n] or None if validation fails.
    """

    def reject(reason):
        global _RESAMPLE_FAILURES

        if _RESAMPLE_FAILURES < 8:
            print(f"  RESAMPLE REJECTED: {reason}")

        _RESAMPLE_FAILURES += 1
        return None

    d = np.asarray(distance, dtype=float)
    v = np.asarray(values, dtype=float)

    if d.ndim != 1 or v.ndim != 2:
        return reject(
            f"Invalid dimensions: distance={d.shape}, values={v.shape}"
        )

    if len(d) != len(v) or v.shape[1] != 5:
        return reject(
            f"Array mismatch: distance={len(d)}, values={v.shape}"
        )

    valid = (
        np.isfinite(d)
        & np.all(np.isfinite(v), axis=1)
    )

    d = d[valid]
    v = v[valid]

    if len(d) < 50:
        return reject(
            f"Too few finite samples: {len(d)}"
        )

    order = np.argsort(d)

    d = d[order]
    v = v[order]

    d, indices = np.unique(
        d,
        return_index=True
    )

    v = v[indices]

    if len(d) < 50:
        return reject(
            f"Too few unique distances: {len(d)}"
        )

    total_distance = d[-1] - d[0]

    # Convert existing kilometre-scale data to metres.
    # New correctly generated data is already in metres.
    if 2.0 <= total_distance <= 10.0:
        d = d * 1000.0
        total_distance = d[-1] - d[0]

    if total_distance < 2000:
        return reject(
            f"Distance too short: {total_distance:.1f} m"
        )

    gaps = np.diff(d)

    if len(gaps) == 0:
        return reject("No distance intervals")

    if gaps.max() > 0.05 * total_distance:
        return reject(
            f"Large distance gap: {gaps.max():.1f} m "
            f"(lap length {total_distance:.1f} m)"
        )

    grid = np.linspace(
        d[0],
        d[-1],
        n
    )

    output = []

    for channel_index, column in enumerate(v.T):

        good = np.isfinite(column)

        if good.mean() < 0.95:
            return reject(
                f"Channel {channel_index} has "
                f"only {good.mean() * 100:.1f}% valid values"
            )

        output.append(
            np.interp(
                grid,
                d[good],
                column[good]
            )
        )

    output = np.asarray(
        output,
        dtype=np.float32
    )

    limits = np.array([
        380,
        100,
        1,
        8,
        15500
    ])

    if output.min() < 0:
        return reject(
            f"Negative channel value: minimum={output.min():.2f}"
        )

    channel_max = output.max(axis=1)

    if np.any(channel_max > limits):
        return reject(
            f"Channel maximum exceeds limits: {channel_max.tolist()}"
        )

    nearest = np.abs(
        d[None, :] - grid[:, None]
    ).argmin(axis=1)

    for channel in (2, 3):
        output[channel] = v[nearest, channel]

    return output


# ============================================================
# DOWNLOAD
# ============================================================

def download(rounds=None, sessions=("R", "Q")):
    """
    Download 2024 race and qualifying telemetry from OpenF1.

    Output files retain the existing APEX raw-data format.
    """

    C.RAW.mkdir(parents=True, exist_ok=True)
    C.CACHE.mkdir(parents=True, exist_ok=True)

    print(
        f"\nAPEX | OpenF1 historical data | Season {C.YEAR}"
    )

    print("Retrieving event and session information...\n")

    meetings = api_get(
        "meetings",
        {"year": C.YEAR}
    )

    all_sessions = api_get(
        "sessions",
        {"year": C.YEAR}
    )

    if not meetings or not all_sessions:
        raise SystemExit(
            "OpenF1 returned no meeting/session information."
        )

    meeting_lookup = {
        int(m["meeting_key"]): m
        for m in meetings
    }

    race_meetings = sorted(
        {
            int(s["meeting_key"])
            for s in all_sessions
            if s.get("session_name") == "Race"
            and not s.get("is_cancelled", False)
        },
        key=lambda key: meeting_lookup.get(
            key, {}
        ).get("date_start", "")
    )

    round_lookup = {
        key: index + 1
        for index, key in enumerate(race_meetings)
    }

    selected = []

    for session in all_sessions:

        name = session.get("session_name")

        if name not in ("Race", "Qualifying"):
            continue

        meeting_key = int(session["meeting_key"])

        round_number = round_lookup.get(meeting_key)

        if round_number is None:
            continue

        if rounds and round_number not in rounds:
            continue

        code = {
            "Race": "R",
            "Qualifying": "Q"
        }[name]

        if code not in sessions:
            continue

        selected.append(
            (round_number, code, session)
        )

    selected.sort(
        key=lambda item: (item[0], item[1])
    )

    if not selected:
        raise SystemExit(
            "No matching sessions were found."
        )

    print(
        f"Found {len(selected)} sessions to process.\n"
    )

    for round_number, session_code, session in selected:

        output = C.RAW / (
            f"{round_number:02d}_{session_code}.pkl"
        )

        if output.exists():
            print(
                f"SKIP {output.name} (already downloaded)"
            )
            continue

        session_key = int(session["session_key"])
        meeting_key = int(session["meeting_key"])

        meeting = meeting_lookup.get(
            meeting_key,
            {}
        )

        event = meeting.get(
            "meeting_name",
            session.get(
                "circuit_short_name",
                "Unknown event"
            )
        )

        print(
            f"\n{round_number:02d} | {event} | "
            f"{session_code} | session {session_key}"
        )

        try:

            driver_rows = api_get(
                "drivers",
                {"session_key": session_key}
            )

            lap_rows = api_get(
                "laps",
                {"session_key": session_key}
            )

            if not driver_rows or not lap_rows:
                print(
                    "  No driver or lap data available."
                )
                continue

            drivers = {}

            for driver in driver_rows:

                number = int(
                    driver["driver_number"]
                )

                acronym = driver.get(
                    "name_acronym"
                )

                if acronym not in C.DRIVERS:
                    continue

                drivers[number] = {
                    "code": acronym,
                    "team": team_name(
                        driver.get("team_name"),
                        acronym
                    )
                }

            laps = pd.DataFrame(lap_rows)

            if laps.empty:
                continue

            rows = []

            for number, info in sorted(drivers.items()):

                driver_laps = laps[
                    laps.driver_number == number
                ].copy()

                if driver_laps.empty:
                    continue

                driver_laps = driver_laps[
                    driver_laps.is_pit_out_lap != True
                ]

                driver_laps = driver_laps[
                    pd.to_numeric(
                        driver_laps.lap_duration,
                        errors="coerce"
                    ).between(45, 180)
                ]

                if driver_laps.empty:
                    continue

                print(
                    f"  {info['code']} | "
                    f"{len(driver_laps)} candidate laps | "
                    "fetching telemetry..."
                )

                car_rows = api_get(
                    "car_data",
                    {
                        "session_key": session_key,
                        "driver_number": number
                    }
                )

                if not car_rows:
                    print(
                        "    No telemetry returned."
                    )
                    continue

                car = pd.DataFrame(car_rows)

                required = [
                    "date",
                    "speed",
                    "throttle",
                    "brake",
                    "n_gear",
                    "rpm"
                ]

                if not all(
                    key in car.columns
                    for key in required
                ):
                    print(
                        "    Telemetry columns missing."
                    )
                    continue

                car["date"] = pd.to_datetime(
                    car["date"],
                    utc=True,
                    errors="coerce"
                )

                for column in (
                    "speed",
                    "throttle",
                    "brake",
                    "n_gear",
                    "rpm"
                ):
                    car[column] = pd.to_numeric(
                        car[column],
                        errors="coerce"
                    )

                car = (
                    car.dropna(subset=required)
                    .sort_values("date")
                    .drop_duplicates(subset="date")
                    .reset_index(drop=True)
                )

                for _, lap in driver_laps.iterrows():

                    try:

                        start = pd.to_datetime(
                            lap["date_start"],
                            utc=True,
                            errors="coerce"
                        )

                        duration = float(
                            lap["lap_duration"]
                        )

                        if pd.isna(start):
                            continue

                        if not np.isfinite(duration):
                            continue

                        lap_car = car[
                            (
                                car.date
                                >= start - pd.Timedelta(
                                    seconds=0.25
                                )
                            )
                            & (
                                car.date
                                <= start + pd.Timedelta(
                                    seconds=duration + 0.25
                                )
                            )
                        ].copy()

                        if len(lap_car) < 50:
                            continue

                        lap_car = (
                            lap_car.sort_values("date")
                            .drop_duplicates(subset="date")
                            .reset_index(drop=True)
                        )

                        distance, times = telemetry_distance(
                            lap_car
                        )

                        if distance is None:
                            continue

                        if len(times) != len(lap_car):
                            continue

                        values = np.column_stack([
                            lap_car.speed.to_numpy(dtype=float),
                            lap_car.throttle.to_numpy(dtype=float),
                            lap_car.brake.to_numpy(dtype=float) / 100.0,
                            lap_car.n_gear.to_numpy(dtype=float),
                            lap_car.rpm.to_numpy(dtype=float)
                        ])

                        if len(values) != len(distance):
                            continue

                        rows.append({
                            "Driver": info["code"],
                            "Team": info["team"],
                            "round": round_number,
                            "event": event,
                            "session": session_code,
                            "lap": int(
                                lap["lap_number"]
                            ),
                            "distance": distance,
                            "values": values
                        })

                    except Exception as exc:
                        print(
                            f"    Skipped lap "
                            f"{lap.get('lap_number')}: {exc}"
                        )

            if rows:

                pd.DataFrame(rows).to_pickle(
                    output
                )

                print(
                    f"  SAVED {output.name} | "
                    f"{len(rows)} usable telemetry laps"
                )

            else:

                print(
                    "  No usable laps were produced."
                )

        except Exception as exc:

            print(
                f"FAILED round {round_number} "
                f"{session_code}: {exc}"
            )

            print(
                "Run the downloader again to retry this session."
            )


# ============================================================
# PREPROCESS
# ============================================================

def preprocess(min_laps=100):

    global _RESAMPLE_FAILURES
    _RESAMPLE_FAILURES = 0

    files = sorted(
        C.RAW.glob("*.pkl")
    )

    if not files:
        raise SystemExit(
            "No raw data. Run scripts/download.py first."
        )

    frames = [
        pd.read_pickle(file)
        for file in files
    ]

    df = pd.concat(
        frames,
        ignore_index=True
    )

    df = df[
        df.Driver.isin(C.DRIVERS)
    ].reset_index(drop=True)

    if df.empty:
        raise SystemExit(
            "No recognised driver data was found."
        )

    df["length"] = df.distance.map(
        lambda d: (
            np.nanmax(d)
            if len(d)
            else 0
        )
    )

    med = df.groupby(
        "round"
    ).length.transform("median")

    df = df[
        med.notna()
        & (med > 0)
        & (
            (df.length / med - 1).abs()
            < 0.05
        )
    ].reset_index(drop=True)

    X = []
    keep = []

    print(
        f"\nPreprocessing {len(df)} candidate laps..."
    )

    for index, row in df.iterrows():

        result = resample(
            row.distance,
            row["values"]
        )

        if result is not None:
            X.append(result)
            keep.append(index)

    print(
        f"\nResampling rejection count: {_RESAMPLE_FAILURES}"
    )

    if not X:
        raise SystemExit(
            "No valid laps survived preprocessing. "
            "Use the rejection messages above to identify the issue."
        )

    meta = df.loc[
        keep,
        [
            "Driver",
            "Team",
            "round",
            "event",
            "session",
            "lap"
        ]
    ].reset_index(drop=True)

    counts = meta.Driver.value_counts()

    eligible = (
        meta.Driver.map(counts)
        >= min_laps
    )

    C.PROC.mkdir(
        parents=True,
        exist_ok=True
    )

    save(
        C.PROC / "laps.npz",
        np.stack(X)[eligible.to_numpy()],
        meta[eligible]
    )

    print(
        f"\nSaved {int(eligible.sum())} laps | "
        f"{meta[eligible].Driver.nunique()} eligible drivers"
    )

    print(
        "\nDriver lap counts:"
    )

    print(
        meta[eligible]
        .Driver.value_counts()
        .to_string()
    )


# ============================================================
# SAVE / LOAD
# ============================================================

def save(path, X, meta):

    np.savez_compressed(
        path,
        X=X,
        **{
            key: meta[key].to_numpy(
                str
                if meta[key].dtype.kind not in "iu"
                else int
            )
            for key in meta
        }
    )


def load():

    for path in (
        C.PROC / "laps.npz",
        C.ART / "demo_laps.npz"
    ):

        if path.exists():

            data = np.load(path)

            return (
                data["X"],
                pd.DataFrame({
                    key: data[key]
                    for key in data.files
                    if key != "X"
                })
            )

    return None, None
