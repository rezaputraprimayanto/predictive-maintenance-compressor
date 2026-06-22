# RADAR — Rapid Anomaly Detection & Asset Reliability

Predictive Maintenance Dashboard for MetroPT-3 Compressor Anomaly Detection

## Overview

RADAR is a full-stack predictive maintenance monitoring dashboard designed to monitor compressor sensor data from the MetroPT-3 dataset. The dashboard supports simulated real-time monitoring, anomaly detection, anomaly history, root cause analysis, recommended corrective actions, PDF report generation, and email notification.

This system is developed as a prototype/research implementation using historical MetroPT-3 CSV data streamed as simulated real-time sensor data. The system uses a PyTorch LSTM Autoencoder model to detect abnormal operating patterns, calculate anomaly ratio, generate anomaly reports, and support maintenance decision-making.

## Dataset: MetroPT-3

* Dataset name: MetroPT-3 Dataset
* Source: UCI Machine Learning Repository
* Dataset DOI: https://doi.org/10.24432/C5VW3R
* Domain: Predictive maintenance for railway compressor systems
* Equipment: Air Production Unit (APU) compressor installed on a metro train
* Data type: Multivariate time-series sensor data
* Number of data points: 1,516,948
* Time period: February to August 2020
* Effective sampling rate used in this project: approximately 0.1 Hz or one record every 10 seconds
* Dataset purpose: anomaly detection, failure prediction, and remaining useful life prediction

The dataset contains analog and digital sensor signals collected from the compressor of a metro train.

## Sensor Features

Analog sensors used by the model:

| Feature | Description | Unit |
| --- | --- | --- |
| TP2 | Pressure measured at the compressor | bar |
| TP3 | Pressure generated at the pneumatic panel | bar |
| H1 | Pressure drop during the discharge of the cyclonic separator filter | bar |
| DV_pressure | Pressure drop generated during air dryer tower discharge | bar |
| Reservoirs | Downstream pressure of the reservoirs | bar |
| Oil_temperature | Oil temperature of the compressor | °C |
| Motor_current | Current of one phase of the three-phase motor | A |

Digital sensors available in the dataset but not used in the final model:

| Feature | Description |
| --- | --- |
| COMP | Electrical signal of the compressor air intake valve |
| DV_eletric | Electrical signal that controls the compressor outlet valve |
| TOWERS | Electrical signal indicating the active air dryer tower |
| MPG | Electrical signal related to compressor load start |
| LPS | Low pressure signal |
| Pressure_switch | Signal detecting discharge in air-drying towers |
| Oil_level | Signal indicating low oil level |
| Caudal_impulse | Pulse signal related to airflow amount |

## Failure Information

The MetroPT-3 dataset is unlabeled at the row level, but it provides failure reports that can be used as ground truth for evaluating anomaly detection and failure prediction.

| Event | Start Time | End Time | Failure Type | Severity |
| --- | --- | --- | --- | --- |
| 1 | 2020-04-18 00:00 | 2020-04-18 23:59 | Air leak | High stress |
| 2 | 2020-05-29 23:30 | 2020-05-30 06:00 | Air leak | High stress |
| 3 | 2020-06-05 10:00 | 2020-06-07 14:30 | Air leak | High stress |
| 4 | 2020-07-15 14:30 | 2020-07-15 19:00 | Air leak | High stress |

## Model

The final anomaly detection model is a PyTorch LSTM Autoencoder trained on normal operating patterns.

Model configuration:

* Model type: LSTM Autoencoder
* Framework: PyTorch
* Scaler: RobustScaler
* Input features: TP2, TP3, H1, DV_pressure, Reservoirs, Oil_temperature, Motor_current
* Window size: 60 time steps
* Stride: 10 time steps
* Effective sampling interval: 10 seconds
* Window duration: approximately 10 minutes
* Inference interval: approximately 100 seconds
* Threshold value: 388.02940949999885
* Threshold percentile: 98.5
* Minimum consecutive anomaly windows: 4
* Anomaly ratio formula:

```text
anomaly_ratio = reconstruction_error / threshold_value × 100
```

Status interpretation:

| Anomaly Ratio | Status |
| ---: | --- |
| < 80% | Normal |
| 80% – <100% | Warning |
| 100% – 130% | Anomaly |
| > 130% | Critical |

## Final Model Performance

| Metric | Value |
| --- | ---: |
| Event Recall | 1.00 |
| Early Warning Recall, 1-hour window | 0.75 |
| Early Warning Recall, 24-hour window | 0.75 |
| Mean Lead Time | 0.3431 hours, approximately 20.58 minutes |
| False Alert Groups per Day | 0.2895 |
| Detected Failure Events | 4 / 4 |
| Failure Events Detected Before Failure | 3 / 4 |

The optimized LSTM Autoencoder detected all four reported failure events. It provided early warnings for three out of four failure events, with an average lead time of approximately 20.58 minutes before failure and a low false alert group rate.

## Dashboard Features

