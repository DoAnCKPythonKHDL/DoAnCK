"""Mo-dun cung cap cac lop nap du lieu tu tep Parquet va JSON."""

import json
import pandas as pd
import pyarrow.lib as pa_lib

from gia_nha_tphcm.cau_hinh import DocCauHinh
from gia_nha_tphcm.lop_co_so import BoNapDuLieu, LoiDuLieuError


class NapParquet(BoNapDuLieu):
    """Lop doc du lieu tu tep dinh dang Parquet va kiem tra hop le."""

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
    """Lop doc du lieu tu tep dinh dang JSON dang mang doi tuong."""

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


def nap_du_lieu(cau_hinh: DocCauHinh) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Nap dong thoi du lieu tin dang BĐS va du lieu dan so theo cau hinh.

    Tham so:
        cau_hinh: doi tuong DocCauHinh da duoc kiem tra hop le.

    Tra ve:
        Cap (df_tin_dang, df_dan_so) tuong ung voi hai nguon du lieu tho.

    Ngoai le:
        LoiCauHinhError: khi thieu khoa duong dan trong cau_hinh.yaml.
        LoiDuLieuError: khi mot trong hai tep nguon khong doc duoc hoac khong hop le.
    """
    cot_bat_buoc_tin = tuple(cau_hinh.lam_sach.get("cot_bat_buoc", ()))
    phan_tich = cau_hinh.phan_tich
    cot_bat_buoc_dan_so = (
        phan_tich["khoa_phai"],
        *phan_tich.get("cot_tu_nguon_dan_so", ()),
    )

    df_tin_dang = NapParquet(
        cau_hinh.lay_duong_dan("tin_dang_tho"),
        cot_bat_buoc=cot_bat_buoc_tin,
    ).nap()
    df_dan_so = NapJson(
        cau_hinh.lay_duong_dan("dan_so_tho"),
        cot_bat_buoc=cot_bat_buoc_dan_so,
    ).nap()

    return df_tin_dang, df_dan_so
