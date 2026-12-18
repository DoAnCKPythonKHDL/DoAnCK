"""Mo-dun dinh nghia lop co so va ngoai le cho khau nap du lieu."""

from abc import ABC, abstractmethod
from collections.abc import Sequence
from pathlib import Path
import pandas as pd


class LoiDuLieuError(Exception):
    """Ngoai le phat ra khi tep du lieu thieu, hong, rong hoac sai cau truc.

    Tham so:
        message: thong bao mo ta ro tep, dinh dang hoac cot du lieu bi loi.

    Tra ve:
        Doi tuong ngoai le ke thua tu Exception.

    Ngoai le:
        Khong phat sinh ngoai le phu khi khoi tao.
    """


class BoNapDuLieu(ABC):
    """Lop co so truu tuong quy dinh giao dien chung cho cac bo nap du lieu.

    Cung cap thuoc tinh `duong_dan`, `cot_bat_buoc` va cac phuong thuc dung chung
    `kiem_tra_tep_ton_tai`, `kiem_tra_du_lieu` cho cac lop con (`NapParquet`,
    `NapJson`) cai de phuong thuc truu tuong `nap`.

    Tham so:
        duong_dan: duong dan toi tep du lieu nguon.
        cot_bat_buoc: danh sach ten cot bat buoc phai co trong bang dau ra.

    Tra ve:
        Doi tuong bo nap du lieu ke thua BoNapDuLieu.

    Ngoai le:
        LoiDuLieuError: khi tep nguon thieu, rong, hong hoac thieu cot bat buoc.
    """

    def __init__(
        self,
        duong_dan: str | Path,
        cot_bat_buoc: Sequence[str] | None = None,
    ) -> None:
        """Khoi tao bo nap du lieu voi duong dan tep va danh sach cot bat buoc.

        Tham so:
            duong_dan: duong dan toi tep du lieu nguon.
            cot_bat_buoc: danh sach ten cot can co sau khi nap (tuy chon).

        Tra ve:
            Khong co gia tri tra ve.

        Ngoai le:
            Khong phat sinh ngoai le khi khoi tao.
        """
        self._duong_dan = Path(duong_dan)
        self._cot_bat_buoc: tuple[str, ...] = (
            tuple(cot_bat_buoc) if cot_bat_buoc is not None else ()
        )

    @property
    def duong_dan(self) -> Path:
        """Tra ve doi tuong Path tro toi tep du lieu dang cau hinh.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Doi tuong Path cua tep du lieu.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return self._duong_dan

    @property
    def cot_bat_buoc(self) -> tuple[str, ...]:
        """Tra ve bo ten cot bat buoc phai co trong DataFrame dau ra.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Tuple chua ten cac cot bat buoc.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return self._cot_bat_buoc

    def kiem_tra_tep_ton_tai(self) -> Path:
        """Kiem tra tep du lieu co ton tai va la tep hop le hay khong.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Doi tuong Path cua tep neu hop le.

        Ngoai le:
            LoiDuLieuError: khi tep khong ton tai hoac khong phai tep thuong.
        """
        if not self._duong_dan.is_file():
            raise LoiDuLieuError(f"Khong tim thay tep du lieu: {self._duong_dan}")
        return self._duong_dan

    def kiem_tra_du_lieu(self, df: pd.DataFrame) -> pd.DataFrame:
        """Kiem tra tinh hop le cua DataFrame sau khi doc tu tep.

        Tham so:
            df: bang du lieu pandas.DataFrame vua duoc doc.

        Tra ve:
            Chinh bang du lieu df neu vuot qua cac buoc kiem tra.

        Ngoai le:
            LoiDuLieuError: khi df rong hoac thieu bat ky cot bat buoc nao.
        """
        if df.empty:
            raise LoiDuLieuError(f"Tep du lieu rong (0 dong): {self._duong_dan}")

        if self._cot_bat_buoc:
            cot_thieu = [cot for cot in self._cot_bat_buoc if cot not in df.columns]
            if cot_thieu:
                raise LoiDuLieuError(
                    f"Tep {self._duong_dan} thieu cot bat buoc: {', '.join(cot_thieu)}"
                )

        return df

    @abstractmethod
    def nap(self) -> pd.DataFrame:
        """Doc tep du lieu nguon va tra ve DataFrame da duoc kiem tra.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Bang du lieu pandas.DataFrame hop le.

        Ngoai le:
            LoiDuLieuError: khi tep khong ton tai, sai dinh dang hoac sai cau truc.
        """

    def __repr__(self) -> str:
        """Tra ve chuoi mo ta ngan gon doi tuong bo nap du lieu.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Chuoi bieu dien ten lop va duong dan tep.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return f"{self.__class__.__name__}(duong_dan='{self._duong_dan}')"
