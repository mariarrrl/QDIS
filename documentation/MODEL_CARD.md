# QDIS — Machine Learning Model Card

## Intended Use

Educational and portfolio demonstration of
predictive quality analytics.

## Model Types

- Dummy classification baselines
- Logistic Regression
- Random Forest classification
- Isolation Forest anomaly detection

## Prediction Targets

1. Next-measurement out-of-specification outcome.
2. CAPA deadline failure.
3. Unusual measurement behavior.

## Evaluation Design

Chronological holdout evaluation.

Training labels must be available before the
temporal split date.

Preprocessing is fitted on training records.

## Classification Results

| Task | Model | Accuracy | Precision | Recall | F1 | ROC_AUC | PR_AUC |
| --- | --- | --- | --- | --- | --- | --- | --- |
| NC_Prediction | Dummy Baseline | 0.9706 | 0.0 | 0.0 | 0.0 | 0.5 | 0.0294 |
| NC_Prediction | Logistic Regression | 0.6322 | 0.0462 | 0.5849 | 0.0856 | 0.6285 | 0.0535 |
| NC_Prediction | Random Forest | 0.8067 | 0.0597 | 0.3774 | 0.1031 | 0.6763 | 0.0763 |
| CAPA_Delay | Dummy Baseline | 0.6744 | 0.6744 | 1.0 | 0.8056 | 0.5 | 0.6744 |
| CAPA_Delay | Logistic Regression | 0.4651 | 0.65 | 0.4483 | 0.5306 | 0.4901 | 0.6976 |
| CAPA_Delay | Random Forest | 0.5116 | 0.7222 | 0.4483 | 0.5532 | 0.5246 | 0.7141 |

## Anomaly Detection Results

| Train_Records | Test_Records | Detected_Anomalies | Anomaly_Rate | OOS_Records | Anomaly_OOS_Overlap | Temporal_Cutoff |
| --- | --- | --- | --- | --- | --- | --- |
| 7400 | 1900 | 93 | 0.0489 | 55 | 50 | 2026-03-23 |

## Explainability

Permutation feature importance is used to evaluate
changes in average precision after feature shuffling.

Feature importance does not establish causal relationships.

## Observed Limitations

The NC prediction task demonstrates limited
discrimination and low positive-class F1 scores.

The CAPA classification models do not demonstrate
sufficient predictive performance relative to the
baseline.

Anomaly detection identifies unusual observations,
but anomalies are not necessarily confirmed defects.

Model scores are not calibrated risk probabilities.

## Deployment Status

Research and demonstration only.

No model is approved for industrial deployment.

External validation, calibration, prospective testing,
drift monitoring and qualified oversight are required
before operational use.
