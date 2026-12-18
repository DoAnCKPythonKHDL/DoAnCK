"""Kiem thu don vi va ca bien cho mo-dun phan_tich va giao dien goi."""

import math
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

import gia_nha_tphcm
from gia_nha_tphcm import (
    lam_sach,
    nap_du_lieu,
    tong_hop,
    tra_loi_cau_hoi,
)
from gia_nha_tphcm.lop_co_so import LoiDuLieuError
from gia_nha_tphcm.phan_tich import BoPhanTich

GOC_DU_AN = Path(__file__).resolve().parents[1]
DU_LIEU_MAU = GOC_DU_AN / "tests" / "du_lieu_mau"
TIN_DANG_MAU = DU_LIEU_MAU / "tin_dang_mau.parquet"
DAN_SO_MAU = DU_LIEU_MAU / "dan_so_mau.json"


def _tao_bang_hop_nhat_mau() -> pd.DataFrame:
    """Tao bang du lieu sach da hop nhat tu bo du lieu mau nho."""
    df_sach = lam_sach(nap_du_lieu(TIN_DANG_MAU))
    df_dan_so = nap_du_lieu(DAN_SO_MAU)
    return BoPhanTich().hop_nhat(df_sach, df_dan_so)


def test_tong_hop_theo_khu_vuc_va_quan() -> None:
    """Kiem tra tong_hop tinh dung trung vi, so tin va khong sua bang vao."""
    df_hop_nhat = _tao_bang_hop_nhat_mau()
    ban_sao = df_hop_nhat.copy()

    bang_kv = tong_hop(df_hop_nhat, ["khu_vuc"])
    pd.testing.assert_frame_equal(df_hop_nhat, ban_sao)

    assert list(bang_kv["khu_vuc"]) == ["Trung tâm", "Khu Đông", "Ngoại thành"]
    assert list(bang_kv["so_tin"]) == [2, 1, 2]
    assert bang_kv["don_gia_trung_vi"].tolist() == pytest.approx(
        [160_000_000.0, 100_000_000.0, 32_500_000.0]
    )
    assert float(bang_kv["ty_le_phan_tram"].sum()) == pytest.approx(100.0)
    assert not bool(bang_kv.isna().any().any())

    bang_quan = tong_hop(df_hop_nhat, ["district_name"])
    assert len(bang_quan) == 5


def test_tong_hop_bang_rong() -> None:
    """Kiem tra tong_hop phat ra LoiDuLieuError khi bang dau vao rong."""
    df_rong = pd.DataFrame(columns=["khu_vuc", "don_gia_m2"])
    with pytest.raises(LoiDuLieuError):
        tong_hop(df_rong, ["khu_vuc"])


def test_tong_hop_thieu_cot() -> None:
    """Kiem tra tong_hop phat ra LoiDuLieuError khi thieu cot hoac tham so sai."""
    df_hop_nhat = _tao_bang_hop_nhat_mau()

    with pytest.raises(LoiDuLieuError):
        tong_hop(df_hop_nhat, ["cot_khong_ton_tai"])

    with pytest.raises(LoiDuLieuError):
        tong_hop(df_hop_nhat, [])

    df_thieu_gia = df_hop_nhat.drop(columns=["don_gia_m2", "price"])
    with pytest.raises(LoiDuLieuError):
        tong_hop(df_thieu_gia, ["khu_vuc"])


def test_tong_hop_cot_toan_thieu() -> None:
    """Kiem tra tong_hop phat ra LoiDuLieuError khi cot nhom hoac don gia toan NaN."""
    df_hop_nhat = _tao_bang_hop_nhat_mau()

    df_kv_nan = df_hop_nhat.copy()
    df_kv_nan["khu_vuc"] = np.nan
    with pytest.raises(LoiDuLieuError):
        tong_hop(df_kv_nan, ["khu_vuc"])

    df_gia_nan = df_hop_nhat.copy()
    df_gia_nan["don_gia_m2"] = np.nan
    with pytest.raises(LoiDuLieuError):
        tong_hop(df_gia_nan, ["khu_vuc"])


