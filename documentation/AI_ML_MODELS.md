# AI and ML plan (no models trained yet)

> Plan only. Nothing in this file is built; the owner asked to leave AI for later (26 Dec 2026).
| Feature | Type | Measure |
| --- | --- | --- |
| Demand forecast | Custom ML (XGBoost vs simple baseline, time-based validation) | MAE |
| Supplier delay | Custom ML | F1 |
| Stockout risk | Rule first, then custom ML | Precision, recall |
| Anomaly detection | Rule first, then ML | Precision, recall |
| Mismatch cause ranking | Rule first, then custom ML on simulated mistakes | Top-1 / top-3 accuracy |
| What-if | Rule-based simulation using the forecast | Checked by worked examples |
| Damage classification | Fine-tuned DL (ResNet or EfficientNet) | Precision, recall |
| Package detection | Pretrained DL, fine-tune if needed (check YOLO licence) | mAP |

Training on Kaggle. Datasets are not chosen yet.
