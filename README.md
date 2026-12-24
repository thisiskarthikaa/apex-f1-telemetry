# APEX — F1 Driver DNA 🏎️

[**Live Demo — APEX F1 Driver DNA**](https://apex-f1-telemetry.streamlit.app/)

APEX is a machine learning project that explores driver identification through Formula 1 telemetry. It uses real-world racing data to investigate whether differences in speed, throttle, braking, gear usage and engine RPM can help distinguish one driver from another.

A **1D Convolutional Neural Network (CNN)** is trained on processed lap telemetry to classify laps into 20 driver categories. The project combines time-series modelling, telemetry analysis and interactive visualization in a single platform.

## Features

- **Driver Identification** — Predicts the driver category associated with a lap's telemetry.
- **Telemetry Lab** — Explores driving signals through interactive visualizations.
- **Teammate Showdown** — Challenges the model to distinguish between teammates.
- **Research Lab** — Provides model evaluation, confusion matrices, per-driver metrics, training history and feature ablation analysis.

## Dataset & Model

| Component | Details |
|---|---|
| Data source | FastF1 |
| Season | 2024 Formula 1 |
| Processed data | 8,150 laps |
| Input features | Speed, throttle, brake, gear and RPM |
| Input shape | 5 channels × 200 time steps |
| Architecture | 1D Convolutional Neural Network |
| Framework | PyTorch |
| Classification | 20 driver classes |

### Evaluation Strategy

The dataset is divided chronologically by race rounds rather than randomly:

- **Training:** Rounds 1–4
- **Validation:** Round 5
- **Testing:** Rounds 6–7

This approach evaluates the model on later races, providing a more meaningful assessment of its ability to generalize across the season.

## Technology Stack

- **Programming:** Python, HTML, CSS
- **Machine Learning:** PyTorch, scikit-learn
- **Data Processing:** NumPy, Pandas
- **Data Acquisition:** FastF1
- **Visualization:** Plotly
- **Web Application:** Streamlit
- **Version Control:** Git, GitHub

## Skills Demonstrated

- Data acquisition and handling of real-world telemetry data
- Data cleaning, preprocessing and feature engineering
- Time-series data preparation and analysis
- Deep learning and CNN model development
- Multi-class classification
- Model training, validation and testing
- Model evaluation and performance analysis
- Confusion matrix and feature ablation analysis
- Interactive data visualization and dashboard development
- Front-end styling and web application development
- Experiment organization and version control

## Limitations

APEX is an experimental machine learning project, not a definitive driver identification system. Its predictions are limited to the driver classes represented in the training data. The model may also learn circuit-specific, seasonal or car-related patterns alongside individual driving characteristics.

The results should therefore be interpreted as an exploration of telemetry-based classification, not proof of a unique driving signature.

## Documentation

For the complete experimental design, model architecture, preprocessing pipeline and evaluation methodology, see [METHODOLOGY.md](METHODOLOGY.md).