"""Bo kiem thu cho diem vao dong lenh chay.py va BoDieuPhoiPipeline."""

import hashlib
import json
import math
import os
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

import chay
from gia_nha_tphcm.cau_hinh import DocCauHinh
from gia_nha_tphcm.lop_co_so import LoiDuLieuError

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


def test_chay_phan_tich_chan_bang_dan_so_trung_khoa(tmp_path: Path) -> None:
    """Kiem tra chay_phan_tich phat ra LoiDuLieuError neu bang dan so trung khoa."""
    tep_ch = _tao_cau_hinh_tam(tmp_path)
    ds_trung = json.loads((tmp_path / "data" / "raw" / "dan_so_mau.json").read_text("utf-8"))
    ds_trung.append(dict(ds_trung[0]))
    (tmp_path / "data" / "raw" / "dan_so_mau.json").write_text(
        json.dumps(ds_trung, ensure_ascii=False), encoding="utf-8"
    )

    dieu_phoi = chay.BoDieuPhoiPipeline(DocCauHinh(tep_ch))
    dieu_phoi.chay_lam_sach()

    with pytest.raises(LoiDuLieuError, match="trung khoa"):
        dieu_phoi.chay_phan_tich()


def _doc_json_nghiem_ngat(duong_dan: Path) -> dict:
    """Doc JSON UTF-8 va tu choi NaN/Infinity ngoai chuan RFC 8259."""

    def _chan_hang_so(gia_tri: str) -> None:
        raise ValueError(f"JSON chua hang so ngoai chuan: {gia_tri}")

    return json.loads(
        duong_dan.read_text(encoding="utf-8"),
        parse_constant=_chan_hang_so,
    )


