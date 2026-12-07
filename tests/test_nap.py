"""Kiem thu don vi cho mo-dun nap du lieu (lop_co_so va nap)."""

from pathlib import Path
import pandas as pd
import pytest

from gia_nha_tphcm.lop_co_so import LoiDuLieuError
from gia_nha_tphcm.nap import NapJson, NapParquet, nap_du_lieu

GOC_DU_AN = Path(__file__).resolve().parents[1]
DU_LIEU_MAU = GOC_DU_AN / "tests" / "du_lieu_mau"
TIN_DANG_MAU = DU_LIEU_MAU / "tin_dang_mau.parquet"
DAN_SO_MAU = DU_LIEU_MAU / "dan_so_mau.json"


def test_nap_du_lieu_parquet_mau() -> None:
    """Kiem tra nap_du_lieu doc dung tep Parquet mau voi chu ky chuan Muc 5.2."""
    df = nap_du_lieu(TIN_DANG_MAU)

    assert isinstance(df, pd.DataFrame)
    assert df.shape == (10, 18)
    for cot in ("province_name", "district_name", "price", "area", "house_position"):
        assert cot in df.columns


def test_nap_du_lieu_json_mau() -> None:
    """Kiem tra nap_du_lieu doc dung tep JSON mau voi 6 don vi hanh chinh."""
    df = nap_du_lieu(str(DAN_SO_MAU))

    assert isinstance(df, pd.DataFrame)
    assert df.shape == (6, 6)
    for cot in ("quan_huyen", "khu_vuc", "loai_hanh_chinh", "mat_do_dan_so"):
        assert cot in df.columns
    assert "Quận 1" in df["quan_huyen"].tolist()


def test_nap_du_lieu_tep_khong_ton_tai(tmp_path: Path) -> None:
    """Kiem tra nap_du_lieu phat ra LoiDuLieuError khi tep khong ton tai."""
    with pytest.raises(LoiDuLieuError):
        nap_du_lieu(tmp_path / "khong_ton_tai.parquet")

    with pytest.raises(LoiDuLieuError):
        nap_du_lieu(tmp_path / "khong_ton_tai.json")


def test_nap_du_lieu_tep_rong(tmp_path: Path) -> None:
    """Kiem tra nap_du_lieu phat ra LoiDuLieuError khi tep rong (0 dong)."""
    tep_parquet_rong = tmp_path / "rong.parquet"
    pd.DataFrame({"district_name": pd.Series(dtype="str")}).to_parquet(
        tep_parquet_rong, index=False
    )
    with pytest.raises(LoiDuLieuError):
        nap_du_lieu(tep_parquet_rong)

    tep_json_rong = tmp_path / "rong.json"
    tep_json_rong.write_text("[]", encoding="utf-8")
    with pytest.raises(LoiDuLieuError):
        nap_du_lieu(tep_json_rong)


def test_nap_du_lieu_dinh_dang_khong_ho_tro_hoac_hong(tmp_path: Path) -> None:
    """Kiem tra loi khi dinh dang khong ho tro hoac noi dung tep bi hong."""
    tep_csv = tmp_path / "du_lieu.csv"
    tep_csv.write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(LoiDuLieuError):
        nap_du_lieu(tep_csv)

    tep_json_hong = tmp_path / "hong.json"
    tep_json_hong.write_text("{khong hop le", encoding="utf-8")
    with pytest.raises(LoiDuLieuError):
        nap_du_lieu(tep_json_hong)

    tep_parquet_hong = tmp_path / "hong.parquet"
    tep_parquet_hong.write_bytes(b"khong phai parquet")
    with pytest.raises(LoiDuLieuError):
        nap_du_lieu(tep_parquet_hong)


def test_nap_du_lieu_thieu_cot_bat_buoc() -> None:
    """Kiem tra NapParquet va NapJson phat ra LoiDuLieuError khi thieu cot."""
    with pytest.raises(LoiDuLieuError):
        NapParquet(TIN_DANG_MAU, cot_bat_buoc=("cot_khong_ton_tai",)).nap()

    with pytest.raises(LoiDuLieuError):
        NapJson(DAN_SO_MAU, cot_bat_buoc=("cot_khong_ton_tai",)).nap()
