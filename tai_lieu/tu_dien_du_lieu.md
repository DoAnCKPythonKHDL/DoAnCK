# Từ điển dữ liệu

Tài liệu mô tả cấu trúc, kiểu dữ liệu, đơn vị đo và miền giá trị thực tế (đối chiếu trên tập TP.HCM gồm `119.308` dòng trong `tin_dang_bds.parquet` và `22` đơn vị hành chính trong `dan_so_tphcm.json`).

---

## 1. Nguồn 1: `data/raw/tin_dang_bds.parquet` (`350.075` dòng toàn quốc × `18` cột)

| Tên cột | Kiểu gốc | Đơn vị | Ý nghĩa | Miền giá trị thực tế (TP.HCM) & ghi chú khuyết tật |
| :--- | :--- | :---: | :--- | :--- |
| `property_type_name` | `str` | – | Loại hình bất động sản | `Nhà`, `Căn hộ chung cư`, `Đất`, `Biệt thự/Nhà liền kề`, `Shophouse` (0 thiếu) |
| `province_name` | `str` | – | Tỉnh / Thành phố trực thuộc TW | Toàn quốc; lọc `"Hồ Chí Minh"` còn `119.308` dòng (0 thiếu) |
| `district_name` | `str` | – | Quận / Huyện / TP. Thủ Đức | `22` biến thể chuỗi khác rỗng (`"1"`, `"3"`..`"12"`, `"Thủ Đức"`, tên quận/huyện; `23` giá trị tính cả `3.890` `NaN`) |
| `ward_name` | `str` | – | Phường / Xã / Thị trấn | Chuỗi tên phường/xã/số phường (`17.426` `NaN`) |
| `street_name` | `str` | – | Tên đường (đã loại số nhà cá nhân) | Chuỗi tên đường (`44.425` `NaN`) |
| `project_name` | `str` | – | Tên dự án (chung cư / khu dân cư) | Chuỗi tên dự án (`96.994` `NaN`) |
| `price` | `str` | VNĐ | Tổng giá rao bán | Đang lưu dạng chuỗi (`str`); `3.292` thiếu; miền số `2.45e6` $\rightarrow$ `1.15e14` (có ngoại lai nhập sai đơn vị) |
| `area` | `float64` | $\text{m}^2$ | Diện tích đất / sàn | `3.611` $\rightarrow$ `24.000.000.0` (0 thiếu; có ngoại lai quá nhỏ hoặc quá lớn) |
| `floor_count` | `float64` | tầng | Số tầng công trình | `1.0` $\rightarrow$ `33.0` (`95.388` `NaN`; bị ép `float64` do thiếu) |
| `frontage_width` | `float64` | m | Chiều rộng mặt tiền | `1.0` $\rightarrow$ `530.0` (`58.362` `NaN`) |
| `house_depth` | `float64` | m | Chiều sâu nhà | `1.24` $\rightarrow$ `205.19` (`117.564` `NaN`) |
| `road_width` | `float64` | m | Bề rộng đường/hẻm trước nhà | `1.0` $\rightarrow$ `793.0` (`106.279` `NaN`) |
| `bedroom_count` | `float64` | phòng | Số phòng ngủ | `1.0` $\rightarrow$ `107.0` (`49.575` `NaN`; bị ép `float64` do thiếu) |
| `bathroom_count` | `float64` | phòng | Số phòng tắm / WC | `1.0` $\rightarrow$ `108.0` (`53.994` `NaN`; bị ép `float64` do thiếu) |
| `house_direction` | `str` | – | Hướng cửa chính | `8` hướng chính viết không đồng nhất (vd `"Tây Bắc"` và `"Tây - Bắc"`; `92.578` `NaN`) |
| `balcony_direction` | `str` | – | Hướng ban công | Tương tự `house_direction` (`105.244` `NaN`) |
| `published_at` | `str` | ISO-8601 | Thời điểm đăng tin | Chuỗi ngày giờ (`2025-06-01` $\rightarrow$ `2025-07-30`, `59/60` ngày có tin, khuyết ngày `30/06/2025`; `143` dòng ISO-8601 không có mili-giây, gây lỗi với `pd.to_datetime` mặc định; `BoLamSach` dùng `format="ISO8601"` chuyển đổi thành công `100%`, `0` dòng bị loại vì ngày) |
| `house_position` | `str` | – | Vị trí nhà (mặt tiền hay trong hẻm) | `"Mat tien"` (`35.125`), `"Hem"` (`42.805`), `None` (`41.378` thiếu) |

