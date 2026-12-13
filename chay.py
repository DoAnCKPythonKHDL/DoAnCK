"""Diem vao dong lenh duy nhat dieu phoi cac giai doan cua chuong trinh."""

import argparse
import json
import logging
import math
import os
import platform
import random
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd

if TYPE_CHECKING:
    from gia_nha_tphcm.cau_hinh import DocCauHinh

THU_MUC_GOC = Path(__file__).resolve().parent
CAC_GIAI_DOAN = ("nap", "lam-sach", "phan-tich", "bieu-do", "tat-ca")


def _them_duong_dan_src() -> None:
    """Them thu muc src vao sys.path de nhap goi gia_nha_tphcm tu thu muc goc."""
    duong_dan_src = str(THU_MUC_GOC / "src")
    if duong_dan_src not in sys.path:
        sys.path.insert(0, duong_dan_src)


class LoiChayChuongTrinhError(Exception):
    """Ngoai le phat ra khi mot giai doan trong pipeline khong the thuc thi.

    Tham so:
        message: thong bao mo ta ro tep, khoa hoac giai doan bi loi.

    Tra ve:
        Doi tuong ngoai le ke thua tu Exception.

    Ngoai le:
        Khong phat sinh ngoai le phu khi khoi tao.
    """


class BoDieuPhoiPipeline:
    """Lop dieu phoi thu tu chay cac giai doan, ghi nhat ky va xuat tom tat.

    Tham so:
        cau_hinh: doi tuong DocCauHinh da xac thuc tu tep cau_hinh.yaml.

    Tra ve:
        Doi tuong BoDieuPhoiPipeline quan ly toan bo luong chay du an.

    Ngoai le:
        LoiChayChuongTrinhError: khi duong dan hoac giai doan khong hop le.
    """

    def __init__(self, cau_hinh: "DocCauHinh") -> None:
        """Khoi tao bo dieu phoi voi cau hinh va cac lop nghiep vu cua pipeline.

        Tham so:
            cau_hinh: doi tuong DocCauHinh da xac thuc tu tep cau_hinh.yaml.

        Tra ve:
            Khong co gia tri tra ve.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        _them_duong_dan_src()
        from gia_nha_tphcm.bieu_do import VeBieuDo
        from gia_nha_tphcm.lam_sach import BoLamSach
        from gia_nha_tphcm.phan_tich import BoPhanTich

        self._cau_hinh = cau_hinh
        self._goc_du_an = cau_hinh.duong_dan_tep.resolve().parent
        self._bo_lam_sach: BoLamSach = BoLamSach(cau_hinh)
        self._bo_phan_tich: BoPhanTich = BoPhanTich(cau_hinh)
        self._bo_ve_bieu_do: VeBieuDo = VeBieuDo(cau_hinh)
        self._logger = logging.getLogger("gia_nha_tphcm.pipeline")

    @property
    def cau_hinh(self) -> "DocCauHinh":
        """Tra ve doi tuong cau hinh dang su dung.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Doi tuong DocCauHinh cua pipeline.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return self._cau_hinh

    @staticmethod
    def _lay_chuoi_duong_dan(cau_hinh: "DocCauHinh", khoa: str) -> str:
        """Lay va kiem tra gia tri chuoi cua mot khoa trong nhom duong_dan."""
        ban_do = cau_hinh.duong_dan
        if khoa not in ban_do:
            raise LoiChayChuongTrinhError(
                f"Thieu khoa 'duong_dan.{khoa}' trong tep '{cau_hinh.duong_dan_tep}'."
            )
        gia_tri = ban_do[khoa]
        if not isinstance(gia_tri, str) or not gia_tri.strip():
            raise LoiChayChuongTrinhError(
                f"Khoa 'duong_dan.{khoa}' trong tep '{cau_hinh.duong_dan_tep}' "
                f"phai la chuoi duong dan khac rong (nhan duoc: {gia_tri!r})."
            )
        return gia_tri.strip()

    def _giai_quyet_duong_dan(self, khoa: str) -> Path:
        """Giai quyet duong dan tuong doi theo thu muc goc cua tep cau hinh."""
        chuoi = self._lay_chuoi_duong_dan(self._cau_hinh, khoa)
        duong_dan = Path(chuoi)
        if not duong_dan.is_absolute():
            return self._goc_du_an / duong_dan
        return duong_dan

    def lay_duong_dan_ghi_an_toan(self, khoa: str) -> Path:
        """Giai quyet va kiem tra an toan cho mot duong dan dich ghi trong YAML.

        Tham so:
            khoa: ten khoa trong nhom duong_dan cua cau_hinh.yaml.

        Tra ve:
            Doi tuong Path da kiem tra khong nam trong data/raw/ va khong trung nguon.

        Ngoai le:
            LoiChayChuongTrinhError: khi duong dan sai kieu, trong data/raw/ hoac trung nguon.
        """
        return self._kiem_tra_dich_ghi_an_toan(self._giai_quyet_duong_dan(khoa), khoa)

    @staticmethod
    def _nam_trong_data_raw(duong_dan: Path) -> bool:
        """Kiem tra duong dan co nam trong thu muc chi doc data/raw/ hay khong."""
        chuan = duong_dan.resolve()
        cac_phan = [phan.lower() for phan in chuan.parts]
        for i in range(len(cac_phan) - 1):
            if cac_phan[i] == "data" and cac_phan[i + 1] == "raw":
                return True
        return False

    def _cac_tep_nguon_can_bao_ve(self) -> list[Path]:
        """Liet ke moi tep nguon va tep hien co trong data/raw/ can bao ve."""
        danh_sach: list[Path] = []
        da_thay: set[Path] = set()
        for khoa_nguon in ("tin_dang_tho", "dan_so_tho"):
            nguon = self._giai_quyet_duong_dan(khoa_nguon)
            if nguon.exists():
                chuan = nguon.resolve()
                if chuan not in da_thay:
                    da_thay.add(chuan)
                    danh_sach.append(nguon)
        for goc in (THU_MUC_GOC, self._goc_du_an):
            thu_muc_raw = goc / "data" / "raw"
            if thu_muc_raw.is_dir():
                for tep_raw in thu_muc_raw.rglob("*"):
                    if tep_raw.is_file():
                        chuan = tep_raw.resolve()
                        if chuan not in da_thay:
                            da_thay.add(chuan)
                            danh_sach.append(tep_raw)
        return danh_sach

    def _kiem_tra_trung_ban_the(self, dich: Path, ten_khoa: str) -> None:
        """Chan lien ket cung (hardlink) hoac trung ban the (samefile) voi nguon."""
        if not dich.exists():
            return

        if dich.is_dir():
            for goc in (THU_MUC_GOC, self._goc_du_an):
                thu_muc_raw = goc / "data" / "raw"
                if thu_muc_raw.is_dir():
                    try:
                        if os.path.samefile(dich, thu_muc_raw):
                            raise LoiChayChuongTrinhError(
                                f"Cam ghi tep vao thu muc chi doc data/raw/ "
                                f"(khoa 'duong_dan.{ten_khoa}' = '{dich}')."
                            )
                    except OSError:
                        continue
            ung_vien = [p for p in dich.rglob("*") if p.is_file()]
        else:
            ung_vien = [dich]

        if not ung_vien:
            return

        tep_nguon = self._cac_tep_nguon_can_bao_ve()
        for muc in ung_vien:
            for nguon in tep_nguon:
                try:
                    if os.path.samefile(muc, nguon):
                        raise LoiChayChuongTrinhError(
                            f"Dich ghi 'duong_dan.{ten_khoa}' ('{muc}') lien ket cung "
                            f"hoac trung ban the voi tep nguon '{nguon}'."
                        )
                except OSError:
                    continue

    def _kiem_tra_dich_ghi_an_toan(self, dich: Path, ten_khoa: str) -> Path:
        """Chan ghi de vao data/raw/ (moi goc), trung nguon va lien ket cung (4.1)."""
        dich_chuan = dich.resolve()
        for goc in (THU_MUC_GOC, self._goc_du_an):
            thu_muc_raw = (goc / "data" / "raw").resolve()
            if dich_chuan == thu_muc_raw or thu_muc_raw in dich_chuan.parents:
                raise LoiChayChuongTrinhError(
                    f"Cam ghi tep vao thu muc chi doc data/raw/ "
                    f"(khoa 'duong_dan.{ten_khoa}' = '{dich}')."
                )
        if self._nam_trong_data_raw(dich_chuan):
            raise LoiChayChuongTrinhError(
                f"Cam ghi tep vao thu muc chi doc data/raw/ "
                f"(khoa 'duong_dan.{ten_khoa}' = '{dich}')."
            )

        for khoa_nguon in ("tin_dang_tho", "dan_so_tho"):
            nguon = self._giai_quyet_duong_dan(khoa_nguon).resolve()
            if dich_chuan == nguon:
                raise LoiChayChuongTrinhError(
                    f"Dich ghi 'duong_dan.{ten_khoa}' trung voi tep nguon "
                    f"'duong_dan.{khoa_nguon}' ('{nguon}')."
                )

        self._kiem_tra_trung_ban_the(dich, ten_khoa)
        return dich

    @staticmethod
    def _co_dinh_seed(seed: int) -> None:
        """Co dinh bo sinh so ngau nhien Python va NumPy de dam bao tai lap."""
        random.seed(seed)
        np.random.seed(seed)

    @staticmethod
    def _luu_parquet_an_toan(df: pd.DataFrame, dich: Path) -> None:
        """Ghi DataFrame ra tep Parquet theo co che atomic bang tep tam."""
        dich.parent.mkdir(parents=True, exist_ok=True)
        fd, duong_dan_tam = tempfile.mkstemp(dir=str(dich.parent), suffix=".tmp")
        os.close(fd)
        da_thay = False
        try:
            df.to_parquet(duong_dan_tam, index=False)
            os.replace(duong_dan_tam, dich)
            da_thay = True
        finally:
            if not da_thay:
                Path(duong_dan_tam).unlink(missing_ok=True)

    @staticmethod
    def _luu_csv_an_toan(df: pd.DataFrame, dich: Path) -> None:
        """Ghi DataFrame ra tep CSV UTF-8 theo co che atomic bang tep tam."""
        dich.parent.mkdir(parents=True, exist_ok=True)
        fd, duong_dan_tam = tempfile.mkstemp(dir=str(dich.parent), suffix=".tmp")
        os.close(fd)
        da_thay = False
        try:
            df.to_csv(duong_dan_tam, index=False, encoding="utf-8")
            os.replace(duong_dan_tam, dich)
            da_thay = True
        finally:
            if not da_thay:
                Path(duong_dan_tam).unlink(missing_ok=True)

    def _dinh_dang_duong_dan_tuong_doi(self, duong_dan: Path, khoa_thu_muc: str) -> str:
        """Chuyen duong dan tep ket qua sang dang tuong doi POSIX cho tom_tat.json."""
        try:
            return duong_dan.resolve().relative_to(self._goc_du_an).as_posix()
        except ValueError:
            goc_cau_hinh = Path(self._lay_chuoi_duong_dan(self._cau_hinh, khoa_thu_muc))
            return (goc_cau_hinh / duong_dan.name).as_posix()

    @staticmethod
    def _chuan_hoa_gia_tri_json(gia_tri: Any, ten_khoa: str) -> Any:
        """Chuan hoa kieu NumPy sang kieu Python va chan NaN/Infinity."""
        if isinstance(gia_tri, (bool, np.bool_)):
            return bool(gia_tri)
        if isinstance(gia_tri, (int, np.integer)):
            return int(gia_tri)
        if isinstance(gia_tri, (float, np.floating)):
            so = float(gia_tri)
            if not math.isfinite(so):
                raise LoiChayChuongTrinhError(
                    f"Gia tri khong huu han (NaN/Inf) tai khoa '{ten_khoa}'."
                )
            return so
        if isinstance(gia_tri, str):
            return gia_tri
        if isinstance(gia_tri, list):
            return [
                BoDieuPhoiPipeline._chuan_hoa_gia_tri_json(pt, f"{ten_khoa}[{i}]")
                for i, pt in enumerate(gia_tri)
            ]
        if isinstance(gia_tri, dict):
            return {
                str(k): BoDieuPhoiPipeline._chuan_hoa_gia_tri_json(
                    v, f"{ten_khoa}.{k}"
                )
                for k, v in gia_tri.items()
            }
        raise LoiChayChuongTrinhError(
            f"Gia tri tai khoa '{ten_khoa}' co kieu khong hop le cho JSON: "
            f"{type(gia_tri).__name__}"
        )

    def _doc_tin_dang_tho(self) -> pd.DataFrame:
        """Doc nguon tin dang tho bang NapParquet tu mo-dun nap.py."""
        from gia_nha_tphcm.nap import NapParquet

        duong_dan_tho = self._giai_quyet_duong_dan("tin_dang_tho")
        cot_bat_buoc = tuple(self._cau_hinh.lam_sach.get("cot_bat_buoc", ()))
        return NapParquet(duong_dan_tho, cot_bat_buoc=cot_bat_buoc).nap()

    def _doc_dan_so_tho(self) -> pd.DataFrame:
        """Doc nguon dan so TP.HCM bang NapJson tu mo-dun nap.py."""
        from gia_nha_tphcm.nap import NapJson

        duong_dan_ds = self._giai_quyet_duong_dan("dan_so_tho")
        phan_tich = self._cau_hinh.phan_tich
        cot_bat_buoc = (
            phan_tich["khoa_phai"],
            *phan_tich.get("cot_tu_nguon_dan_so", ()),
        )
        return NapJson(duong_dan_ds, cot_bat_buoc=cot_bat_buoc).nap()

    def _doc_parquet_noi_bo(self, duong_dan: Path, giai_doan_truoc: str) -> pd.DataFrame:
        """Doc tep Parquet trung gian/da xu ly qua NapParquet de bat loi hong tep an toan."""
        from gia_nha_tphcm.nap import NapParquet

        if not duong_dan.is_file():
            raise LoiChayChuongTrinhError(
                f"Chua co tep du lieu '{duong_dan}'. "
                f"Hay chay '--giai-doan {giai_doan_truoc}' truoc."
            )
        return NapParquet(duong_dan).nap()

    def chay_nap(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Chay giai doan nap toan bo hai nguon du lieu tho.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Cap DataFrame (bang tin dang tho, bang dan so TP.HCM).

        Ngoai le:
            LoiChayChuongTrinhError: khi thieu mo-dun nap.py hoac khoa duong dan sai.
            LoiDuLieuError: khi tep nguon thieu, hong hoac sai cau truc.
        """
        bat_dau = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        self._logger.info("Bat dau giai doan nap luc %s", bat_dau)
        df_bds = self._doc_tin_dang_tho()
        df_ds = self._doc_dan_so_tho()
        self._logger.info(
            "Xong nap: tin_dang_vao=%d, tin_dang_ra=%d, dan_so_vao=%d, dan_so_ra=%d, "
            "bi_loai=0 (doc nguyen ven nguon tho)",
            len(df_bds),
            len(df_bds),
            len(df_ds),
            len(df_ds),
        )
        print("[xong] nap")
        return df_bds, df_ds

    def chay_lam_sach(
        self,
        df_tho: pd.DataFrame | None = None,
    ) -> tuple[pd.DataFrame, dict[str, int], int]:
        """Chay giai doan lam sach du lieu va luu bang trung gian vao data/interim/.

        Tham so:
            df_tho: bang du lieu tho tuy chon; neu None se tu doc tu cau_hinh.yaml.

        Tra ve:
            Bo ba (df_sach, thong_ke_4_khoa, so_dong_tho_tinh_muc_tieu).

        Ngoai le:
            LoiChayChuongTrinhError: khi thieu tep nguon hoac dich ghi khong an toan.
            LoiLamSachError: khi bang du lieu dau vao vi pham quy tac lam sach.
        """
        bat_dau = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        self._logger.info("Bat dau giai doan lam-sach luc %s", bat_dau)

        duong_dan_ra = self._kiem_tra_dich_ghi_an_toan(
            self._giai_quyet_duong_dan("trung_gian"), "trung_gian"
        )
        bang_vao = df_tho if df_tho is not None else self._doc_tin_dang_tho()
        df_sach = self._bo_lam_sach.lam_sach(bang_vao)
        thong_ke = self._bo_lam_sach.thong_ke_lam_sach(bang_vao, df_sach)
        nhat_ky = self._bo_lam_sach.nhat_ky_gan_nhat

        self._luu_parquet_an_toan(df_sach, duong_dan_ra)

        self._logger.info(
            "Xong lam-sach: toan_quoc=%d, loai_ngoai_tinh=%d, vao_tinh=%d, ra=%d, "
            "loai_trong_tinh=%d (thieu_loi=%d, ngoai_lai=%d, trung=%d), "
            "thong_ke=%s, luu=%s",
            nhat_ky["so_dong_toan_quoc"],
            nhat_ky["loai_ngoai_tinh"],
            nhat_ky["so_dong_vao"],
            nhat_ky["so_dong_ra"],
            nhat_ky["so_dong_vao"] - nhat_ky["so_dong_ra"],
            nhat_ky["loai_thieu_hoac_loi_dinh_dang"],
            nhat_ky["loai_ngoai_lai"],
            nhat_ky["loai_trung"],
            thong_ke,
            self._lay_chuoi_duong_dan(self._cau_hinh, "trung_gian"),
        )
        print("[xong] lam-sach")
        return df_sach, thong_ke, int(nhat_ky["so_dong_vao"])

    def _luu_bang_ket_qua(
        self,
        df: pd.DataFrame,
        thu_muc_bang: Path,
        ten_tep: str,
    ) -> str:
        """Kiem tra an toan, luu bang CSV UTF-8 va tra ve duong dan tuong doi POSIX."""
        tep_dich = self._kiem_tra_dich_ghi_an_toan(thu_muc_bang / ten_tep, "thu_muc_bang")
        self._luu_csv_an_toan(df, tep_dich)
        return self._dinh_dang_duong_dan_tuong_doi(tep_dich, "thu_muc_bang")

    def chay_phan_tich(
        self,
        df_sach: pd.DataFrame | None = None,
        df_ds: pd.DataFrame | None = None,
    ) -> tuple[pd.DataFrame, dict[str, Any], list[str]]:
        """Chay giai doan ghep bang 1-nhieu, tong hop va tra loi cau hoi phan tich.

        Tham so:
            df_sach: bang du lieu sach tuy chon; neu None se doc tu data/interim/.
            df_ds: bang dan so tuy chon; neu None se doc tu nguon JSON theo cau hinh.

        Tra ve:
            Bo ba (bang da hop nhat, ket qua tra loi cau hoi, danh sach tep bang csv).

        Ngoai le:
            LoiChayChuongTrinhError: khi thieu tep trung gian hoac dich ghi khong an toan.
            LoiDuLieuError: khi du lieu hong, thieu cot hoac bang dan so trung khoa ghep.
        """
        bat_dau = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        self._logger.info("Bat dau giai doan phan-tich luc %s", bat_dau)

        duong_dan_xu_ly = self._kiem_tra_dich_ghi_an_toan(
            self._giai_quyet_duong_dan("da_xu_ly"), "da_xu_ly"
        )
        thu_muc_bang = self._kiem_tra_dich_ghi_an_toan(
            self._giai_quyet_duong_dan("thu_muc_bang"), "thu_muc_bang"
        )

        bang_sach = (
            df_sach
            if df_sach is not None
            else self._doc_parquet_noi_bo(
                self._giai_quyet_duong_dan("trung_gian"), "lam-sach"
            )
        )
        bang_ds = df_ds if df_ds is not None else self._doc_dan_so_tho()

        df_hop_nhat = self._bo_phan_tich.hop_nhat(bang_sach, bang_ds)
        nhat_ky_ghep = self._bo_phan_tich.nhat_ky_ghep

        self._luu_parquet_an_toan(df_hop_nhat, duong_dan_xu_ly)

        ds_bang: list[str] = []
        bang_khu_vuc = self._bo_phan_tich.tong_hop(df_hop_nhat, ["khu_vuc"])
        ds_bang.append(
            self._luu_bang_ket_qua(
                bang_khu_vuc, thu_muc_bang, "b1_tong_hop_theo_khu_vuc.csv"
            )
        )

        khoa_trai = str(self._cau_hinh.phan_tich["khoa_trai"])
        if (
            khoa_trai in df_hop_nhat.columns
            and "mat_do_dan_so" in df_hop_nhat.columns
            and bool(df_hop_nhat["mat_do_dan_so"].notna().any())
        ):
            bang_quan, _ = self._bo_phan_tich.phan_tich_theo_mat_do(df_hop_nhat)
            ds_bang.append(
                self._luu_bang_ket_qua(
                    bang_quan, thu_muc_bang, "b2_tong_hop_theo_quan_mat_do.csv"
                )
            )
        else:
            self._logger.warning(
                "Bo qua b2_tong_hop_theo_quan_mat_do.csv do thieu gia tri mat_do_dan_so."
            )

        if (
            "house_position" in df_hop_nhat.columns
            and bool(
                df_hop_nhat["house_position"]
                .isin(self._bo_phan_tich.VI_TRI_HOP_LE)
                .any()
            )
        ):
            bang_vt, bang_cheo = self._bo_phan_tich.phan_tich_theo_vi_tri(df_hop_nhat)
            ds_bang.append(
                self._luu_bang_ket_qua(
                    bang_vt, thu_muc_bang, "b3_so_sanh_mat_tien_hem.csv"
                )
            )
            if not bang_cheo.empty:
                ds_bang.append(
                    self._luu_bang_ket_qua(
                        bang_cheo, thu_muc_bang, "b4_bang_cheo_khu_vuc_vi_tri.csv"
                    )
                )
        else:
            self._logger.warning(
                "Bo qua bang so sanh mat tien/hem do khong co ban ghi Mat tien hoac Hem."
            )

        ket_qua = self._bo_phan_tich.tra_loi_cau_hoi(df_hop_nhat)
        self._logger.info(
            "Xong phan-tich: vao=%d, ra=%d, bi_loai=0, khong_khop_khoa=%d, so_bang=%d",
            nhat_ky_ghep.get("so_dong_vao", len(bang_sach)),
            nhat_ky_ghep.get("so_dong_ra", len(df_hop_nhat)),
            nhat_ky_ghep.get("so_dong_khong_khop", 0),
            len(ds_bang),
        )
        print("[xong] phan-tich")
        return df_hop_nhat, ket_qua, ds_bang

    def chay_bieu_do(self, df_hop_nhat: pd.DataFrame | None = None) -> list[str]:
        """Chay giai doan ve va xuat cac bieu do PNG vao ket_qua/hinh/.

        Tham so:
            df_hop_nhat: bang du lieu da hop nhat tuy chon; neu None se doc tu processed/.

        Tra ve:
            Danh sach duong dan tuong doi cua cac tep hinh da xuat.

        Ngoai le:
            LoiChayChuongTrinhError: khi thieu tep da xu ly hoac dich ghi khong an toan.
            LoiDuLieuError: khi tep da xu ly hong, rong hoac thieu cot ve bieu do.
        """
        bat_dau = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        self._logger.info("Bat dau giai doan bieu-do luc %s", bat_dau)

        bang_ve = (
            df_hop_nhat
            if df_hop_nhat is not None
            else self._doc_parquet_noi_bo(
                self._giai_quyet_duong_dan("da_xu_ly"), "phan-tich"
            )
        )

        thu_muc_hinh = self._kiem_tra_dich_ghi_an_toan(
            self._giai_quyet_duong_dan("thu_muc_hinh"), "thu_muc_hinh"
        )
        thu_muc_hinh.mkdir(parents=True, exist_ok=True)
        cac_hinh = self._bo_ve_bieu_do.ve_tat_ca(bang_ve, thu_muc_hinh)
        ds_hinh = [
            self._dinh_dang_duong_dan_tuong_doi(Path(p), "thu_muc_hinh")
            for p in cac_hinh
        ]
        self._logger.info(
            "Xong bieu-do: vao=%d, ra=%d hinh, bi_loai=0",
            len(bang_ve),
            len(ds_hinh),
        )
        print("[xong] bieu-do")
        return ds_hinh

    def ghi_tom_tat(
        self,
        so_dong_tho: int,
        so_dong_sach: int,
        thong_ke: dict[str, int],
        ket_qua: dict[str, Any],
        ds_hinh: list[str],
        ds_bang: list[str],
        thoi_gian_chay_giay: float,
    ) -> Path:
        """Ghi tep ket_qua/tom_tat.json ma hoa UTF-8 an toan, dung khuon Muc 5.4.

        Tham so:
            so_dong_tho: so dong du lieu muc tieu truoc khi lam sach.
            so_dong_sach: so dong hop le sau khi lam sach.
            thong_ke: tu dien 4 khoa tu thong_ke_lam_sach.
            ket_qua: tu dien toi thieu 3 khoa (so huu han hoac chuoi).
            ds_hinh: danh sach duong dan tep bieu do png.
            ds_bang: danh sach duong dan tep bang csv.
            thoi_gian_chay_giay: tong thoi gian thuc thi tinh bang giay.

        Tra ve:
            Doi tuong Path tro toi tep ket_qua/tom_tat.json vua ghi.

        Ngoai le:
            LoiChayChuongTrinhError: khi ket_qua khong du 3 khoa, chua NaN/Inf,
                sai kieu JSON hoac dich ghi vi pham quy tac data/raw/.
            OSError: khi khong the ghi tep tam hoac thay the tep dich.
        """
        if not isinstance(ket_qua, dict) or len(ket_qua) < 3:
            raise LoiChayChuongTrinhError(
                "Khoa 'ket_qua' trong tom_tat.json phai la tu dien co it nhat 3 khoa."
            )
        ket_qua_sach: dict[str, int | float | str] = {}
        for khoa, gia_tri in ket_qua.items():
            da_chuan = self._chuan_hoa_gia_tri_json(gia_tri, f"ket_qua.{khoa}")
            if isinstance(da_chuan, bool) or not isinstance(da_chuan, (int, float, str)):
                raise LoiChayChuongTrinhError(
                    f"Gia tri cua 'ket_qua.{khoa}' phai la so huu han hoac chuoi."
                )
            ket_qua_sach[str(khoa)] = da_chuan

        du_an = self._cau_hinh["du_an"]
        noi_dung = {
            "nhom": str(du_an["nhom"]),
            "thanh_vien": [str(tv) for tv in du_an["thanh_vien"]],
            "cau_hoi": str(du_an["cau_hoi"]),
            "nguon_du_lieu": [
                {
                    "ten": "tin dang bat dong san TP.HCM 2025-2026",
                    "loai": "parquet",
                    "duong_dan": self._lay_chuoi_duong_dan(
                        self._cau_hinh, "tin_dang_tho"
                    ),
                },
                {
                    "ten": "nien giam thong ke dan so TP.HCM 2024",
                    "loai": "json",
                    "duong_dan": self._lay_chuoi_duong_dan(
                        self._cau_hinh, "dan_so_tho"
                    ),
                },
            ],
            "so_dong_tho": int(so_dong_tho),
            "so_dong_sach": int(so_dong_sach),
            "thong_ke_lam_sach": self._chuan_hoa_gia_tri_json(
                thong_ke, "thong_ke_lam_sach"
            ),
            "ket_qua": ket_qua_sach,
            "hinh": [str(p) for p in ds_hinh],
            "bang": [str(p) for p in ds_bang],
            "seed": int(self._cau_hinh.seed),
            "phien_ban_python": platform.python_version(),
            "thoi_gian_chay_giay": round(
                float(
                    self._chuan_hoa_gia_tri_json(
                        thoi_gian_chay_giay, "thoi_gian_chay_giay"
                    )
                ),
                2,
            ),
        }
        chuoi_json = json.dumps(noi_dung, ensure_ascii=False, indent=2, allow_nan=False)

        duong_dan_tom_tat = self._kiem_tra_dich_ghi_an_toan(
            self._giai_quyet_duong_dan("tom_tat"), "tom_tat"
        )
        duong_dan_tom_tat.parent.mkdir(parents=True, exist_ok=True)
        fd, duong_dan_tam = tempfile.mkstemp(
            dir=str(duong_dan_tom_tat.parent), suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as tep_tam:
                tep_tam.write(chuoi_json)
            os.replace(duong_dan_tam, duong_dan_tom_tat)
        except OSError:
            if Path(duong_dan_tam).exists():
                Path(duong_dan_tam).unlink(missing_ok=True)
            raise

        self._logger.info(
            "Da ghi tep tom tat ket qua tai %s",
            self._lay_chuoi_duong_dan(self._cau_hinh, "tom_tat"),
        )
        return duong_dan_tom_tat

    def chay(self, giai_doan: str) -> None:
        """Thuc thi giai doan duoc yeu cau tu dong lenh.

        Tham so:
            giai_doan: mot trong ('nap', 'lam-sach', 'phan-tich', 'bieu-do', 'tat-ca').

        Tra ve:
            Khong co gia tri tra ve.

        Ngoai le:
            LoiChayChuongTrinhError: khi ten giai doan khong hop le hoac giai doan that bai.
        """
        bat_dau = time.perf_counter()
        seed = int(self._cau_hinh.seed)
        self._co_dinh_seed(seed)
        self._logger.info("Khoi chay giai doan '%s' voi seed=%d", giai_doan, seed)
        if giai_doan == "nap":
            self.chay_nap()
        elif giai_doan == "lam-sach":
            self.chay_lam_sach()
        elif giai_doan == "phan-tich":
            self.chay_phan_tich()
        elif giai_doan == "bieu-do":
            self.chay_bieu_do()
        elif giai_doan == "tat-ca":
            df_bds, df_ds = self.chay_nap()
            df_sach, thong_ke, so_dong_tho = self.chay_lam_sach(df_bds)
            df_hop_nhat, ket_qua, ds_bang = self.chay_phan_tich(df_ds=df_ds)
            ds_hinh = self.chay_bieu_do(df_hop_nhat)
            self.ghi_tom_tat(
                so_dong_tho=so_dong_tho,
                so_dong_sach=len(df_sach),
                thong_ke=thong_ke,
                ket_qua=ket_qua,
                ds_hinh=ds_hinh,
                ds_bang=ds_bang,
                thoi_gian_chay_giay=time.perf_counter() - bat_dau,
            )
        else:
            raise LoiChayChuongTrinhError(f"Giai doan khong hop le: '{giai_doan}'")

    def __repr__(self) -> str:
        """Tra ve chuoi mo ta ngan gon bo dieu phoi pipeline.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Chuoi bieu dien tep cau hinh va seed cua pipeline.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return f"BoDieuPhoiPipeline(cau_hinh={self._cau_hinh!r})"


def _dong_nhat_ky() -> None:
    """Dong sach cac bo xu ly tep cua root logger de khong giu khoa tep tren Windows."""
    bo_ghi = logging.getLogger()
    for handler in list(bo_ghi.handlers):
        handler.flush()
        handler.close()
    bo_ghi.handlers.clear()


def thiet_lap_nhat_ky(duong_dan_log: Path, ghi_de: bool = False) -> None:
    """Cau hinh bo ghi nhat ky chi tiet ra tep ket_qua/nhat_ky.log.

    Tham so:
        duong_dan_log: duong dan toi tep nhat ky can ghi.
        ghi_de: True de tao tep moi cho lan chay tat-ca; False de ghi noi tiep.

    Tra ve:
        Khong co gia tri tra ve.

    Ngoai le:
        OSError: khi khong tao duoc thu muc hoac mo tep nhat ky.
    """
    duong_dan_log.parent.mkdir(parents=True, exist_ok=True)
    _dong_nhat_ky()
    bo_ghi = logging.getLogger()
    bo_ghi.setLevel(logging.INFO)

    che_do = "w" if ghi_de else "a"
    xu_ly_tep = logging.FileHandler(duong_dan_log, mode=che_do, encoding="utf-8")
    xu_ly_tep.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    )
    bo_ghi.addHandler(xu_ly_tep)


