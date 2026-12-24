
import json
import random

import numpy as np
import pandas as pd
import torch

from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    precision_recall_fscore_support,
    confusion_matrix,
    classification_report,
)

from . import config as C, data
from .model import DriverCNN, predict


# ============================================================
# CHRONOLOGICAL EXPERIMENT
# ============================================================

TRAIN_ROUNDS = [1, 2, 3, 4]
VALIDATION_ROUNDS = [5]
TEST_ROUNDS = [6, 7]


def splits(meta, name="chronological"):
    """Return chronological train, validation and test indices."""

    if name != "chronological":
        raise ValueError(f"Unsupported split: {name}")

    rounds = meta["round"].astype(int).to_numpy()

    tr = np.flatnonzero(np.isin(rounds, TRAIN_ROUNDS))
    va = np.flatnonzero(np.isin(rounds, VALIDATION_ROUNDS))
    te = np.flatnonzero(np.isin(rounds, TEST_ROUNDS))

    if not len(tr) or not len(va) or not len(te):
        raise ValueError("One or more chronological splits are empty.")

    # Ensure weekends never overlap.
    train_rounds = set(rounds[tr])
    val_rounds = set(rounds[va])
    test_rounds = set(rounds[te])

    assert not train_rounds & val_rounds
    assert not train_rounds & test_rounds
    assert not val_rounds & test_rounds

    # Every retained driver must exist in all three splits.
    train_drivers = set(meta.iloc[tr]["Driver"])
    val_drivers = set(meta.iloc[va]["Driver"])
    test_drivers = set(meta.iloc[te]["Driver"])

    classes = set(meta["Driver"])

    for label, present in [
        ("training", train_drivers),
        ("validation", val_drivers),
        ("testing", test_drivers),
    ]:
        missing = sorted(classes - present)

        if missing:
            raise ValueError(
                f"Drivers missing from {label}: {missing}"
            )

    return tr, va, te


# ============================================================
# MODEL TRAINING
# ============================================================

def fit(X, y, tr, va, classes, channels, epochs, seed=None):
    """Train a CNN using a specified random seed."""

    if seed is None:
        seed = C.SEED

    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)

    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"  Device: {dev}")

    Z = torch.tensor(X[:, channels], dtype=torch.float32)

    # Fit normalisation using training data only.
    mean = Z[tr].mean((0, 2), keepdim=True)
    std = Z[tr].std((0, 2), keepdim=True) + 1e-6

    Z = (Z - mean) / std
    t = torch.tensor(y, dtype=torch.long)

    net = DriverCNN(len(channels), len(classes)).to(dev)

    counts = np.bincount(y[tr], minlength=len(classes))

    weights = len(tr) / (
        len(classes) * np.maximum(counts, 1)
    )

    lossf = torch.nn.CrossEntropyLoss(
        torch.tensor(weights, dtype=torch.float32, device=dev)
    )

    opt = torch.optim.AdamW(
        net.parameters(),
        lr=1e-3,
        weight_decay=1e-3
    )

    best = -1
    state = None
    hist = []
    wait = 0

    for ep in range(epochs):

        net.train()
        total = 0.0

        shuffled = np.random.permutation(tr)

        for b in torch.tensor(
            shuffled, dtype=torch.long
        ).split(128):

            if len(b) < 2:
                continue

            opt.zero_grad()

            loss = lossf(
                net(Z[b].to(dev)),
                t[b].to(dev)
            )

            loss.backward()
            opt.step()

            total += loss.item() * len(b)

        # Validation: test data is never used for model selection.
        net.eval()
        predictions = []

        with torch.no_grad():

            for b in np.array_split(
                va,
                max(1, int(np.ceil(len(va) / 512)))
            ):

                if len(b) == 0:
                    continue

                pred = net(
                    Z[torch.tensor(b, dtype=torch.long)].to(dev)
                ).argmax(1)

                predictions.append(pred.cpu())

        p = torch.cat(predictions).numpy()

        score = balanced_accuracy_score(y[va], p)
        epoch_loss = total / len(tr)

        hist.append({
            "epoch": ep + 1,
            "loss": epoch_loss,
            "val_balanced_accuracy": float(score),
        })

        print(
            f"  Epoch {ep + 1:02d} | "
            f"loss {epoch_loss:.4f} | "
            f"validation balanced accuracy {score:.4f}"
        )

        if score > best:
            best = score
            wait = 0

            state = {
                k: v.detach().cpu().clone()
                for k, v in net.state_dict().items()
            }

        else:
            wait += 1

        if wait >= 8:
            print("  Early stopping.")
            break

    if state is None:
        raise RuntimeError("Training did not produce a valid checkpoint.")

    return {
        "state": state,
        "mean": mean,
        "std": std,
        "classes": classes,
        "channels": channels,
    }, hist


