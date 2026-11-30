"""Kiem thu don vi cho mo-dun nap du lieu (lop_co_so va nap)."""

import sys
from pathlib import Path
import pandas as pd
import yaml

GOC_DU_AN = Path(__file__).resolve().parents[1]
if str(GOC_DU_AN / "src") not in sys.path:
    sys.path.insert(0, str(GOC_DU_AN / "src"))

from gia_nha_tphcm.cau_hinh import DocCauHinh
from gia_nha_tphcm.nap import NapJson, NapParquet, nap_du_lieu

DU_LIEU_MAU = GOC_DU_AN / "tests" / "du_lieu_mau"
TIN_DANG_MAU = DU_LIEU_MAU / "tin_dang_mau.parquet"
DAN_SO_MAU = DU_LIEU_MAU / "dan_so_mau.json"


def test_nap_parquet_mau_thanh_cong() -> None:
    """Kiem tra NapParquet doc dung tep tin dang mau va du cot bat buoc."""
    cot_bat_buoc = ("province_name", "district_name", "price", "area", "house_position")
    bo_nap = NapParquet(TIN_DANG_MAU, cot_bat_buoc=cot_bat_buoc)
    df = bo_nap.nap()

    assert isinstance(df, pd.DataFrame)
    assert df.shape == (10, 18)
    for cot in cot_bat_buoc:
        assert cot in df.columns


def test_nap_json_mau_thanh_cong() -> None:
    """Kiem tra NapJson doc dung tep dan so mau voi 6 don vi hanh chinh."""
    cot_bat_buoc = ("quan_huyen", "khu_vuc", "loai_hanh_chinh", "mat_do_dan_so")
    bo_nap = NapJson(DAN_SO_MAU, cot_bat_buoc=cot_bat_buoc)
    df = bo_nap.nap()

    assert isinstance(df, pd.DataFrame)
    assert df.shape == (6, 6)
    for cot in cot_bat_buoc:
        assert cot in df.columns
    assert "Quận 1" in df["quan_huyen"].tolist()


def test_nap_du_lieu_tu_cau_hinh(tmp_path: Path) -> None:
    """Kiem tra ham nap_du_lieu doc dong thoi hai nguon tu DocCauHinh."""
    with (GOC_DU_AN / "cau_hinh.yaml").open("r", encoding="utf-8") as f:
        noi_dung = yaml.safe_load(f)

    noi_dung["duong_dan"]["tin_dang_tho"] = str(TIN_DANG_MAU)
    noi_dung["duong_dan"]["dan_so_tho"] = str(DAN_SO_MAU)

    tep_cau_hinh = tmp_path / "cau_hinh_test.yaml"
    with tep_cau_hinh.open("w", encoding="utf-8") as f:
        yaml.safe_dump(noi_dung, f, allow_unicode=True)

    cau_hinh = DocCauHinh(tep_cau_hinh)
    df_tin, df_dan_so = nap_du_lieu(cau_hinh)

    assert df_tin.shape == (10, 18)
    assert df_dan_so.shape == (6, 6)
