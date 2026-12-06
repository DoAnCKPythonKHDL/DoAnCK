"""Mo-dun lam sach du lieu tin dang bat dong san TP.HCM."""

import logging
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .cau_hinh import DocCauHinh
from .lop_co_so import LoiDuLieuError

GHI_NHAT_KY = logging.getLogger(__name__)


class LoiLamSachError(LoiDuLieuError):
    """Ngoai le co so khi xay ra loi trong khau lam sach du lieu.

    Tham so:
        message: thong bao mo ta chi tiet loi lam sach.

    Tra ve:
        Doi tuong ngoai le ke thua tu LoiDuLieuError.

    Ngoai le:
        Khong phat sinh ngoai le phu khi khoi tao.
    """


class DuLieuRongError(LoiLamSachError):
    """Ngoai le phat ra khi bang du lieu dau vao rong hoac khong con dong hop le.

    Tham so:
        message: thong bao mo ta ngu canh bang rong.

    Tra ve:
        Doi tuong ngoai le ke thua tu LoiLamSachError.

    Ngoai le:
        Khong phat sinh ngoai le phu khi khoi tao.
    """


class ThieuCotError(LoiLamSachError):
    """Ngoai le phat ra khi bang du lieu thieu mot hoac nhieu cot bat buoc.

    Tham so:
        message: thong bao liet ke cac ten cot bi thieu.

    Tra ve:
        Doi tuong ngoai le ke thua tu LoiLamSachError.

    Ngoai le:
        Khong phat sinh ngoai le phu khi khoi tao.
    """


class CotToanThieuError(LoiLamSachError):
    """Ngoai le phat ra khi mot cot cot loi chi chua toan gia tri thieu.

    Tham so:
        message: thong bao chi ro cot nao toan NaN/None.

    Tra ve:
        Doi tuong ngoai le ke thua tu LoiLamSachError.

    Ngoai le:
        Khong phat sinh ngoai le phu khi khoi tao.
    """


