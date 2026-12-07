"""Mo-dun hop nhat, tinh don gia, tong hop thong ke va tra loi cau hoi phan tich."""

from collections.abc import Sequence
import logging
from pathlib import Path
import numpy as np
import pandas as pd

from gia_nha_tphcm.cau_hinh import DocCauHinh
from gia_nha_tphcm.lop_co_so import LoiDuLieuError

GHI_NHAT_KY = logging.getLogger(__name__)


class BoPhanTich:
    """Lop thuc hien tinh don gia, ghep du lieu dan so va tong hop thong ke."""

    def __init__(self, cau_hinh: DocCauHinh | None = None) -> None:
        """Khoi tao bo phan tich bang quan he chua voi DocCauHinh.

        Tham so:
            cau_hinh: doi tuong DocCauHinh; mac dinh tu tim tep cau_hinh.yaml.

        Tra ve:
            Khong co gia tri tra ve.

        Ngoai le:
            LoiCauHinhError: khi nap tep cau_hinh.yaml mac dinh that bai.
        """
        self._cau_hinh = (
            cau_hinh if cau_hinh is not None else self._tai_cau_hinh_mac_dinh()
        )
        self._nhat_ky_ghep: dict[str, int] = {}

    @staticmethod
    def _tai_cau_hinh_mac_dinh() -> DocCauHinh:
        """Tim va nap tep cau_hinh.yaml tu thu muc hien tai hoac thu muc goc kho."""
        duong_dan = Path("cau_hinh.yaml")
        if not duong_dan.is_file():
            duong_dan = Path(__file__).resolve().parents[2] / "cau_hinh.yaml"
        return DocCauHinh(duong_dan)

    @classmethod
    def tu_tep_cau_hinh(
        cls,
        duong_dan_tep: str | Path = "cau_hinh.yaml",
    ) -> "BoPhanTich":
        """Khoi tao BoPhanTich truc tiep tu duong dan tep cau hinh YAML.

        Tham so:
            duong_dan_tep: duong dan tuong doi toi tep cau_hinh.yaml.

        Tra ve:
            Doi tuong BoPhanTich da gan cau hinh hop le.

        Ngoai le:
            LoiCauHinhError: khi tep cau hinh khong ton tai hoac sai dinh dang.
        """
        return cls(DocCauHinh(duong_dan_tep))

    @property
    def cau_hinh(self) -> DocCauHinh:
        """Tra ve doi tuong DocCauHinh dang duoc BoPhanTich su dung.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Doi tuong DocCauHinh cua bo phan tich.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return self._cau_hinh

    @property
    def cot_don_gia(self) -> str:
        """Tra ve ten cot don gia tren moi met vuong tu cau hinh phan tich.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Chuoi ten cot don gia (vi du 'don_gia_m2').

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return str(self._cau_hinh.phan_tich["cot_don_gia"])

    @property
    def nhat_ky_ghep(self) -> dict[str, int]:
        """Tra ve ban sao thong ke cua lan ghep noi du lieu gan nhat.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Tu dien chua so dong vao, so dong ra va so dong khong khop khoa.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return dict(self._nhat_ky_ghep)

    @staticmethod
    def kiem_tra_bang_dau_vao(
        df: pd.DataFrame,
        cot_bat_buoc: Sequence[str],
        cot_khong_toan_thieu: Sequence[str] = (),
    ) -> None:
        """Kiem tra bang du lieu khong rong, du cot va khong co cot loi toan NaN.

        Tham so:
            df: bang du lieu pandas.DataFrame can xac thuc.
            cot_bat_buoc: danh sach ten cot bat buoc phai ton tai trong df.
            cot_khong_toan_thieu: danh sach ten cot khong duoc chua toan gia tri thieu.

        Tra ve:
            Khong co gia tri tra ve.

        Ngoai le:
            LoiDuLieuError: khi df khong phai DataFrame, bang rong, thieu cot
                bat buoc hoac co cot loi toan gia tri thieu.
        """
        if not isinstance(df, pd.DataFrame):
            raise LoiDuLieuError("Dau vao phan tich phai la pandas.DataFrame.")
        if df.empty:
            raise LoiDuLieuError("Bang du lieu dau vao rong (0 dong).")

        cot_thieu = [cot for cot in cot_bat_buoc if cot not in df.columns]
        if cot_thieu:
            raise LoiDuLieuError(
                f"Bang du lieu thieu cot bat buoc: {', '.join(cot_thieu)}"
            )

        for cot in cot_khong_toan_thieu:
            if cot in df.columns and bool(df[cot].isna().all()):
                raise LoiDuLieuError(
                    f"Cot bat buoc '{cot}' chua toan gia tri thieu."
                )

    def tinh_don_gia(self, df: pd.DataFrame) -> pd.DataFrame:
        """Tinh cot don gia tren moi met vuong bang phep chia vector hoa NumPy.

        Tham so:
            df: bang du lieu da lam sach co chua hai cot 'price' va 'area'.

        Tra ve:
            Ban sao DataFrame co them cot don gia (VNĐ/m2).

        Ngoai le:
            LoiDuLieuError: khi bang rong, thieu cot 'price'/'area', cot toan thieu,
                hoac ton tai gia tri gia/dien tich khong duong hay khong huu han.
        """
        self.kiem_tra_bang_dau_vao(df, ("price", "area"), ("price", "area"))

        gia = pd.to_numeric(df["price"], errors="coerce").to_numpy(dtype=float)
        dien_tich = pd.to_numeric(df["area"], errors="coerce").to_numpy(dtype=float)

        hop_le = (
            np.isfinite(gia)
            & np.isfinite(dien_tich)
            & (gia > 0.0)
            & (dien_tich > 0.0)
        )
        if not bool(np.all(hop_le)):
            so_loi = int(np.size(hop_le) - np.count_nonzero(hop_le))
            raise LoiDuLieuError(
                f"Phat hien {so_loi} dong co 'price' hoac 'area' khong hop le "
                f"(NaN, Inf hoac <= 0) khi tinh '{self.cot_don_gia}'."
            )

        ket_qua = df.copy()
        ket_qua[self.cot_don_gia] = np.divide(gia, dien_tich)
        return ket_qua

    def _dam_bao_cot_don_gia(self, df: pd.DataFrame) -> pd.DataFrame:
        """Dam bao DataFrame co cot don gia hop le (giu nguyen hoac tinh tu price/area)."""
        ten_cot = self.cot_don_gia
        if ten_cot not in df.columns:
            return self.tinh_don_gia(df)

        self.kiem_tra_bang_dau_vao(df, (ten_cot,), (ten_cot,))
        don_gia = pd.to_numeric(df[ten_cot], errors="coerce").to_numpy(dtype=float)
        hop_le = np.isfinite(don_gia) & (don_gia > 0.0)
        if not bool(np.any(hop_le)):
            raise LoiDuLieuError(
                f"Cot '{ten_cot}' khong co gia tri so duong huu han nao."
            )
        ket_qua = df.copy()
        ket_qua[ten_cot] = np.where(hop_le, don_gia, np.nan)
        return ket_qua

    def hop_nhat(
        self,
        df_tin_sach: pd.DataFrame,
        df_dan_so: pd.DataFrame,
    ) -> pd.DataFrame:
        """Ghep left merge (many-to-one) tin dang da lam sach voi bang dan so TP.HCM.

        Tham so:
            df_tin_sach: bang tin dang da lam sach chua khoa trai va gia/dien tich.
            df_dan_so: bang thong ke dan so cap quan/huyen chua khoa phai duy nhat.

        Tra ve:
            Bang DataFrame da hop nhat co cot don gia va cac thuoc tinh dan so.

        Ngoai le:
            LoiDuLieuError: khi mot trong hai bang rong, thieu cot bat buoc,
                cot khoa toan thieu, hoac bang dan so chua khoa NaN hay trung lap.
        """
        phan_tich = self._cau_hinh.phan_tich
        khoa_trai = str(phan_tich["khoa_trai"])
        khoa_phai = str(phan_tich["khoa_phai"])
        cot_tu_dan_so = tuple(
            str(cot) for cot in phan_tich.get("cot_tu_nguon_dan_so", ())
        )

        self.kiem_tra_bang_dau_vao(df_tin_sach, (khoa_trai,), (khoa_trai,))
        bang_tin = self._dam_bao_cot_don_gia(df_tin_sach)

        cot_dan_so = tuple(dict.fromkeys((khoa_phai, *cot_tu_dan_so)))
        self.kiem_tra_bang_dau_vao(df_dan_so, cot_dan_so, (khoa_phai,))

        if bool(df_dan_so[khoa_phai].isna().any()):
            raise LoiDuLieuError(
                f"Bang dan so chua gia tri thieu (NaN) o khoa ghep '{khoa_phai}'."
            )
        if bool(df_dan_so[khoa_phai].duplicated().any()):
            khoa_trung = (
                df_dan_so.loc[df_dan_so[khoa_phai].duplicated(), khoa_phai]
                .astype(str)
                .tolist()
            )
            raise LoiDuLieuError(
                f"Bang dan so bi trung khoa ghep '{khoa_phai}': {khoa_trung}"
            )

        cot_trung_ten = [
            cot for cot in cot_dan_so if cot in bang_tin.columns and cot != khoa_trai
        ]
        if cot_trung_ten:
            bang_tin = bang_tin.drop(columns=cot_trung_ten)

        bang_phai = df_dan_so.loc[:, list(cot_dan_so)].copy()
        try:
            df_hop_nhat = bang_tin.merge(
                bang_phai,
                left_on=khoa_trai,
                right_on=khoa_phai,
                how="left",
                validate="many_to_one",
            )
        except pd.errors.MergeError as loi:
            raise LoiDuLieuError(
                f"Khong the ghep bang theo '{khoa_trai}' == '{khoa_phai}': {loi}"
            ) from loi

        so_dong_vao = len(bang_tin)
        so_dong_ra = len(df_hop_nhat)
        so_khong_khop = int(df_hop_nhat[khoa_phai].isna().sum())
        self._nhat_ky_ghep = {
            "so_dong_vao": so_dong_vao,
            "so_dong_ra": so_dong_ra,
            "so_dong_khop": so_dong_ra - so_khong_khop,
            "so_dong_khong_khop": so_khong_khop,
        }

        GHI_NHAT_KY.info(
            "Ghep dan so hoan tat: vao=%d, ra=%d, khop=%d, khong_khop=%d",
            so_dong_vao,
            so_dong_ra,
            so_dong_ra - so_khong_khop,
            so_khong_khop,
        )
        if so_khong_khop > 0:
            ds_khong_khop = (
                df_hop_nhat.loc[df_hop_nhat[khoa_phai].isna(), khoa_trai]
                .dropna()
                .astype(str)
                .unique()
                .tolist()
            )
            GHI_NHAT_KY.warning(
                "Co %d dong khong khop khoa '%s': %s",
                so_khong_khop,
                khoa_trai,
                ds_khong_khop,
            )

        return df_hop_nhat

    def __len__(self) -> int:
        """Tra ve so dong cua bang hop nhat o lan ghep gan nhat.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            So nguyen la so dong sau khi ghep (0 neu chua thuc hien ghep).

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return int(self._nhat_ky_ghep.get("so_dong_ra", 0))

    def __repr__(self) -> str:
        """Tra ve chuoi mo ta ngan gon doi tuong BoPhanTich.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Chuoi bieu dien cau hinh va ten cot don gia dang su dung.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return (
            f"BoPhanTich(cau_hinh={self._cau_hinh!r}, "
            f"cot_don_gia='{self.cot_don_gia}')"
        )
