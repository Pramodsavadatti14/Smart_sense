# utils.py
def safe_get_sensor(buf, key):
    try:
        v = buf.get(key, {}).get('buffer', [None])[0]
        return None if v is None else float(v)
    except Exception:
        return None

def device_from_url(url):
    try:
        return url.split('//',1)[1].split('/',1)[0]
    except Exception:
        return None
