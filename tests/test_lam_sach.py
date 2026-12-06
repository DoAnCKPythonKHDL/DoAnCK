"""Bo kiem thu cho mo-dun lam_sach va cac ca bien bat buoc."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gia_nha_tphcm.lam_sach import (
    BoLamSach,
    CotToanThieuError,
    DuLieuRongError,
    LoiLamSachError,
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
    """Kiem tra regex ten quan dinh quang cao, so tran '2'/'9', 'Quận1' va loai 'Quận 1.5'."""
    df = pd.DataFrame(
        {
            "property_type_name": ["Nhà", "Nhà", "Nhà", "Đất", "Nhà", "Nhà"],
            "province_name": ["Hồ Chí Minh"] * 6,
            "district_name": [
                "Quận 2 Gần Metro",
                "Q.9",
                "Quận 1 Chỉ 10 Phút",
                "Quận1",
                "9",
                "Quận 1.5",
            ],
            "ward_name": ["Thảo Điền", "Long Bình", "Bến Thành", "Đa Kao", "Phú Hữu", "P1"],
            "street_name": ["Xuân Thủy", "Nguyễn Xiển", "Lê Lai", "ĐBP", "Lò Lu", "ABC"],
            "price": [
                "9,000,000,000",
                "25000000",
                "15000000000",
                "6000000000",
                "5500000000",
                "8000000000",
            ],
            "area": [75.0, 50.0, 5.0, 60.0, 55.0, 50.0],
            "published_at": [
                "2025-06-01T10:00:00",
                "2025-06-02T10:00:00",
                "2025-06-03T10:00:00",
                "2025-06-04T10:00:00",
                "2025-06-05T10:00:00",
                "2025-06-06T10:00:00",
            ],
            "house_position": ["mặt tiền", "hem", "Mat tien", "hẻm xe hơi", "Hem", "Mat tien"],
        }
    )

    ket_qua = lam_sach(df)
    assert len(ket_qua) == 3
    assert ket_qua["district_name"].tolist() == [
        "Thành phố Thủ Đức",
        "Quận 1",
        "Thành phố Thủ Đức",
    ]
    assert ket_qua["house_position"].tolist() == ["Mat tien", "Hem", "Hem"]


def test_lam_sach_index_trung_khong_loi() -> None:
    """Kiem tra bang co chi so index bi trung van lam sach va thong ke chinh xac."""
    df = _tao_bang_chuan()
    df.index = [7, 7, 7]

    ket_qua = lam_sach(df)
    thong_ke = thong_ke_lam_sach(df, ket_qua)

    assert len(ket_qua) == 3
    assert list(ket_qua.index) == [0, 1, 2]
    assert thong_ke["ban_ghi_trung"] == 0


def test_lam_sach_ngay_hon_hop_mui_gio() -> None:
    """Kiem tra published_at hon hop mui gio quy dung gio UTC va bo tz."""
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
    assert ket_qua["published_at"].dt.strftime("%Y-%m-%d %H:%M:%S").tolist() == [
        "2025-06-12 23:53:44",
        "2025-06-15 08:30:00",
        "2025-06-16 02:15:00",
    ]


def test_lam_sach_so_thap_phan_dau_phay_va_inf() -> None:
    """Kiem tra phan biet dau phay thap phan '60,5' voi hang nghin va loai inf."""
    df = _tao_bang_chuan()
    df["price"] = ["9,000,000,000", "inf", "4500000000"]
    df["area"] = ["60,5", "75.0", "70,25"]

    ket_qua = lam_sach(df)
    assert len(ket_qua) == 2
    assert ket_qua["area"].tolist() == [60.5, 70.25]
    assert ket_qua["price"].tolist() == [9_000_000_000.0, 4_500_000_000.0]


def test_lam_sach_vi_tri_mo_ho_phu_dinh_va_chuoi_con() -> None:
    """Kiem tra tranh khop nham 'ngoai thanh', phu dinh 'khong phai hem' va chuoi mo ho."""
    df = pd.DataFrame(
        {
            "property_type_name": ["Nhà"] * 5,
            "province_name": ["Hồ Chí Minh"] * 5,
            "district_name": ["1", "3", "4", "5", "7"],
            "ward_name": ["P1", "P2", "P3", "P4", "P5"],
            "street_name": ["D1", "D2", "D3", "D4", "D5"],
            "price": ["5000000000"] * 5,
            "area": [50.0] * 5,
            "published_at": ["2025-06-12T10:00:00"] * 5,
            "house_position": [
                "Hẻm 1 căn ra mặt tiền",
                "ngoai thành",
                "không phải hẻm",
                "Mặt tiền đường lớn",
                "Hẻm xe hơi",
            ],
        }
    )

    ket_qua = lam_sach(df)
    assert ket_qua["house_position"].tolist() == [
        "Khong ro",
        "Khong ro",
        "Khong ro",
        "Mat tien",
        "Hem",
    ]


def test_lam_sach_thieu_cot_khoa_trung_khong_gop_nham() -> None:
    """Kiem tra thieu ward_name/street_name thi bo qua khu trung thay vi gop mat tin."""
    df = _tao_bang_chuan().drop(columns=["ward_name", "street_name"])
    df.loc[1, ["district_name", "price", "area", "property_type_name"]] = [
        "1",
        "12000000000",
        60.0,
        "Nhà",
    ]

    ket_qua = lam_sach(df)
    thong_ke = thong_ke_lam_sach(df, ket_qua)
    assert len(ket_qua) == 3
    assert thong_ke["ban_ghi_trung"] == 0


def test_lam_sach_khu_trung_bat_bien_khi_dao_thu_tu() -> None:
    """Kiem tra dao thu tu dong trung khoa cho ket qua y het, xung dot cung ngay -> Khong ro."""
    df = pd.DataFrame(
        {
            "property_type_name": ["Nhà", "Nhà", "Đất", "Đất"],
            "province_name": ["Hồ Chí Minh"] * 4,
            "district_name": ["1", "1", "7", "7"],
            "ward_name": ["Bến Nghé", "Bến Nghé", "Tân Phong", "Tân Phong"],
            "street_name": ["Lê Lợi", "Lê Lợi", "Nguyễn Văn Linh", "Nguyễn Văn Linh"],
            "price": ["12000000000", "12000000000", "6000000000", "6000000000"],
            "area": [60.0, 60.0, 80.0, 80.0],
            "published_at": [
                "2025-06-10T10:00:00",
                "2025-06-15T10:00:00",
                "2025-06-12T10:00:00",
                "2025-06-12T10:00:00",
            ],
            "house_position": ["Hem", "Mat tien", "Hem", "Mat tien"],
        }
    )

    kq_thuan = lam_sach(df).sort_values("district_name").reset_index(drop=True)
    kq_nguoc = lam_sach(df.iloc[::-1].copy()).sort_values("district_name").reset_index(drop=True)

    pd.testing.assert_frame_equal(kq_thuan, kq_nguoc)
    assert kq_thuan["house_position"].tolist() == ["Mat tien", "Khong ro"]


def test_thong_ke_tu_choi_bang_sau_bi_sua_va_dong_bo_ngoai_lai() -> None:
    """Kiem tra bang sau bi sua gia/nhan bi tu choi va kieu_sai dong bo loai_ngoai_lai."""
    df_tho = pd.DataFrame(
        {
            "property_type_name": ["Nhà", "Nhà"],
            "province_name": ["Hồ Chí Minh", "Hồ Chí Minh"],
            "district_name": ["1", "7"],
            "ward_name": ["Bến Nghé", "Tân Phong"],
            "street_name": ["Lê Lợi", "Nguyễn Văn Linh"],
            "price": [12_000_000_000.0, 6_000_000_000.0],
            "area": [60.0, 5.0],
            "published_at": ["2025-06-12T10:00:00", "ngay-loi"],
            "house_position": ["Mat tien", "Hem"],
        }
    )
    bo = BoLamSach()
    df_sach = bo.lam_sach(df_tho)
    thong_ke = bo.thong_ke_lam_sach(df_tho, df_sach)

    # Dong 2 vua sai ngay vua area=5 -> da bi loai o buoc loi cot loi, loai_ngoai_lai = 0
    assert bo.nhat_ky_gan_nhat["loai_ngoai_lai"] == 0
    assert thong_ke["kieu_sai"] == 2

    df_sua = df_sach.copy()
    df_sua.loc[0, "price"] = 12_000_050_000.0
    with pytest.raises(LoiLamSachError):
        bo.thong_ke_lam_sach(df_tho, df_sua)

    with pytest.raises(ThieuCotError):
        bo.thong_ke_lam_sach(df_tho, df_sach.drop(columns=["house_position"]))


def test_thong_ke_lam_sach_bat_bien_tinh_tay() -> None:
    """Kiem thu bat bien: doi chieu thong_ke_lam_sach voi dap so tinh tay.

    Phep tinh tay tren 7 dong TP.HCM trong mau_lam_sach.csv (dong 8 la Ha Noi):
    - gia_tri_thieu = 3 (dong 3 thieu house_position, dong 4 thieu district, dong 5 thieu price)
    - ban_ghi_trung = 1 (dong 2 trung dong 1 theo cot_khoa_trung)
    - kieu_sai = 14 (6 o price dang str + 7 o published_at dang str + 1 dong ngoai lai gia 15tr)
    - danh_muc_chuan_hoa = 7 (5 o district_name + 2 o house_position doi gia tri)
    """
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
    """Kiem tra thong_ke_lam_sach phat ra DuLieuRongError khi truoc hoac sau rong."""
    df_chuan = _tao_bang_chuan()
    df_sach = lam_sach(df_chuan)
    with pytest.raises(DuLieuRongError):
        thong_ke_lam_sach(df_chuan.iloc[0:0], df_sach)
    with pytest.raises(DuLieuRongError):
        thong_ke_lam_sach(df_chuan, df_sach.iloc[0:0])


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
