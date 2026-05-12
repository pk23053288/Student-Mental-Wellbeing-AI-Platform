# Student Wellbeing AI Model Card

## Dataset

The primary training source is KaggleHub dataset:

```python
import kagglehub
path = kagglehub.dataset_download("ziya07/student-emotional-and-psychological-state-dataset")
print("Path to dataset files:", path)
```

The trainer can also accept a local CSV or a folder containing a CSV.

## Prediction tasks

The model trains four supervised heads:

1. `stress_score` regression
2. `anxiety_score` regression
3. `stress_level` classification
4. `anxiety_level` classification

If level columns are missing but score columns exist, the trainer derives levels using calibrated bands:

- Low: `<35`
- Moderate: `35–59`
- High: `60–79`
- Critical: `>=80`

If score columns are missing but level columns exist, the trainer creates approximate numeric targets for demo use.

## Model architecture

The trainer uses a tabular ensemble designed for strong performance on structured educational/psychological data:

- Numeric preprocessing: median imputation + standard scaling
- Categorical preprocessing: most-frequent imputation + one-hot encoding
- Regression heads: Random Forest + Extra Trees + Histogram Gradient Boosting voting regressor
- Classification heads: Random Forest + Extra Trees + Histogram Gradient Boosting soft-voting classifier

## Why this design

The dataset is structured/tabular rather than image/audio/text. Tree ensembles generally perform strongly on mixed numeric/categorical tabular data, handle non-linear feature interactions, and remain lightweight enough for local CPU inference.

## Important limitation

This system is a wellbeing risk-screening and analytics project, not a medical diagnosis tool. Any high-risk output should be treated as a signal for human follow-up by parents, teachers, counselors, or qualified professionals.