* Simulated real-time MetroPT-3 sensor monitoring
* Real-time anomaly detection using PyTorch LSTM Autoencoder
* Current anomaly ratio and system status
* Time-series anomaly ratio graph with 100% threshold
* Equipment sensor parameter visualization
* Anomaly history table
* Anomaly detail view
* Top contributing variables
* Rule-based root cause diagnosis
* Recommended corrective actions
* PDF anomaly report generation
* Automated email notification
* Email notification logs
* Configurable email notification settings
* Simulation start, pause, and reset controls

## System Architecture

```text
MetroPT-3 CSV
      ↓
Streaming Simulator
      ↓
Sensor Buffer
      ↓
Preprocessing and Scaling
      ↓
PyTorch LSTM Autoencoder
      ↓
Reconstruction Error
      ↓
Anomaly Ratio
      ↓
Alert Rule Engine
      ↓
Database Logging
      ↓
Dashboard Visualization
      ↓
Rule-Based Diagnosis
      ↓
PDF Report Generator
      ↓
Email Notification Service
```

## Technology Stack

Frontend:
* Next.js
* TypeScript
* Tailwind CSS
* Recharts

Backend:
* FastAPI
* SQLAlchemy
* SQLite

Machine Learning:
* PyTorch
* scikit-learn
* numpy
* pandas
* joblib

Reporting:
* ReportLab

Notification:
* SMTP email service

## Project Structure

```text
radar-dashboard/
├── backend/
│   ├── app/
│   ├── storage/
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── app/
│   ├── components/
│   ├── lib/
│   └── package.json
├── data/
│   ├── raw/
│   └── processed/
├── models/
│   ├── lstm_autoencoder_pytorch.pt
│   ├── robust_scaler.pkl
│   └── final_model_deployment_config.json
└── README.md
```

## Dataset Placement

The MetroPT-3 CSV file should be placed at:

```text
data/raw/metropt3.csv
```

The CSV file is not included in the repository due to its large size. Users should download it from the UCI Machine Learning Repository.

## Model Files

Trained model artifacts should be placed in:

```text
models/
```

Expected model files:

```text
models/lstm_autoencoder_pytorch.pt
models/robust_scaler.pkl
models/final_model_deployment_config.json
```

## Installation

Backend:

```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

## Environment Variables

`.env` example:

```env
APP_NAME=RADAR
DATABASE_URL=sqlite:///./radar.db

SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USERNAME=your_email@example.com
SMTP_PASSWORD=your_password
SMTP_FROM_EMAIL=radar@example.com
SMTP_USE_TLS=true

EMAIL_NOTIFICATION_ENABLED=false
PDF_REPORT_ENABLED=true
```

## API Overview

Dashboard:
* GET /api/dashboard/summary
* GET /api/dashboard/current-status
* GET /api/dashboard/anomaly-trend

Simulation:
* POST /api/simulation/start
* POST /api/simulation/pause
* POST /api/simulation/reset
* GET /api/simulation/status

Sensors:
* GET /api/sensors/latest
* GET /api/sensors/history

Predictions:
* GET /api/predictions/latest
* GET /api/predictions/history
* POST /api/predictions/run

Anomalies:
* GET /api/anomalies
* GET /api/anomalies/{id}
* POST /api/anomalies/{id}/acknowledge
* POST /api/anomalies/{id}/resolve

Reports:
* GET /api/reports
* GET /api/reports/{id}/download
* POST /api/reports/generate/{anomaly_event_id}

Email:
* GET /api/email/logs
* POST /api/email/resend/{anomaly_event_id}
* POST /api/email/test

Settings:
* GET /api/settings
* PUT /api/settings

## Citation

If you use the MetroPT-3 dataset, please cite the dataset and the related paper.

Dataset citation:

```text
Davari, N., Veloso, B., Ribeiro, R. P., & Gama, J. (2021). MetroPT-3 Dataset [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5VW3R
```

Paper citation:

```text
Veloso, B., Ribeiro, R. P., Gama, J., & Pereira, P. M. (2022). The MetroPT dataset for predictive maintenance. Scientific Data, 9, 764. https://doi.org/10.1038/s41597-022-01877-3
```

Related introductory paper:

```text
Davari, N., Veloso, B., Ribeiro, R. P., Pereira, P. M., & Gama, J. (2021). Predictive maintenance based on anomaly detection using deep learning for air production unit in the railway industry. 2021 IEEE 8th International Conference on Data Science and Advanced Analytics (DSAA).
```

## License and Dataset Usage

* This project is for research and educational purposes.
* The MetroPT-3 dataset is provided by the UCI Machine Learning Repository.
* The dataset is licensed under Creative Commons Attribution 4.0 International (CC BY 4.0).
* Users must cite the dataset and original authors when using the dataset.

## Disclaimer

This project is a prototype predictive maintenance monitoring system based on historical MetroPT-3 data. For real industrial deployment, model validation, system integration, cybersecurity, safety compliance, and domain expert review are required.
