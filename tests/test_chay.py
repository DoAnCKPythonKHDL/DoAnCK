"""Bo kiem thu cho diem vao dong lenh chay.py va BoDieuPhoiPipeline."""

import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import yaml

import chay
from gia_nha_tphcm.cau_hinh import DocCauHinh

GOC_DU_AN = Path(__file__).resolve().parent.parent
TIN_DANG_MAU = Path(__file__).resolve().parent / "du_lieu_mau" / "tin_dang_mau.parquet"
DAN_SO_MAU = Path(__file__).resolve().parent / "du_lieu_mau" / "dan_so_mau.json"


def _tao_cau_hinh_tam(tmp_path: Path, ghi_de_duong_dan: dict | None = None) -> Path:
    """Tao tep cau_hinh.yaml tam trong tmp_path tro toi du lieu mau nho."""
    with (GOC_DU_AN / "cau_hinh.yaml").open("r", encoding="utf-8") as tep:
        noi_dung = yaml.safe_load(tep)

    thu_muc_raw = tmp_path / "data" / "raw"
    thu_muc_raw.mkdir(parents=True, exist_ok=True)
    tep_bds = thu_muc_raw / "tin_dang_mau.parquet"
    tep_ds = thu_muc_raw / "dan_so_mau.json"
    tep_bds.write_bytes(TIN_DANG_MAU.read_bytes())
    tep_ds.write_bytes(DAN_SO_MAU.read_bytes())

    noi_dung["duong_dan"]["tin_dang_tho"] = "data/raw/tin_dang_mau.parquet"
    noi_dung["duong_dan"]["dan_so_tho"] = "data/raw/dan_so_mau.json"
    if ghi_de_duong_dan:
        noi_dung["duong_dan"].update(ghi_de_duong_dan)

    tep_ch = tmp_path / "cau_hinh.yaml"
    with tep_ch.open("w", encoding="utf-8") as tep:
        yaml.safe_dump(noi_dung, tep, allow_unicode=True)
    return tep_ch


