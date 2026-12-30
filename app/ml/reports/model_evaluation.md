# Model Evaluation Report

## 1. Objective

Evaluate and compare multiple regression models for next-month household electricity consumption prediction.

The models evaluated are:
- Naive Baseline
- Linear Regression
- Decision Tree
- Random Forest
- Gradient Boosting

## 2. Dataset Information

- Data source: Cleaned monthly consumption data from PostgreSQL.
- Original monthly records: 115.
- Records after feature engineering: 95.
- Training records: 65.
- Testing records: 30.
- Train-test approach: Chronological split.
- Last training target month: March 2026.
- First testing target month: April 2026.

## 3. Feature Engineering

The following features were used:

- Current month consumption.
- Lag 1: Previous month's consumption.
- Lag 2: Consumption from two months earlier.
- Lag 3: Consumption from three months earlier.

The target variable is next-month electricity consumption.

## 4. Evaluation Metrics

### Mean Absolute Error (MAE)

Measures the average absolute difference between actual and predicted electricity consumption.

Lower MAE indicates better predictions.

### Root Mean Squared Error (RMSE)

Measures prediction error while penalizing larger errors more heavily.

Lower RMSE indicates better predictions.

### R-squared (R2)

Measures how much variation in actual consumption is explained by the model.

A value closer to 1 indicates a better fit. A negative R2 indicates performance worse than predicting the mean of the actual values.

## 5. Holdout Test Results

The models were evaluated using 30 testing records.

| Model | MAE (kWh) | RMSE (kWh) | R2 Score |
|---|---:|---:|---:|
| Naive Baseline | 14.645 | 23.280 | 0.642 |
| Linear Regression | 15.727 | 19.698 | 0.744 |
| Decision Tree | 10.120 | 12.002 | 0.905 |
| Random Forest | 4.940 | 6.384 | 0.973 |
| Gradient Boosting | 11.663 | 15.438 | 0.842 |

### Holdout Test Comparison

Random Forest achieved the best holdout test results:

- Lowest MAE: 4.940 kWh.
- Lowest RMSE: 6.384 kWh.
- Highest R2 score: 0.973.

Based on these test results, Random Forest performed better than the other evaluated models.

## 6. Time-Series Cross-Validation

Three-fold time-series cross-validation was performed using the training data.

Each fold used an expanding training window and two validation months.

### Average Cross-Validation Results

| Model | Average MAE | Average RMSE | Average R2 Score |
|---|---:|---:|---:|
| Naive Baseline | 17.771 | 23.937 | 0.385 |
| Linear Regression | 26.274 | 32.271 | -0.246 |
| Decision Tree | 19.573 | 28.651 | -1.125 |
| Random Forest | 27.378 | 33.195 | -1.195 |
| Gradient Boosting | 30.611 | 37.537 | -1.336 |

### Cross-Validation Observations

- The Naive Baseline achieved the lowest average MAE.
- The Naive Baseline also achieved the highest average R2 score.
- The machine learning models showed considerable variation across validation folds.
- Negative average R2 scores indicate that the models did not consistently generalize well across these validation periods.

## 7. Model Comparison and Observations

The holdout test and cross-validation results show different performance patterns.

- Random Forest performed best on the holdout test dataset.
- The Naive Baseline performed best on average during time-series cross-validation.
- Decision Tree performed better than Linear Regression and Gradient Boosting on the holdout test dataset.
- The difference between holdout test and cross-validation performance indicates that further validation is required.

The dataset contains only 115 original monthly records, and each cross-validation fold contains two validation months. Therefore, the evaluation results should be interpreted cautiously.

## 8. Conclusion

Based on the current holdout test results, Random Forest is the best-performing machine learning model, achieving an MAE of 4.940 kWh, an RMSE of 6.384 kWh, and an R2 score of 0.973.

However, time-series cross-validation produced different results, with the Naive Baseline achieving the lowest average MAE.

Therefore, Random Forest is considered a promising candidate, but its final selection for deployment requires further validation.

The results are preliminary because the dataset is synthetic and relatively small. Evaluation using additional unseen consumption data is recommended before real-world deployment.
