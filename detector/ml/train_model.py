from pathlib import Path

import joblib 
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score

from imblearn.over_sampling import SMOTE
from scipy.sparse import csr_matrix, hstack

try:
    from .features import clean_text, extract_features
except ImportError:
    from features import clean_text, extract_features


# Load Dataset
BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "fake_job_postings.csv"
MODEL_PATH = BASE_DIR / "job_model.pkl"
VECTORIZER_PATH = BASE_DIR / "tfidf.pkl"

df = pd.read_csv(DATA_PATH)
df = df[["description", "fraudulent"]]
df.dropna(inplace=True)

# Clean Text
df["cleaned"] = df["description"].apply(clean_text)

# Extra Features
extra_features = df["cleaned"].apply(extract_features).tolist()
extra_sparse = csr_matrix(extra_features)

# TF-IDF Vectorizer
vectorizer = TfidfVectorizer(
    stop_words="english", max_features=4000, ngram_range=(1, 2)
)

X_text = vectorizer.fit_transform(df["cleaned"])

# Combine TF-IDF + Extra Features
X = hstack([X_text, extra_sparse], format="csr")
y = df["fraudulent"]

# Balance Dataset
smote = SMOTE(random_state=42)
X_resampled, y_resampled = smote.fit_resample(X, y)

# Split Dataset
X_train, X_test, y_train, y_test = train_test_split(
    X_resampled, y_resampled, test_size=0.2, random_state=42
)

# RandomForest Model
model = RandomForestClassifier(
    n_estimators=200, random_state=42, class_weight="balanced"
)

model.fit(X_train, y_train)

# Accuracy
pred = model.predict(X_test)
acc = accuracy_score(y_test, pred)

print("\nTraining Completed!")
print("Accuracy:", acc)

# Save Model + Vectorizer
joblib.dump(model, MODEL_PATH)
joblib.dump(vectorizer, VECTORIZER_PATH)

print(f"Saved: {MODEL_PATH}")
print(f"Saved: {VECTORIZER_PATH}")