# ============================================================
# CLUSTER BOOTSTRAP CONFIDENCE INTERVAL
# ============================================================

def interval(correct, groups, n=1000, seed=None):
    """95% bootstrap CI clustered by (round, driver)."""

    if seed is None:
        seed = C.SEED

    correct = np.asarray(correct, dtype=float)
    groups = np.asarray(groups)

    rng = np.random.default_rng(seed)

    _, g = np.unique(groups, return_inverse=True)

    hit = np.bincount(g, weights=correct)
    size = np.bincount(g)

    samples = rng.integers(
        0,
        len(size),
        size=(n, len(size))
    )

    scores = (
        hit[samples].sum(axis=1)
        / size[samples].sum(axis=1)
    )

    return np.percentile(scores, [2.5, 97.5]).tolist()


# ============================================================
# EVALUATION
# ============================================================

def evaluate(ck, X, meta, tr, te, seed=None):

    if seed is None:
        seed = C.SEED

    classes = ck["classes"]

    P = predict(ck, X[te])
    m = meta.iloc[te].reset_index(drop=True)

    y = np.array([
        classes.index(d)
        for d in m["Driver"]
    ])

    p = P.argmax(axis=1)

    precision, recall, f1, _ = precision_recall_fscore_support(
        y,
        p,
        labels=np.arange(len(classes)),
        average="macro",
        zero_division=0,
    )

    # --------------------------------------------------------
    # Teammate identification
    # --------------------------------------------------------

    mates = meta.groupby(
        ["round", "Team"]
    )["Driver"].unique().to_dict()

    hits = []
    groups_teammate = []
    team_results = {}

    for row, (r, team, driver) in enumerate(
        zip(m["round"], m["Team"], m["Driver"])
    ):

        pair = [
            classes.index(d)
            for d in mates[(r, team)]
            if d in classes
        ]

        if len(pair) != 2:
            continue

        predicted_driver = pair[
            int(P[row, pair].argmax())
        ]

        correct = predicted_driver == classes.index(driver)

        hits.append(correct)
        groups_teammate.append(f"{r}-{driver}")

        team_results.setdefault(team, []).append(correct)

    # --------------------------------------------------------
    # Confidence intervals and baselines
    # --------------------------------------------------------

    groups = (
        m["round"].astype(str)
        + "-"
        + m["Driver"]
    ).to_numpy()

    train_labels = [
        classes.index(d)
        for d in meta.iloc[tr]["Driver"]
    ]

    majority_class = np.bincount(
        train_labels,
        minlength=len(classes)
    ).argmax()

    majority_baseline = float(
        (y == majority_class).mean()
    )

    return {
        "accuracy": float(accuracy_score(y, p)),

        "ci95": interval(y == p, groups, seed=seed),

        "balanced_accuracy": float(
            balanced_accuracy_score(y, p)
        ),

        "precision": float(precision),
        "recall": float(recall),
        "macro_f1": float(f1),

        "chance": 1 / len(classes),
        "majority_baseline": majority_baseline,

        "teammate_accuracy": (
            float(np.mean(hits)) if hits else None
        ),

        "teammate_ci95": (
            interval(hits, groups_teammate, seed=seed)
            if hits else None
        ),

        "per_event": {
            str(k): float(g.mean())
            for k, g in pd.Series(y == p).groupby(
                m["event"].to_numpy()
            )
        },

        "teammate_by_team": {
            k: float(np.mean(v))
            for k, v in team_results.items()
        },

        "train_laps": int(len(tr)),
        "test_laps": int(len(te)),

        "confusion": confusion_matrix(
            y,
            p,
            labels=np.arange(len(classes))
        ).tolist(),

        "per_class": classification_report(
            y,
            p,
            labels=np.arange(len(classes)),
            target_names=classes,
            output_dict=True,
            zero_division=0,
        ),
    }


# ============================================================
# MAIN EXPERIMENT
# ============================================================

