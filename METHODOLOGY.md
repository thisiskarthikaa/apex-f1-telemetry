**Question:** can a driver be identified from the telemetry of one lap?

**Data:** 2024 race and qualifying car data via FastF1 (an unofficial library). Green-flag, accurate, non-pit, non-deleted laps within 107% of the session's fastest. Speed, throttle, brake, gear and RPM are resampled over distance to [5, 200]. Drivers need at least 100 valid laps.

**Model:** four-block 1D CNN, class-weighted loss, early stopping on validation balanced accuracy. Normalisation uses training laps only.

**Experiments**
- Standard: random stratified laps. Optimistic, because neighbouring laps are very similar.
- Race to qualifying: train on races, test on qualifying. The same circuits appear in both.
- Unseen weekend: whole rounds held out. In 2024 each circuit hosted one round, so this is also the unseen-circuit test; the two cannot be separated.
- Teammate: choose between the two drivers of a team at that round (chance 50%).
- Ablation: retrain without one channel at a time.

Intervals are 95% bootstrap intervals over (round, driver) groups.

**Limitations:** car, setup, fuel, tyres, weather and strategy are confounded with driving style. A high score is not proof of a driving "fingerprint". Softmax scores are not calibrated probabilities.

This is an unofficial fan and research project, not associated with Formula 1.
