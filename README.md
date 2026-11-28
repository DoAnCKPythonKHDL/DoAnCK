# Phân tích mặt bằng giá nhà đất TP.HCM theo phân vùng đô thị, mật độ dân số và vị trí nhà

## Cau hoi phan tich

Trên thị trường nhà đất TP.HCM giai đoạn 2025–2026, đơn giá trung vị trên mỗi mét vuông chênh lệch bao nhiêu lần giữa nhóm quận trung tâm và các huyện ngoại thành, và mức giá này khác nhau ra sao theo mật độ dân số cũng như giữa nhà mặt tiền với nhà trong hẻm?

## Nguon du lieu

1. **Tinix Vietnam Real Estate Listings (đã loại bỏ các cột văn bản tự do chứa PII):** `data/raw/tin_dang_bds.parquet` (trích xuất từ `shard_0000.parquet`, `350.075` dòng toàn quốc × `18` cột, trong đó TP.HCM có `119.308` dòng; giấy phép `CC BY-NC 4.0`).
2. **Niên giám thống kê TP.HCM 2024 – Cục Thống kê TP.HCM:** `data/raw/dan_so_tphcm.json` (`22` đơn vị hành chính cấp huyện tổng hợp từ Biểu 6: diện tích tự nhiên, dân số trung bình, mật độ dân số và phân vùng đô thị; ấn phẩm thống kê công khai).

## Cach chay

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
# Bảo đảm 2 tệp dữ liệu thô đã nằm trong thư mục data/raw/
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

| Tên lớp | Tệp chứa | Trách nhiệm |
| :--- | :--- | :--- |
| `LoiCauHinhError` | `src/gia_nha_tphcm/cau_hinh.py` | Ngoại lệ riêng khi tệp hoặc giá trị cấu hình không hợp lệ. |
| `DocCauHinh` | `src/gia_nha_tphcm/cau_hinh.py` | Đọc, kiểm tra và cung cấp tham số từ `cau_hinh.yaml` cho pipeline. |

## Quyet dinh lam sach du lieu

| Khuyết tật gặp phải | Cách xử lý | Lý do chọn cách đó |
| :--- | :--- | :--- |
| **Giá trị thiếu:** thiếu `district_name` (`3.890` dòng), `price` (`3.292` dòng), `house_position` (`41.378` dòng), cùng các cột đếm `floor_count` (`95.388`), `bedroom_count` (`49.575`), `bathroom_count` (`53.994`). | Loại bỏ các dòng thiếu cột lõi để tính đơn giá và phân vùng (`district_name`, `price`, `area`); với `house_position` giữ nhãn `"Khong ro"` hoặc lọc riêng khi so sánh mặt tiền/hẻm; giữ nguyên `NaN` hoặc xử lý theo nhóm với các cột phụ không dùng tính đơn giá. | Nếu điền trung bình/trung vị vào `price` hoặc `district_name` sẽ làm sai lệch phân bố giá và gán nhầm khu vực địa lý; còn loại bỏ toàn bộ dòng thiếu ở cột phụ sẽ làm mất hơn 80% tập dữ liệu. |
| **Bản ghi trùng:** môi giới đăng lặp cùng một bất động sản (`27.842` dòng trùng theo bộ khóa thuộc tính `district_name`, `ward_name`, `street_name`, `area`, `price`, `property_type_name`). | Khử trùng bằng `drop_duplicates` trên danh sách `cot_khoa_trung` trong `cau_hinh.yaml`, giữ bản ghi đầu tiên (`keep="first"`), đồng thời đếm và ghi nhật ký số dòng bị loại. | Giữ nguyên tin đăng lặp sẽ làm thổi phồng tần suất ở các quận có nhiều môi giới đăng lại, khiến trung vị và phân vị bị kéo lệch theo mật độ spam tin. |
| **Kiểu dữ liệu sai & ngoại lai:** cột `price` lưu dạng chuỗi `str`; `published_at` dạng chuỗi `str` (có `143` dòng lỗi định dạng); các cột đếm (`floor_count`, `bedroom_count`, `bathroom_count`) bị ép `float64`; tồn tại giá/diện tích ngoại lai bất hợp lý (`area` tới `24.000.000 m²`, `price` tới `115.000 tỷ`). | Ép `price` sang số (`pd.to_numeric`), `published_at` sang `datetime` (`errors="coerce"`), loại các dòng không chuyển đổi được hoặc nằm ngoài khoảng ngưỡng cấu hình trong `cau_hinh.yaml` (`gia_toi_thieu_vnd`, `dien_tich_toi_thieu/da`, `don_gia_m2_toi_thieu/da`). | Dùng ngưỡng cấu hình trong YAML giúp dễ điều chỉnh không cần sửa mã nguồn; loại ngoại lai nhập nhầm đơn vị giúp phép chia `price / area` phản ánh đúng mặt bằng giá thực tế thay vì bị méo bởi lỗi gõ số. |
| **Danh mục chưa chuẩn hóa:** cột `district_name` tại TP.HCM có `23` biến thể lẫn số (`"1"`..`"12"`), thiếu tiền tố `"Quận"`, hoặc ghi `"Thủ Đức"` chưa khớp với `22` khóa `quan_huyen` trong `dan_so_tphcm.json`. | Chuẩn hóa chuỗi (`strip`, `lower`) và ánh xạ qua bảng `chuan_hoa_quan` trong `cau_hinh.yaml` để đưa toàn bộ về đúng `22` tên đơn vị hành chính chuẩn (gom Quận 2, Quận 9, Thủ Đức về `Thành phố Thủ Đức`), đếm và ghi log các dòng không khớp khi `left merge`. | Nếu không chuẩn hóa trước khi `left merge`, phần lớn tin đăng ghi `"1"`, `"7"`, `"Thủ Đức"` sẽ bị mất khóa nối (trả về `NaN` cho `khu_vuc` và `mat_do_dan_so`), làm sai lệch hoàn toàn kết quả phân tích theo phân vùng. |

## Ket qua chinh

*(Sẽ cập nhật các con số chính xác từ `ket_qua/tom_tat.json` sau khi chạy hoàn tất chương trình)*

## Moi truong

- Python 3.11.9
- Hệ điều hành: Windows 11
