"""Cau hinh duong dan thu muc goc va src cho bo kiem thu pytest."""

import sys
from pathlib import Path

THU_MUC_GOC = Path(__file__).resolve().parent.parent
for duong_dan in (str(THU_MUC_GOC), str(THU_MUC_GOC / "src")):
    if duong_dan not in sys.path:
        sys.path.insert(0, duong_dan)
