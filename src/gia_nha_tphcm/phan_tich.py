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
    """Lop thuc hien tinh don gia, ghep du lieu dan so va tong hop thong ke.

    Chua doi tuong `DocCauHinh` de lay khoa ghep, ten cot don gia (`cot_don_gia`)
    va danh sach cot dan so; luu trang thai `nhat_ky_ghep` sau moi lan `hop_nhat`.

    Tham so:
        cau_hinh: doi tuong DocCauHinh tuy chon (mac dinh tu tim cau_hinh.yaml).

    Tra ve:
        Doi tuong BoPhanTich san sang tinh don gia, ghep bang va tong hop.

    Ngoai le:
        LoiCauHinhError: khi tep cau_hinh.yaml mac dinh khong ton tai hoac sai.
        LoiDuLieuError: khi bang dau vao rong, thieu cot hoac sai cau truc.
    """

    VI_TRI_HOP_LE = ("Mat tien", "Hem")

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
            len(self),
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

    def tong_hop(self, df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Tong hop thong ke mo ta don gia theo danh sach cot phan nhom.

        Tham so:
            df: bang du lieu da lam sach va hop nhat (co don gia hoac price/area).
            theo: danh sach ten cot dung de phan nhom.

        Tra ve:
            Bang DataFrame moi, moi dong la mot nhom kem cac cot thong ke mo ta.

        Ngoai le:
            LoiDuLieuError: khi tham so 'theo' khong hop le, bang rong, thieu cot
                bat buoc hoac cot phan nhom/don gia chua toan gia tri thieu.
        """
        if (
            not isinstance(theo, Sequence)
            or isinstance(theo, (str, bytes))
            or len(theo) == 0
            or not all(isinstance(cot, str) and cot.strip() for cot in theo)
        ):
            raise LoiDuLieuError(
                "Tham so 'theo' phai la danh sach chua it nhat mot ten cot hop le."
            )

        ds_theo = list(dict.fromkeys(theo))
        self.kiem_tra_bang_dau_vao(df, ds_theo, ds_theo)
        bang = self._dam_bao_cot_don_gia(df)
        ten_cot = self.cot_don_gia

        cot_can_loc = list(dict.fromkeys([*ds_theo, ten_cot]))
        hop_le = bang.dropna(subset=cot_can_loc)
        if hop_le.empty:
            raise LoiDuLieuError(
                "Khong con dong hop le de tong hop sau khi loai gia tri thieu."
            )

        nhom = hop_le.groupby(ds_theo, observed=True, sort=False)[ten_cot]
        ket_qua = nhom.agg(
            so_tin="count",
            don_gia_trung_vi="median",
            don_gia_trung_binh="mean",
            don_gia_do_lech_chuan="std",
            don_gia_phan_vi_25=lambda s: float(np.percentile(s.to_numpy(dtype=float), 25)),
            don_gia_phan_vi_75=lambda s: float(np.percentile(s.to_numpy(dtype=float), 75)),
            don_gia_thap_nhat="min",
            don_gia_cao_nhat="max",
        ).reset_index()

        ket_qua["so_tin"] = ket_qua["so_tin"].astype(int)
        ket_qua["don_gia_do_lech_chuan"] = (
            ket_qua["don_gia_do_lech_chuan"].fillna(0.0).astype(float)
        )
        tong_tin = float(len(hop_le))
        ty_le = np.round(
            ket_qua["so_tin"].to_numpy(dtype=float) / tong_tin * 100.0, 2
        )
        vi_tri_chen = len(ds_theo) + 1
        ket_qua.insert(vi_tri_chen, "ty_le_phan_tram", ty_le)

        cot_sap_xep = ["don_gia_trung_vi", *ds_theo]
        chieu_sap_xep = [False, *([True] * len(ds_theo))]
        return ket_qua.sort_values(
            by=cot_sap_xep,
            ascending=chieu_sap_xep,
            kind="mergesort",
        ).reset_index(drop=True)

    @staticmethod
    def tinh_tuong_quan(x: np.ndarray, y: np.ndarray) -> float:
        """Tinh he so tuong quan tuyen tinh Pearson an toan bang NumPy.

        Tham so:
            x: mang gia tri so thu nhat.
            y: mang gia tri so thu hai cung kich thuoc.

        Tra ve:
            He so tuong quan Pearson trong [-1.0, 1.0]; tra ve 0.0 neu phuong sai bang 0.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        if x.size < 2 or y.size < 2 or x.size != y.size:
            return 0.0
        x_lech = x - np.mean(x)
        y_lech = y - np.mean(y)
        mau_so = float(np.sqrt(np.sum(x_lech**2) * np.sum(y_lech**2)))
        if mau_so <= 0.0 or not np.isfinite(mau_so):
            return 0.0
        he_so = float(np.sum(x_lech * y_lech) / mau_so)
        return float(np.clip(he_so, -1.0, 1.0))

    def phan_tich_theo_mat_do(
        self,
        df: pd.DataFrame,
    ) -> tuple[pd.DataFrame, float]:
        """Tong hop don gia cap quan/huyen kem mat do dan so va he so tuong quan.

        Tham so:
            df: bang du lieu da hop nhat chua khoa quan/huyen, mat_do_dan_so va don gia.

        Tra ve:
            Cap (bang_theo_quan, he_so_tuong_quan_pearson) giua mat do va don gia trung vi.

        Ngoai le:
            LoiDuLieuError: khi bang rong, thieu cot bat buoc hoac cot toan thieu.
        """
        khoa_quan = str(self._cau_hinh.phan_tich["khoa_trai"])
        cot_can = [khoa_quan, "mat_do_dan_so"]
        if "khu_vuc" in df.columns and not bool(df["khu_vuc"].isna().all()):
            cot_nhom = [khoa_quan, "khu_vuc"]
        else:
            cot_nhom = [khoa_quan]

        self.kiem_tra_bang_dau_vao(df, cot_can, cot_can)
        bang = self._dam_bao_cot_don_gia(df)
        mat_do_so = pd.to_numeric(bang["mat_do_dan_so"], errors="coerce")
        if bool(mat_do_so.isna().all()):
            raise LoiDuLieuError(
                "Cot 'mat_do_dan_so' khong chua gia tri so hop le."
            )

        bang = bang.copy()
        bang["mat_do_dan_so"] = mat_do_so
        hop_le = bang.dropna(subset=[*cot_nhom, "mat_do_dan_so", self.cot_don_gia])
        if hop_le.empty:
            raise LoiDuLieuError(
                "Khong co dong hop le de phan tich tuong quan mat do dan so."
            )

        bang_quan = self.tong_hop(hop_le, cot_nhom)
        mat_do_quan = (
            hop_le.groupby(khoa_quan, observed=True)["mat_do_dan_so"]
            .median()
            .rename("mat_do_dan_so")
        )
        bang_quan = bang_quan.merge(
            mat_do_quan,
            left_on=khoa_quan,
            right_index=True,
            how="left",
        )

        he_so = self.tinh_tuong_quan(
            bang_quan["mat_do_dan_so"].to_numpy(dtype=float),
            bang_quan["don_gia_trung_vi"].to_numpy(dtype=float),
        )
        return bang_quan, round(he_so, 4)

    def phan_tich_theo_vi_tri(
        self,
        df: pd.DataFrame,
    ) -> tuple[pd.DataFrame, pd.DataFrame]:
        """So sanh don gia trung vi giua nha mat tien va nha trong hem.

        Tham so:
            df: bang du lieu da lam sach va hop nhat chua cot 'house_position'.

        Tra ve:
            Cap (bang_vi_tri_toan_tp, bang_cheo_theo_khu_vuc) da loai bo 'Khong ro'.

        Ngoai le:
            LoiDuLieuError: khi bang rong, thieu cot 'house_position', cot toan thieu
                hoac khong co dong nao thuoc 'Mat tien' hay 'Hem'.
        """
        self.kiem_tra_bang_dau_vao(df, ("house_position",), ("house_position",))
        bang = self._dam_bao_cot_don_gia(df)
        ten_cot = self.cot_don_gia

        hop_le = bang[bang["house_position"].isin(self.VI_TRI_HOP_LE)].dropna(
            subset=["house_position", ten_cot]
        )
        if hop_le.empty:
            raise LoiDuLieuError(
                "Khong co dong hop le thuoc 'Mat tien' hoac 'Hem' de so sanh."
            )

        bang_vi_tri = self.tong_hop(hop_le, ["house_position"])

        cot_bang_cheo = [
            "khu_vuc",
            "so_tin_mat_tien",
            "so_tin_hem",
            "trung_vi_mat_tien",
            "trung_vi_hem",
            "chenh_lech_mat_tien_hem",
            "ty_so_mat_tien_tren_hem",
        ]
        if "khu_vuc" not in hop_le.columns or bool(hop_le["khu_vuc"].isna().all()):
            return bang_vi_tri, pd.DataFrame(columns=cot_bang_cheo)

        hop_le_kv = hop_le.dropna(subset=["khu_vuc"])
        if hop_le_kv.empty:
            return bang_vi_tri, pd.DataFrame(columns=cot_bang_cheo)

        trung_vi = (
            hop_le_kv.groupby(["khu_vuc", "house_position"], observed=True)[ten_cot]
            .median()
            .unstack(fill_value=0.0)
        )
        so_tin = (
            hop_le_kv.groupby(["khu_vuc", "house_position"], observed=True)[ten_cot]
            .count()
            .unstack(fill_value=0)
        )
        for vi_tri in self.VI_TRI_HOP_LE:
            if vi_tri not in trung_vi.columns:
                trung_vi[vi_tri] = 0.0
            if vi_tri not in so_tin.columns:
                so_tin[vi_tri] = 0

        mt = trung_vi["Mat tien"].to_numpy(dtype=float)
        hem = trung_vi["Hem"].to_numpy(dtype=float)
        ty_so = np.round(
            np.divide(mt, hem, out=np.zeros_like(mt, dtype=float), where=hem > 0.0),
            2,
        )
        chenh_lech = np.where((mt > 0.0) & (hem > 0.0), mt - hem, 0.0)

        bang_cheo = pd.DataFrame(
            {
                "khu_vuc": trung_vi.index.astype(str),
                "so_tin_mat_tien": so_tin["Mat tien"].to_numpy(dtype=int),
                "so_tin_hem": so_tin["Hem"].to_numpy(dtype=int),
                "trung_vi_mat_tien": mt,
                "trung_vi_hem": hem,
                "chenh_lech_mat_tien_hem": chenh_lech,
                "ty_so_mat_tien_tren_hem": ty_so,
            }
        )
        bang_cheo = bang_cheo.sort_values(
            by=["trung_vi_mat_tien", "khu_vuc"],
            ascending=[False, True],
            kind="mergesort",
        ).reset_index(drop=True)
        return bang_vi_tri, bang_cheo

    def tra_loi_cau_hoi(self, df: pd.DataFrame) -> dict[str, object]:
        """Tra loi cau hoi phan tich bang cac chi so tom tat phang chuan JSON.

        Tham so:
            df: bang du lieu da lam sach va hop nhat du cac cot phan tich.

        Tra ve:
            Tu dien phang (gia tri la int, float huu han hoac str) tra loi ba ve
            cua cau hoi nghien cuu: phan vung do thi, mat do dan so va vi tri nha.

        Ngoai le:
            LoiDuLieuError: khi bang rong, thieu cot bat buoc hoac cot loi toan thieu.
        """
        cot_bat_buoc = ("khu_vuc", "mat_do_dan_so", "house_position")
        self.kiem_tra_bang_dau_vao(df, cot_bat_buoc, ("khu_vuc", "mat_do_dan_so"))
        bang = self._dam_bao_cot_don_gia(df)
        ten_cot = self.cot_don_gia

        bang_khu_vuc = self.tong_hop(bang, ["khu_vuc"])
        hop_le_gia = bang[ten_cot].dropna().to_numpy(dtype=float)
        trung_vi_chung = round(float(np.median(hop_le_gia)), 2)

        dong_cao = bang_khu_vuc.iloc[0]
        dong_thap = bang_khu_vuc.iloc[-1]
        gia_cao = round(float(dong_cao["don_gia_trung_vi"]), 2)
        gia_thap = round(float(dong_thap["don_gia_trung_vi"]), 2)
        ty_so_cao_thap = round(gia_cao / gia_thap, 2) if gia_thap > 0.0 else 0.0

        ket_qua: dict[str, object] = {
            "tong_so_tin_hop_le": int(hop_le_gia.size),
            "don_gia_trung_vi_toan_tphcm": trung_vi_chung,
            "khu_vuc_cao_nhat": str(dong_cao["khu_vuc"]),
            "don_gia_trung_vi_khu_vuc_cao_nhat": gia_cao,
            "khu_vuc_thap_nhat": str(dong_thap["khu_vuc"]),
            "don_gia_trung_vi_khu_vuc_thap_nhat": gia_thap,
            "ty_so_khu_vuc_cao_tren_thap": ty_so_cao_thap,
        }

        ban_do_kv = {
            str(dong["khu_vuc"]): round(float(dong["don_gia_trung_vi"]), 2)
            for _, dong in bang_khu_vuc.iterrows()
        }
        if "Trung tâm" in ban_do_kv and "Ngoại thành" in ban_do_kv:
            gia_tt = ban_do_kv["Trung tâm"]
            gia_nt = ban_do_kv["Ngoại thành"]
            ket_qua["don_gia_trung_vi_trung_tam"] = gia_tt
            ket_qua["don_gia_trung_vi_ngoai_thanh"] = gia_nt
            ket_qua["ty_so_trung_tam_tren_ngoai_thanh"] = (
                round(gia_tt / gia_nt, 2) if gia_nt > 0.0 else 0.0
            )

        khoa_quan = str(self._cau_hinh.phan_tich["khoa_trai"])
        if khoa_quan in bang.columns and not bool(bang[khoa_quan].isna().all()):
            _, tuong_quan = self.phan_tich_theo_mat_do(bang)
        else:
            mat_do = pd.to_numeric(bang["mat_do_dan_so"], errors="coerce")
            hop_le_md = pd.DataFrame(
                {"md": mat_do, "gia": bang[ten_cot]}
            ).dropna()
            tuong_quan = round(
                self.tinh_tuong_quan(
                    hop_le_md["md"].to_numpy(dtype=float),
                    hop_le_md["gia"].to_numpy(dtype=float),
                ),
                4,
            )
        ket_qua["tuong_quan_mat_do_va_don_gia"] = float(tuong_quan)

        co_vi_tri = bang["house_position"].isin(self.VI_TRI_HOP_LE)
        if bool(co_vi_tri.any()):
            bang_vt, _ = self.phan_tich_theo_vi_tri(bang)
            ban_do_vt = {
                str(dong["house_position"]): round(
                    float(dong["don_gia_trung_vi"]), 2
                )
                for _, dong in bang_vt.iterrows()
            }
            if "Mat tien" in ban_do_vt:
                ket_qua["don_gia_trung_vi_mat_tien"] = ban_do_vt["Mat tien"]
            if "Hem" in ban_do_vt:
                ket_qua["don_gia_trung_vi_hem"] = ban_do_vt["Hem"]
            if "Mat tien" in ban_do_vt and "Hem" in ban_do_vt:
                gia_mt = ban_do_vt["Mat tien"]
                gia_hem = ban_do_vt["Hem"]
                ket_qua["chenh_lech_mat_tien_va_hem"] = round(gia_mt - gia_hem, 2)
                ket_qua["ty_so_mat_tien_tren_hem"] = (
                    round(gia_mt / gia_hem, 2) if gia_hem > 0.0 else 0.0
                )

        return ket_qua

    def __len__(self) -> int:
        """Tra ve so ban ghi cua bang hop nhat o lan thuc thi gan nhat.

        Dung trong `__repr__`, ghi nhat ky `hop_nhat` va kiem tra nhanh quy mo
        bang du lieu da ghep truoc khi tong hop hoac xuat ket qua.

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
            Chuoi bieu dien cau hinh, cot don gia va so dong hop nhat gan nhat.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return (
            f"BoPhanTich(cau_hinh={self._cau_hinh!r}, "
            f"cot_don_gia='{self.cot_don_gia}', "
            f"so_dong_hop_nhat={len(self)})"
        )


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tong hop so lieu don gia theo cac cot duoc chi dinh.

    Tham so:
        df: bang du lieu da lam sach va hop nhat.
        theo: danh sach ten cot dung de nhom.

    Tra ve:
        Bang moi, moi dong la mot nhom, kem cac cot thong ke mo ta.

    Ngoai le:
        LoiDuLieuError: khi bang rong, thieu cot trong `theo` hoac cot toan thieu.
    """
    bo_phan_tich = BoPhanTich()
    return bo_phan_tich.tong_hop(df, theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tra loi cau hoi phan tich bang tu dien so lieu tom tat.

    Tham so:
        df: bang du lieu da lam sach va hop nhat.

    Tra ve:
        Tu dien phang cac chi so chinh (int, float huu han hoac str).

    Ngoai le:
        LoiDuLieuError: khi bang rong, thieu cot bat buoc hoac cot loi toan thieu.
    """
    bo_phan_tich = BoPhanTich()
    return bo_phan_tich.tra_loi_cau_hoi(df)
