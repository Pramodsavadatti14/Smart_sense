# config.py

# ---------------- CONFIG ----------------
REQUEST_VARS = ['roll','pitch','yaw','accX','accY','accZ','magX','magY','magZ']

DB_NAME = "har.db"
MODEL_NAME = "model.pkl"

MIN_ROWS_TO_TRAIN = 300
TRAIN_BATCH_SIZE = 200
LAST_TRAIN_FILE = "last_trained_count.txt"

# Detection & smoothing
FALL_DELTA_THRESHOLD = 6.0
SLEEP_STD_THRESHOLD = 0.04
SLEEP_WINDOW = 40

SMOOTH_WINDOW = 5
SMOOTH_REQUIRED = 2

# Polling
PHONE_POLL_SLEEP = 0.15
PRINT_EVERY_N = 6