---

## 2. Nguồn 2: `data/raw/dan_so_tphcm.json` (`22` đơn vị hành chính)

Nguồn: *Niên giám thống kê TP.HCM 2024 – Biểu 6 (trang 55)*, Cục Thống kê TP.HCM.

| Tên trường | Kiểu | Đơn vị | Ý nghĩa | Miền giá trị thực tế |
| :--- | :--- | :---: | :--- | :--- |
| `quan_huyen` | `str` | – | Tên chuẩn của 22 đơn vị hành chính cấp huyện (khóa ghép `left merge`) | `22` giá trị duy nhất (`Quận 1`, `Thành phố Thủ Đức`, `Cần Giờ`, ...) |
| `loai_hanh_chinh` | `str` | – | Phân loại hành chính | `Quận` (16), `Huyện` (5), `Thành phố thuộc TP` (1) |
| `khu_vuc` | `str` | – | Phân vùng đô thị TP.HCM | `Trung tâm`, `Nội thành cũ`, `Khu Đông`, `Khu Nam`, `Khu Tây`, `Ngoại thành` |
| `dien_tich_km2` | `float` | $\text{km}^2$ | Diện tích tự nhiên | `4.18` (Quận 4) $\rightarrow$ `704.45` (Cần Giờ); tổng `2.095.39` |
| `dan_so` | `int` | người | Dân số trung bình năm 2024 | `77.289` (Cần Giờ) $\rightarrow$ `1.266.424` (TP. Thủ Đức); tổng `9.543.629` |
| `mat_do_dan_so` | `int` | người/$\text{km}^2$ | Mật độ dân số năm 2024 | `110` (Cần Giờ) $\rightarrow$ `42.225` (Quận 4) |

---

## 3. Quy ước cột đầu ra giữa các mô-đun (`lam_sach` $\rightarrow$ `phan_tich` $\rightarrow$ `bieu_do`)

Để 3 thành viên làm việc song song và ghép nối không lỗi khóa:

| Giai đoạn | Tên cột giữ nguyên / mới tạo | Kiểu & đơn vị | Ghi chú đồng bộ |
| :--- | :--- | :---: | :--- |
| Sau `lam_sach(df)` | `price` | `float64` (VNĐ) | Giữ nguyên tên `price`, đã ép số và lọc ngoại lai |
| Sau `lam_sach(df)` | `area` | `float64` ($\text{m}^2$) | Giữ nguyên tên `area`, đã lọc theo ngưỡng YAML |
| Sau `lam_sach(df)` | `published_at` | `datetime64[ns]` | Giữ nguyên tên `published_at`, đã ép kiểu thời gian |
| Sau `lam_sach(df)` | `district_name` | `str` | Đã chuẩn hóa theo `chuan_hoa_quan` để khớp 100% với `quan_huyen` |
| Sau `lam_sach(df)` | `house_position` | `str` | Chỉ còn giá trị chuẩn (`Mat tien`, `Hem`, hoặc điền/loại theo quyết định làm sạch) |
| Sau `phan_tich` (`merge`) | `don_gia_m2` | `float64` (VNĐ/$\text{m}^2$) | Tính bằng `price / area` |
| Sau `phan_tich` (`merge`) | `khu_vuc`, `loai_hanh_chinh`, `dien_tich_km2`, `dan_so`, `mat_do_dan_so` | Theo Nguồn 2 | Gắn qua `left merge` theo `district_name == quan_huyen` |
