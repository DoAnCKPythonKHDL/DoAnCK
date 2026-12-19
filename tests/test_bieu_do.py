"""Kiem thu don vi cho mo-dun truc quan hoa bieu do."""

import json
import sys
from pathlib import Path
import pandas as pd
import pytest

GOC_DU_AN = Path(__file__).resolve().parents[1]
if str(GOC_DU_AN / "src") not in sys.path:
    sys.path.insert(0, str(GOC_DU_AN / "src"))

from gia_nha_tphcm.bieu_do import VeBieuDo, ve_bieu_do
from gia_nha_tphcm.cau_hinh import DocCauHinh
from gia_nha_tphcm.lop_co_so import LoiDuLieuError

DAN_SO_MAU = GOC_DU_AN / "tests" / "du_lieu_mau" / "dan_so_mau.json"


def _tao_bang_du_lieu_mau() -> pd.DataFrame:
    """Tao bang du lieu gia lap nho dua tren dan_so_mau.json de ve bieu do."""
    with DAN_SO_MAU.open("r", encoding="utf-8") as f:
        dan_so = json.load(f)

    ban_do = {dong["quan_huyen"]: dong for dong in dan_so}
    cac_dong = [
        ("Quận 1", "Mat tien", 260_000_000.0),
        ("Quận 1", "Hem", 150_000_000.0),
        ("Quận 3", "Mat tien", 210_000_000.0),
        ("Thành phố Thủ Đức", "Mat tien", 95_000_000.0),
        ("Thành phố Thủ Đức", "Hem", 62_000_000.0),
        ("Quận 7", "Mat tien", 125_000_000.0),
        ("Bình Chánh", "Hem", 48_000_000.0),
        ("Cần Giờ", "Hem", 18_000_000.0),
    ]
    du_lieu = [
        {
            "district_name": quan,
            "khu_vuc": ban_do[quan]["khu_vuc"],
            "mat_do_dan_so": ban_do[quan]["mat_do_dan_so"],
            "house_position": vi_tri,
            "don_gia_m2": don_gia,
        }
        for quan, vi_tri, don_gia in cac_dong
    ]
    return pd.DataFrame(du_lieu)


