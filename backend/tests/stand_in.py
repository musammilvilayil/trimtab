"""A fast model in place of TabPFN, so the tests need no download and finish in seconds."""

from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def fit(X, y, is_text, seed, members):
    return make_pipeline(SimpleImputer(keep_empty_features=True), StandardScaler(), LogisticRegression()).fit(X, y).predict_proba
