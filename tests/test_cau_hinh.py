"""Kiem thu don vi cho mo-dun doc va xac thuc cau hinh YAML."""

from pathlib import Path
import pytest
import yaml

from gia_nha_tphcm.cau_hinh import DocCauHinh, LoiCauHinhError

GOC_DU_AN = Path(__file__).resolve().parents[1]
CAU_HINH_GOC = GOC_DU_AN / "cau_hinh.yaml"


def _doc_ban_sao_yaml() -> dict:
    """Doc ban sao noi dung cau_hinh.yaml goc de tao du lieu test tam."""
    with CAU_HINH_GOC.open("r", encoding="utf-8") as tep:
        return yaml.safe_load(tep)


def test_doc_cau_hinh_hop_le() -> None:
    """Kiem tra DocCauHinh doc thanh cong cau_hinh.yaml va cung cap du thuoc tinh."""
    cau_hinh = DocCauHinh(CAU_HINH_GOC)

    assert cau_hinh.duong_dan_tep == CAU_HINH_GOC
    assert cau_hinh.seed == 20262
    assert cau_hinh["du_an"]["nhom"] == "14"
    assert cau_hinh.lay_duong_dan("tin_dang_tho").as_posix() == "data/raw/tin_dang_bds.parquet"
    assert cau_hinh.phan_tich["cot_don_gia"] == "don_gia_m2"
    assert cau_hinh.bieu_do["dpi"] >= 150
    assert "seed=20262" in repr(cau_hinh)


def test_doc_cau_hinh_khong_ton_tai(tmp_path: Path) -> None:
    """Kiem tra DocCauHinh phat LoiCauHinhError khi tep YAML khong ton tai."""
    with pytest.raises(LoiCauHinhError):
        DocCauHinh(tmp_path / "khong_ton_tai.yaml")


def test_doc_cau_hinh_sai_cu_phap_va_thieu_nhom(tmp_path: Path) -> None:
    """Kiem tra DocCauHinh phat LoiCauHinhError khi YAML loi hoac thieu nhom bat buoc."""
    tep_loi = tmp_path / "loi.yaml"
    tep_loi.write_text("du_an: [khong dong ngoac", encoding="utf-8")
    with pytest.raises(LoiCauHinhError):
        DocCauHinh(tep_loi)

    du_lieu = _doc_ban_sao_yaml()
    del du_lieu["phan_tich"]
    tep_thieu = tmp_path / "thieu_nhom.yaml"
    tep_thieu.write_text(yaml.safe_dump(du_lieu, allow_unicode=True), encoding="utf-8")
    with pytest.raises(LoiCauHinhError):
        DocCauHinh(tep_thieu)


def test_doc_cau_hinh_nguong_khong_hop_le(tmp_path: Path) -> None:
    """Kiem tra DocCauHinh chan nguong am va khoang min >= max."""
    du_lieu = _doc_ban_sao_yaml()
    du_lieu["lam_sach"]["nguong"]["dien_tich_toi_thieu_m2"] = 500.0
    du_lieu["lam_sach"]["nguong"]["dien_tich_toi_da_m2"] = 100.0
    tep = tmp_path / "nguong_sai.yaml"
    tep.write_text(yaml.safe_dump(du_lieu, allow_unicode=True), encoding="utf-8")
    with pytest.raises(LoiCauHinhError):
        DocCauHinh(tep)

    with pytest.raises(LoiCauHinhError):
        DocCauHinh.kiem_tra_so_duong(0, "gia_toi_thieu_vnd")
    with pytest.raises(LoiCauHinhError):
        DocCauHinh.kiem_tra_so_duong(True, "dpi")


def test_doc_cau_hinh_lay_duong_dan_va_khoa_thieu() -> None:
    """Kiem tra lay_duong_dan va __getitem__ phat LoiCauHinhError khi khoa khong ton tai."""
    cau_hinh = DocCauHinh(CAU_HINH_GOC)
    with pytest.raises(LoiCauHinhError):
        cau_hinh.lay_duong_dan("khoa_khong_co")
    with pytest.raises(LoiCauHinhError):
        _ = cau_hinh["nhom_khong_co"]
