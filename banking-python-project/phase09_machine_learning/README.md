# Phase 9 — Machine Learning with scikit-learn

## Concept
Applying supervised and unsupervised learning to the feature tables from Phase 8:
classification (churn, fraud, default), clustering (segmentation), proper evaluation
for imbalanced problems, and model interpretability basics.

## Banking use case
Four classic banking ML problems, each end-to-end (train/validate/evaluate/persist):
1. **Customer churn** — will this customer stop transacting in the next 90 days?
2. **Fraud detection** — is this transaction fraudulent? (severely imbalanced)
3. **Loan default prediction** — will this loan default?
4. **Customer segmentation** — unsupervised clustering into behavioural segments.

## Python implementation
See `solution/`:
- `churn_model.py` — `train_test_split` (time-based, per Phase 8), `Pipeline` with
  `ColumnTransformer` (scaling + encoding), `LogisticRegression` and
  `RandomForestClassifier`, evaluated with ROC-AUC, precision/recall, calibration
- `fraud_model.py` — handles severe class imbalance with `imbalanced-learn`
  (SMOTE or class-weighting), evaluated with precision-recall AUC (not accuracy —
  explain why), threshold tuning against a business cost matrix
- `default_model.py` — gradient boosting (`GradientBoostingClassifier` or similar),
  feature importance, calibration curve, and a simple "reject inference" discussion
- `segmentation_model.py` — `StandardScaler` + `KMeans` (with elbow/silhouette to pick
  k), segment profiling (mean feature values per cluster) into human-readable personas
- `model_registry.py` — simple `joblib` persistence with a versioned filename +
  metadata JSON (train date, metrics, feature list) — a mini "model registry"

## Exercises
1. Build the churn pipeline end-to-end using `sklearn.pipeline.Pipeline` so
   preprocessing and model are one saveable object (no manual re-preprocessing at
   inference time — a classic production bug source).
2. Train the fraud model with and without SMOTE/class-weighting; compare precision-recall
   curves and explain the difference.
3. Tune the default-prediction decision threshold against a simple cost matrix
   (false negative cost > false positive cost) instead of using the default 0.5.
4. Run K-Means on customer features, choose k via silhouette score, and write a
   one-paragraph persona description for each resulting segment.
5. Persist each trained pipeline with `joblib`, plus a metadata JSON; write a loader
   function that reconstructs and scores new data with it.

## Challenges (senior-level stretch)
- Implement k-fold cross-validation with `StratifiedKFold` for the imbalanced fraud
  problem and explain why stratification matters here.
- Add SHAP (or permutation importance as a lighter alternative) to explain individual
  fraud-model predictions — a regulator/analyst will ask "why was this flagged?"
- Simulate model drift: retrain the churn model on an artificially shifted feature
  distribution and detect the drift with a simple population stability index (PSI)
  check before scores silently degrade.

## Testing
`pytest phase09_machine_learning -v` — tests the full pipeline (preprocessing + model)
produces deterministic output given a fixed `random_state`; tests the persisted model
reloads and gives identical predictions to the in-memory model; tests threshold tuning
logic against a small synthetic cost-matrix fixture.

## Senior-level interview questions
1. **Why is accuracy a bad metric for fraud detection?** — with severe class imbalance
   (fraud is rare), a model predicting "never fraud" scores near-100% accuracy while
   being useless; use precision/recall, PR-AUC, or business-cost-weighted metrics.
2. **How do you choose a classification threshold in a real deployment, not just use
   0.5?** — build a cost matrix (cost of false positive vs false negative) and pick the
   threshold that minimizes expected cost, or that meets a target recall/precision the
   business has agreed to.
3. **What's the danger of using `train_test_split` with `shuffle=True` on time-ordered
   behavioural data?** — same leakage issue as Phase 8: it can leak near-future
   information into training and overstate performance versus true future prediction.
4. **How do you validate that a `Pipeline` avoids preprocessing leakage across
   cross-validation folds?** — fit the whole `Pipeline` (scaler, encoder, model)
   inside each CV fold via `cross_val_score`/`cross_validate`, never fit preprocessing
   on the full dataset once beforehand.
5. **How would you monitor a deployed model for degrading performance over time without
   ground-truth labels arriving immediately (e.g. loan default label ish only known
   months later)?** — monitor input feature distribution drift (PSI/KL-divergence) and
   prediction-score distribution drift as early proxies while waiting for delayed
   ground truth to confirm actual performance degradation.
