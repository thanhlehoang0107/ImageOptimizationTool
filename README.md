# ImageOptimizationTool - Công cụ tối ưu hóa ảnh

<u>Version:</u> 1.0.0  
<u>Author:</u> ThanhRòm  
<u>Release Date:</u> 2025-12-16

## 📋**GIỚI THIỆU**

ImageOptimizationTool là ứng dụng desktop giúp nén, resize và tối ưu hóa hàng loạt file ảnh với giao diện trực quan. Sử dụng **Multithreading** để tăng tốc độ xử lý và hỗ trợ thêm **Watermark** tự động.

## ✨**TÍNH NĂNG**

### <u>Tính năng chính:</u>

- 🖼️ **Nén ảnh chất lượng cao** - Xuất JPEG/WebP với chất lượng tùy chỉnh
- 📐 **Resize thông minh** - Điều chỉnh theo chiều rộng tối đa
- 💧 **Watermark tự động** - Thêm logo vào ảnh với vị trí tùy chọn
- 💾 **Lưu/Tải cấu hình** - Lưu cài đặt vào file JSON để dùng lại
- ⚡ **Xử lý đa luồng** - Multi-threading tăng tốc gấp nhiều lần
- 📊 **Báo cáo chi tiết** - Hiển thị dung lượng tiết kiệm được
- 📷 **Bảo toàn EXIF** - Giữ lại siêu dữ liệu ảnh

## 📚**HƯỚNG DẪN**

### <u>Yêu cầu hệ thống</u>

- **Python:** 3.7 trở lên
- **Hệ điều hành:** Windows, macOS, Linux

### <u>Thư viện sử dụng</u>

- **tkinter:** GUI framework (có sẵn trong Python)
- **Pillow:** Xử lý ảnh

### <u>Cài đặt</u>

```bash
pip install Pillow
```

> **Lưu ý:** Ứng dụng sẽ tự động cài đặt Pillow nếu thiếu khi chạy lần đầu.

### <u>Chạy ứng dụng</u>

```bash
python main.py
```

### <u>Sử dụng</u>

1. Chọn thư mục nguồn chứa ảnh
2. Chọn thư mục đích (hoặc "Lưu tại chỗ")
3. Chọn định dạng file đầu vào (JPG, PNG, GIF...)
4. Chọn định dạng xuất (JPEG, WebP)
5. Cấu hình chất lượng nén, watermark (nếu cần)
6. Nhấn "Bắt đầu quét" → Xác nhận → "THỰC HIỆN XỬ LÝ"

## **KIẾN TRÚC**

```
ImageOptimizationTool/
├── main.py          # File chính chứa toàn bộ logic
└── README.md        # Tài liệu này
```

### <u>Cấu trúc code</u>

| Phần | Mô tả |
|------|-------|
| Phần 0 | Bootstrap & Import |
| Phần 1 | Core xử lý ảnh (process_image, watermark) |
| Phần 1.5 | Lưu/Tải cấu hình JSON |
| Phần 2-3 | GUI Application class |
| Phần 4 | Khởi chạy ứng dụng |

## **LỊCH SỬ PHÁT TRIỂN**

### **Version 1.0.0** - Initial Release by ThanhRòm (2025-12-16)

<details>
  <summary>INITIAL</summary>

- **100% Miễn phí:** Sử dụng Tkinter thay PySimpleGUI
- **Xử lý Đa luồng:** ThreadPoolExecutor xử lý nhiều file cùng lúc
- **Lưu/Tải Cấu hình:** Toàn bộ cài đặt lưu vào JSON
- **Thanh tiến trình & Log:** Hiển thị tiến độ trực quan
- **Bảo toàn EXIF:** Giữ lại siêu dữ liệu
- **Đóng dấu Watermark:** Tùy chọn thêm logo
- **Ước tính dung lượng:** Báo cáo tiết kiệm được
</details>

## **BẢN QUYỀN**

© 2025 ThanhRòm.

Phần mềm được phát triển cho mục đích học tập và hỗ trợ công việc cá nhân.

## **LIÊN HỆ**

*Made with ❤️ by ThanhRòm*
- GitHub: [thanhlehoang0107](https://github.com/thanhlehoang0107)
- Email: thanh.lehoang0107@gmail.com