def tao_bo_phan_tich_tham_so() -> argparse.ArgumentParser:
    """Tao bo phan tich tham so dong lenh argparse dung quy uoc Muc 5.3.

    Tham so:
        Khong co tham so.

    Tra ve:
        Doi tuong ArgumentParser da cau hinh --giai-doan va --cau-hinh.

    Ngoai le:
        Khong phat sinh ngoai le.
    """
    parser = argparse.ArgumentParser(
        description="Chuong trinh phan tich gia nha dat TP.HCM (MTH10605)."
    )
    parser.add_argument(
        "--giai-doan",
        required=True,
        choices=CAC_GIAI_DOAN,
        help="Giai doan can chay: nap, lam-sach, phan-tich, bieu-do hoac tat-ca.",
    )
    parser.add_argument(
        "--cau-hinh",
        default=None,
        help=(
            "Duong dan tuong doi toi tep cau hinh YAML "
            "(mac dinh: cau_hinh.yaml o thu muc goc kho)."
        ),
    )
    return parser


def _tim_tep_cau_hinh(duong_dan_truyen: str | None) -> Path:
    """Tim tep cau hinh: mac dinh lay o goc kho, neu chi dinh thi ton trong."""
    if duong_dan_truyen is None:
        return THU_MUC_GOC / "cau_hinh.yaml"
    duong_dan = Path(duong_dan_truyen)
    if duong_dan.is_file():
        return duong_dan
    if not duong_dan.is_absolute():
        duong_dan_goc = THU_MUC_GOC / duong_dan
        if duong_dan_goc.is_file():
            return duong_dan_goc
    return duong_dan


