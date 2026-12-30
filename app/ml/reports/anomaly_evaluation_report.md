# Anomaly Detection Evaluation Report

## 1. Overview

The anomaly detection system uses five separate Isolation Forest models,
one for each electricity meter.

Evaluation is performed against synthetically generated event labels.

## 2. Dataset

| Description | Records |
|---|---:|
| Historical interval readings | 350,400 |
| Training interval readings | 205,740 |
| Testing interval readings | 144,660 |
| Training daily records | 2,140 |
| Testing daily records | 1,505 |
| Number of meters | 5 |
| Features | 7 |

## 3. Overall Evaluation Metrics

| Metric | Score |
|---|---:|
| Accuracy | 98.34% |
| Precision | 96.83% |
| Recall | 98.74% |
| F1-score | 97.78% |

### Confusion Matrix

| Actual / Predicted | Normal | Anomaly |
|---|---:|---:|
| Normal | 930 | 18 |
| Anomaly | 7 | 550 |

- True Negative: 930
- False Positive: 18
- False Negative: 7
- True Positive: 550

## 4. Meter-wise Evaluation

| Meter ID | Accuracy | Precision | Recall | F1-score |
|---|---:|---:|---:|---:|
| 1 | 99.00% | 98.18% | 99.08% | 98.63% |
| 3 | 96.68% | 93.91% | 97.30% | 95.58% |
| 4 | 98.34% | 95.80% | 100.00% | 97.85% |
| 5 | 98.67% | 98.26% | 98.26% | 98.26% |
| 6 | 99.00% | 98.17% | 99.07% | 98.62% |

### Meter-wise Confusion Matrices

- Meter 1: [[190, 2], [1, 108]]
- Meter 3: [[183, 7], [3, 108]]
- Meter 4: [[182, 5], [0, 114]]
- Meter 5: [[184, 2], [2, 113]]
- Meter 6: [[191, 2], [1, 107]]

## 5. Month-wise Evaluation

| Month | Records | Actual Events | Detected Anomalies | Precision | Recall | F1-score |
|---|---:|---:|---:|---:|---:|---:|
| Jan 2026 | 155 | 0 | 3 | N/A | N/A | N/A |
| Feb 2026 | 140 | 0 | 5 | N/A | N/A | N/A |
| Mar 2026 | 155 | 142 | 142 | 100.00% | 100.00% | 100.00% |
| Apr 2026 | 150 | 134 | 133 | 99.25% | 98.51% | 98.88% |
| May 2026 | 155 | 143 | 142 | 98.59% | 97.90% | 98.25% |
| Jun 2026 | 150 | 138 | 138 | 98.55% | 98.55% | 98.55% |
| Jul 2026 | 155 | 0 | 1 | N/A | N/A | N/A |
| Aug 2026 | 155 | 0 | 2 | N/A | N/A | N/A |
| Sep 2026 | 150 | 0 | 2 | N/A | N/A | N/A |
| Oct 2026 | 140 | 0 | 0 | N/A | N/A | N/A |

N/A indicates that the month contains no actual positive event labels,
so positive-class precision, recall and F1-score are not informative.

## 6. Observations

- The overall F1-score is 97.78%.
- Meter 1 achieved the highest meter-wise F1-score of 98.63%.
- Meter 3 achieved the lowest meter-wise F1-score of 95.58%.
- Meter 4 achieved 100% recall.
- The model detected 550 out of 557 synthetic event days.
- There were 18 false positives and 7 false negatives.

## 7. Important Limitations

- Evaluation labels represent synthetic events injected by the
  historical reading generator, not verified real-world electrical faults.
- The generator injects additional consumption events only from
  March through June, between 1 PM and 5 PM.
- The reported metrics therefore measure agreement with the synthetic
  event-generation mechanism.
- The testing period was used during model experimentation, so it is
  not a completely untouched final holdout dataset.
- Real-world performance must be validated using independently
  labelled meter data.

## 8. Model Information

Algorithm: Isolation Forest

Number of models: 5 (one per meter)

Parameters:
- n_estimators = 200
- contamination = "auto"
- random_state = 42

Saved model:

app/ml/models/anomaly_isolation_forest.joblib

All five meter models are stored together in this file.

## 9. Conclusion

The anomaly detection pipeline completed successfully.
The five meter-specific models achieved an overall F1-score of 97.78%
against the synthetic event labels.

Meter-wise and month-wise evaluation has also been completed.
The saved models are ready for the next stage of integration and testing.