def test_chay_tat_ca_tich_hop_tu_thu_muc_khac(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Kiem tra chay --giai-doan tat-ca end-to-end tu CWD khac sinh du dau ra chuan."""
    tep_ch = _tao_cau_hinh_tam(tmp_path)
    bds_goc = (tmp_path / "data" / "raw" / "tin_dang_mau.parquet").read_bytes()
    ds_goc = (tmp_path / "data" / "raw" / "dan_so_mau.json").read_bytes()

    thu_muc_khac = tmp_path / "cwd_khac"
    thu_muc_khac.mkdir()
    monkeypatch.chdir(thu_muc_khac)

    ma_thoat = chay.main(["--giai-doan", "tat-ca", "--cau-hinh", str(tep_ch)])
    da_in = capsys.readouterr()

    assert ma_thoat == 0
    assert da_in.err == ""
    for moc in ("[xong] nap", "[xong] lam-sach", "[xong] phan-tich", "[xong] bieu-do"):
        assert moc in da_in.out

    tom_tat_path = tmp_path / "ket_qua" / "tom_tat.json"
    assert tom_tat_path.is_file()
    tom_tat = _doc_json_nghiem_ngat(tom_tat_path)

    khoa_ngoai = {
        "nhom",
        "thanh_vien",
        "cau_hoi",
        "nguon_du_lieu",
        "so_dong_tho",
        "so_dong_sach",
        "thong_ke_lam_sach",
        "ket_qua",
        "hinh",
        "bang",
        "seed",
        "phien_ban_python",
        "thoi_gian_chay_giay",
    }
    assert set(tom_tat.keys()) == khoa_ngoai
    assert tom_tat["so_dong_sach"] == 5
    assert set(tom_tat["thong_ke_lam_sach"].keys()) == {
        "gia_tri_thieu",
        "ban_ghi_trung",
        "kieu_sai",
        "danh_muc_chuan_hoa",
    }
    assert len(tom_tat["ket_qua"]) >= 3
    for gia_tri in tom_tat["ket_qua"].values():
        assert not isinstance(gia_tri, bool)
        assert isinstance(gia_tri, (int, float, str))
        if isinstance(gia_tri, float):
            assert math.isfinite(gia_tri)

    assert len(tom_tat["bang"]) == 4
    assert len(tom_tat["hinh"]) == 3
    for duong_dan_rel in (*tom_tat["bang"], *tom_tat["hinh"]):
        assert "\\" not in duong_dan_rel
        assert ":" not in duong_dan_rel
        assert not duong_dan_rel.startswith("/")
        tep_that = tmp_path / duong_dan_rel
        assert tep_that.is_file()
        assert tep_that.stat().st_size > 0
    for hinh_rel in tom_tat["hinh"]:
        assert (tmp_path / hinh_rel).stat().st_size > 1000

    nhat_ky = (tmp_path / "ket_qua" / "nhat_ky.log").read_text(encoding="utf-8")
    for dau_moc in ("Xong nap:", "Xong lam-sach:", "Xong phan-tich:", "Xong bieu-do:"):
        assert dau_moc in nhat_ky

    assert (tmp_path / "data" / "raw" / "tin_dang_mau.parquet").read_bytes() == bds_goc
    assert (tmp_path / "data" / "raw" / "dan_so_mau.json").read_bytes() == ds_goc


def test_chay_tat_ca_tai_lap_hai_lan_khop_tung_con_so(tmp_path: Path) -> None:
    """Kiem tra xoa interim/processed/ket_qua va chay lai ra ket qua giong het lan mot."""
    tep_ch = _tao_cau_hinh_tam(tmp_path)
    assert chay.main(["--giai-doan", "tat-ca", "--cau-hinh", str(tep_ch)]) == 0

    lan_1 = _doc_json_nghiem_ngat(tmp_path / "ket_qua" / "tom_tat.json")
    csv_lan_1 = {
        p.name: p.read_bytes()
        for p in sorted((tmp_path / "ket_qua" / "bang").glob("*.csv"))
    }

    for thu_muc in ("data/interim", "data/processed", "ket_qua"):
        shutil.rmtree(tmp_path / thu_muc)

    assert chay.main(["--giai-doan", "tat-ca", "--cau-hinh", str(tep_ch)]) == 0
    lan_2 = _doc_json_nghiem_ngat(tmp_path / "ket_qua" / "tom_tat.json")
    csv_lan_2 = {
        p.name: p.read_bytes()
        for p in sorted((tmp_path / "ket_qua" / "bang").glob("*.csv"))
    }

    lan_1.pop("thoi_gian_chay_giay")
    lan_2.pop("thoi_gian_chay_giay")
    assert lan_1 == lan_2
    assert csv_lan_1 == csv_lan_2


def test_chay_bon_giai_doan_rieng_khop_tat_ca(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Kiem tra chay lan luot 4 giai doan rieng tao du bang, hinh va giu du nhat ky."""
    tep_ch = _tao_cau_hinh_tam(tmp_path)
    for giai_doan in ("nap", "lam-sach", "phan-tich", "bieu-do"):
        assert chay.main(["--giai-doan", giai_doan, "--cau-hinh", str(tep_ch)]) == 0

    da_in = capsys.readouterr().out
    for moc in ("[xong] nap", "[xong] lam-sach", "[xong] phan-tich", "[xong] bieu-do"):
        assert moc in da_in

    assert len(list((tmp_path / "ket_qua" / "bang").glob("*.csv"))) == 4
    assert len(list((tmp_path / "ket_qua" / "hinh").glob("*.png"))) == 3
    nhat_ky = (tmp_path / "ket_qua" / "nhat_ky.log").read_text(encoding="utf-8")
    for dau_moc in ("Xong nap:", "Xong lam-sach:", "Xong phan-tich:", "Xong bieu-do:"):
        assert dau_moc in nhat_ky


def test_chay_tep_parquet_noi_bo_hong_khong_tran_traceback(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Kiem tra tep trung_gian hoac da_xu_ly bi hong thoat ma 1 va khong tran traceback."""
    tep_ch = _tao_cau_hinh_tam(tmp_path)
    tep_trung_gian = tmp_path / "data" / "interim" / "tin_dang_tphcm_sach.parquet"
    tep_trung_gian.parent.mkdir(parents=True, exist_ok=True)
    tep_trung_gian.write_bytes(b"khong phai tep parquet")

    ma_pt = chay.main(["--giai-doan", "phan-tich", "--cau-hinh", str(tep_ch)])
    loi_pt = capsys.readouterr().err
    assert ma_pt == 1
    assert "tin_dang_tphcm_sach.parquet" in loi_pt
    assert "Traceback" not in loi_pt

    tep_xu_ly = tmp_path / "data" / "processed" / "nha_dat_tphcm_hop_nhat.parquet"
    tep_xu_ly.parent.mkdir(parents=True, exist_ok=True)
    tep_xu_ly.write_bytes(b"khong phai tep parquet")

    ma_bd = chay.main(["--giai-doan", "bieu-do", "--cau-hinh", str(tep_ch)])
    loi_bd = capsys.readouterr().err
    assert ma_bd == 1
    assert "nha_dat_tphcm_hop_nhat.parquet" in loi_bd
    assert "Traceback" not in loi_bd


def test_chay_giai_doan_khong_hop_le_tra_ma_khac_khong() -> None:
    """Kiem tra truyen gia tri --giai-doan ngoai 5 muc bat buoc thoat ma khac 0."""
    ma_thoat = chay.main(["--giai-doan", "khong-hop-le"])
    assert ma_thoat != 0


def test_chay_phan_tich_du_lieu_khong_co_mat_tien_hem(tmp_path: Path) -> None:
    """Kiem tra chay_phan_tich van thanh cong khi toan bo house_position la Khong ro."""
    tep_ch = _tao_cau_hinh_tam(tmp_path)
    dieu_phoi = chay.BoDieuPhoiPipeline(DocCauHinh(tep_ch))
    df_sach, _, _ = dieu_phoi.chay_lam_sach()

    df_khong_ro = df_sach.copy()
    df_khong_ro["house_position"] = "Khong ro"
    df_hop_nhat, ket_qua, ds_bang = dieu_phoi.chay_phan_tich(df_sach=df_khong_ro)

    assert len(df_hop_nhat) == len(df_khong_ro)
    assert len(ds_bang) == 2
    assert len(ket_qua) >= 3
    assert isinstance(pd.read_csv(tmp_path / ds_bang[0]), pd.DataFrame)


def test_chay_chan_ghi_tom_tat_va_bang_vao_data_raw(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Kiem tra chan dich ghi thu_muc_bang va tom_tat tro vao thu muc chi doc data/raw/."""
    tep_ch = _tao_cau_hinh_tam(
        tmp_path,
        {"thu_muc_bang": "data/raw/bang_cam"},
    )
    assert chay.main(["--giai-doan", "lam-sach", "--cau-hinh", str(tep_ch)]) == 0
    _ = capsys.readouterr()

    ma_thoat = chay.main(["--giai-doan", "phan-tich", "--cau-hinh", str(tep_ch)])
    loi_in = capsys.readouterr().err
    assert ma_thoat == 1
    assert "data/raw/" in loi_in
    assert not (tmp_path / "data" / "raw" / "bang_cam").exists()

    thu_muc_tt = tmp_path / "ca_tom_tat"
    tep_ch_tt = _tao_cau_hinh_tam(
        thu_muc_tt,
        {"tom_tat": "data/raw/tom_tat.json"},
    )
    ma_tt = chay.main(["--giai-doan", "tat-ca", "--cau-hinh", str(tep_ch_tt)])
    loi_tt = capsys.readouterr().err
    assert ma_tt == 1
    assert "data/raw/" in loi_tt
    assert not (thu_muc_tt / "data" / "raw" / "tom_tat.json").exists()


def _bam_sha256(duong_dan: Path) -> str:
    """Tinh ma bam SHA-256 cua mot tep."""
    return hashlib.sha256(duong_dan.read_bytes()).hexdigest()


def test_chay_chan_lien_ket_cung_nhat_ky_ghi_de_nguon(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Kiem tra chan hardlink tu data/raw/ sang ket_qua/nhat_ky.log o ca w va a."""
    tep_ch = _tao_cau_hinh_tam(tmp_path)
    tep_nguon = tmp_path / "data" / "raw" / "dan_so_mau.json"
    bam_goc = _bam_sha256(tep_nguon)

    tep_log = tmp_path / "ket_qua" / "nhat_ky.log"
    tep_log.parent.mkdir(parents=True, exist_ok=True)
    os.link(tep_nguon, tep_log)

    for giai_doan in ("tat-ca", "nap"):
        ma_thoat = chay.main(["--giai-doan", giai_doan, "--cau-hinh", str(tep_ch)])
        loi_in = capsys.readouterr().err
        assert ma_thoat == 1
        assert "Traceback" not in loi_in
        assert "nhat_ky" in loi_in
        assert _bam_sha256(tep_nguon) == bam_goc


def test_chay_chan_lien_ket_cung_hinh_png_ghi_de_nguon(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Kiem tra chan hardlink tu data/raw/ sang tep PNG trong ket_qua/hinh/."""
    tep_ch = _tao_cau_hinh_tam(tmp_path)
    tep_nguon = tmp_path / "data" / "raw" / "dan_so_mau.json"
    bam_goc = _bam_sha256(tep_nguon)

    tep_hinh = tmp_path / "ket_qua" / "hinh" / "h1_don_gia_theo_khu_vuc.png"
    tep_hinh.parent.mkdir(parents=True, exist_ok=True)
    os.link(tep_nguon, tep_hinh)

    ma_thoat = chay.main(["--giai-doan", "tat-ca", "--cau-hinh", str(tep_ch)])
    loi_in = capsys.readouterr().err
    assert ma_thoat == 1
    assert "Traceback" not in loi_in
    assert "thu_muc_hinh" in loi_in
    assert _bam_sha256(tep_nguon) == bam_goc


def test_chay_mac_dinh_uu_tien_cau_hinh_goc_kho_khi_cwd_co_tep_trung_ten(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Kiem tra bo qua --cau-hinh luon dung YAML o goc kho, con truyen co thi ton trong."""
    goc_kho = tmp_path / "repo_gia"
    _tao_cau_hinh_tam(goc_kho)

    cwd_la = tmp_path / "thu_muc_khac"
    tep_ch_la = _tao_cau_hinh_tam(cwd_la)
    noi_dung_la = yaml.safe_load(tep_ch_la.read_text(encoding="utf-8"))
    noi_dung_la["du_an"]["nhom"] = "99"
    tep_ch_la.write_text(yaml.safe_dump(noi_dung_la, allow_unicode=True), encoding="utf-8")

    monkeypatch.setattr(chay, "THU_MUC_GOC", goc_kho)
    monkeypatch.chdir(cwd_la)

    assert chay.main(["--giai-doan", "tat-ca"]) == 0
    tom_tat_goc = _doc_json_nghiem_ngat(goc_kho / "ket_qua" / "tom_tat.json")
    assert tom_tat_goc["nhom"] == "14"
    assert not (cwd_la / "ket_qua" / "tom_tat.json").exists()

    assert chay.main(["--giai-doan", "tat-ca", "--cau-hinh", "cau_hinh.yaml"]) == 0
    tom_tat_la = _doc_json_nghiem_ngat(cwd_la / "ket_qua" / "tom_tat.json")
    assert tom_tat_la["nhom"] == "99"
