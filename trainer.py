# trainer.py
import time
import pickle
import sqlite3
import numpy as np
import pandas as pd

from config import (
    DB_NAME,
    MODEL_NAME,
    MIN_ROWS_TO_TRAIN,
    TRAIN_BATCH_SIZE,
    LAST_TRAIN_FILE
)


def read_last_trained_count():
    try:
        with open(LAST_TRAIN_FILE, "r") as f:
            return int(f.read().strip())
    except Exception:
        return 0


def write_last_trained_count(n):
    try:
        with open(LAST_TRAIN_FILE, "w") as f:
            f.write(str(int(n)))
    except Exception:
        pass


def trainer_loop():
    """
    EXACT SAME trainer behavior as original code.
    Periodically retrains ML model only when enough new rows are available.
    """
    last_trained = read_last_trained_count()

    while True:
        try:
            conn = sqlite3.connect(DB_NAME)
            df = pd.read_sql_query("SELECT * FROM sensor_data", conn)
            conn.close()

            if df is None or df.empty:
                time.sleep(10)
                continue

            total_rows = len(df)
            print(f"✔ dataset.csv rows: {total_rows}")

            # save dataset.csv (same behavior)
            df.to_csv("dataset.csv", index=False)

            # ---- training condition ----
            if (
                total_rows >= MIN_ROWS_TO_TRAIN
                and (total_rows - last_trained) >= TRAIN_BATCH_SIZE
            ):
                print(
                    f"🔁 Training model: total rows {total_rows} "
                    f"(last trained {last_trained})"
                )

                X = df[
                    ['roll','pitch','yaw','accX','accY','accZ']
                ].fillna(0)

                # ⚠ Same auto-labeling logic as original
                y = np.where(X['accZ'] > 9.3, "standing", "moving")

                from sklearn.ensemble import RandomForestClassifier
                model = RandomForestClassifier(
                    n_estimators=100,
                    random_state=42
                )
                model.fit(X, y)

                pickle.dump(model, open(MODEL_NAME, "wb"))

                last_trained = total_rows
                write_last_trained_count(last_trained)

                print("✔ model trained and saved.")

            else:
                print(
                    f"ℹ Not training yet. "
                    f"Need {MIN_ROWS_TO_TRAIN} rows and "
                    f"{TRAIN_BATCH_SIZE} new since last train."
                )

        except Exception as e:
            print("❌ Trainer error:", e)

        time.sleep(30)
