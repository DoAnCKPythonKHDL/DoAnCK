"""Mo-dun truc quan hoa ket qua phan tich gia nha dat TP.HCM."""

from collections.abc import Sequence
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gia_nha_tphcm.cau_hinh import DocCauHinh
from gia_nha_tphcm.lop_co_so import LoiDuLieuError

DON_VI_TRIEU_DONG = 1_000_000.0


class VeBieuDo:
    """Lop ve va xuat cac bieu do phan tich theo tham so cau hinh."""

    def __init__(self, cau_hinh: DocCauHinh | None = None) -> None:
        """Khoi tao bo ve bieu do bang quan he chua voi DocCauHinh.

        Tham so:
            cau_hinh: doi tuong DocCauHinh; mac dinh doc tu cau_hinh.yaml.

        Tra ve:
            Khong co gia tri tra ve.

        Ngoai le:
            LoiCauHinhError: khi tep cau_hinh.yaml khong ton tai hoac sai dinh dang.
        """
        self._cau_hinh = cau_hinh if cau_hinh is not None else DocCauHinh()
        self._danh_sach_tep: list[Path] = []

    @property
    def cau_hinh(self) -> DocCauHinh:
        """Tra ve doi tuong DocCauHinh dang duoc su dung.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Doi tuong DocCauHinh chua cac tham so bieu do va ten cot.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return self._cau_hinh

    @property
    def danh_sach_tep(self) -> list[Path]:
        """Tra ve danh sach duong dan tep PNG da tao o lan ve gan nhat.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Ban sao danh sach cac doi tuong Path toi tep PNG.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return list(self._danh_sach_tep)

    @staticmethod
    def kiem_tra_du_lieu_ve(
        df: pd.DataFrame,
        cot_bat_buoc: Sequence[str],
    ) -> None:
        """Kiem tra bang du lieu dau vao truoc khi ve bieu do.

        Tham so:
            df: bang du lieu da lam sach va hop nhat.
            cot_bat_buoc: danh sach ten cot phai co mat trong df.

        Tra ve:
            Khong co gia tri tra ve.

        Ngoai le:
            LoiDuLieuError: khi bang rong hoac thieu bat ky cot bat buoc nao.
        """
        if df.empty:
            raise LoiDuLieuError("Bang du lieu rong, khong the ve bieu do.")

        cot_thieu = [cot for cot in cot_bat_buoc if cot not in df.columns]
        if cot_thieu:
            raise LoiDuLieuError(
                f"Thieu cot bat buoc de ve bieu do: {', '.join(cot_thieu)}"
            )

    def _cot_can_thiet(self) -> tuple[str, str, str, str, str]:
        """Lay ten nam cot chuan tu cau hinh phan tich."""
        phan_tich = self._cau_hinh.phan_tich
        return (
            str(phan_tich["cot_don_gia"]),
            str(phan_tich["khoa_trai"]),
            "khu_vuc",
            "mat_do_dan_so",
            "house_position",
        )

    def _ve_don_gia_theo_khu_vuc(
        self,
        df: pd.DataFrame,
        cot_don_gia: str,
        thu_muc: Path,
    ) -> Path:
        """Ve bieu do cot ngang so sanh don gia trung vi theo khu vuc do thi."""
        thong_so = self._cau_hinh.bieu_do
        dpi = int(thong_so["dpi"])
        kich_thuoc = tuple(thong_so.get("kich_thuoc_mac_dinh", (10, 6)))
        mau_chinh = str(thong_so.get("mau_chinh", "#1f4e79"))
        mau_phu = str(thong_so.get("mau_phu", "#d95f02"))

        hop_le = df[["khu_vuc", cot_don_gia]].dropna()
        if hop_le.empty:
            raise LoiDuLieuError(
                "Khong co du lieu hop le cho khu_vuc va don gia."
            )

        trung_vi = (
            hop_le.groupby("khu_vuc", observed=True)[cot_don_gia]
            .median()
            .div(DON_VI_TRIEU_DONG)
            .sort_values(ascending=True)
        )
        trung_vi_chung = float(hop_le[cot_don_gia].median() / DON_VI_TRIEU_DONG)

        fig, ax = plt.subplots(figsize=kich_thuoc)
        vi_tri = np.arange(len(trung_vi))
        thanh = ax.barh(
            vi_tri,
            trung_vi.to_numpy(dtype=float),
            color=mau_chinh,
            height=0.6,
            label="Don gia trung vi theo khu vuc",
        )
        ax.axvline(
            trung_vi_chung,
            color=mau_phu,
            linestyle="--",
            linewidth=1.6,
            label=f"Trung vi toan TP.HCM ({trung_vi_chung:.1f})",
        )

        ax.set_yticks(vi_tri)
        ax.set_yticklabels(trung_vi.index.tolist())
        ax.set_xlim(0, float(trung_vi.max()) * 1.18)
        ax.set_xlabel("Don gia trung vi (trieu dong/m2)")
        ax.set_ylabel("Phan vung do thi")
        ax.set_title("So sanh don gia nha dat trung vi theo khu vuc TP.HCM")
        ax.grid(axis="x", linestyle=":", alpha=0.5)
        ax.legend(loc="lower right")

        for cot in thanh:
            rong = float(cot.get_width())
            ax.text(
                rong + float(trung_vi.max()) * 0.015,
                cot.get_y() + cot.get_height() / 2,
                f"{rong:.1f}",
                va="center",
                fontsize=9,
            )

        fig.tight_layout()
        tep_ra = thu_muc / "h1_don_gia_theo_khu_vuc.png"
        fig.savefig(tep_ra, dpi=dpi)
        plt.close(fig)
        return tep_ra

    def ve_tat_ca(
        self,
        df: pd.DataFrame,
        thu_muc_ra: str | Path,
    ) -> list[Path]:
        """Ve toan bo bieu do ket qua va luu duoi dang tep PNG.

        Tham so:
            df: bang du lieu da lam sach va hop nhat du cac cot phan tich.
            thu_muc_ra: thu muc dich de luu cac tep hinh PNG.

        Tra ve:
            Danh sach duong dan toi cac tep bieu do PNG da duoc tao.

        Ngoai le:
            LoiDuLieuError: khi df rong, thieu cot hoac khong co du lieu hop le.
        """
        cot_don_gia, cot_quan, cot_khu_vuc, cot_mat_do, cot_vi_tri = (
            self._cot_can_thiet()
        )
        self.kiem_tra_du_lieu_ve(
            df,
            (cot_don_gia, cot_quan, cot_khu_vuc, cot_mat_do, cot_vi_tri),
        )

        dich = Path(thu_muc_ra)
        dich.mkdir(parents=True, exist_ok=True)

        ket_qua = [self._ve_don_gia_theo_khu_vuc(df, cot_don_gia, dich)]
        self._danh_sach_tep = ket_qua
        return list(ket_qua)

    def __len__(self) -> int:
        """Tra ve so luong bieu do da ve o lan thuc thi gan nhat.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            So nguyen la so tep hinh PNG da duoc tao.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return len(self._danh_sach_tep)

    def __repr__(self) -> str:
        """Tra ve chuoi mo ta ngan gon doi tuong VeBieuDo.

        Tham so:
            Khong co tham so ngoai self.

        Tra ve:
            Chuoi bieu dien cau hinh dang dung va so bieu do da ve.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return (
            f"VeBieuDo(cau_hinh={self._cau_hinh!r}, "
            f"so_bieu_do={len(self)})"
        )


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Ve cac bieu do phan tich va luu vao thu muc dich.

    Tham so:
        df: bang du lieu da lam sach va hop nhat.
        thu_muc_ra: duong dan thu muc luu cac tep PNG ket qua.

    Tra ve:
        Danh sach duong dan toi cac tep PNG da duoc tao.

    Ngoai le:
        LoiDuLieuError: khi bang du lieu rong hoac thieu cot bat buoc.
    """
    bo_ve = VeBieuDo()
    return bo_ve.ve_tat_ca(df, thu_muc_ra)