def test_ve_bieu_do_truong_hop_thuong(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Kiem tra ve_bieu_do tao du 3 tep PNG tu ca goc kho va thu muc ngoai."""
    thu_muc_goc = tmp_path / "tu_goc_kho"
    monkeypatch.chdir(GOC_DU_AN)
    df = _tao_bang_du_lieu_mau()
    ban_sao = df.copy()

    ket_qua = ve_bieu_do(df, thu_muc_goc)

    assert len(ket_qua) == 3
    for tep in ket_qua:
        assert tep.parent == thu_muc_goc
        assert tep.suffix == ".png"
        assert tep.is_file()
        assert tep.stat().st_size > 1000
    assert df.equals(ban_sao)

    thu_muc_ngoai = tmp_path / "ngoai_kho"
    thu_muc_ngoai.mkdir()
    monkeypatch.chdir(thu_muc_ngoai)
    ket_qua_ngoai = ve_bieu_do(df, thu_muc_ngoai / "hinh")

    assert len(ket_qua_ngoai) == 3
    assert all(
        tep.is_file() and tep.stat().st_size > 1000 for tep in ket_qua_ngoai
    )


def test_ve_bieu_do_bang_rong(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Kiem tra ve_bieu_do phat LoiDuLieuError khi bang du lieu rong."""
    monkeypatch.chdir(GOC_DU_AN)
    with pytest.raises(LoiDuLieuError):
        ve_bieu_do(pd.DataFrame(), tmp_path)


def test_ve_bieu_do_thieu_cot(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Kiem tra ve_bieu_do phat LoiDuLieuError khi thieu cot bat buoc."""
    monkeypatch.chdir(GOC_DU_AN)
    df_thieu = _tao_bang_du_lieu_mau().drop(columns=["don_gia_m2"])
    with pytest.raises(LoiDuLieuError):
        ve_bieu_do(df_thieu, tmp_path)


def test_ve_bieu_do_cot_vi_tri_toan_thieu(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Kiem tra ve_bieu_do phat LoiDuLieuError khi house_position toan gia tri thieu."""
    monkeypatch.chdir(GOC_DU_AN)
    df_null = _tao_bang_du_lieu_mau()
    df_null["house_position"] = None
    with pytest.raises(LoiDuLieuError):
        ve_bieu_do(df_null, tmp_path)


def test_ve_bieu_do_quan_he_chua_va_dunder(tmp_path: Path) -> None:
    """Kiem tra lop VeBieuDo dung DocCauHinh, __len__ va __repr__ dung muc dich."""
    cau_hinh = DocCauHinh(GOC_DU_AN / "cau_hinh.yaml")
    bo_ve = VeBieuDo(cau_hinh)
    assert len(bo_ve) == 0

    cac_tep = bo_ve.ve_tat_ca(_tao_bang_du_lieu_mau(), tmp_path)
    assert len(bo_ve) == 3
    assert bo_ve.danh_sach_tep == cac_tep
    assert "so_bieu_do=3" in repr(bo_ve)


def test_tinh_tuong_quan_va_chu_thich_dao_chieu(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Kiem tra tinh he so r an toan o ca bien va ve h3 khi co khu vuc hem > mat tien."""
    import numpy as np

    assert VeBieuDo._dinh_dang_so_vn(10000, 0) == "10.000"
    assert VeBieuDo._dinh_dang_so_vn(231.48, 1) == "231,5"
    assert VeBieuDo._dinh_dang_so_vn(0.5979, 2) == "0,60"

    assert VeBieuDo._tinh_tuong_quan(np.array([1.0]), np.array([2.0])) == 0.0
    assert (
        VeBieuDo._tinh_tuong_quan(np.array([5.0, 5.0]), np.array([1.0, 2.0]))
        == 0.0
    )
    assert VeBieuDo._tinh_tuong_quan(
        np.array([1.0, 2.0, 3.0]), np.array([2.0, 4.0, 6.0])
    ) == pytest.approx(1.0)

    monkeypatch.chdir(GOC_DU_AN)
    df = _tao_bang_du_lieu_mau()
    df_dao = pd.concat(
        [
            df,
            pd.DataFrame(
                [
                    {
                        "district_name": "Bình Chánh",
                        "khu_vuc": "Ngoại thành",
                        "mat_do_dan_so": 3227.0,
                        "house_position": "Mat tien",
                        "don_gia_m2": 20_000_000.0,
                    }
                ]
            ),
        ],
        ignore_index=True,
    )
    ket_qua = ve_bieu_do(df_dao, tmp_path)
    assert len(ket_qua) == 3
    assert all(tep.is_file() and tep.stat().st_size > 1000 for tep in ket_qua)


def test_mau_khu_vuc_va_dinh_dang_r_va_hop_noi_vung(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Kiem tra bang mau du phong, dinh dang r co dau va h2 co vung k >= 3."""
    from gia_nha_tphcm.bieu_do import MAU_DU_PHONG, MAU_KHU_VUC

    assert VeBieuDo._lay_mau_khu_vuc("Trung tâm", 0) == MAU_KHU_VUC["Trung tâm"]
    assert VeBieuDo._lay_mau_khu_vuc("Vùng mới", 2) == MAU_DU_PHONG[2]
    assert VeBieuDo._dinh_dang_he_so_r(-0.7783, 2) == "-0,78"
    assert VeBieuDo._dinh_dang_he_so_r(0.0216, 2) == "+0,02"
    assert VeBieuDo._dinh_dang_he_so_r(-0.001, 2) == "0,00"
    assert VeBieuDo._dinh_dang_he_so_r(0.0, 2) == "0,00"

    monkeypatch.chdir(GOC_DU_AN)
    df_co_vung_lon = pd.concat(
        [
            _tao_bang_du_lieu_mau(),
            pd.DataFrame(
                [
                    {
                        "district_name": "Quận 5",
                        "khu_vuc": "Trung tâm",
                        "mat_do_dan_so": 34300.0,
                        "house_position": "Mat tien",
                        "don_gia_m2": 180_000_000.0,
                    },
                    {
                        "district_name": "Quận 4",
                        "khu_vuc": "Trung tâm",
                        "mat_do_dan_so": 42225.0,
                        "house_position": "Hem",
                        "don_gia_m2": 91_250_000.0,
                    },
                ]
            ),
        ],
        ignore_index=True,
    )
    ket_qua = ve_bieu_do(df_co_vung_lon, tmp_path)
    assert len(ket_qua) == 3
    assert all(tep.is_file() and tep.stat().st_size > 1000 for tep in ket_qua)
