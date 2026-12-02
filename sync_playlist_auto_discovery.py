import os
import re
import time as pytime
import requests
import calendar
from datetime import datetime, date, timedelta, timezone
from github import Github, GithubException

# ==========================
# KONFIGURASI UTAMA
# ==========================
GITHUB_TOKEN = os.getenv('GITHUB_PAT')  # Ambil dari environment variable

# Sumber konten (tanpa footer). Kita akan tambahkan footer sendiri.
SOURCE_URL   = "https://raw.githubusercontent.com/Xaffin/-/refs/heads/main/%E0%B8%A3%E0%B9%88%E0%B8%B3%E0%B8%A3%E0%B8%A7%E0%B8%A2"

# REPO tujuan (Format: "username/repository")
DEST_REPO    = os.getenv("GITHUB_REPOSITORY", "phxnkhlay/iluJ")
GIT_BRANCH   = "main"
COMMIT_MSG   = "Auto update: Sync playlist from source + footer update"
SLEEP_BETWEEN_COMMITS_SEC = 0.7

# Mode expired per FILE NAME (bukan per repo)
EXPIRE_HOUR_LOCAL = 13    # 13:00 WIB
EXPIRE_MINUTE_LOCAL = 0

# Saat expired (global), kita bisa tulis marker ini (opsional)
SYNC_DISABLED_MARKER = ".SYNC_DISABLED"
HONOR_MARKER_EVEN_BEFORE_EXPIRY = False  # set True jika ingin hormati marker walau belum expired

# ==========================
# UTIL TANGGAL & WIB
# ==========================
JAKARTA_TZ = timezone(timedelta(hours=7))

def now_jakarta() -> datetime:
    return datetime.now(tz=JAKARTA_TZ)

def expiry_cutoff(dt: date) -> datetime:
    """Expire pada Hari-H pukul EXPIRE_HOUR_LOCAL:EXPIRE_MINUTE_LOCAL WIB."""
    return datetime(dt.year, dt.month, dt.day, EXPIRE_HOUR_LOCAL, EXPIRE_MINUTE_LOCAL, tzinfo=JAKARTA_TZ)

# ==========================
# PARSER TANGGAL DARI NAMA (FILE)
# ==========================
ID_MONTHS = {
    "JANUARI": 1, "FEBRUARI": 2, "MARET": 3, "APRIL": 4, "MEI": 5, "JUNI": 6,
    "JULI": 7, "AGUSTUS": 8, "SEPTEMBER": 9, "OKTOBER": 10, "NOVEMBER": 11, "DESEMBER": 12
}

def parse_date_from_name(name: str) -> date | None:
    """
    Coba berbagai pola tanggal di NAMA FILE:
    1) DC21NOVEMBER2025 / 21NOVEMBER2025 (DD<BULAN_ID>YYYY) -- case-insensitive
    2) 21-11-2025 | 21_11_2025 | 21.11.2025 | 21/11/2025
    3) 2025-11-21 | 2025_11_21
    4) 8 digit rapat: YYYYMMDD atau DDMMYYYY
    """
    name = name.upper()

    # Pola 1
    m = re.search(r'(\d{1,2})(JANUARI|FEBRUARI|MARET|APRIL|MEI|JUNI|JULI|AGUSTUS|SEPTEMBER|OKTOBER|NOVEMBER|DESEMBER)(\d{4})', name, re.IGNORECASE)
    if m:
        dd = int(m.group(1))
        mm = ID_MONTHS[m.group(2).upper()]
        yyyy = int(m.group(3))
        try:
            return date(yyyy, mm, dd)
        except ValueError:
            pass

    # Pola 2: DD[-_./]MM[-_./]YYYY
    m = re.search(r'(\d{1,2})[-_./](\d{1,2})[-_./](\d{4})', name)
    if m:
        dd = int(m.group(1)); mm = int(m.group(2)); yyyy = int(m.group(3))
        try:
            return date(yyyy, mm, dd)
        except ValueError:
            pass

    # Pola 3: YYYY[-_./]MM[-_./]DD
    m = re.search(r'(\d{4})[-_./](\d{1,2})[-_./](\d{1,2})', name)
    if m:
        yyyy = int(m.group(1)); mm = int(m.group(2)); dd = int(m.group(3))
        try:
            return date(yyyy, mm, dd)
        except ValueError:
            pass

    # Pola 4: 8 digit rapat
    m = re.search(r'(\d{8})', name)
    if m:
        digits = m.group(1)
        # Coba YYYYMMDD
        try:
            yyyy = int(digits[0:4]); mm = int(digits[4:6]); dd = int(digits[6:8])
