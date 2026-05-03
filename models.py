# models.py — model wrapper
import os, pickle

MODEL_NAME = 'model.pkl'

def model_exists():
    return os.path.exists(MODEL_NAME)

def predict_model_label_row(row):
    """row: list of 6 floats -> (label, prob)"""
    if not model_exists():
        return None, 0.0
    try:
        model = pickle.load(open(MODEL_NAME, 'rb'))
        import pandas as pd, numpy as np
        df = pd.DataFrame([row], columns=['roll','pitch','yaw','accX','accY','accZ'])
        if hasattr(model, 'predict_proba'):
            probs = model.predict_proba(df)[0]
            idx = int(np.argmax(probs))
            return model.classes_[idx], float(probs[idx])
        else:
            lab = model.predict(df)[0]
            return lab, 1.0
    except Exception as e:
        print("❌ Model predict error:", e)
        return None, 0.0