class BoLamSach:
    """Lop dong goi quy trinh lam sach va thong ke khuyet tat du lieu.

    Tham so:
        cau_hinh: doi tuong DocCauHinh (tuy chon, mac dinh doc cau_hinh.yaml).

    Tra ve:
        Doi tuong BoLamSach san sang xu ly bang du lieu tin dang.

    Ngoai le:
        LoiCauHinhError: khi nap cau_hinh.yaml mac dinh that bai.
    """

    COT_LOI_KHONG_TOAN_THIEU = (
        "province_name",
        "district_name",
        "price",
        "area",
        "published_at",
    )
    MAU_QUAN_REGEX = re.compile(
        r"(?:(?<=^)|(?<=[\s,\-/]))("
        r"quận\s*0*(?:1[0-2]|[1-9])(?![\d.])"
        r"|q\.?\s*0*(?:1[0-2]|[1-9])(?![\d.])"
        r"|tp\.?\s*thủ đức"
        r"|thành phố thủ đức"
        r"|thủ đức"
        r"|bình thạnh|gò vấp|tân bình|tân phú|bình tân|phú nhuận"
        r"|bình chánh|nhà bè|củ chi|hóc môn|cần giờ"
        r")(?=$|[\s,\-/])"
    )
    MAU_MAT_TIEN = re.compile(
        r"(?<!\w)(?:mat\s+tien|mặt\s+tiền|mat\s+pho|mặt\s+phố)(?!\w)"
    )
    MAU_HEM = re.compile(r"(?<!\w)(?:hem|hẻm|ngo|ngõ)(?!\w)")
    MAU_PHU_DINH = re.compile(
        r"(?<!\w)(?:khong\s+phai|không\s+phải|ko\s+phai|k\s+phai|khong\s+la|không\s+là)\s+"
        r"(?:mat\s+tien|mặt\s+tiền|mat\s+pho|mặt\s+phố|hem|hẻm|ngo|ngõ)(?!\w)"
    )

    def __init__(self, cau_hinh: DocCauHinh | None = None) -> None:
        """Khoi tao bo lam sach voi doi tuong cau hinh YAML.

        Tham so:
            cau_hinh: doi tuong DocCauHinh chua tham so lam sach va anh xa quan.

        Tra ve:
            Khong co gia tri tra ve.

        Ngoai le:
            LoiCauHinhError: khi nap tep cau_hinh.yaml mac dinh bi loi.
        """
        self._cau_hinh = cau_hinh if cau_hinh is not None else self._tai_cau_hinh_mac_dinh()
        self._nhat_ky_gan_nhat: dict[str, int] = {}

    @staticmethod
    def _tai_cau_hinh_mac_dinh() -> DocCauHinh:
        """Tim va nap tep cau_hinh.yaml tu thu muc hien tai hoac thu muc goc kho."""
        duong_dan = Path("cau_hinh.yaml")
        if not duong_dan.is_file():
            duong_dan = Path(__file__).resolve().parents[2] / "cau_hinh.yaml"
        return DocCauHinh(duong_dan)

    @classmethod
    def tu_tep_cau_hinh(cls, duong_dan_tep: str | Path = "cau_hinh.yaml") -> "BoLamSach":
        """Khoi tao BoLamSach truc tiep tu duong dan tep cau hinh YAML.

        Tham so:
            duong_dan_tep: duong dan tuong doi toi tep cau_hinh.yaml.

        Tra ve:
            Doi tuong BoLamSach da gan cau hinh hop le.

        Ngoai le:
            LoiCauHinhError: khi tep cau hinh khong ton tai hoac khong hop le.
        """
        return cls(DocCauHinh(duong_dan_tep))

    @property
    def cau_hinh(self) -> DocCauHinh:
        """Tra ve doi tuong cau hinh dang duoc BoLamSach su dung.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Doi tuong DocCauHinh dang gan voi bo lam sach.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return self._cau_hinh

    @property
    def nhat_ky_gan_nhat(self) -> dict[str, int]:
        """Tra ve ban sao so lieu thong ke cua lan lam sach gan nhat.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Tu dien chua cac chi so so dong vao, ra, bi loai theo ly do.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return dict(self._nhat_ky_gan_nhat)

    @staticmethod
    def chuan_hoa_ten_quan(
        gia_tri: Any,
        bang_anh_xa: dict[str, str],
    ) -> str | None:
        """Chuan hoa ten quan/huyen TP.HCM bang regex va bang anh xa cau hinh.

        Tham so:
            gia_tri: gia tri tho cua cot district_name.
            bang_anh_xa: tu dien anh xa tu bien the chu thuong sang ten chuan.

        Tra ve:
            Ten quan/huyen chuan neu khop, hoac None neu thieu hoac khong khop.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        if pd.isna(gia_tri):
            return None
        chuoi = re.sub(r"\s+", " ", str(gia_tri).strip().lower())
        if not chuoi or chuoi in {"nan", "none", "<na>"}:
            return None

        if chuoi in bang_anh_xa:
            return bang_anh_xa[chuoi]

        khop_so_tran = re.match(r"^0*(1[0-2]|[1-9])$", chuoi)
        if khop_so_tran:
            so_quan = khop_so_tran.group(1)
            return bang_anh_xa.get(so_quan) or bang_anh_xa.get(f"quận {so_quan}")

        khop_viet_tat = re.match(r"^(?:q\.?|quận)\s*0*(1[0-2]|[1-9])$", chuoi)
        if khop_viet_tat:
            khoa = f"quận {khop_viet_tat.group(1)}"
            return bang_anh_xa.get(khoa)

        khop_huyen = re.match(r"^h\.?\s+(.+)$", chuoi)
        if khop_huyen:
            khoa = f"huyện {khop_huyen.group(1).strip()}"
            if khoa in bang_anh_xa:
                return bang_anh_xa[khoa]

        khop_mau = BoLamSach.MAU_QUAN_REGEX.search(chuoi)
        if not khop_mau:
            return None
        doan = re.sub(r"\s+", " ", khop_mau.group(1).strip())
        doan = re.sub(r"^(?:q\.?|quận)\s*0*(1[0-2]|[1-9])$", r"quận \1", doan)
        doan = re.sub(r"^tp\.?\s*", "tp. ", doan)
        return bang_anh_xa.get(doan)

    @staticmethod
    def chuan_hoa_vi_tri(gia_tri: Any) -> str:
        """Chuan hoa nhan vi tri nha ve ba nhom Mat tien, Hem hoac Khong ro.

        Tham so:
            gia_tri: gia tri tho cua cot house_position.

        Tra ve:
            Chuoi da chuan hoa thuoc {'Mat tien', 'Hem', 'Khong ro'}.
            Su dung ranh gioi tu (word boundary) de tranh khop nham chuoi con
            (vd 'ngoai thanh') va gan 'Khong ro' khi mo ho hoac phu dinh.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        if pd.isna(gia_tri):
            return "Khong ro"
        chuoi = re.sub(r"\s+", " ", str(gia_tri).strip().lower())
        if not chuoi or chuoi in {"nan", "none", "<na>", "khong ro"}:
            return "Khong ro"
        if BoLamSach.MAU_PHU_DINH.search(chuoi):
            return "Khong ro"

        co_mat_tien = bool(BoLamSach.MAU_MAT_TIEN.search(chuoi))
        co_hem = bool(BoLamSach.MAU_HEM.search(chuoi))
        if co_mat_tien and co_hem:
            return "Khong ro"
        if co_mat_tien:
            return "Mat tien"
        if co_hem:
            return "Hem"
        return "Khong ro"

    @staticmethod
    def ep_kieu_so(cot: pd.Series) -> pd.Series:
        """Chuyen mot Series chua chuoi hoac so sang kieu float64 an toan.

        Tham so:
            cot: cot du lieu can ep kieu so. Ho tro dau phay hang nghin
                (vd '9,000,000,000') va dau phay thap phan kieu Viet ('12,5').

        Tra ve:
            Series kieu float64, cac gia tri loi hoac +/-inf duoc doi thanh NaN.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        if pd.api.types.is_numeric_dtype(cot):
            so = cot.astype("float64")
            return so.replace([np.inf, -np.inf], np.nan)

        chuoi = cot.astype("string").str.strip()
        la_hang_nghin = chuoi.str.match(
            r"^[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?$", na=False
        )
        la_thap_phan_phay = (~la_hang_nghin) & chuoi.str.match(
            r"^[+-]?\d+,\d+$", na=False
        )
        chuoi = chuoi.where(~la_hang_nghin, chuoi.str.replace(",", "", regex=False))
        chuoi = chuoi.where(~la_thap_phan_phay, chuoi.str.replace(",", ".", regex=False))
        so = pd.to_numeric(chuoi, errors="coerce").astype("float64")
        return so.replace([np.inf, -np.inf], np.nan)

    @staticmethod
    def ep_kieu_thoi_gian(cot: pd.Series) -> pd.Series:
        """Chuyen cot thoi gian sang kieu datetime64 khong mui gio an toan.

        Tham so:
            cot: cot chua chuoi ISO-8601 hoac datetime (co the hon hop mui gio).

        Tra ve:
            Series kieu datetime64 (khong mui gio, quy ve UTC neu co offset),
            gia tri hong thanh NaT.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        if pd.api.types.is_datetime64_any_dtype(cot):
            if getattr(cot.dt, "tz", None) is not None:
                return cot.dt.tz_convert("UTC").dt.tz_localize(None)
            return cot

        chuoi_ngay = cot.astype("string").str.strip()
        try:
            ket_qua = pd.to_datetime(chuoi_ngay, format="ISO8601", errors="coerce")
        except ValueError:
            ket_qua = pd.to_datetime(
                chuoi_ngay, format="ISO8601", utc=True, errors="coerce"
            )
        if getattr(ket_qua.dt, "tz", None) is not None:
            ket_qua = ket_qua.dt.tz_convert("UTC").dt.tz_localize(None)
        return ket_qua

    def _kiem_tra_dau_vao(self, df: pd.DataFrame) -> None:
        """Kiem tra dieu kien bang rong, thieu cot bat buoc va cot toan gia tri thieu."""
        if not isinstance(df, pd.DataFrame) or df.empty:
            raise DuLieuRongError("Bang du lieu dau vao bi rong.")

        cot_bat_buoc = self._cau_hinh.lam_sach["cot_bat_buoc"]
        cot_thieu = [cot for cot in cot_bat_buoc if cot not in df.columns]
        if cot_thieu:
            raise ThieuCotError(
                f"Bang du lieu thieu cac cot bat buoc: {', '.join(cot_thieu)}"
            )

        for cot in self.COT_LOI_KHONG_TOAN_THIEU:
            if cot in df.columns and df[cot].isna().all():
                raise CotToanThieuError(
                    f"Cot bat buoc '{cot}' chi chua toan gia tri thieu."
                )

    def _loc_tinh_thanh(self, df: pd.DataFrame) -> pd.DataFrame:
        """Loc ban ghi thuoc tinh thanh muc tieu va dat lai chi so duy nhat 0..N-1."""
        tinh_loc = str(self._cau_hinh.lam_sach["tinh_thanh_loc"]).strip()
        tinh_chuan = df["province_name"].astype("string").str.strip()
        ket_qua = df.loc[tinh_chuan == tinh_loc].reset_index(drop=True).copy()
        if ket_qua.empty:
            raise DuLieuRongError(
                f"Khong co ban ghi nao thuoc '{tinh_loc}' trong bang du lieu."
            )
        return ket_qua

    def _chuan_hoa_cot_va_kieu(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chuan hoa district_name, house_position va ep kieu price, area, published_at."""
        bang_quan = {
            str(k).strip().lower(): str(v).strip()
            for k, v in self._cau_hinh.chuan_hoa_quan.items()
        }
        ban_sao = df.copy()
        ban_sao["district_name"] = ban_sao["district_name"].map(
            lambda x: self.chuan_hoa_ten_quan(x, bang_quan)
        )
        ban_sao["house_position"] = ban_sao["house_position"].map(self.chuan_hoa_vi_tri)
        ban_sao["price"] = self.ep_kieu_so(ban_sao["price"])
        ban_sao["area"] = self.ep_kieu_so(ban_sao["area"])
        ban_sao["published_at"] = self.ep_kieu_thoi_gian(ban_sao["published_at"])
        return ban_sao

    def _mat_na_hop_le_so_va_ngay(self, df: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
        """Tra ve hai mat na: khong thieu cot loi va dat nguong gia/dien tich/don gia."""
        hop_le_loi = (
            df["district_name"].notna()
            & df["price"].notna()
            & df["area"].notna()
            & df["published_at"].notna()
        )
        nguong = self._cau_hinh.nguong
        gia_tri_dien_tich = df["area"].to_numpy(dtype="float64")
        gia_tri_gia = df["price"].to_numpy(dtype="float64")
        with np.errstate(divide="ignore", invalid="ignore"):
            don_gia = np.where(
                gia_tri_dien_tich > 0, gia_tri_gia / gia_tri_dien_tich, np.nan
            )
        hop_le_nguong = (
            (gia_tri_gia >= nguong["gia_toi_thieu_vnd"])
            & (gia_tri_dien_tich >= nguong["dien_tich_toi_thieu_m2"])
            & (gia_tri_dien_tich <= nguong["dien_tich_toi_da_m2"])
            & (don_gia >= nguong["don_gia_m2_toi_thieu"])
            & (don_gia <= nguong["don_gia_m2_toi_da"])
        )
        return hop_le_loi, pd.Series(hop_le_nguong, index=df.index)

    def _lay_khoa_trung_day_du(self, df: pd.DataFrame) -> list[str]:
        """Tra ve danh sach cot khoa trung neu co du toan bo, nguoc lai bo qua khau gop."""
        khoa_cau_hinh = list(self._cau_hinh.lam_sach["cot_khoa_trung"])
        khoa_thieu = [cot for cot in khoa_cau_hinh if cot not in df.columns]
        if khoa_thieu:
            GHI_NHAT_KY.warning(
                "Bo qua khau khu trung vi thieu cot khoa trong cau hinh: %s",
                ", ".join(khoa_thieu),
            )
            return []
        return khoa_cau_hinh

    def lam_sach(self, df: pd.DataFrame) -> pd.DataFrame:
        """Thuc hien quy trinh lam sach day du va tra ve bang du lieu moi.

        Tham so:
            df: bang du lieu tho doc tu nguon tin dang bat dong san.

        Tra ve:
            Bang du lieu da loc tinh muc tieu, chuan hoa, ep kieu, loai ngoai lai va khu trung.

        Ngoai le:
            DuLieuRongError: khi bang rong hoac sau lam sach khong con dong nao.
            ThieuCotError: khi bang thieu mot hoac nhieu cot bat buoc.
            CotToanThieuError: khi mot cot cot loi toan gia tri thieu.
        """
        self._kiem_tra_dau_vao(df)
        tong_truoc_loc_tinh = len(df)
        df_tinh = self._loc_tinh_thanh(df)
        so_dong_vao = len(df_tinh)
        loai_ngoai_tinh = tong_truoc_loc_tinh - so_dong_vao

        df_chuan = self._chuan_hoa_cot_va_kieu(df_tinh)
        hop_le_loi, hop_le_nguong = self._mat_na_hop_le_so_va_ngay(df_chuan)

        loai_loi = int((~hop_le_loi).sum())
        df_hop_le = df_chuan.loc[hop_le_loi & hop_le_nguong].copy()
        loai_ngoai_lai = int((hop_le_loi & ~hop_le_nguong).sum())

        khoa_trung = self._lay_khoa_trung_day_du(df_hop_le)
        truoc_khu_trung = len(df_hop_le)
        if khoa_trung:
            df_hop_le = df_hop_le.drop_duplicates(subset=khoa_trung, keep="first")
        loai_trung = truoc_khu_trung - len(df_hop_le)

        if df_hop_le.empty:
            raise DuLieuRongError(
                "Sau khi lam sach va loc nguong, bang du lieu khong con dong hop le."
            )

        cot_giu = [
            cot
            for cot in self._cau_hinh.phan_tich["cot_giu_sau_lam_sach"]
            if cot in df_hop_le.columns
        ]
        if cot_giu:
            df_hop_le = df_hop_le[cot_giu]

        ket_qua = df_hop_le.reset_index(drop=True)
        self._nhat_ky_gan_nhat = {
            "so_dong_toan_quoc": tong_truoc_loc_tinh,
            "loai_ngoai_tinh": loai_ngoai_tinh,
            "so_dong_vao": so_dong_vao,
            "so_dong_ra": len(ket_qua),
            "loai_thieu_hoac_loi_dinh_dang": loai_loi,
            "loai_ngoai_lai": loai_ngoai_lai,
            "loai_trung": loai_trung,
        }
        GHI_NHAT_KY.info(
            "Lam sach xong: toan_quoc=%d, loai_ngoai_tinh=%d, vao=%d, ra=%d, "
            "loai_thieu_loi=%d, loai_ngoai_lai=%d, loai_trung=%d",
            tong_truoc_loc_tinh,
            loai_ngoai_tinh,
            so_dong_vao,
            len(ket_qua),
            loai_loi,
            loai_ngoai_lai,
            loai_trung,
        )
        return ket_qua

    def thong_ke_lam_sach(
        self,
        truoc: pd.DataFrame,
        sau: pd.DataFrame,
    ) -> dict[str, int]:
        """Tinh so lieu thong ke bon loai khuyet tat giua bang truoc va sau khi lam sach.

        Tham so:
            truoc: bang du lieu tho ban dau (co the chua nhieu tinh thanh).
            sau: bang du lieu da duoc lam sach (phai khong rong va du cot loi).

        Tra ve:
            Tu dien gom dung bon khoa kieu int:
            - 'gia_tri_thieu': so o NaN/None trong cot bat buoc cua tinh muc tieu da xu ly.
            - 'ban_ghi_trung': so dong trung bi loai theo cot_khoa_trung.
            - 'kieu_sai': so o o cot so/ngay luu sai kieu goc + so o inf + so dong ngoai lai.
            - 'danh_muc_chuan_hoa': so o district_name va house_position thay doi sau chuan hoa.

        Ngoai le:
            DuLieuRongError: khi bang truoc hoac bang sau rong, hoac khong co du lieu tinh.
            ThieuCotError: khi thieu cot bat buoc trong bang truoc hoac bang sau.
            CotToanThieuError: khi mot cot cot loi trong bang truoc toan gia tri thieu.
        """
        self._kiem_tra_dau_vao(truoc)
        if not isinstance(sau, pd.DataFrame) or sau.empty:
            raise DuLieuRongError("Bang du lieu 'sau' rong hoac khong hop le.")
        cot_sau_thieu = [
            cot
            for cot in ("district_name", "price", "area", "published_at")
            if cot not in sau.columns
        ]
        if cot_sau_thieu:
            raise ThieuCotError(
                f"Bang 'sau' thieu cot bat buoc: {', '.join(cot_sau_thieu)}"
            )

        df_tinh = self._loc_tinh_thanh(truoc)
        if len(sau) > len(df_tinh):
            raise LoiLamSachError(
                f"Bang 'sau' ({len(sau)} dong) khong the nhieu dong hon "
                f"bang 'truoc' thuoc tinh muc tieu ({len(df_tinh)} dong)."
            )

        cot_bat_buoc = self._cau_hinh.lam_sach["cot_bat_buoc"]
        thieu_truoc = int(df_tinh[cot_bat_buoc].isna().sum().sum())
        cot_chung = [cot for cot in cot_bat_buoc if cot in sau.columns]
        thieu_sau = int(sau[cot_chung].isna().sum().sum())
        gia_tri_thieu = max(0, thieu_truoc - thieu_sau)

        df_chuan = self._chuan_hoa_cot_va_kieu(df_tinh)
        hop_le_loi, hop_le_nguong = self._mat_na_hop_le_so_va_ngay(df_chuan)
        df_hop_le = df_chuan.loc[hop_le_loi & hop_le_nguong]
        khoa_trung = self._lay_khoa_trung_day_du(df_hop_le)
        ban_ghi_trung = (
            int(df_hop_le.duplicated(subset=khoa_trung, keep="first").sum())
            if khoa_trung
            else 0
        )

        kieu_sai = self._dem_kieu_sai(df_tinh, df_chuan, hop_le_nguong)
        danh_muc_chuan_hoa = self._dem_danh_muc_chuan_hoa(df_tinh, df_chuan)

        return {
            "gia_tri_thieu": gia_tri_thieu,
            "ban_ghi_trung": ban_ghi_trung,
            "kieu_sai": kieu_sai,
            "danh_muc_chuan_hoa": danh_muc_chuan_hoa,
        }

    @staticmethod
    def _dem_kieu_sai(
        df_tinh: pd.DataFrame,
        df_chuan: pd.DataFrame,
        hop_le_nguong: pd.Series,
    ) -> int:
        """Dem tong so o sai kieu duoc ep kieu, gia tri inf va so dong ngoai lai so."""
        so_o_sai_kieu = 0
        for cot in ("price", "area"):
            if not pd.api.types.is_numeric_dtype(df_tinh[cot]):
                so_o_sai_kieu += int(df_tinh[cot].notna().sum())
            else:
                so_o_sai_kieu += int(
                    np.isinf(df_tinh[cot].to_numpy(dtype="float64")).sum()
                )
        if not pd.api.types.is_datetime64_any_dtype(df_tinh["published_at"]):
            so_o_sai_kieu += int(df_tinh["published_at"].notna().sum())

        co_so_hop_le = df_chuan["price"].notna() & df_chuan["area"].notna()
        so_ngoai_lai = int((co_so_hop_le & ~hop_le_nguong).sum())
        return so_o_sai_kieu + so_ngoai_lai

    @staticmethod
    def _dem_danh_muc_chuan_hoa(
        df_tinh: pd.DataFrame,
        df_chuan: pd.DataFrame,
    ) -> int:
        """Dem so o district_name va house_position khac null da thay doi sau chuan hoa."""
        tong_thay_doi = 0
        for cot in ("district_name", "house_position"):
            co_du_lieu = df_tinh[cot].notna()
            goc = df_tinh.loc[co_du_lieu, cot].astype("string")
            moi = df_chuan.loc[co_du_lieu, cot].astype("string").fillna("")
            tong_thay_doi += int((goc != moi).sum())
        return tong_thay_doi

    def __call__(self, df: pd.DataFrame) -> pd.DataFrame:
        """Cho phep goi truc tiep doi tuong BoLamSach nhu mot ham len bang du lieu.

        Tham so:
            df: bang du lieu tho can lam sach.

        Tra ve:
            Bang du lieu da duoc lam sach.

        Ngoai le:
            LoiLamSachError: cac ngoai le phat sinh tu quy trinh lam sach.
        """
        return self.lam_sach(df)

    def __len__(self) -> int:
        """Tra ve so dong sach con lai cua lan thuc thi lam sach gan nhat.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            So nguyen so dong sau khi lam sach (0 neu chua chay lan nao).

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return int(self._nhat_ky_gan_nhat.get("so_dong_ra", 0))

    def __repr__(self) -> str:
        """Tra ve chuoi mo ta ngan gon trang thai cua doi tuong BoLamSach.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Chuoi mo ta tinh muc tieu, so quy tac quan va so dong ra gan nhat.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        tinh = self._cau_hinh.lam_sach["tinh_thanh_loc"]
        so_quy_tac = len(self._cau_hinh.chuan_hoa_quan)
        return (
            f"BoLamSach(tinh='{tinh}', so_quy_tac_quan={so_quy_tac}, "
            f"so_dong_ra_gan_nhat={len(self)})"
        )


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Ham cong khai lam sach bang du lieu tin dang nha dat theo cau hinh mac dinh.

    Tham so:
        df: bang du lieu tho dau vao.

    Tra ve:
        Bang du lieu moi da duoc lam sach hoan chinh.

    Ngoai le:
        DuLieuRongError: khi bang rong hoac khong con dong hop le sau lam sach.
        ThieuCotError: khi bang thieu cot bat buoc.
        CotToanThieuError: khi mot cot cot loi chi chua toan gia tri thieu.
    """
    bo_lam_sach = BoLamSach()
    return bo_lam_sach(df)


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Ham cong khai thong ke so luong khuyet tat da xu ly giua bang truoc va sau.

    Tham so:
        truoc: bang du lieu tho truoc khi lam sach.
        sau: bang du lieu sau khi lam sach.

    Tra ve:
        Tu dien co dung 4 khoa: 'gia_tri_thieu', 'ban_ghi_trung',
        'kieu_sai', 'danh_muc_chuan_hoa'.

    Ngoai le:
        DuLieuRongError: khi bang truoc hoac bang sau rong.
        ThieuCotError: khi thieu cot bat buoc.
        CotToanThieuError: khi mot cot cot loi toan gia tri thieu.
    """
    bo_lam_sach = BoLamSach()
    return bo_lam_sach.thong_ke_lam_sach(truoc, sau)