def test_tra_loi_cau_hoi_truong_hop_thuong() -> None:
    """Kiem tra tra_loi_cau_hoi tinh dung cac ty le va kieu JSON phang."""
    df_hop_nhat = _tao_bang_hop_nhat_mau()
    ket_qua = tra_loi_cau_hoi(df_hop_nhat)

    assert isinstance(ket_qua, dict)
    assert len(ket_qua) >= 3
    for khoa, gia_tri in ket_qua.items():
        assert isinstance(khoa, str)
        assert not isinstance(gia_tri, bool)
        assert isinstance(gia_tri, (int, float, str))
        if isinstance(gia_tri, float):
            assert math.isfinite(gia_tri)

    assert ket_qua["tong_so_tin_hop_le"] == 5
    assert ket_qua["khu_vuc_cao_nhat"] == "Trung tâm"
    assert ket_qua["khu_vuc_thap_nhat"] == "Ngoại thành"
    assert ket_qua["ty_so_trung_tam_tren_ngoai_thanh"] == pytest.approx(4.92)
    assert ket_qua["don_gia_trung_vi_mat_tien"] == pytest.approx(150_000_000.0)
    assert ket_qua["don_gia_trung_vi_hem"] == pytest.approx(85_000_000.0)
    assert ket_qua["ty_so_mat_tien_tren_hem"] == pytest.approx(1.76)
    assert ket_qua["tuong_quan_mat_do_va_don_gia"] == pytest.approx(0.5898)


def test_tra_loi_cau_hoi_ca_bien() -> None:
    """Kiem tra tra_loi_cau_hoi xu ly ba ca bien: rong, thieu cot, toan NaN."""
    df_hop_nhat = _tao_bang_hop_nhat_mau()

    with pytest.raises(LoiDuLieuError):
        tra_loi_cau_hoi(pd.DataFrame())

    with pytest.raises(LoiDuLieuError):
        tra_loi_cau_hoi(df_hop_nhat.drop(columns=["mat_do_dan_so"]))

    df_kv_nan = df_hop_nhat.copy()
    df_kv_nan["khu_vuc"] = np.nan
    with pytest.raises(LoiDuLieuError):
        tra_loi_cau_hoi(df_kv_nan)


def test_bo_phan_tich_hop_nhat_khoa_khong_khop_va_trung_khoa() -> None:
    """Kiem tra hop_nhat dem dung khoa khong khop va chan khoa trung bang dan so."""
    df_sach = lam_sach(nap_du_lieu(TIN_DANG_MAU))
    df_dan_so = nap_du_lieu(DAN_SO_MAU)
    bo = BoPhanTich()

    df_dan_so_thieu = df_dan_so[df_dan_so["quan_huyen"] != "Cần Giờ"]
    assert len(bo) == 0
    assert "so_dong_hop_nhat=0" in repr(bo)
    df_kq = bo.hop_nhat(df_sach, df_dan_so_thieu)

    assert len(df_kq) == 5
    assert len(bo) == 5
    assert bo.nhat_ky_ghep["so_dong_khop"] == 4
    assert bo.nhat_ky_ghep["so_dong_khong_khop"] == 1
    assert "BoPhanTich(" in repr(bo)
    assert "so_dong_hop_nhat=5" in repr(bo)

    df_dan_so_trung = pd.concat([df_dan_so, df_dan_so.iloc[[0]]], ignore_index=True)
    with pytest.raises(LoiDuLieuError):
        bo.hop_nhat(df_sach, df_dan_so_trung)


def test_bo_phan_tich_vi_tri_loc_khong_ro() -> None:
    """Kiem tra phan_tich_theo_vi_tri loai bo 'Khong ro' va chan bang khong hop le."""
    df_hop_nhat = _tao_bang_hop_nhat_mau()
    bo = BoPhanTich()

    bang_vt, bang_cheo = bo.phan_tich_theo_vi_tri(df_hop_nhat)
    assert set(bang_vt["house_position"]) == {"Mat tien", "Hem"}
    assert "Khong ro" not in set(bang_vt["house_position"])
    assert "ty_so_mat_tien_tren_hem" in bang_cheo.columns

    df_khong_ro = df_hop_nhat.copy()
    df_khong_ro["house_position"] = "Khong ro"
    with pytest.raises(LoiDuLieuError):
        bo.phan_tich_theo_vi_tri(df_khong_ro)


def test_goi_xuat_du_sau_ham_cong_khai() -> None:
    """Kiem tra src/gia_nha_tphcm/__init__.py xuat du sau ham theo Muc 5.2."""
    ky_vong = {
        "nap_du_lieu",
        "lam_sach",
        "thong_ke_lam_sach",
        "tong_hop",
        "tra_loi_cau_hoi",
        "ve_bieu_do",
    }
    assert set(gia_nha_tphcm.__all__) == ky_vong
    for ten_ham in ky_vong:
        assert callable(getattr(gia_nha_tphcm, ten_ham))
