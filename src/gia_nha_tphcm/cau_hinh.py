"""Mo-dun doc va kiem tra tep cau hinh YAML cho du an."""

from pathlib import Path
from typing import Any
import yaml


class LoiCauHinhError(Exception):
    """Ngoai le phat ra khi tep cau hinh thieu hoac co gia tri khong hop le.

    Tham so:
        message: thong bao mo ta chi tiet loi cau hinh YAML.

    Tra ve:
        Doi tuong ngoai le ke thua tu Exception.

    Ngoai le:
        Khong phat sinh ngoai le phu khi khoi tao.
    """


class DocCauHinh:
    """Lop doc, kiem tra va cung cap cac tham so tu tep cau_hinh.yaml.

    Tham so:
        duong_dan_tep: duong dan tuong doi toi tep YAML cau hinh.

    Tra ve:
        Doi tuong DocCauHinh da xac thuc hop le cac nhom khoa va nguong.

    Ngoai le:
        LoiCauHinhError: khi tep khong ton tai, sai YAML hoac thieu khoa.
    """

    KHOA_BAT_BUOC = (
        "du_an",
        "duong_dan",
        "lam_sach",
        "chuan_hoa_quan",
        "bieu_do",
        "phan_tich",
    )

    def __init__(self, duong_dan_tep: str | Path = "cau_hinh.yaml") -> None:
        """Khoi tao doi tuong cau hinh va kiem tra tinh hop le ban dau.

        Tham so:
            duong_dan_tep: duong dan tuong doi toi tep YAML cau hinh.

        Tra ve:
            Khong co gia tri tra ve.

        Ngoai le:
            LoiCauHinhError: khi tep khong ton tai, sai cu phap YAML hoac thieu khoa.
        """
        self._duong_dan_tep = Path(duong_dan_tep)
        self._du_lieu = self._doc_va_kiem_tra()

    def _doc_va_kiem_tra(self) -> dict[str, Any]:
        """Doc noi dung YAML va xac thuc cac khoa bat buoc cung nguong gia tri."""
        if not self._duong_dan_tep.is_file():
            raise LoiCauHinhError(
                f"Khong tim thay tep cau hinh: {self._duong_dan_tep}"
            )
        try:
            with self._duong_dan_tep.open("r", encoding="utf-8") as tep:
                noi_dung = yaml.safe_load(tep)
        except yaml.YAMLError as loi:
            raise LoiCauHinhError(
                f"Tep cau hinh sai cu phap YAML ({self._duong_dan_tep}): {loi}"
            ) from loi

        if not isinstance(noi_dung, dict):
            raise LoiCauHinhError(
                f"Noi dung tep cau hinh phai la anh xa YAML: {self._duong_dan_tep}"
            )

        for khoa in self.KHOA_BAT_BUOC:
            if khoa not in noi_dung or not isinstance(noi_dung[khoa], dict):
                raise LoiCauHinhError(
                    f"Thieu hoac sai kieu nhom cau hinh bat buoc: '{khoa}'"
                )

        self._kiem_tra_du_lieu(noi_dung)
        return noi_dung

    def _kiem_tra_du_lieu(self, noi_dung: dict[str, Any]) -> None:
        """Kiem tra rang buoc gia tri cho seed, nguong lam sach va bieu do."""
        seed = noi_dung["du_an"].get("seed")
        if not isinstance(seed, int) or isinstance(seed, bool):
            raise LoiCauHinhError("Gia tri 'du_an.seed' phai la so nguyen.")

        nguong = noi_dung["lam_sach"].get("nguong")
        if not isinstance(nguong, dict):
            raise LoiCauHinhError("Thieu nhom 'lam_sach.nguong' trong cau hinh.")

        cac_nguong = (
            "gia_toi_thieu_vnd",
            "dien_tich_toi_thieu_m2",
            "dien_tich_toi_da_m2",
            "don_gia_m2_toi_thieu",
            "don_gia_m2_toi_da",
        )
        for ten in cac_nguong:
            if ten not in nguong:
                raise LoiCauHinhError(f"Thieu nguong bat buoc: 'lam_sach.nguong.{ten}'")
            self.kiem_tra_so_duong(nguong[ten], ten)

        if nguong["dien_tich_toi_thieu_m2"] >= nguong["dien_tich_toi_da_m2"]:
            raise LoiCauHinhError(
                "dien_tich_toi_thieu_m2 phai nho hon dien_tich_toi_da_m2."
            )
        if nguong["don_gia_m2_toi_thieu"] >= nguong["don_gia_m2_toi_da"]:
            raise LoiCauHinhError(
                "don_gia_m2_toi_thieu phai nho hon don_gia_m2_toi_da."
            )

        dpi = noi_dung["bieu_do"].get("dpi")
        self.kiem_tra_so_duong(dpi, "bieu_do.dpi")

        phan_tich = noi_dung["phan_tich"]
        for khoa in ("khoa_trai", "khoa_phai", "cot_don_gia"):
            if not phan_tich.get(khoa):
                raise LoiCauHinhError(f"Thieu khoa bat buoc: 'phan_tich.{khoa}'")

    @staticmethod
    def kiem_tra_so_duong(gia_tri: Any, ten_tham_so: str) -> float:
        """Kiem tra mot tham so cau hinh la so duong hop le.

        Tham so:
            gia_tri: gia tri can kiem tra.
            ten_tham_so: ten tham so dung de thong bao loi neu khong hop le.

        Tra ve:
            Gia tri da ep sang kieu float neu hop le.

        Ngoai le:
            LoiCauHinhError: khi gia tri khong phai so hoac nho hon hay bang 0.
        """
        if isinstance(gia_tri, bool) or not isinstance(gia_tri, (int, float)):
            raise LoiCauHinhError(f"Tham so '{ten_tham_so}' phai la kieu so.")
        ket_qua = float(gia_tri)
        if ket_qua <= 0:
            raise LoiCauHinhError(f"Tham so '{ten_tham_so}' phai lon hon 0.")
        return ket_qua

    @property
    def duong_dan_tep(self) -> Path:
        """Tra ve duong dan tep cau hinh dang su dung.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Doi tuong Path tro toi tep cau_hinh.yaml.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return self._duong_dan_tep

    @property
    def seed(self) -> int:
        """Tra ve gia tri seed co dinh dung cho tinh tai lap.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            So nguyen seed tu muc du_an.seed.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return int(self._du_lieu["du_an"]["seed"])

    @property
    def duong_dan(self) -> dict[str, str]:
        """Tra ve ban sao tu dien cac duong dan cua du an.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Tu dien anh xa ten khoa sang duong dan tuong doi.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return dict(self._du_lieu["duong_dan"])

    @property
    def lam_sach(self) -> dict[str, Any]:
        """Tra ve ban sao nhom tham so lam sach du lieu.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Tu dien cau hinh lam sach (tinh loc, cot bat buoc, nguong).

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return dict(self._du_lieu["lam_sach"])

    @property
    def nguong(self) -> dict[str, float]:
        """Tra ve ban sao tu dien cac nguong loc du lieu so.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Tu dien chua cac nguong gia va dien tich.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return dict(self._du_lieu["lam_sach"]["nguong"])

    @property
    def chuan_hoa_quan(self) -> dict[str, str]:
        """Tra ve bang anh xa chuan hoa ten quan/huyen TP.HCM.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Tu dien anh xa tu bien the chu thuong sang ten quan chuan.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return dict(self._du_lieu["chuan_hoa_quan"])

    @property
    def bieu_do(self) -> dict[str, Any]:
        """Tra ve cau hinh ve bieu do (dpi, kich thuoc, bang mau).

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Tu dien chua cac tham so ve bieu do.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return dict(self._du_lieu["bieu_do"])

    @property
    def phan_tich(self) -> dict[str, Any]:
        """Tra ve cau hinh ten cot va khoa ghep cho khau phan tich.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Tu dien chua khoa ghep, cot don gia va danh sach cot dau ra.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return dict(self._du_lieu["phan_tich"])

    def lay_duong_dan(self, khoa: str) -> Path:
        """Lay doi tuong Path tuong ung voi mot khoa trong muc duong_dan.

        Tham so:
            khoa: ten khoa trong nhom duong_dan cua cau_hinh.yaml.

        Tra ve:
            Doi tuong Path tuong doi cua tai nguyen duoc hoi.

        Ngoai le:
            LoiCauHinhError: khi khoa khong ton tai trong nhom duong_dan.
        """
        ban_do = self._du_lieu["duong_dan"]
        if khoa not in ban_do:
            raise LoiCauHinhError(f"Khong co khoa duong dan: '{khoa}'")
        return Path(ban_do[khoa])

    def __getitem__(self, khoa: str) -> Any:
        """Truy cap truc tiep mot nhom cau hinh theo ten khoa.

        Tham so:
            khoa: ten nhom cau hinh o cap ngoai cung.

        Tra ve:
            Gia tri cau hinh tuong ung voi khoa.

        Ngoai le:
            LoiCauHinhError: khi khoa khong ton tai trong cau hinh.
        """
        if khoa not in self._du_lieu:
            raise LoiCauHinhError(f"Khong co nhom cau hinh: '{khoa}'")
        return self._du_lieu[khoa]

    def __repr__(self) -> str:
        """Tra ve chuoi mo ta ngan gon doi tuong DocCauHinh.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Chuoi bieu dien ten tep cau hinh va gia tri seed.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return f"DocCauHinh(duong_dan_tep='{self._duong_dan_tep}', seed={self.seed})"