def test_chay_chan_ghi_de_vao_data_raw_va_tep_nguon(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Kiem tra chay.py tu choi ghi de tep nguon trong data/raw/ va giu nguyen tep goc."""
    tep_ch = _tao_cau_hinh_tam(
        tmp_path,
        {"trung_gian": "data/raw/tin_dang_mau.parquet"},
    )
    noi_dung_goc = (tmp_path / "data" / "raw" / "tin_dang_mau.parquet").read_bytes()

    ma_thoat = chay.main(["--giai-doan", "lam-sach", "--cau-hinh", str(tep_ch)])
    loi_in = capsys.readouterr().err

    assert ma_thoat == 1
    assert "data/raw/" in loi_in
    assert (tmp_path / "data" / "raw" / "tin_dang_mau.parquet").read_bytes() == noi_dung_goc


def test_chay_chan_ghi_data_raw_khi_yaml_o_thu_muc_con(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Kiem tra YAML nam trong thu muc con khong the ghi nguoc ra ../data/raw/."""
    thu_muc_raw = tmp_path / "data" / "raw"
    thu_muc_raw.mkdir(parents=True, exist_ok=True)
    (thu_muc_raw / "tin_dang_mau.parquet").write_bytes(TIN_DANG_MAU.read_bytes())
    (thu_muc_raw / "dan_so_mau.json").write_bytes(DAN_SO_MAU.read_bytes())

    thu_muc_con = tmp_path / "sub"
    thu_muc_con.mkdir()
    with (GOC_DU_AN / "cau_hinh.yaml").open("r", encoding="utf-8") as tep:
        noi_dung = yaml.safe_load(tep)
    noi_dung["duong_dan"]["tin_dang_tho"] = "../data/raw/tin_dang_mau.parquet"
    noi_dung["duong_dan"]["dan_so_tho"] = "../data/raw/dan_so_mau.json"
    noi_dung["duong_dan"]["trung_gian"] = "../data/raw/forbidden.parquet"
    noi_dung["duong_dan"]["nhat_ky"] = "../ket_qua/nhat_ky.log"

    tep_ch = thu_muc_con / "cau_hinh.yaml"
    with tep_ch.open("w", encoding="utf-8") as tep:
        yaml.safe_dump(noi_dung, tep, allow_unicode=True)

    ma_thoat = chay.main(["--giai-doan", "lam-sach", "--cau-hinh", str(tep_ch)])
    loi_in = capsys.readouterr().err

    assert ma_thoat == 1
    assert "data/raw/" in loi_in
    assert not (thu_muc_raw / "forbidden.parquet").exists()


def test_chay_yaml_duong_dan_null_khong_tran_traceback(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Kiem tra duong_dan.nhat_ky: null tra ma loi 1 va thong bao ro khoa, khong traceback."""
    tep_ch = _tao_cau_hinh_tam(tmp_path, {"nhat_ky": None})

    ma_thoat = chay.main(["--giai-doan", "nap", "--cau-hinh", str(tep_ch)])
    loi_in = capsys.readouterr().err

    assert ma_thoat == 1
    assert "duong_dan.nhat_ky" in loi_in
    assert "Traceback" not in loi_in


def test_chay_nap_va_lam_sach_tu_thu_muc_khac(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Kiem tra chay CLI nap va lam-sach thanh cong ngay ca khi cwd o thu muc khac."""
    tep_ch = _tao_cau_hinh_tam(tmp_path)
    thu_muc_khac = tmp_path / "noi_khac"
    thu_muc_khac.mkdir()
    monkeypatch.chdir(thu_muc_khac)

    assert chay.main(["--giai-doan", "nap", "--cau-hinh", str(tep_ch)]) == 0
    assert chay.main(["--giai-doan", "lam-sach", "--cau-hinh", str(tep_ch)]) == 0

    da_in = capsys.readouterr().out
    assert "[xong] nap" in da_in
    assert "[xong] lam-sach" in da_in
    assert (tmp_path / "data" / "interim" / "tin_dang_tphcm_sach.parquet").is_file()
    assert (tmp_path / "ket_qua" / "nhat_ky.log").is_file()


def test_ghi_tom_tat_chuan_hoa_numpy_chan_nan_va_ghi_atomic(tmp_path: Path) -> None:
    """Kiem tra ghi_tom_tat doi so NumPy sang JSON hop le va khong lam hong tep cu khi loi."""
    tep_ch = _tao_cau_hinh_tam(tmp_path)
    dieu_phoi = chay.BoDieuPhoiPipeline(DocCauHinh(tep_ch))
    thong_ke = {
        "gia_tri_thieu": 1,
        "ban_ghi_trung": 0,
        "kieu_sai": 2,
        "danh_muc_chuan_hoa": 3,
    }

    duong_dan = dieu_phoi.ghi_tom_tat(
        so_dong_tho=10,
        so_dong_sach=8,
        thong_ke=thong_ke,
        ket_qua={
            "quan_cao_nhat": "Quận 1",
            "don_gia_trung_vi": np.float64(250_000_000.5),
            "so_tin_mat_tien": np.int64(5),
        },
        ds_hinh=["ket_qua/hinh/h1.png"],
        ds_bang=["ket_qua/bang/b1.csv"],
        thoi_gian_chay_giay=1.23,
    )
    ban_hop_le = json.loads(duong_dan.read_text(encoding="utf-8"))
    assert ban_hop_le["ket_qua"]["so_tin_mat_tien"] == 5
    assert ban_hop_le["ket_qua"]["quan_cao_nhat"] == "Quận 1"

    with pytest.raises(chay.LoiChayChuongTrinhError):
        dieu_phoi.ghi_tom_tat(
            so_dong_tho=10,
            so_dong_sach=8,
            thong_ke=thong_ke,
            ket_qua={"a": float("nan"), "b": 1, "c": 2},
            ds_hinh=[],
            ds_bang=[],
            thoi_gian_chay_giay=1.0,
        )

    with pytest.raises(chay.LoiChayChuongTrinhError):
        dieu_phoi.ghi_tom_tat(
            so_dong_tho=10,
            so_dong_sach=8,
            thong_ke=thong_ke,
            ket_qua={"chi_co_mot_khoa": 1},
            ds_hinh=[],
            ds_bang=[],
            thoi_gian_chay_giay=1.0,
        )

    assert json.loads(duong_dan.read_text(encoding="utf-8")) == ban_hop_le


def test_chay_phan_tich_chan_bang_dan_so_trung_khoa(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Kiem tra chay_phan_tich phat ra LoiChayChuongTrinhError neu bang dan so trung khoa."""
    tep_ch = _tao_cau_hinh_tam(tmp_path)
    ds_trung = json.loads((tmp_path / "data" / "raw" / "dan_so_mau.json").read_text("utf-8"))
    ds_trung.append(dict(ds_trung[0]))
    (tmp_path / "data" / "raw" / "dan_so_mau.json").write_text(
        json.dumps(ds_trung, ensure_ascii=False), encoding="utf-8"
    )

    dieu_phoi = chay.BoDieuPhoiPipeline(DocCauHinh(tep_ch))
    dieu_phoi.chay_lam_sach()

    mo_dun_gia = SimpleNamespace(
        tong_hop=lambda df, theo: df.groupby(theo, as_index=False)["price"].median(),
        tra_loi_cau_hoi=lambda df: {"k1": 1, "k2": 2, "k3": "ok"},
    )
    monkeypatch.setattr(
        dieu_phoi,
        "_nap_mo_dun_tuy_chon",
        lambda ten_mo_dun, ten_ham: (
            getattr(mo_dun_gia, ten_ham)
            if ten_mo_dun == "phan_tich"
            else chay.BoDieuPhoiPipeline._nap_mo_dun_tuy_chon(ten_mo_dun, ten_ham)
        ),
    )

    with pytest.raises(chay.LoiChayChuongTrinhError, match="trung khoa"):
        dieu_phoi.chay_phan_tich()
