"""Mo-dun truc quan hoa ket qua phan tich gia nha dat TP.HCM."""

from collections.abc import Sequence
from pathlib import Path
from matplotlib.axes import Axes
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter
import numpy as np
import pandas as pd

from gia_nha_tphcm.cau_hinh import DocCauHinh
from gia_nha_tphcm.lop_co_so import LoiDuLieuError
from gia_nha_tphcm.phan_tich import BoPhanTich

DON_VI_TRIEU_DONG = 1_000_000.0


class VeBieuDo:
    """Lop ve va xuat cac bieu do phan tich theo tham so cau hinh.

    Tham so:
        cau_hinh: doi tuong DocCauHinh tuy chon (mac dinh tu tim cau_hinh.yaml).

    Tra ve:
        Doi tuong VeBieuDo san sang xuat cac tep PNG dat chuan >= 150 dpi.

    Ngoai le:
        LoiCauHinhError: khi tep cau_hinh.yaml mac dinh khong ton tai hoac sai.
    """

    def __init__(self, cau_hinh: DocCauHinh | None = None) -> None:
        """Khoi tao bo ve bieu do bang quan he chua voi DocCauHinh.

        Tham so:
            cau_hinh: doi tuong DocCauHinh; mac dinh tu tim tep cau_hinh.yaml.

        Tra ve:
            Khong co gia tri tra ve.

        Ngoai le:
            LoiCauHinhError: khi tep cau_hinh.yaml khong ton tai hoac sai dinh dang.
        """
        self._cau_hinh = (
            cau_hinh if cau_hinh is not None else self._tai_cau_hinh_mac_dinh()
        )
        self._danh_sach_tep: list[Path] = []

    @staticmethod
    def _tai_cau_hinh_mac_dinh() -> DocCauHinh:
        """Tim va nap tep cau_hinh.yaml tu thu muc hien tai hoac thu muc goc kho."""
        duong_dan = Path("cau_hinh.yaml")
        if not duong_dan.is_file():
            duong_dan = Path(__file__).resolve().parents[2] / "cau_hinh.yaml"
        return DocCauHinh(duong_dan)

    @staticmethod
    def _tao_khung_hinh(kich_thuoc: tuple[float, float]) -> tuple[Figure, Axes]:
        """Khoi tao Figure va Axes bang backend Agg khong dung trang thai pyplot."""
        fig = Figure(figsize=kich_thuoc)
        FigureCanvasAgg(fig)
        ax = fig.subplots()
        return fig, ax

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

        thong_ke_kv = (
            hop_le.groupby("khu_vuc", observed=True)[cot_don_gia]
            .agg(trung_vi="median", so_tin="count")
            .sort_values("trung_vi", ascending=True)
        )
        trung_vi = thong_ke_kv["trung_vi"].div(DON_VI_TRIEU_DONG)
        so_tin_kv = thong_ke_kv["so_tin"].astype(int)
        trung_vi_chung = float(hop_le[cot_don_gia].median() / DON_VI_TRIEU_DONG)
        gia_lon_nhat = float(trung_vi.max())

        fig, ax = self._tao_khung_hinh(kich_thuoc)
        try:
            vi_tri = np.arange(len(trung_vi))
            thanh = ax.barh(
                vi_tri,
                trung_vi.to_numpy(dtype=float),
                color=mau_chinh,
                height=0.6,
                zorder=3,
                label="Đơn giá trung vị theo khu vực",
            )
            ax.axvline(
                trung_vi_chung,
                color=mau_phu,
                linestyle="--",
                linewidth=1.6,
                zorder=2,
                label=f"Trung vị toàn TP.HCM ({trung_vi_chung:.1f})",
            )

            nhan_truc_y = [
                f"{kv} (n={so:,})"
                for kv, so in zip(trung_vi.index.tolist(), so_tin_kv.tolist())
            ]
            ax.set_yticks(vi_tri)
            ax.set_yticklabels(nhan_truc_y)
            ax.set_xlim(0, gia_lon_nhat * 1.22)
            ax.set_xlabel("Đơn giá trung vị (triệu đồng/m²)")
            ax.set_ylabel("Phân vùng đô thị")
            ax.set_title(
                f"So sánh đơn giá nhà đất trung vị theo phân vùng đô thị "
                f"(n = {len(hop_le):,})"
            )
            ax.grid(axis="x", linestyle=":", alpha=0.5, zorder=1)
            ax.legend(loc="lower right")

            for cot in thanh:
                rong = float(cot.get_width())
                ax.text(
                    rong + gia_lon_nhat * 0.015,
                    cot.get_y() + cot.get_height() / 2,
                    f"{rong:.1f}",
                    va="center",
                    fontsize=9,
                    zorder=5,
                    bbox={
                        "facecolor": "white",
                        "edgecolor": "none",
                        "alpha": 0.85,
                        "pad": 1.2,
                    },
                )

            gia_thap_nhat = float(trung_vi.iloc[0])
            if len(trung_vi) >= 2 and gia_thap_nhat > 0.0:
                ty_so = gia_lon_nhat / gia_thap_nhat
                ten_thap = str(trung_vi.index[0])
                ax.annotate(
                    f"Cao gấp {ty_so:.2f} lần\n{ten_thap}",
                    xy=(gia_lon_nhat * 0.78, float(vi_tri[-1]) - 0.30),
                    xytext=(
                        gia_lon_nhat * 0.66,
                        max(float(vi_tri[-1]) - 1.55, 0.3),
                    ),
                    fontsize=8.8,
                    fontweight="bold",
                    color=mau_phu,
                    zorder=6,
                    bbox={
                        "boxstyle": "round,pad=0.35",
                        "facecolor": "#fff7ed",
                        "edgecolor": mau_phu,
                        "alpha": 0.95,
                    },
                    arrowprops={
                        "arrowstyle": "->",
                        "color": mau_phu,
                        "linewidth": 1.4,
                        "connectionstyle": "arc3,rad=0.12",
                    },
                )

            fig.tight_layout()
            tep_ra = thu_muc / "h1_don_gia_theo_khu_vuc.png"
            fig.savefig(tep_ra, dpi=dpi, bbox_inches="tight")
        finally:
            fig.clear()
        return tep_ra

    @staticmethod
    def _tinh_tuong_quan(x: np.ndarray, y: np.ndarray) -> float:
        """Tinh he so tuong quan Pearson an toan bang ham dung chung tu BoPhanTich.

        Tham so:
            x: mang gia tri thu nhat.
            y: mang gia tri thu hai co cung kich thuoc voi x.

        Tra ve:
            He so tuong quan Pearson nam trong [-1.0, 1.0]; 0.0 neu du lieu suy bien.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return BoPhanTich.tinh_tuong_quan(x, y)

    @staticmethod
    def _tinh_do_lech_nhan(
        diem_nhan: pd.DataFrame,
        max_x: float,
        max_y: float,
    ) -> list[tuple[int, int]]:
        """Tinh vi tri lech nhan (dx, dy) de tranh chong chu va cham truc hoanh."""
        dx_max = max(max_x, 1.0)
        dy_max = max(max_y, 1.0)
        da_dat: list[tuple[float, float]] = []
        ket_qua: list[tuple[int, int]] = []
        for _, dong in diem_nhan.iterrows():
            xn = float(dong["mat_do"]) / dx_max
            yn = float(dong["don_gia_trieu"]) / dy_max
            gan_nhau = any(
                abs(xn - px) < 0.08 and abs(yn - py) < 0.08
                for px, py in da_dat
            )
            if gan_nhau:
                ket_qua.append((10, 1) if yn < 0.05 else (6, -12))
            elif xn > 0.88:
                ket_qua.append((-42, 6))
            elif xn < 0.02 and yn < 0.06:
                ket_qua.append((0, 12))
            else:
                ket_qua.append((6, 5))
            da_dat.append((xn, yn))
        return ket_qua

    def _ve_mat_do_va_don_gia(
        self,
        df: pd.DataFrame,
        cot_don_gia: str,
        cot_quan: str,
        thu_muc: Path,
    ) -> Path:
        """Ve bieu do phan tan giua mat do dan so va don gia trung vi theo quan."""
        dpi, kich_thuoc, _, mau_phu = self._thong_so_ve()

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
        he_so_r = self._tinh_tuong_quan(
            theo_quan["mat_do"].to_numpy(dtype=float),
            theo_quan["don_gia_trieu"].to_numpy(dtype=float),
        )

        fig, ax = self._tao_khung_hinh(kich_thuoc)
        try:
            for khu_vuc, nhom in theo_quan.groupby("khu_vuc", observed=True):
                ax.scatter(
                    nhom["mat_do"].to_numpy(dtype=float),
                    nhom["don_gia_trieu"].to_numpy(dtype=float),
                    s=75,
                    alpha=0.88,
                    zorder=3,
                    label=str(khu_vuc),
                )

            max_x = float(theo_quan["mat_do"].max())
            max_y = float(theo_quan["don_gia_trieu"].max())
            chi_so_cao = theo_quan["don_gia_trieu"].idxmax()
            dong_cao = theo_quan.loc[chi_so_cao]
            x_cao = float(dong_cao["mat_do"])
            y_cao = float(dong_cao["don_gia_trieu"])

            diem_nhan = self._chon_diem_gan_nhan(theo_quan, cot_quan)
            diem_nhan = diem_nhan[
                diem_nhan[cot_quan] != dong_cao[cot_quan]
            ].sort_values("mat_do")
            cac_lech = self._tinh_do_lech_nhan(diem_nhan, max_x, max_y)
            for (_, dong), (dx, dy) in zip(diem_nhan.iterrows(), cac_lech):
                ax.annotate(
                    str(dong[cot_quan]),
                    (float(dong["mat_do"]), float(dong["don_gia_trieu"])),
                    textcoords="offset points",
                    xytext=(dx, dy),
                    fontsize=8.5,
                    zorder=4,
                )

            vi_tri_chu_x = max_x * 0.05 if x_cao > max_x * 0.30 else max_x * 0.45
            ax.annotate(
                f"{dong_cao[cot_quan]}: cao nhất\n({y_cao:.1f} tr/m²)",
                xy=(x_cao, y_cao),
                xytext=(vi_tri_chu_x, max_y * 0.90),
                fontsize=8.8,
                fontweight="bold",
                color=mau_phu,
                zorder=6,
                bbox={
                    "boxstyle": "round,pad=0.32",
                    "facecolor": "#fff7ed",
                    "edgecolor": mau_phu,
                    "alpha": 0.95,
                },
                arrowprops={
                    "arrowstyle": "->",
                    "color": mau_phu,
                    "linewidth": 1.4,
                    "connectionstyle": "arc3,rad=-0.10",
                },
            )

            ax.set_xlim(0, max(max_x, 1.0) * 1.15)
            ax.set_ylim(0, max(max_y, 1.0) * 1.18)
            ax.xaxis.set_major_formatter(
                FuncFormatter(lambda val, _: f"{int(val):,}")
            )
            ax.set_xlabel("Mật độ dân số (người/km²)")
            ax.set_ylabel("Đơn giá trung vị (triệu đồng/m²)")
            ax.set_title(
                f"Tương quan mật độ dân số và đơn giá trung vị "
                f"({len(theo_quan)} quận/huyện, r = {he_so_r:.2f})"
            )
            ax.grid(True, linestyle=":", alpha=0.5, zorder=1)
            ax.legend(title="Khu vực", loc="upper right", fontsize=8.5)

            fig.tight_layout()
            tep_ra = thu_muc / "h2_mat_do_dan_so_va_don_gia.png"
            fig.savefig(tep_ra, dpi=dpi, bbox_inches="tight")
        finally:
            fig.clear()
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
        so_tin_kv = (
            hop_le.groupby("khu_vuc", observed=True)[cot_don_gia]
            .count()
            .reindex(bang.index, fill_value=0)
            .astype(int)
        )
        for cot in vi_tri_hop_le:
            if cot not in bang.columns:
                bang[cot] = 0.0
        bang = bang.sort_values("Mat tien", ascending=False)
        so_tin_kv = so_tin_kv.reindex(bang.index, fill_value=0)

        fig, ax = self._tao_khung_hinh(kich_thuoc)
        try:
            x = np.arange(len(bang))
            do_rong = 0.36
            thanh_mt = ax.bar(
                x - do_rong / 2,
                bang["Mat tien"].to_numpy(dtype=float),
                width=do_rong,
                color=mau_chinh,
                zorder=3,
                label="Nhà mặt tiền",
            )
            thanh_hem = ax.bar(
                x + do_rong / 2,
                bang["Hem"].to_numpy(dtype=float),
                width=do_rong,
                color=mau_phu,
                zorder=3,
                label="Nhà trong hẻm",
            )

            gia_lon_nhat = float(
                max(bang["Mat tien"].max(), bang["Hem"].max(), 1.0)
            )
            nhan_truc_x = [
                f"{kv}\n(n={so:,})"
                for kv, so in zip(bang.index.tolist(), so_tin_kv.tolist())
            ]
            ax.set_xticks(x)
            ax.set_xticklabels(nhan_truc_x, fontsize=8.8)
            ax.set_ylim(0, gia_lon_nhat * 1.18)
            ax.set_xlabel("Phân vùng đô thị")
            ax.set_ylabel("Đơn giá trung vị (triệu đồng/m²)")
            ax.set_title(
                f"So sánh đơn giá nhà mặt tiền và nhà trong hẻm theo khu vực "
                f"(n = {len(hop_le):,})"
            )
            ax.grid(axis="y", linestyle=":", alpha=0.5, zorder=1)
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
                            fontsize=8.5,
                        )

            dao_chieu = bang[
                (bang["Mat tien"] > 0.0) & (bang["Hem"] > bang["Mat tien"])
            ]
            if not dao_chieu.empty:
                ten_dao = str(dao_chieu.index[0])
                vi_tri_dao = int(bang.index.get_loc(ten_dao))
                gia_mt_dao = float(dao_chieu.iloc[0]["Mat tien"])
                gia_hem_dao = float(dao_chieu.iloc[0]["Hem"])
                ax.annotate(
                    f"Đảo chiều tại {ten_dao}:\n"
                    f"hẻm cao hơn mặt tiền ({gia_hem_dao:.1f} vs {gia_mt_dao:.1f})",
                    xy=(
                        vi_tri_dao + do_rong / 2,
                        gia_hem_dao + gia_lon_nhat * 0.05,
                    ),
                    xytext=(
                        max(vi_tri_dao - 1.9, 0.2),
                        max(
                            gia_hem_dao + gia_lon_nhat * 0.30,
                            gia_lon_nhat * 0.42,
                        ),
                    ),
                    fontsize=8.5,
                    fontweight="bold",
                    color=mau_phu,
                    zorder=6,
                    bbox={
                        "boxstyle": "round,pad=0.32",
                        "facecolor": "#fff7ed",
                        "edgecolor": mau_phu,
                        "alpha": 0.95,
                    },
                    arrowprops={
                        "arrowstyle": "->",
                        "color": mau_phu,
                        "linewidth": 1.4,
                        "connectionstyle": "arc3,rad=-0.12",
                    },
                )
            elif (
                float(bang.iloc[0]["Hem"]) > 0.0
                and float(bang.iloc[0]["Mat tien"]) > 0.0
            ):
                ty_so_dau = float(bang.iloc[0]["Mat tien"]) / float(
                    bang.iloc[0]["Hem"]
                )
                ax.annotate(
                    f"{bang.index[0]}: gấp {ty_so_dau:.2f} lần hẻm",
                    xy=(0 - do_rong / 2, float(bang.iloc[0]["Mat tien"])),
                    xytext=(0.55, gia_lon_nhat * 0.95),
                    fontsize=8.5,
                    fontweight="bold",
                    color=mau_chinh,
                    zorder=6,
                    bbox={
                        "boxstyle": "round,pad=0.3",
                        "facecolor": "#eff6ff",
                        "edgecolor": mau_chinh,
                        "alpha": 0.95,
                    },
                    arrowprops={
                        "arrowstyle": "->",
                        "color": mau_chinh,
                        "linewidth": 1.3,
                    },
                )

            fig.tight_layout()
            tep_ra = thu_muc / "h3_mat_tien_so_voi_hem.png"
            fig.savefig(tep_ra, dpi=dpi, bbox_inches="tight")
        finally:
            fig.clear()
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
