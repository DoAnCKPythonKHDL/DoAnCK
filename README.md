# Phan tich mat bang gia nha dat TP.HCM theo phan vung do thi, mat do dan so va vi tri nha

## Cau hoi phan tich

Tren thi truong nha dat TP.HCM giai doan 2025-2026, don gia trung vi tren moi met vuong chenh lech bao nhieu lan giua nhom quan trung tam va cac huyen ngoai thanh, va muc gia nay khac nhau ra sao theo mat do dan so cung nhu giua nha mat tien voi nha trong hem?

## Nguon du lieu

1. **Tinix Vietnam Real Estate Listings (da loai bo cot van ban tu do chua PII):** `data/raw/tin_dang_bds.parquet` (trich xuat tu `shard_0000.parquet`, 350.075 dong, 18 cot; giay phep `CC BY-NC 4.0`).
2. **Nien giam thong ke TP.HCM 2024 - Cuc Thong ke TP.HCM:** `data/raw/dan_so_tphcm.json` (22 don vi hanh chinh cap huyen tu Bieu 6: dien tich, dan so trung binh, mat do dan so, phan vung do thi; an pham thong ke cong khai).

## Cach chay

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
# Bao dam 2 tep du lieu tho da nam trong data/raw/
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

## Cau truc thu muc

```text
gia_nha_tphcm/
|-- README.md
|-- PHAN_CONG.md
|-- requirements.txt
|-- cau_hinh.yaml
|-- chay.py
|-- .gitignore
|-- data/
|   |-- raw/
|   |-- external/
|   |-- interim/
|   `-- processed/
|-- src/gia_nha_tphcm/
|   `-- cau_hinh.py
|-- notebooks/
|-- ket_qua/
|   |-- hinh/
|   `-- bang/
`-- tai_lieu/
    `-- tu_dien_du_lieu.md
```

## Danh sach lop

| Ten lop | Tep chua | Trach nhiem |
| :--- | :--- | :--- |
| `LoiCauHinhError` | `src/gia_nha_tphcm/cau_hinh.py` | Ngoai le rieng khi tep hoac gia tri cau hinh khong hop le. |
| `DocCauHinh` | `src/gia_nha_tphcm/cau_hinh.py` | Doc, kiem tra va cung cap tham so tu `cau_hinh.yaml` cho pipeline. |

## Quyet dinh lam sach du lieu

| Khuyet tat gap phai | Cach xu ly | Ly do chon cach do |
| :--- | :--- | :--- |
| *(Se cap nhat sau khi hoan thanh khau lam sach du lieu)* | | |

## Ket qua chinh

*(Se cap nhat tu `ket_qua/tom_tat.json` sau khi chay hoan tat chuong trinh)*

## Moi truong

- Python 3.11.9
- He dieu hanh: Windows 11
