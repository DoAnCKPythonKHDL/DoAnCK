"""Cau hinh duong dan thu muc src cho bo kiem thu pytest."""

import sys
from pathlib import Path

THU_MUC_SRC = str(Path(__file__).resolve().parent.parent / "src")
if THU_MUC_SRC not in sys.path:
    sys.path.insert(0, THU_MUC_SRC)