def run(epochs=40, ablation=True, seed=None):

    if seed is None:
        seed = C.SEED

    X, meta = data.load()

    if X is None:
        raise SystemExit(
            "No processed data. Run scripts/preprocess.py first."
        )

    # --------------------------------------------------------
    # Identify drivers present in ALL three chronological splits.
    # --------------------------------------------------------

    rounds = meta["round"].astype(int)

    train_drivers = set(
        meta.loc[rounds.isin(TRAIN_ROUNDS), "Driver"]
    )

    validation_drivers = set(
        meta.loc[rounds.isin(VALIDATION_ROUNDS), "Driver"]
    )

    test_drivers = set(
        meta.loc[rounds.isin(TEST_ROUNDS), "Driver"]
    )

    eligible = sorted(
        train_drivers
        & validation_drivers
        & test_drivers
    )

    excluded = sorted(
        set(meta["Driver"].unique()) - set(eligible)
    )

    if len(eligible) < 2:
        raise ValueError(
            "Not enough drivers appear in all three splits."
        )

    # Filter metadata and telemetry together.
    keep = meta["Driver"].isin(eligible).to_numpy()

    X = X[keep]
    meta = meta.loc[keep].reset_index(drop=True)

    classes = eligible

    y = np.array([
        classes.index(d)
        for d in meta["Driver"]
    ])

    # Now every retained driver is present in every split.
    tr, va, te = splits(meta)

    C.ART.mkdir(parents=True, exist_ok=True)

    print("\n" + "=" * 60)
    print("APEX — CHRONOLOGICAL DRIVER IDENTIFICATION")
    print("=" * 60)

    print("Seed:", seed)
    print("Drivers:", len(classes))
    print("Excluded drivers:", excluded or "None")

    print("Training rounds:", TRAIN_ROUNDS)
    print("Validation rounds:", VALIDATION_ROUNDS)
    print("Test rounds:", TEST_ROUNDS)

    print("Training laps:", len(tr))
    print("Validation laps:", len(va))
    print("Test laps:", len(te))

    print("Classes:", classes)

    results = {
        "experiment": "chronological",
        "seed": seed,
        "train_rounds": TRAIN_ROUNDS,
        "validation_rounds": VALIDATION_ROUNDS,
        "test_rounds": TEST_ROUNDS,
        "excluded_drivers": excluded,
        "classes": classes,
        "experiments": {},
        "history": {},
        "ablation": {},
    }

    # --------------------------------------------------------
    # Primary five-channel model
    # --------------------------------------------------------

    channels = list(range(5))

    print("\nPRIMARY MODEL")
    print("-" * 60)

    ck, history = fit(
        X, y, tr, va,
        classes, channels, epochs,
        seed=seed
    )

    metrics = evaluate(
        ck, X, meta, tr, te,
        seed=seed
    )

    results["experiments"]["chronological"] = metrics
    results["history"]["chronological"] = history

    ck["test_rounds"] = TEST_ROUNDS
    ck["train_rounds"] = TRAIN_ROUNDS
    ck["validation_rounds"] = VALIDATION_ROUNDS

    torch.save(ck, C.ART / "model.pt")

    # Save a small test-set demo for the dashboard.
    demo = (
        meta.iloc[te]
        .groupby(["Driver", "session"])
        .head(3)
        .index.to_numpy()
    )

    data.save(
        C.ART / "demo_laps.npz",
        X[demo],
        meta.iloc[demo]
    )

    # --------------------------------------------------------
    # Channel ablation
    # --------------------------------------------------------

    if ablation:

        print("\nCHANNEL ABLATION")
        print("-" * 60)

        for k, channel_name in enumerate(C.CHANNELS):

            selected = [
                j for j in range(5)
                if j != k
            ]

            print(f"\nWithout {channel_name}")

            ablation_ck, _ = fit(
                X, y, tr, va,
                classes, selected, epochs,
                seed=seed
            )

            ablation_metrics = evaluate(
                ablation_ck, X, meta, tr, te,
                seed=seed
            )

            results["ablation"][channel_name] = {
                key: ablation_metrics[key]
                for key in [
                    "accuracy",
                    "balanced_accuracy",
                    "macro_f1",
                    "teammate_accuracy",
                ]
            }

    # --------------------------------------------------------
    # Save results
    # --------------------------------------------------------

    (C.ART / "results.json").write_text(
        json.dumps(results, indent=2)
    )

    print("\n" + "=" * 60)
    print("EXPERIMENT COMPLETE")
    print("=" * 60)

    print("Test accuracy:", round(metrics["accuracy"], 4))
    print(
        "Test balanced accuracy:",
        round(metrics["balanced_accuracy"], 4)
    )
    print("Test macro F1:", round(metrics["macro_f1"], 4))
    print("Teammate accuracy:", metrics["teammate_accuracy"])

    print("\nSaved:")
    print(C.ART / "model.pt")
    print(C.ART / "demo_laps.npz")
    print(C.ART / "results.json")
