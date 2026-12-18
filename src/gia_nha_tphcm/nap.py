"""Mo-dun cung cap cac lop nap du lieu tu tep Parquet va JSON."""

import json
from pathlib import Path
import pandas as pd
import pyarrow.lib as pa_lib

from gia_nha_tphcm.lop_co_so import BoNapDuLieu, LoiDuLieuError


class NapParquet(BoNapDuLieu):
    """Lop doc du lieu tu tep dinh dang Parquet va kiem tra hop le.

    Ke thua `BoNapDuLieu`, su dung `pyarrow` de doc tep `.parquet` va tai su dung
    `kiem_tra_tep_ton_tai`, `kiem_tra_du_lieu` tu lop cha.

    Tham so:
        duong_dan: duong dan toi tep Parquet nguon.
        cot_bat_buoc: danh sach ten cot bat buoc phai co sau khi doc (tuy chon).

    Tra ve:
        Doi tuong NapParquet san sang goi phuong thuc `nap()`.

    Ngoai le:
        LoiDuLieuError: khi tep khong ton tai, hong dinh dang Parquet, rong
            hoac thieu cot bat buoc.
    """

    def nap(self) -> pd.DataFrame:
        """Doc tep Parquet theo duong dan da cau hinh.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Bang du lieu pandas.DataFrame da duoc kiem tra khong rong va du cot.

        Ngoai le:
            LoiDuLieuError: khi tep khong ton tai, hong dinh dang Parquet,
                rong hoac thieu cot bat buoc.
        """
        tep = self.kiem_tra_tep_ton_tai()
        try:
            df = pd.read_parquet(tep, engine="pyarrow")
        except (OSError, ValueError, pa_lib.ArrowException) as loi:
            raise LoiDuLieuError(
                f"Khong the doc tep Parquet '{tep}': {loi}"
            ) from loi

        return self.kiem_tra_du_lieu(df)


class NapJson(BoNapDuLieu):
    """Lop doc du lieu tu tep dinh dang JSON dang mang doi tuong.

    Ke thua `BoNapDuLieu`, doc mang ban ghi JSON UTF-8 thanh DataFrame va tai
    su dung `kiem_tra_tep_ton_tai`, `kiem_tra_du_lieu` tu lop cha.

    Tham so:
        duong_dan: duong dan toi tep JSON nguon.
        cot_bat_buoc: danh sach ten cot bat buoc phai co sau khi doc (tuy chon).

    Tra ve:
        Doi tuong NapJson san sang goi phuong thuc `nap()`.

    Ngoai le:
        LoiDuLieuError: khi tep khong ton tai, sai cu phap JSON, khong phai
            danh sach ban ghi, rong hoac thieu cot bat buoc.
    """

    def nap(self) -> pd.DataFrame:
        """Doc tep JSON theo duong dan da cau hinh.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Bang du lieu pandas.DataFrame da duoc kiem tra khong rong va du cot.

        Ngoai le:
            LoiDuLieuError: khi tep khong ton tai, sai cu phap JSON,
                khong phai danh sach ban ghi, rong hoac thieu cot bat buoc.
        """
        tep = self.kiem_tra_tep_ton_tai()
        try:
            with tep.open("r", encoding="utf-8") as f:
                du_lieu = json.load(f)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as loi:
            raise LoiDuLieuError(
                f"Khong the doc tep JSON '{tep}': {loi}"
            ) from loi

        if not isinstance(du_lieu, list) or not all(
            isinstance(dong, dict) for dong in du_lieu
        ):
            raise LoiDuLieuError(
                f"Noi dung tep JSON '{tep}' phai la danh sach cac doi tuong."
            )

        df = pd.DataFrame(du_lieu)
        return self.kiem_tra_du_lieu(df)


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Nap du lieu tu tep Parquet hoac JSON theo duong dan duoc cung cap.

    Tham so:
        duong_dan: duong dan toi tep du lieu (.parquet hoac .json).

    Tra ve:
        Bang du lieu pandas.DataFrame da duoc kiem tra hop le.

    Ngoai le:
        LoiDuLieuError: khi dinh dang tep khong duoc ho tro, tep thieu,
            rong, hong hoac sai cau truc.
    """
    duong_dan_tep = Path(duong_dan)
    duoi = duong_dan_tep.suffix.lower()
    cac_bo_nap: dict[str, type[BoNapDuLieu]] = {
        ".parquet": NapParquet,
        ".json": NapJson,
    }
    lop_nap = cac_bo_nap.get(duoi)
    if lop_nap is None:
        raise LoiDuLieuError(
            f"Dinh dang tep khong duoc ho tro '{duoi}': {duong_dan_tep}"
        )
    return lop_nap(duong_dan_tep).nap()