def main(ds_tham_so: list[str] | None = None) -> int:
    """Ham chinh thuc thi CLI va tra ve ma thoat 0 hoac khac 0.

    Tham so:
        ds_tham_so: danh sach tham so tuy chon dung cho kiem thu.

    Tra ve:
        0 neu chay thanh cong, ma khac 0 neu co loi (khong tran traceback).

    Ngoai le:
        Khong de ngoai le chua xu ly tran ra man hinh.
    """
    parser = tao_bo_phan_tich_tham_so()
    try:
        tham_so = parser.parse_args(ds_tham_so)
    except SystemExit as loi_thoat:
        return int(loi_thoat.code) if isinstance(loi_thoat.code, int) else 2

    _them_duong_dan_src()
    import pyarrow.lib as pa_lib

    from gia_nha_tphcm.cau_hinh import DocCauHinh, LoiCauHinhError
    from gia_nha_tphcm.lam_sach import LoiLamSachError
    from gia_nha_tphcm.lop_co_so import LoiDuLieuError

    try:
        duong_dan_ch = _tim_tep_cau_hinh(tham_so.cau_hinh)
        cau_hinh = DocCauHinh(duong_dan_ch)
        dieu_phoi = BoDieuPhoiPipeline(cau_hinh)
        duong_dan_log = dieu_phoi.lay_duong_dan_ghi_an_toan("nhat_ky")
        thiet_lap_nhat_ky(duong_dan_log, ghi_de=(tham_so.giai_doan == "tat-ca"))
        dieu_phoi.chay(tham_so.giai_doan)
        return 0
    except (
        LoiCauHinhError,
        LoiDuLieuError,
        LoiLamSachError,
        LoiChayChuongTrinhError,
    ) as loi:
        logging.getLogger("gia_nha_tphcm.pipeline").error("Loi thuc thi: %s", loi)
        print(f"[loi] {loi}", file=sys.stderr)
        return 1
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        RuntimeError,
        pa_lib.ArrowException,
    ) as loi:
        logging.getLogger("gia_nha_tphcm.pipeline").error("Loi he thong: %s", loi)
        print(f"[loi] Xay ra loi khi chay '{tham_so.giai_doan}': {loi}", file=sys.stderr)
        return 1
    finally:
        _dong_nhat_ky()


if __name__ == "__main__":
    raise SystemExit(main())
