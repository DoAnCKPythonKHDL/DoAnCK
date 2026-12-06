"""Bo kiem thu cho mo-dun lam_sach va cac ca bien bat buoc."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gia_nha_tphcm.lam_sach import (
    BoLamSach,
    CotToanThieuError,
    DuLieuRongError,
    ThieuCotError,
    lam_sach,
    thong_ke_lam_sach,
)

GOC_DU_AN = Path(__file__).resolve().parent.parent
DUONG_DAN_MAU = Path(__file__).resolve().parent / "du_lieu_mau" / "mau_lam_sach.csv"


def _tao_bang_chuan() -> pd.DataFrame:
    """Tao bang du lieu mau nho hop le gom 3 dong TP.HCM."""
    return pd.DataFrame(
        {
            "property_type_name": ["Nhà", "Đất", "Căn hộ chung cư"],
            "province_name": ["Hồ Chí Minh", "Hồ Chí Minh", "Hồ Chí Minh"],
            "district_name": ["1", "Thủ Đức", "7"],
            "ward_name": ["Bến Nghé", "Thảo Điền", "Tân Phong"],
            "street_name": ["Lê Lợi", "Xuân Thủy", "Nguyễn Hữu Thọ"],
            "price": ["12000000000", "9000000000", "4500000000"],
            "area": [60.0, 75.0, 70.0],
            "published_at": [
                "2025-06-12T23:53:44",
                "2025-06-15T08:30:00.500000",
                "2025-06-16T09:15:00",
            ],
            "house_position": ["Mat tien", "Hem", None],
        }
    )


def test_lam_sach_du_lieu_chuan() -> None:
    """Kiem tra lam_sach xu ly dung kieu du lieu, chuan hoa quan va vi tri nha."""
    df = _tao_bang_chuan()
    ket_qua = lam_sach(df)

    assert len(ket_qua) == 3
    assert ket_qua["district_name"].tolist() == [
        "Quận 1",
        "Thành phố Thủ Đức",
        "Quận 7",
    ]
    assert ket_qua["house_position"].tolist() == ["Mat tien", "Hem", "Khong ro"]
    assert pd.api.types.is_numeric_dtype(ket_qua["price"])
    assert pd.api.types.is_datetime64_any_dtype(ket_qua["published_at"])


def test_lam_sach_khong_sua_bang_dau_vao_va_luy_dang() -> None:
    """Kiem tra lam_sach khong lam thay doi df goc va goi hai lan ra bang nhau."""
    df = _tao_bang_chuan()
    ban_sao_goc = df.copy(deep=True)

    lan_1 = lam_sach(df)
    pd.testing.assert_frame_equal(df, ban_sao_goc)

    lan_2 = lam_sach(df)
    pd.testing.assert_frame_equal(lan_1, lan_2)


def test_lam_sach_bang_rong() -> None:
    """Ca bien 1: bang dau vao rong phai phat ra DuLieuRongError."""
    df_rong = _tao_bang_chuan().iloc[0:0].copy()
    with pytest.raises(DuLieuRongError):
        lam_sach(df_rong)


def test_lam_sach_thieu_cot_bat_buoc() -> None:
    """Ca bien 2: bang thieu mot cot bat buoc phai phat ra ThieuCotError."""
    df_thieu = _tao_bang_chuan().drop(columns=["price"])
    with pytest.raises(ThieuCotError):
        lam_sach(df_thieu)


def test_lam_sach_cot_toan_gia_tri_thieu() -> None:
    """Ca bien 3: cot bat buoc chi chua toan NaN phai phat ra CotToanThieuError."""
    df_nan = _tao_bang_chuan()
    df_nan["price"] = np.nan
    with pytest.raises(CotToanThieuError):
        lam_sach(df_nan)


def test_lam_sach_chuan_hoa_quan_regex_va_nguong_ngoai_lai() -> None:
    """Kiem tra regex ten quan dinh quang cao va loc ngoai lai gia/dien tich."""
    df = pd.DataFrame(
        {
            "property_type_name": ["Nhà", "Nhà", "Nhà", "Đất"],
            "province_name": ["Hồ Chí Minh"] * 4,
            "district_name": ["Quận 2 Gần Metro", "Q.9", "Quận 1 Chỉ 10 Phút", "7"],
            "ward_name": ["Thảo Điền", "Long Bình", "Bến Thành", "Tân Quy"],
            "street_name": ["Xuân Thủy", "Nguyễn Xiển", "Lê Lai", "Lâm Văn Bền"],
            "price": ["9,000,000,000", "25000000", "15000000000", "6000000000"],
            "area": [75.0, 50.0, 5.0, 60.0],
            "published_at": [
                "2025-06-01T10:00:00",
                "2025-06-02T10:00:00",
                "2025-06-03T10:00:00",
                "2025-06-04T10:00:00",
            ],
            "house_position": ["mặt tiền", "hem", "Mat tien", "hẻm xe hơi"],
        }
    )

    ket_qua = lam_sach(df)
    assert len(ket_qua) == 2
    assert ket_qua["district_name"].tolist() == ["Thành phố Thủ Đức", "Quận 7"]
    assert ket_qua["house_position"].tolist() == ["Mat tien", "Hem"]


def test_lam_sach_index_trung_khong_loi() -> None:
    """Kiem tra bang co chi so index bi trung van lam sach va thong ke chinh xac."""
    df = _tao_bang_chuan()
    df.index = [0, 0, 1]

    ket_qua = lam_sach(df)
    thong_ke = thong_ke_lam_sach(df, ket_qua)

    assert len(ket_qua) == 3
    assert list(ket_qua.index) == [0, 1, 2]
    assert thong_ke["ban_ghi_trung"] == 0


def test_lam_sach_ngay_hon_hop_mui_gio() -> None:
    """Kiem tra published_at chua hon hop chuoi co va khong co mui gio."""
    df = _tao_bang_chuan()
    df["published_at"] = [
        "2025-06-12T23:53:44",
        "2025-06-15T08:30:00.500000Z",
        "2025-06-16T09:15:00+07:00",
    ]

    ket_qua = lam_sach(df)
    assert len(ket_qua) == 3
    assert pd.api.types.is_datetime64_any_dtype(ket_qua["published_at"])
    assert getattr(ket_qua["published_at"].dt, "tz", None) is None


def test_lam_sach_so_thap_phan_dau_phay_va_inf() -> None:
    """Kiem tra phan biet dau phay thap phan '60,5' voi hang nghin va loai inf."""
    df = _tao_bang_chuan()
    df["price"] = ["9,000,000,000", "inf", "4500000000"]
    df["area"] = ["60,5", "75.0", "70,25"]

    ket_qua = lam_sach(df)
    assert len(ket_qua) == 2
    assert ket_qua["area"].tolist() == [60.5, 70.25]
    assert ket_qua["price"].tolist() == [9_000_000_000.0, 4_500_000_000.0]


def test_lam_sach_vi_tri_vua_hem_vua_mat_tien() -> None:
    """Kiem tra chuoi mo ho chua dong thoi hem va mat tien phai thanh Khong ro."""
    df = _tao_bang_chuan()
    df["house_position"] = ["Hẻm 1 căn ra mặt tiền", "Mặt tiền đường lớn", "Hẻm xe hơi"]

    ket_qua = lam_sach(df)
    assert ket_qua["house_position"].tolist() == ["Khong ro", "Mat tien", "Hem"]


def test_thong_ke_lam_sach_bat_bien_tinh_tay() -> None:
    """Kiem thu bat bien: doi chieu thong_ke_lam_sach voi dap so tinh tay."""
    df_tho = pd.read_csv(
        DUONG_DAN_MAU,
        dtype={"district_name": "string", "price": "string", "published_at": "string"},
    )
    df_sach = lam_sach(df_tho)
    thong_ke = thong_ke_lam_sach(df_tho, df_sach)

    assert len(df_sach) == 2
    assert thong_ke == {
        "gia_tri_thieu": 3,
        "ban_ghi_trung": 1,
        "kieu_sai": 14,
        "danh_muc_chuan_hoa": 7,
    }


def test_thong_ke_lam_sach_dung_cau_truc_khoa() -> None:
    """Kiem tra thong_ke_lam_sach tra ve dung 4 khoa kieu int voi du lieu hop le."""
    df_tho = _tao_bang_chuan()
    df_sach = lam_sach(df_tho)
    thong_ke = thong_ke_lam_sach(df_tho, df_sach)

    assert set(thong_ke.keys()) == {
        "gia_tri_thieu",
        "ban_ghi_trung",
        "kieu_sai",
        "danh_muc_chuan_hoa",
    }
    assert all(isinstance(v, int) for v in thong_ke.values())
    assert thong_ke == {
        "gia_tri_thieu": 1,
        "ban_ghi_trung": 0,
        "kieu_sai": 6,
        "danh_muc_chuan_hoa": 3,
    }


def test_thong_ke_lam_sach_bang_rong() -> None:
    """Kiem tra thong_ke_lam_sach phat ra DuLieuRongError khi bang truoc rong."""
    df_chuan = _tao_bang_chuan()
    df_sach = lam_sach(df_chuan)
    with pytest.raises(DuLieuRongError):
        thong_ke_lam_sach(df_chuan.iloc[0:0], df_sach)


def test_thong_ke_lam_sach_thieu_cot() -> None:
    """Kiem tra thong_ke_lam_sach phat ra ThieuCotError khi thieu cot bat buoc."""
    df_chuan = _tao_bang_chuan()
    df_sach = lam_sach(df_chuan)
    with pytest.raises(ThieuCotError):
        thong_ke_lam_sach(df_chuan.drop(columns=["area"]), df_sach)


def test_thong_ke_lam_sach_cot_toan_thieu() -> None:
    """Kiem tra thong_ke_lam_sach phat ra CotToanThieuError khi cot toan NaN."""
    df_chuan = _tao_bang_chuan()
    df_sach = lam_sach(df_chuan)
    df_nan = df_chuan.copy()
    df_nan["published_at"] = np.nan
    with pytest.raises(CotToanThieuError):
        thong_ke_lam_sach(df_nan, df_sach)


def test_bo_lam_sach_phuong_thuc_dac_biet_va_tu_tep() -> None:
    """Kiem tra quan he chua, classmethod, property, __len__ va __repr__ cua BoLamSach."""
    bo = BoLamSach.tu_tep_cau_hinh(GOC_DU_AN / "cau_hinh.yaml")
    assert len(bo) == 0
    assert "Hồ Chí Minh" in repr(bo)

    df_sach = bo(_tao_bang_chuan())
    assert len(bo) == len(df_sach)
    assert bo.nhat_ky_gan_nhat["so_dong_ra"] == 3
