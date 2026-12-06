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

    def _thong_so_ve(self) -> tuple[int, tuple[float, float], str, str]:
        """Lay bo tham so ve chung tu cau hinh bieu_do."""
        thong_so = self._cau_hinh.bieu_do
        dpi = int(thong_so["dpi"])
        kich_thuoc = tuple(thong_so.get("kich_thuoc_mac_dinh", (10, 6)))
        mau_chinh = str(thong_so.get("mau_chinh", "#1f4e79"))
        mau_phu = str(thong_so.get("mau_phu", "#d95f02"))
        return dpi, (float(kich_thuoc[0]), float(kich_thuoc[1])), mau_chinh, mau_phu

    def _ve_don_gia_theo_khu_vuc(
        self,
        df: pd.DataFrame,
        cot_don_gia: str,
        thu_muc: Path,
    ) -> Path:
        """Ve bieu do cot ngang so sanh don gia trung vi theo khu vuc do thi."""
        dpi, kich_thuoc, mau_chinh, mau_phu = self._thong_so_ve()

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

    def _ve_mat_do_va_don_gia(
        self,
        df: pd.DataFrame,
        cot_don_gia: str,
        cot_quan: str,
        thu_muc: Path,
    ) -> Path:
        """Ve bieu do phan tan giua mat do dan so va don gia trung vi theo quan."""
        dpi, kich_thuoc, _, _ = self._thong_so_ve()

        hop_le = df[[cot_quan, "khu_vuc", "mat_do_dan_so", cot_don_gia]].dropna()
        if hop_le.empty:
            raise LoiDuLieuError(
                "Khong co du lieu hop le cho mat do dan so va don gia."
            )

        theo_quan = (
            hop_le.groupby([cot_quan, "khu_vuc"], observed=True)
            .agg(
                mat_do=("mat_do_dan_so", "median"),
                don_gia=(cot_don_gia, "median"),
            )
            .reset_index()
        )
        theo_quan["don_gia_trieu"] = theo_quan["don_gia"] / DON_VI_TRIEU_DONG

        fig, ax = plt.subplots(figsize=kich_thuoc)
        for khu_vuc, nhom in theo_quan.groupby("khu_vuc", observed=True):
            ax.scatter(
                nhom["mat_do"].to_numpy(dtype=float),
                nhom["don_gia_trieu"].to_numpy(dtype=float),
                s=70,
                alpha=0.85,
                label=str(khu_vuc),
            )

        diem_nhan = self._chon_diem_gan_nhan(theo_quan, cot_quan)
        for _, dong in diem_nhan.iterrows():
            ax.annotate(
                str(dong[cot_quan]),
                (float(dong["mat_do"]), float(dong["don_gia_trieu"])),
                textcoords="offset points",
                xytext=(5, 4),
                fontsize=8,
            )

        ax.set_xlim(0, float(theo_quan["mat_do"].max()) * 1.12)
        ax.set_ylim(0, float(theo_quan["don_gia_trieu"].max()) * 1.15)
        ax.set_xlabel("Mat do dan so (nguoi/km2)")
        ax.set_ylabel("Don gia trung vi (trieu dong/m2)")
        ax.set_title("Tuong quan mat do dan so va don gia trung vi theo quan/huyen")
        ax.grid(True, linestyle=":", alpha=0.5)
        ax.legend(title="Khu vuc", loc="upper right", fontsize=8)

        fig.tight_layout()
        tep_ra = thu_muc / "h2_mat_do_dan_so_va_don_gia.png"
        fig.savefig(tep_ra, dpi=dpi)
        plt.close(fig)
        return tep_ra

    @staticmethod
    def _chon_diem_gan_nhan(
        theo_quan: pd.DataFrame,
        cot_quan: str,
    ) -> pd.DataFrame:
        """Chon cac don vi cuc tri de gan nhan tranh chong chu tren do thi."""
        if len(theo_quan) <= 8:
            return theo_quan
        chi_so = {
            theo_quan["don_gia_trieu"].idxmax(),
            theo_quan["don_gia_trieu"].idxmin(),
            theo_quan["mat_do"].idxmax(),
            theo_quan["mat_do"].idxmin(),
        }
        sap_xep = theo_quan.sort_values("don_gia_trieu", ascending=False)
        chi_so.update(sap_xep.head(3).index.tolist())
        return theo_quan.loc[list(chi_so), [cot_quan, "mat_do", "don_gia_trieu"]]

    def _ve_mat_tien_so_voi_hem(
        self,
        df: pd.DataFrame,
        cot_don_gia: str,
        thu_muc: Path,
    ) -> Path:
        """Ve bieu do cot nhom so sanh don gia nha mat tien va nha trong hem."""
        dpi, kich_thuoc, mau_chinh, mau_phu = self._thong_so_ve()

        vi_tri_hop_le = ("Mat tien", "Hem")
        hop_le = df[df["house_position"].isin(vi_tri_hop_le)][
            ["khu_vuc", "house_position", cot_don_gia]
        ].dropna()
        if hop_le.empty:
            raise LoiDuLieuError(
                "Khong co du lieu hop le cho nha mat tien va nha trong hem."
            )

        bang = (
            hop_le.groupby(["khu_vuc", "house_position"], observed=True)[cot_don_gia]
            .median()
            .div(DON_VI_TRIEU_DONG)
            .unstack(fill_value=0.0)
        )
        for cot in vi_tri_hop_le:
            if cot not in bang.columns:
                bang[cot] = 0.0
        bang = bang.sort_values("Mat tien", ascending=False)

        fig, ax = plt.subplots(figsize=kich_thuoc)
        x = np.arange(len(bang))
        do_rong = 0.36
        thanh_mt = ax.bar(
            x - do_rong / 2,
            bang["Mat tien"].to_numpy(dtype=float),
            width=do_rong,
            color=mau_chinh,
            label="Nha mat tien",
        )
        thanh_hem = ax.bar(
            x + do_rong / 2,
            bang["Hem"].to_numpy(dtype=float),
            width=do_rong,
            color=mau_phu,
            label="Nha trong hem",
        )

        gia_lon_nhat = float(max(bang["Mat tien"].max(), bang["Hem"].max(), 1.0))
        ax.set_xticks(x)
        ax.set_xticklabels(bang.index.tolist(), rotation=15, ha="right")
        ax.set_ylim(0, gia_lon_nhat * 1.18)
        ax.set_xlabel("Phan vung do thi")
        ax.set_ylabel("Don gia trung vi (trieu dong/m2)")
        ax.set_title("So sanh don gia nha mat tien va nha trong hem theo khu vuc")
        ax.grid(axis="y", linestyle=":", alpha=0.5)
        ax.legend(loc="upper right")

        for nhom_cot in (thanh_mt, thanh_hem):
            for cot in nhom_cot:
                cao = float(cot.get_height())
                if cao > 0:
                    ax.text(
                        cot.get_x() + cot.get_width() / 2,
                        cao + gia_lon_nhat * 0.015,
                        f"{cao:.1f}",
                        ha="center",
                        va="bottom",
                        fontsize=8,
                    )

        fig.tight_layout()
        tep_ra = thu_muc / "h3_mat_tien_so_voi_hem.png"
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

        ket_qua = [
            self._ve_don_gia_theo_khu_vuc(df, cot_don_gia, dich),
            self._ve_mat_do_va_don_gia(df, cot_don_gia, cot_quan, dich),
            self._ve_mat_tien_so_voi_hem(df, cot_don_gia, dich),
        ]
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
