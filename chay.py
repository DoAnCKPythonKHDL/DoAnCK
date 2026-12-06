"""Diem vao dong lenh duy nhat dieu phoi cac giai doan cua chuong trinh."""

import argparse
import importlib
import json
import logging
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any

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
    """Ngoai le phat ra khi mot giai doan trong pipeline khong the thuc thi."""


class BoDieuPhoiPipeline:
    """Lop dieu phoi thu tu chay cac giai doan, ghi nhat ky va xuat tom tat."""

    def __init__(self, cau_hinh: "DocCauHinh") -> None:
        """Khoi tao bo dieu phoi voi doi tuong cau hinh va bo lam sach.

        Tham so:
            cau_hinh: doi tuong DocCauHinh da xac thuc tu tep cau_hinh.yaml.

        Tra ve:
            Khong co gia tri tra ve.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        _them_duong_dan_src()
        from gia_nha_tphcm.lam_sach import BoLamSach

        self._cau_hinh = cau_hinh
        self._bo_lam_sach = BoLamSach(cau_hinh)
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
    def _nap_mo_dun_tuy_chon(ten_mo_dun: str, ten_ham: str) -> Any:
        """Nap dong mot ham tu mo-dun cua nhom va bao loi ro rang neu chua co."""
        try:
            mo_dun = importlib.import_module(f"gia_nha_tphcm.{ten_mo_dun}")
        except ModuleNotFoundError as loi:
            raise LoiChayChuongTrinhError(
                f"Chua tim thay mo-dun 'src/gia_nha_tphcm/{ten_mo_dun}.py'. "
                f"Hay hoan thien hoac cap nhat nhanh chua mo-dun nay."
            ) from loi
        ham = getattr(mo_dun, ten_ham, None)
        if ham is None:
            raise LoiChayChuongTrinhError(
                f"Mo-dun '{ten_mo_dun}.py' thieu ham cong khai '{ten_ham}'."
            )
        return ham

    def _doc_tin_dang_tho(self) -> pd.DataFrame:
        """Doc nguon tin dang tho bang NapParquet tu mo-dun nap.py."""
        duong_dan_tho = self._cau_hinh.lay_duong_dan("tin_dang_tho")
        nap_parquet = self._nap_mo_dun_tuy_chon("nap", "NapParquet")
        cot_bat_buoc = tuple(self._cau_hinh.lam_sach.get("cot_bat_buoc", ()))
        return nap_parquet(duong_dan_tho, cot_bat_buoc=cot_bat_buoc).nap()

    def _doc_dan_so_tho(self) -> pd.DataFrame:
        """Doc nguon dan so TP.HCM bang NapJson tu mo-dun nap.py."""
        duong_dan_ds = self._cau_hinh.lay_duong_dan("dan_so_tho")
        nap_json = self._nap_mo_dun_tuy_chon("nap", "NapJson")
        phan_tich = self._cau_hinh.phan_tich
        cot_bat_buoc = (
            phan_tich["khoa_phai"],
            *phan_tich.get("cot_tu_nguon_dan_so", ()),
        )
        return nap_json(duong_dan_ds, cot_bat_buoc=cot_bat_buoc).nap()

    def chay_nap(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Chay giai doan nap toan bo hai nguon du lieu tho.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Cap DataFrame (bang tin dang tho, bang dan so TP.HCM).

        Ngoai le:
            LoiChayChuongTrinhError: khi thieu mo-dun nap.py.
            LoiDuLieuError: khi tep nguon thieu, hong hoac sai cau truc.
        """
        bat_dau = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        self._logger.info("Bat dau giai doan nap luc %s", bat_dau)
        df_bds = self._doc_tin_dang_tho()
        df_ds = self._doc_dan_so_tho()
        self._logger.info(
            "Xong nap: tin_dang=%d dong, dan_so=%d dong",
            len(df_bds),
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
            LoiChayChuongTrinhError: khi thieu tep du lieu tho.
            LoiLamSachError: khi bang du lieu dau vao vi pham quy tac lam sach.
        """
        bat_dau = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        self._logger.info("Bat dau giai doan lam-sach luc %s", bat_dau)

        bang_vao = df_tho if df_tho is not None else self._doc_tin_dang_tho()
        df_sach = self._bo_lam_sach.lam_sach(bang_vao)
        thong_ke = self._bo_lam_sach.thong_ke_lam_sach(bang_vao, df_sach)
        nhat_ky = self._bo_lam_sach.nhat_ky_gan_nhat

        duong_dan_ra = self._cau_hinh.lay_duong_dan("trung_gian")
        duong_dan_ra.parent.mkdir(parents=True, exist_ok=True)
        df_sach.to_parquet(duong_dan_ra, index=False)

        self._logger.info(
            "Xong lam-sach: vao=%d, ra=%d, bi_loai=%d (thieu_loi=%d, ngoai_lai=%d, trung=%d), "
            "thong_ke=%s, luu=%s",
            nhat_ky["so_dong_vao"],
            nhat_ky["so_dong_ra"],
            nhat_ky["so_dong_vao"] - nhat_ky["so_dong_ra"],
            nhat_ky["loai_thieu_hoac_loi_dinh_dang"],
            nhat_ky["loai_ngoai_lai"],
            nhat_ky["loai_trung"],
            thong_ke,
            duong_dan_ra,
        )
        print("[xong] lam-sach")
        return df_sach, thong_ke, int(nhat_ky["so_dong_vao"])

    def chay_phan_tich(self) -> tuple[pd.DataFrame, dict[str, Any], list[str]]:
        """Chay giai doan ghep bang, tong hop va tra loi cau hoi phan tich.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Bo ba (bang da hop nhat, ket qua tra loi cau hoi, danh sach tep bang csv).

        Ngoai le:
            LoiChayChuongTrinhError: khi thieu mo-dun phan_tich.py hoac du lieu trung gian.
        """
        bat_dau = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        self._logger.info("Bat dau giai doan phan-tich luc %s", bat_dau)

        tra_loi_cau_hoi = self._nap_mo_dun_tuy_chon("phan_tich", "tra_loi_cau_hoi")
        tong_hop = self._nap_mo_dun_tuy_chon("phan_tich", "tong_hop")

        duong_dan_sach = self._cau_hinh.lay_duong_dan("trung_gian")
        if not duong_dan_sach.is_file():
            raise LoiChayChuongTrinhError(
                f"Chua co tep trung gian '{duong_dan_sach}'. Hay chay '--giai-doan lam-sach' truoc."
            )

        df_sach = pd.read_parquet(duong_dan_sach)
        df_ds = self._doc_dan_so_tho()

        khoa_trai = self._cau_hinh.phan_tich["khoa_trai"]
        khoa_phai = self._cau_hinh.phan_tich["khoa_phai"]
        cot_don_gia = self._cau_hinh.phan_tich["cot_don_gia"]

        df_hop_nhat = df_sach.merge(
            df_ds, left_on=khoa_trai, right_on=khoa_phai, how="left"
        )
        df_hop_nhat[cot_don_gia] = df_hop_nhat["price"] / df_hop_nhat["area"]

        duong_dan_xu_ly = self._cau_hinh.lay_duong_dan("da_xu_ly")
        duong_dan_xu_ly.parent.mkdir(parents=True, exist_ok=True)
        df_hop_nhat.to_parquet(duong_dan_xu_ly, index=False)

        thu_muc_bang = self._cau_hinh.lay_duong_dan("thu_muc_bang")
        thu_muc_bang.mkdir(parents=True, exist_ok=True)
        bang_khu_vuc = tong_hop(df_hop_nhat, ["khu_vuc"])
        tep_bang_1 = thu_muc_bang / "b1_tong_hop_theo_khu_vuc.csv"
        bang_khu_vuc.to_csv(tep_bang_1, index=False, encoding="utf-8")

        ket_qua = tra_loi_cau_hoi(df_hop_nhat)
        self._logger.info("Xong phan-tich: so_dong=%d", len(df_hop_nhat))
        print("[xong] phan-tich")
        return df_hop_nhat, ket_qua, [tep_bang_1.as_posix()]

    def chay_bieu_do(self, df_hop_nhat: pd.DataFrame | None = None) -> list[str]:
        """Chay giai doan ve va xuat cac bieu do PNG vao ket_qua/hinh/.

        Tham so:
            df_hop_nhat: bang du lieu da hop nhat tuy chon; neu None se doc tu processed/.

        Tra ve:
            Danh sach duong dan tuong doi cua cac tep hinh da xuat.

        Ngoai le:
            LoiChayChuongTrinhError: khi thieu mo-dun bieu_do.py hoac tep da xu ly.
        """
        bat_dau = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        self._logger.info("Bat dau giai doan bieu-do luc %s", bat_dau)
        ve_bieu_do = self._nap_mo_dun_tuy_chon("bieu_do", "ve_bieu_do")

        if df_hop_nhat is None:
            duong_dan_xu_ly = self._cau_hinh.lay_duong_dan("da_xu_ly")
            if not duong_dan_xu_ly.is_file():
                raise LoiChayChuongTrinhError(
                    f"Chua co tep da xu ly '{duong_dan_xu_ly}'. "
                    f"Hay chay '--giai-doan phan-tich' truoc."
                )
            df_hop_nhat = pd.read_parquet(duong_dan_xu_ly)

        thu_muc_hinh = self._cau_hinh.lay_duong_dan("thu_muc_hinh")
        thu_muc_hinh.mkdir(parents=True, exist_ok=True)
        cac_hinh = ve_bieu_do(df_hop_nhat, thu_muc_hinh)
        ds_hinh = [Path(p).as_posix() for p in cac_hinh]
        self._logger.info("Xong bieu-do: da xuat %d hinh", len(ds_hinh))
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
        """Ghi tep ket_qua/tom_tat.json ma hoa UTF-8 dung khuon Muc 5.4.

        Tham so:
            so_dong_tho: so dong du lieu muc tieu truoc khi lam sach.
            so_dong_sach: so dong hop le sau khi lam sach.
            thong_ke: tu dien 4 khoa tu thong_ke_lam_sach.
            ket_qua: tu dien so lieu tra loi cau hoi phan tich.
            ds_hinh: danh sach duong dan tep bieu do png.
            ds_bang: danh sach duong dan tep bang csv.
            thoi_gian_chay_giay: tong thoi gian thuc thi tinh bang giay.

        Tra ve:
            Doi tuong Path tro toi tep ket_qua/tom_tat.json vua ghi.

        Ngoai le:
            OSError: khi khong the ghi tep tom_tat.json.
        """
        du_an = self._cau_hinh["du_an"]
        noi_dung = {
            "nhom": str(du_an["nhom"]),
            "thanh_vien": list(du_an["thanh_vien"]),
            "cau_hoi": str(du_an["cau_hoi"]),
            "nguon_du_lieu": [
                {
                    "ten": "tin dang bat dong san TP.HCM 2025-2026",
                    "loai": "parquet",
                    "duong_dan": self._cau_hinh.duong_dan["tin_dang_tho"],
                },
                {
                    "ten": "nien giam thong ke dan so TP.HCM 2024",
                    "loai": "json",
                    "duong_dan": self._cau_hinh.duong_dan["dan_so_tho"],
                },
            ],
            "so_dong_tho": int(so_dong_tho),
            "so_dong_sach": int(so_dong_sach),
            "thong_ke_lam_sach": thong_ke,
            "ket_qua": ket_qua,
            "hinh": ds_hinh,
            "bang": ds_bang,
            "seed": self._cau_hinh.seed,
            "phien_ban_python": platform.python_version(),
            "thoi_gian_chay_giay": round(float(thoi_gian_chay_giay), 2),
        }
        duong_dan_tom_tat = self._cau_hinh.lay_duong_dan("tom_tat")
        duong_dan_tom_tat.parent.mkdir(parents=True, exist_ok=True)
        with duong_dan_tom_tat.open("w", encoding="utf-8") as tep:
            json.dump(noi_dung, tep, ensure_ascii=False, indent=2)
        self._logger.info("Da ghi tep tom tat ket qua tai %s", duong_dan_tom_tat)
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
        if giai_doan == "nap":
            self.chay_nap()
        elif giai_doan == "lam-sach":
            self.chay_lam_sach()
        elif giai_doan == "phan-tich":
            self.chay_phan_tich()
        elif giai_doan == "bieu-do":
            self.chay_bieu_do()
        elif giai_doan == "tat-ca":
            df_bds, _ = self.chay_nap()
            df_sach, thong_ke, so_dong_tho = self.chay_lam_sach(df_bds)
            df_hop_nhat, ket_qua, ds_bang = self.chay_phan_tich()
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


def thiet_lap_nhat_ky(duong_dan_log: Path) -> None:
    """Cau hinh bo ghi nhat ky chi tiet ra tep ket_qua/nhat_ky.log.

    Tham so:
        duong_dan_log: duong dan tuong doi toi tep nhat ky.

    Tra ve:
        Khong co gia tri tra ve.

    Ngoai le:
        OSError: khi khong tao duoc thu muc hoac mo tep nhat ky.
    """
    duong_dan_log.parent.mkdir(parents=True, exist_ok=True)
    bo_ghi = logging.getLogger()
    bo_ghi.handlers.clear()
    bo_ghi.setLevel(logging.INFO)

    xu_ly_tep = logging.FileHandler(duong_dan_log, mode="a", encoding="utf-8")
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
        default="cau_hinh.yaml",
        help="Duong dan tuong doi toi tep cau hinh YAML (mac dinh: cau_hinh.yaml).",
    )
    return parser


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
    from gia_nha_tphcm.cau_hinh import DocCauHinh, LoiCauHinhError
    from gia_nha_tphcm.lam_sach import LoiLamSachError
    from gia_nha_tphcm.lop_co_so import LoiDuLieuError

    try:
        cau_hinh = DocCauHinh(tham_so.cau_hinh)
        thiet_lap_nhat_ky(cau_hinh.lay_duong_dan("nhat_ky"))
        dieu_phoi = BoDieuPhoiPipeline(cau_hinh)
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
    except (OSError, ValueError, KeyError, RuntimeError) as loi:
        logging.getLogger("gia_nha_tphcm.pipeline").error("Loi he thong: %s", loi)
        print(f"[loi] Xay ra loi khi chay '{tham_so.giai_doan}': {loi}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
