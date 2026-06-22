Final Model Card — MetroPT-3 Predictive Maintenance

Selected Model

LSTM Autoencoder PyTorch optimized for anomaly detection and early warning on MetroPT-3 compressor data.

Input Features

scaled_TP2, scaled_TP3, scaled_H1, scaled_DV_pressure, scaled_Reservoirs, scaled_Oil_temperature, scaled_Motor_current

Windowing

- Effective sampling interval: 10 seconds
- Window size: 60 timesteps
- Window duration: 10.00 minutes
- Stride: 10 timesteps
- Stride duration: 1.67 minutes

Preprocessing

- Feature set: analog sensor features
- Scaling method: RobustScaler
- Training strategy: normal-only training

Final Threshold and Alert Rule

- Threshold percentile: 98.5
- Threshold value: 388.02940949999885
- Minimum consecutive anomaly windows: 4

Final Performance

- Event recall: 1.0000
- Early warning 1h recall: 0.7500
- Early warning 24h recall: 0.7500
- Mean lead time 1h: 20.58 minutes
- False alert groups per day: 0.2895

Final Decision

The optimized LSTM Autoencoder is selected as the final model because it detects all failure events, improves early warning recall, and keeps false alert groups per day lower than the baseline models.