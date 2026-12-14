import re
import numpy as np
from sklearn.metrics import f1_score

# ==========================================
# KONSTANTA BERSAMA
# ==========================================

SPAM_KW_M1 = [
    'free','click','unsubscribe','offer','winner','won',
    'urgent','immediately','guarantee','bonus','prize','cash',
    'congratulations','selected','limited','exclusive','deal',
    'discount','save','earn','income','money','profit',
    'investment','million','percent','verify','account',
    'password','security','bank','credit','loan',
    'pharmacy','pills','medication','weight','diet',
    'buy now','order now','act now','click here',
    'this is not spam','you have been selected',
]

SPAM_KW_M2 = [
    'free','click','unsubscribe','offer','winner','won',
    'urgent','immediately','guarantee','bonus','prize','cash',
    'congratulations','selected','limited','exclusive','deal',
    'discount','save','earn','income','money','profit',
    'investment','million','percent','risk','verify',
    'account','password','bank','credit','loan',
    'pharmacy','pills','medication','weight','diet',
]

UI_SPAM_KW = SPAM_KW_M1 + [
    'reward', 'redeem', 'expires', 'action-packed', 'tickets', 
    'bonuses', 'collaboration', 'secure', 'premium', 'worth', 'celebrate'
]

HAM_PLATFORMS = [
    'facebook','google','mozilla','firefox','instagram',
    'twitter','linkedin','microsoft','apple','amazon',
    'youtube','github','whatsapp','telegram','zoom',
    'netflix','spotify','dropbox','slack','notion',
]

# ==========================================
# FUNGSI PEMROSESAN BERSAMA
# ==========================================

def preprocess(text: str) -> str:
    """Preprocessing teks email: case folding, tokenisasi khusus, cleansing."""
    text = str(text).lower()
    text = re.sub(r'http\S+|www\S+',  ' urltoken ',   text)
    text = re.sub(r'\S+@\S+',         ' emailtoken ', text)
    text = re.sub(r'\$[\d,]+',        ' pricetoken ', text)
    text = re.sub(r'\b\d{5,}\b',      ' longnum ',    text)
    text = re.sub(r'\b\d+\b',         ' numtoken ',   text)
    text = re.sub(r'[^a-zA-Z\s]',     ' ',            text)
    return ' '.join(w for w in text.split() if len(w) > 1)


def extra_features_m1(raw_text: str) -> list:
    """Ekstraksi 57 fitur untuk Metode 1."""
    text    = str(raw_text)
    lower   = text.lower()
    length  = max(len(text), 1)
    words   = text.split()
    n_words = max(len(words), 1)

    upper_count    = sum(1 for c in text if c.isupper())
    all_caps_words = sum(1 for w in words if w.isupper() and len(w) > 1)
    html_tags      = len(re.findall(r'<[^>]+>', text))
    excl_count     = text.count('!')
    url_count      = len(re.findall(r'http\S+|www\S+', lower))
    email_count    = len(re.findall(r'\S+@\S+', lower))

    feats = [
        min(length / 3000, 1.0),
        excl_count / length,
        text.count('$') / length,
        text.count('?') / length,
        upper_count / length,
        all_caps_words / n_words,
        min(url_count / 5, 1.0),
        email_count / n_words,
        min(html_tags / 20, 1.0),
        int(excl_count > 3),
        int(upper_count / length > 0.3),
        min(n_words / 500, 1.0),
        int(any(p in lower for p in HAM_PLATFORMS)),
    ]
    for kw in SPAM_KW_M1:
        feats.append(int(kw in lower))
    return feats


def extra_features_m2(raw_text: str) -> list:
    """Ekstraksi 51 fitur untuk Metode 2."""
    text    = str(raw_text)
    lower   = text.lower()
    length  = max(len(text), 1)
    words   = text.split()
    n_words = max(len(words), 1)

    upper_count    = sum(1 for c in text if c.isupper())
    all_caps_words = sum(1 for w in words if w.isupper() and len(w) > 1)
    html_tags      = len(re.findall(r'<[^>]+>', text))
    excl_count     = text.count('!')
    url_count      = len(re.findall(r'http\S+|www\S+', lower))
    email_count    = len(re.findall(r'\S+@\S+', lower))

    feats = [
        min(length / 3000, 1.0),
        excl_count / length,
        text.count('$') / length,
        text.count('?') / length,
        upper_count / length,
        all_caps_words / n_words,
        min(url_count / 5, 1.0),
        email_count / n_words,
        min(html_tags / 20, 1.0),
        int(excl_count > 3),
        int(upper_count / length > 0.3),
        min(n_words / 500, 1.0),
        int(any(p in lower for p in HAM_PLATFORMS)),
    ]
    for kw in SPAM_KW_M2:
        feats.append(int(kw in lower))
    return feats


# Rentang pencarian threshold per metode, disamakan dengan script skripsi:
#   NB_XGB_PURE.py:265            -> 0.10 .. 0.95
#   NB_XGB_MIX_IMPROVED.py:236    -> 0.15 .. 0.85
# Sebelum audit ini, _shared memakai 0.10-0.95 untuk kedua metode sehingga
# Metode 2 di web tidak identik dengan angka skripsi (laten selama optimum
# validasi masih di dalam [0.15, 0.85], aktif begitu keluar).
THRESHOLD_RANGE_M1 = (0.10, 0.95)
THRESHOLD_RANGE_M2 = (0.15, 0.85)


def find_best_threshold(proba, y_true, lo: float = 0.10, hi: float = 0.95,
                        step: float = 0.01):
    """Pencarian dynamic threshold tuning untuk optimalisasi F1-Score berbobot."""
    best_thresh, best_score = 0.5, -1.0
    for t in np.arange(lo, hi, step):
        pred  = (proba >= t).astype(int)
        score = f1_score(y_true, pred, average='weighted', zero_division=0)
        if score > best_score:
            best_score, best_thresh = score, float(t)
    return float(best_thresh), float(best_score)
