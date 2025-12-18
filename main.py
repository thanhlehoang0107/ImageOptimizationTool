"""
================================================================
ImageOptimizationTool v1.0.0 - CÔNG CỤ TỐI ƯU ẢNH
================================================================
Version: 1.0.0
Author: ThanhRòm
License: MIT
================================================================

MÔ TẢ CHUNG:
----------------------------------------------------------------
Ứng dụng desktop (GUI) xử lý và tối ưu hóa hàng loạt file ảnh.
Sử dụng Tkinter thay vì PySimpleGUI (miễn phí 100%).

FINAL SOURCE - Đây là phiên bản hoàn chỉnh v1.0.0

================================================================
HƯỚNG DẪN SỬ DỤNG:
================================================================
1. Chạy script này. Lần đầu sẽ tự động cài đặt Pillow (nếu thiếu).
2. Tùy chỉnh cài đặt trong các Tab (Chính, Nâng cao).
3. Sử dụng Tab "Cấu hình" để Lưu/Tải cài đặt thường dùng.
4. Nhấn "Bắt đầu quét ảnh".
5. Cửa sổ xác nhận hiện ra, bỏ chọn file không muốn xử lý.
6. Nhấn "THỰC HIỆN XỬ LÝ" (ở cửa sổ chính) để bắt đầu.
7. Theo dõi thanh tiến trình và chờ thông báo hoàn thành.

================================================================
TÍNH NĂNG CHÍNH:
================================================================
- 100% Miễn phí: Sử dụng Tkinter (có sẵn trong Python)
- Xử lý Đa luồng: Tăng tốc độ xử lý vượt trội
- Lưu/Tải Cấu hình: Lưu cài đặt vào file JSON
- Thanh tiến trình & Log: Hiển thị tiến độ trực quan
- Bảo toàn EXIF: Tùy chọn giữ lại siêu dữ liệu
- Đóng dấu (Watermark): Tùy chọn tự động thêm logo
- Ước tính dung lượng: Báo cáo dung lượng tiết kiệm được
"""

import sys
import subprocess
import importlib.util
import os
import shutil
import json
import threading
import queue # Sử dụng queue để giao tiếp đa luồng với Tkinter
from concurrent.futures import ThreadPoolExecutor, as_completed

# --- Thay thế PySimpleGUI bằng Tkinter ---
import tkinter as tk
from tkinter import ttk
from tkinter import filedialog
from tkinter import messagebox
from tkinter import scrolledtext

# -----------------------------------------------------------------
# PHẦN 0: BOOTSTRAP
# -----------------------------------------------------------------
print("Đang kiểm tra các thư viện cần thiết...")
pillow_spec = importlib.util.find_spec('PIL')
if pillow_spec is None:
    print("Phát hiện thiếu thư viện: Pillow")
    print("Đang tự động cài đặt Pillow...")
    try:
        python_executable = sys.executable
        subprocess.run(
            [python_executable, "-m", "pip", "install", "Pillow"],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        print("Cài đặt Pillow thành công.")
        print("\n---------------------------------------------------")
        print("Cài đặt thư viện thành công!")
        print("VUI LÒNG CHẠY LẠI SCRIPT (file .py) NÀY MỘT LẦN NỮA.")
        print("---------------------------------------------------")
    except Exception as e:
        print("\n!!! LỖI TỰ ĐỘNG CÀI ĐẶT !!!")
        print("Không thể tự động cài đặt Pillow. Vui lòng chạy lệnh sau bằng tay:")
        print("pip install Pillow")
        print(f"Chi tiết lỗi: {e}")
    sys.exit()
else:
    print("Thư viện Pillow đã sẵn sàng.")
print("Các thư viện đã sẵn sàng. Khởi động ứng dụng...")

from PIL import Image, ImageOps
# ========== CẤU HÌNH HIỂN THỊ THÔNG BÁO KHỞI ĐỘNG ==========
SHOW_STARTUP_INFO = True  # Đặt False để tắt thông báo

APP_INFO = {
    "name": "ImageOptimizationTool v1.0.0",
    "description": "Công cụ tối ưu ảnh hàng loạt - Phiên bản miễn phí 100%",
    "features": [
        "100% FREE (Tkinter)",
        "Đa luồng xử lý",
        "Watermark",
        "Lưu/Tải cấu hình"
    ],
    "author": "ThanhRòm"
}

def show_startup_info(parent=None):
    """
    Hiển thị hộp thoại giới thiệu ứng dụng khi khởi động.
    Nếu có parent, dialog sẽ căn giữa trên parent.
    """
    if not SHOW_STARTUP_INFO:
        return
    
    msg = f"📁 {APP_INFO['name']}\n\n"
    msg += f"📝 {APP_INFO['description']}\n\n"
    msg += "✨ Tính năng:\n"
    for f in APP_INFO['features']:
        msg += f"  • {f}\n"
    msg += f"\n👤 Tác giả: {APP_INFO['author']}"
    
    if parent:
        dialog = tk.Toplevel(parent)
        dialog.title("Giới thiệu ứng dụng")
        dialog.transient(parent)
        dialog.grab_set()
        dialog.resizable(False, False)
        
        frame = ttk.Frame(dialog, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)
        ttk.Label(frame, text=msg, justify=tk.LEFT, font=("Segoe UI", 10)).pack(pady=10)
        ttk.Button(frame, text="OK", command=dialog.destroy, width=15).pack(pady=10)
        
        dialog.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() // 2) - (dialog.winfo_width() // 2)
        y = parent.winfo_y() + (parent.winfo_height() // 2) - (dialog.winfo_height() // 2)
        dialog.geometry(f"+{x}+{y}")
        dialog.wait_window()
    else:
        messagebox.showinfo("Giới thiệu ứng dụng", msg)
# ============================================================


# -----------------------------------------------------------------
# PHẦN 1: LÕI XỬ LÝ ẢNH (Không thay đổi)
# (Các hàm process_image, copy_file, load_watermark, v.v.)
# -----------------------------------------------------------------

# Biến toàn cục cho cấu hình watermark đã tải
g_watermark_image = None
g_watermark_settings = {}

def get_file_size(path):
    """Lấy kích thước file một cách an toàn."""
    try:
        return os.path.getsize(path)
    except OSError:
        return 0

def load_watermark(settings):
    """Tải và chuẩn bị ảnh watermark vào bộ nhớ."""
    global g_watermark_image, g_watermark_settings
    g_watermark_image = None
    g_watermark_settings = {}

    if not settings.get('use_watermark') or not settings.get('watermark_path'):
        return False, "Watermark không được kích hoạt hoặc chưa chọn file."

    try:
        wm_path = settings['watermark_path']
        if not os.path.exists(wm_path):
            return False, f"Lỗi: Không tìm thấy file watermark tại {wm_path}"

        g_watermark_image = Image.open(wm_path).convert("RGBA")
        g_watermark_settings = {
            'position': settings.get('watermark_pos', 'Dưới-Phải'),
            'scale': float(settings.get('watermark_scale', 0.15)),
            'opacity': float(settings.get('watermark_opacity', 0.7))
        }
        return True, "Tải watermark thành công."
    except Exception as e:
        g_watermark_image = None
        return False, f"Lỗi tải watermark: {e}"

def apply_watermark(base_image, wm_image, settings):
    """Đóng dấu watermark lên ảnh chính."""
    image = base_image.copy()
    wm_scale = settings.get('scale', 0.15)
    wm_width = int(image.width * wm_scale)
    wm_height = int(wm_image.height * (wm_width / float(wm_image.width)))
    wm_resized = wm_image.resize((wm_width, wm_height), Image.Resampling.LANCZOS)
    opacity = settings.get('opacity', 0.7)
    if opacity < 1.0:
        alpha = wm_resized.split()[3]
        alpha = alpha.point(lambda p: p * opacity)
        wm_resized.putalpha(alpha)
    pos = settings.get('position', 'Dưới-Phải')
    margin = int(image.width * 0.02)
    if pos == 'Trên-Trái': position = (margin, margin)
    elif pos == 'Trên-Phải': position = (image.width - wm_resized.width - margin, margin)
    elif pos == 'Dưới-Trái': position = (margin, image.height - wm_resized.height - margin)
    elif pos == 'Giữa-Trung tâm': position = ((image.width - wm_resized.width) // 2, (image.height - wm_resized.height) // 2)
    else: position = (image.width - wm_resized.width - margin, image.height - wm_resized.height - margin)
    transparent_layer = Image.new('RGBA', image.size, (0, 0, 0, 0))
    transparent_layer.paste(wm_resized, position, mask=wm_resized)
    if image.mode != 'RGBA': image = image.convert('RGBA')
    image_with_wm = Image.alpha_composite(image, transparent_layer)
    return image_with_wm

def process_image(input_path, output_dir, settings):
    """
    Xử lý một ảnh.
    Trả về: (success, message, original_size, new_size_jpg, new_size_webp)
    """
    max_width = settings['max_width']
    quality_jpeg = settings['quality_jpeg']
    quality_webp = settings['quality_webp']
    create_jpeg = settings['create_jpeg']
    create_webp = settings['create_webp']
    prefix = settings['prefix']
    suffix = settings['suffix']
    keep_exif = settings.get('keep_exif', False)
    use_watermark = settings.get('use_watermark', False)
    
    original_size = get_file_size(input_path)
    new_size_jpg = 0
    new_size_webp = 0

    try:
        img = Image.open(input_path)
        exif_data = None
        if keep_exif:
            try:
                exif_data = img.info.get('exif')
                img = ImageOps.exif_transpose(img)
            except Exception:
                exif_data = None
        original_width, original_height = img.size
        if original_width > max_width:
            ratio = max_width / float(original_width)
            new_height = int(float(original_height) * ratio)
            img_resized = img.resize((max_width, new_height), Image.Resampling.LANCZOS)
        else:
            img_resized = img.copy()
        img.close()
        
        global g_watermark_image, g_watermark_settings
        if use_watermark and g_watermark_image:
            img_to_save = apply_watermark(img_resized, g_watermark_image, g_watermark_settings)
        else:
            img_to_save = img_resized

        base_filename = os.path.splitext(os.path.basename(input_path))[0]
        new_base_filename = f"{prefix}{base_filename}{suffix}"
        
        os.makedirs(output_dir, exist_ok=True) 
        messages = []
        abs_input_path = os.path.abspath(input_path)
        
        save_params = {'optimize': True}
        if keep_exif and exif_data:
            save_params['exif'] = exif_data

        if create_jpeg:
            output_jpeg_path = os.path.join(output_dir, f"{new_base_filename}.jpg")
            if abs_input_path == os.path.abspath(output_jpeg_path):
                messages.append(f"Bỏ qua .jpg (ghi đè file gốc)")
            else:
                if img_to_save.mode in ('RGBA', 'LA', 'P'):
                    img_rgb = Image.new('RGB', img_to_save.size, (255, 255, 255))
                    if img_to_save.mode == 'RGBA':
                         img_rgb.paste(img_to_save, mask=img_to_save.split()[3])
                    else:
                         img_rgb.paste(img_to_save)
                else:
                    img_rgb = img_to_save.convert('RGB')
                img_rgb.save(output_jpeg_path, 'JPEG', quality=quality_jpeg, **save_params)
                messages.append(f"Tạo: {new_base_filename}.jpg")
                new_size_jpg = get_file_size(output_jpeg_path)

        if create_webp:
            output_webp_path = os.path.join(output_dir, f"{new_base_filename}.webp")
            if abs_input_path == os.path.abspath(output_webp_path):
                messages.append(f"Bỏ qua .webp (ghi đè file gốc)")
            else:
                save_params_webp = {'quality': quality_webp, 'method': 6}
                if keep_exif and exif_data:
                    save_params_webp['exif'] = exif_data
                img_to_save.save(output_webp_path, 'WEBP', **save_params_webp)
                messages.append(f"Tạo: {new_base_filename}.webp")
                new_size_webp = get_file_size(output_webp_path)

        if not messages:
            return True, f"Bỏ qua (không chọn file xuất): {base_filename}", original_size, 0
        return True, f"Xử lý '{base_filename}': " + ", ".join(messages), original_size, new_size_jpg + new_size_webp
    except Exception as e:
        return False, f"Lỗi xử lý {input_path}: {e}", original_size, 0

def copy_file(input_path, output_dir):
    """
    Sao chép file.
    Trả về: (success, message, original_size, copied_size)
    """
    original_size = get_file_size(input_path)
    copied_size = 0
    try:
        dest_path = os.path.join(output_dir, os.path.basename(input_path))
        if os.path.abspath(input_path) == os.path.abspath(dest_path):
            return True, f"Bỏ qua (nguồn/đích trùng): {os.path.basename(input_path)}", original_size, 0
        os.makedirs(output_dir, exist_ok=True) 
        shutil.copy2(input_path, output_dir)
        copied_size = original_size
        return True, f"Sao chép: {os.path.basename(input_path)}", original_size, copied_size
    except shutil.SameFileError:
        return True, f"Bỏ qua (SameFileError): {os.path.basename(input_path)}", original_size, 0
    except Exception as e:
        return False, f"Lỗi sao chép {input_path}: {e}", original_size, 0

def scan_files(input_dir, allowed_extensions):
    """Quét file, trả về danh sách đường dẫn tương đối."""
    image_files = []
    other_files = [] 
    if not allowed_extensions: allowed_extensions = [] 
    try:
        for root, _, files in os.walk(input_dir):
            for file in files:
                file_ext = os.path.splitext(file)[1].lower()
                full_path = os.path.join(root, file)
                relative_path = os.path.relpath(full_path, input_dir)
                if file_ext in allowed_extensions:
                    image_files.append(relative_path)
                else:
                    other_files.append(relative_path) 
    except Exception as e:
        messagebox.showerror("Lỗi Quét Thư Mục", f"Lỗi khi quét thư mục: {e}\nKiểm tra lại đường dẫn thư mục nguồn.")
        return None, None
    return image_files, other_files

# -----------------------------------------------------------------
# PHẦN 1.5: LƯU/TẢI CẤU HÌNH
# -----------------------------------------------------------------
SETTINGS_FILE = 'ImageOptimizationTool_settings.json'

# Lớp Application (ở Phần 2) sẽ định nghĩa 'self.settings_vars'
def save_settings(app_vars):
    """Lưu các giá trị hiện tại từ biến Tkinter vào file JSON."""
    try:
        settings_to_save = {key: var.get() for key, var in app_vars.items()}
        with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
            json.dump(settings_to_save, f, indent=4)
        messagebox.showinfo('Thông báo', 'Đã lưu cấu hình thành công!')
    except Exception as e:
        messagebox.showerror('Lỗi', f'Không thể lưu cấu hình:\n{e}')

def load_settings(app_vars, app):
    """Tải cấu hình từ file JSON và cập nhật biến Tkinter."""
    try:
        if not os.path.exists(SETTINGS_FILE):
            messagebox.showinfo('Thông báo', 'Không tìm thấy file cấu hình (lần đầu chạy?).')
            return
        with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
            settings = json.load(f)
        for key, value in settings.items():
            if key in app_vars:
                app_vars[key].set(value)
        
        # Kích hoạt sự kiện (callback) để cập nhật giao diện
        app.toggle_output_dir_visibility()
        app.toggle_watermark_visibility()
        messagebox.showinfo('Thông báo', 'Đã tải cấu hình thành công!')
    except Exception as e:
        messagebox.showerror('Lỗi', f'Không thể tải cấu hình:\n{e}')

# -----------------------------------------------------------------
# PHẦN 2 & 3: LỚP ỨNG DỤNG
# -----------------------------------------------------------------
class Application(tk.Frame):
    def __init__(self, master=None):
        super().__init__(master)
        self.master = master
        self.master.title("ImageOptimizationTool v1.0.0")
        self.master.geometry("650x700")
        self.pack(fill="both", expand=True, padx=10, pady=10)

        # Biến lưu trữ trạng thái
        self.tasks_to_run = []
        self.processing_thread = None
        self.result_queue = queue.Queue()

        self.create_settings_vars()
        self.create_widgets()
        
        # Hiển thị thông báo khởi động sau khi UI tải xong
        self.master.after(100, lambda: show_startup_info(self.master))
        
        # Tải cấu hình tự động nếu có
        if os.path.exists(SETTINGS_FILE):
            self.load_settings()

    def create_settings_vars(self):
        """Khởi tạo tất cả các biến trạng thái của Tkinter."""
        self.settings_vars = {
            '-INPUT_DIR-': tk.StringVar(),
            '-SAVE_IN_PLACE-': tk.BooleanVar(value=False),
            '-OUTPUT_DIR-': tk.StringVar(),
            '-IN_JPG-': tk.BooleanVar(value=True),
            '-IN_PNG-': tk.BooleanVar(value=True),
            '-IN_GIF-': tk.BooleanVar(value=True),
            '-IN_BMP-': tk.BooleanVar(value=False),
            '-IN_TIFF-': tk.BooleanVar(value=False),
            '-OUT_JPG-': tk.BooleanVar(value=True),
            '-OUT_WEBP-': tk.BooleanVar(value=True),
            '-PREFIX-': tk.StringVar(value=''),
            '-SUFFIX-': tk.StringVar(value='_optimized'),
            '-MAX_WIDTH-': tk.IntVar(value=1024),
            '-QUALITY_JPEG-': tk.IntVar(value=85),
            '-QUALITY_WEBP-': tk.IntVar(value=80),
            '-CREATE_SUBDIRS-': tk.BooleanVar(value=True),
            '-COPY_OTHERS-': tk.BooleanVar(value=False),
            '-COPY_UNCHECKED_IMAGES-': tk.BooleanVar(value=True),
            '-KEEP_EXIF-': tk.BooleanVar(value=True),
            '-USE_WATERMARK-': tk.BooleanVar(value=False),
            '-WATERMARK_PATH-': tk.StringVar(),
            '-WATERMARK_POS-': tk.StringVar(value='Dưới-Phải'),
            '-WATERMARK_SCALE-': tk.DoubleVar(value=0.15),
            '-WATERMARK_OPACITY-': tk.DoubleVar(value=0.7),
            '-NUM_THREADS-': tk.IntVar(value=4)
        }

    def create_widgets(self):
        """Tạo toàn bộ giao diện người dùng."""
        # --- Tạo Notebook (Tabs) ---
        notebook = ttk.Notebook(self)
        
        tab1 = ttk.Frame(notebook, padding=10)
        tab2 = ttk.Frame(notebook, padding=10)
        tab3 = ttk.Frame(notebook, padding=10)
        
        notebook.add(tab1, text='  Cài đặt chính  ')
        notebook.add(tab2, text=' Nâng cao & Tính năng ')
        notebook.add(tab3, text='    Cấu hình    ')
        notebook.pack(fill="both", expand=True)

        # --- Tab 1: Cài đặt chính ---
        self.create_tab1_widgets(tab1)
        
        # --- Tab 2: Nâng cao ---
        self.create_tab2_widgets(tab2)
        
        # --- Tab 3: Cấu hình ---
        self.create_tab3_widgets(tab3)
        
        # --- Khu vực Nút bấm, Trạng thái, Log ---
        self.create_control_widgets()

    def create_tab1_widgets(self, tab):
        # 1. Thư mục nguồn
        ttk.Label(tab, text="1. Chọn Thư mục Nguồn:").pack(anchor="w")
        frame_input = ttk.Frame(tab)
        entry_input = ttk.Entry(frame_input, textvariable=self.settings_vars['-INPUT_DIR-'], width=60)
        entry_input.pack(side="left", fill="x", expand=True, ipady=2)
        btn_input = ttk.Button(frame_input, text="Browse", command=lambda: self.browse_directory('-INPUT_DIR-'))
        btn_input.pack(side="left", padx=(5,0))
        frame_input.pack(fill="x", pady=(2, 5))

        # 2. Tùy chọn Lưu
        cb_inplace = ttk.Checkbutton(tab, text="Lưu file vào thư mục nguồn (in-place)",
                                     variable=self.settings_vars['-SAVE_IN_PLACE-'],
                                     command=self.toggle_output_dir_visibility)
        cb_inplace.pack(anchor="w")
        
        # 3. Thư mục đích
        self.lbl_output_dir = ttk.Label(tab, text="2. Chọn Thư mục Đích:")
        self.lbl_output_dir.pack(anchor="w", pady=(5,0))
        self.frame_output = ttk.Frame(tab)
        self.entry_output = ttk.Entry(self.frame_output, textvariable=self.settings_vars['-OUTPUT_DIR-'], width=60)
        self.entry_output.pack(side="left", fill="x", expand=True, ipady=2)
        self.btn_output = ttk.Button(self.frame_output, text="Browse", command=lambda: self.browse_directory('-OUTPUT_DIR-'))
        self.btn_output.pack(side="left", padx=(5,0))
        self.frame_output.pack(fill="x", pady=(2, 5))

        ttk.Separator(tab, orient='horizontal').pack(fill='x', pady=10)

        # 4. Lọc file & Cài đặt
        frame_settings = ttk.Frame(tab)
        frame_settings.pack(fill="x")
        
        # Cột bên trái (Lọc file)
        lf_filter = ttk.LabelFrame(frame_settings, text="3. Lọc file ảnh đầu vào", padding=10)
        ttk.Checkbutton(lf_filter, text="JPG/JPEG", variable=self.settings_vars['-IN_JPG-']).pack(anchor="w")
        ttk.Checkbutton(lf_filter, text="PNG", variable=self.settings_vars['-IN_PNG-']).pack(anchor="w")
        ttk.Checkbutton(lf_filter, text="GIF", variable=self.settings_vars['-IN_GIF-']).pack(anchor="w")
        ttk.Checkbutton(lf_filter, text="BMP", variable=self.settings_vars['-IN_BMP-']).pack(anchor="w")
        ttk.Checkbutton(lf_filter, text="TIFF", variable=self.settings_vars['-IN_TIFF-']).pack(anchor="w")
        lf_filter.pack(side="left", fill="y", anchor="n", padx=(0, 10))

        # Cột bên phải (Cài đặt)
        frame_right = ttk.Frame(frame_settings)
        lf_output_type = ttk.LabelFrame(frame_right, text="Loại file xuất", padding=10)
        ttk.Checkbutton(lf_output_type, text="Tạo JPEG", variable=self.settings_vars['-OUT_JPG-']).pack(anchor="w")
        ttk.Checkbutton(lf_output_type, text="Tạo WebP (khuyến khích)", variable=self.settings_vars['-OUT_WEBP-']).pack(anchor="w")
        lf_output_type.pack(fill="x", pady=(0, 5))

        lf_processing = ttk.LabelFrame(frame_right, text="Cài đặt nén & Tên file", padding=10)
        self.create_form_entry(lf_processing, "Tiền tố (Prefix):", self.settings_vars['-PREFIX-'])
        self.create_form_entry(lf_processing, "Hậu tố (Suffix):", self.settings_vars['-SUFFIX-'])
        self.create_form_entry(lf_processing, "Chiều rộng tối đa (px):", self.settings_vars['-MAX_WIDTH-'])
        self.create_form_entry(lf_processing, "Chất lượng JPEG (0-100):", self.settings_vars['-QUALITY_JPEG-'])
        self.create_form_entry(lf_processing, "Chất lượng WebP (0-100):", self.settings_vars['-QUALITY_WEBP-'])
        lf_processing.pack(fill="x")
        
        frame_right.pack(side="left", fill="x", expand=True)

    def create_tab2_widgets(self, tab):
        # 1. Tùy chọn Xử lý
        lf_options = ttk.LabelFrame(tab, text="Tùy chọn Xử lý", padding=10)
        ttk.Checkbutton(lf_options, text="Giữ lại dữ liệu EXIF (thông tin ảnh)", variable=self.settings_vars['-KEEP_EXIF-']).pack(anchor="w")
        ttk.Checkbutton(lf_options, text="Thêm Watermark (Đóng dấu ảnh)", variable=self.settings_vars['-USE_WATERMARK-'],
                        command=self.toggle_watermark_visibility).pack(anchor="w")
        lf_options.pack(fill="x", pady=(0, 5))

        # 2. Cài đặt Watermark (Frame ẩn/hiện)
        self.lf_watermark = ttk.LabelFrame(tab, text="Cài đặt Watermark", padding=10)
        # (Nội dung được thêm bởi toggle_watermark_visibility)
        
        # 3. Tùy chọn Sao chép
        lf_copy = ttk.LabelFrame(tab, text="Tùy chọn Sao chép & Cấu trúc", padding=10)
        ttk.Checkbutton(lf_copy, text="Tự động tạo cấu trúc thư mục con", variable=self.settings_vars['-CREATE_SUBDIRS-']).pack(anchor="w")
        ttk.Checkbutton(lf_copy, text="Sao chép các file không phải ảnh (video, txt, v.v.)", variable=self.settings_vars['-COPY_OTHERS-']).pack(anchor="w")
        ttk.Checkbutton(lf_copy, text="Sao chép ảnh (đã lọc) nhưng không xử lý (khi bỏ chọn)", variable=self.settings_vars['-COPY_UNCHECKED_IMAGES-']).pack(anchor="w")
        lf_copy.pack(fill="x", pady=10)
        
        # 4. Hiệu suất
        lf_perf = ttk.LabelFrame(tab, text="Hiệu suất", padding=10)
        ttk.Label(lf_perf, text="Số luồng xử lý (threads):").pack(anchor="w")
        ttk.Scale(lf_perf, from_=1, to=16, orient='horizontal', variable=self.settings_vars['-NUM_THREADS-'],
                  command=lambda v: self.settings_vars['-NUM_THREADS-'].set(int(float(v)))).pack(fill="x")
        lf_perf.pack(fill="x", pady=5)
        
        # Gọi lần đầu để thiết lập trạng thái
        self.toggle_watermark_visibility()

    def create_tab3_widgets(self, tab):
        ttk.Label(tab, text="Lưu hoặc tải lại toàn bộ cài đặt của bạn.").pack(pady=5)
        ttk.Button(tab, text="Lưu cấu hình hiện tại", command=self.save_settings).pack(fill="x", pady=5)
        ttk.Button(tab, text="Tải cấu hình đã lưu", command=self.load_settings).pack(fill="x", pady=5)
        ttk.Label(tab, text=f'File cấu hình: {SETTINGS_FILE}', font=("Arial", 8)).pack(pady=10)

    def create_control_widgets(self):
        ttk.Separator(self, orient='horizontal').pack(fill='x', pady=(10, 5))
        
        frame_buttons = ttk.Frame(self)
        self.btn_scan = ttk.Button(frame_buttons, text="1. Bắt đầu quét ảnh", command=self.scan)
        self.btn_scan.pack(side="left", padx=5)
        self.btn_run = ttk.Button(frame_buttons, text="2. THỰC HIỆN XỬ LÝ", command=self.run, state="disabled")
        self.btn_run.pack(side="left", padx=5)
        ttk.Button(frame_buttons, text="Thoát", command=self.master.destroy).pack(side="right", padx=5)
        frame_buttons.pack(fill="x")

        self.lbl_status = ttk.Label(self, text="Trạng thái: Sẵn sàng quét...")
        self.lbl_status.pack(anchor="w", pady=5)
        
        self.progress_bar = ttk.Progressbar(self, orient='horizontal', length=100, mode='determinate')
        self.progress_bar.pack(fill='x', pady=5)
        
        self.log_widget = scrolledtext.ScrolledText(self, height=10, state="disabled", font=("Arial", 9))
        self.log_widget.pack(fill="both", expand=True, pady=(5,0))
        self.log_write("Chào mừng đến với ImageOptimizationTool!\nLog xử lý sẽ xuất hiện ở đây...\n")

    # --- Callbacks và Hàm Hỗ trợ ---

    def create_form_entry(self, parent, label_text, variable, width=15):
        """Hàm tiện ích tạo cặp Label-Entry."""
        frame = ttk.Frame(parent)
        lbl = ttk.Label(frame, text=label_text, width=22, anchor="w")
        lbl.pack(side="left")
        entry = ttk.Entry(frame, textvariable=variable, width=width)
        entry.pack(side="left", fill="x", expand=True)
        frame.pack(fill="x", pady=2)

    def browse_directory(self, var_key):
        """Mở dialog chọn thư mục."""
        dir_name = filedialog.askdirectory()
        if dir_name:
            self.settings_vars[var_key].set(dir_name)
    
    def browse_file(self, var_key):
        """Mở dialog chọn file (cho watermark)."""
        file_name = filedialog.askopenfilename(filetypes=[("PNG files", "*.png"), ("All files", "*.*")])
        if file_name:
            self.settings_vars[var_key].set(file_name)

    def toggle_output_dir_visibility(self):
        """Ẩn/hiện mục chọn thư mục đích."""
        if self.settings_vars['-SAVE_IN_PLACE-'].get():
            self.lbl_output_dir.pack_forget()
            self.frame_output.pack_forget()
        else:
            self.lbl_output_dir.pack(anchor="w", pady=(5,0))
            self.frame_output.pack(fill="x", pady=(2, 5))

    def toggle_watermark_visibility(self):
        """Ẩn/hiện cài đặt watermark."""
        if self.settings_vars['-USE_WATERMARK-'].get():
            # Xóa widget cũ nếu có
            for widget in self.lf_watermark.winfo_children():
                widget.destroy()
            
            # Tạo lại widget
            self.create_form_entry(self.lf_watermark, "Tỷ lệ (so với ảnh):", self.settings_vars['-WATERMARK_SCALE-'], 5)
            self.create_form_entry(self.lf_watermark, "Độ mờ (0.0-1.0):", self.settings_vars['-WATERMARK_OPACITY-'], 5)
            
            frame_pos = ttk.Frame(self.lf_watermark)
            ttk.Label(frame_pos, text="Vị trí:", width=22, anchor="w").pack(side="left")
            ttk.Combobox(frame_pos, textvariable=self.settings_vars['-WATERMARK_POS-'], width=18,
                         values=['Dưới-Phải', 'Dưới-Trái', 'Trên-Phải', 'Trên-Trái', 'Giữa-Trung tâm']).pack(side="left")
            frame_pos.pack(fill="x", pady=2)

            frame_path = ttk.Frame(self.lf_watermark)
            ttk.Label(frame_path, text="File Watermark:", width=22, anchor="w").pack(side="left")
            entry_wm_path = ttk.Entry(frame_path, textvariable=self.settings_vars['-WATERMARK_PATH-'], width=20)
            entry_wm_path.pack(side="left", fill="x", expand=True)
            btn_wm_path = ttk.Button(frame_path, text="...", width=3, command=lambda: self.browse_file('-WATERMARK_PATH-'))
            btn_wm_path.pack(side="left", padx=(5,0))
            frame_path.pack(fill="x", pady=(5,2))

            self.lf_watermark.pack(fill="x", pady=5)
        else:
            self.lf_watermark.pack_forget()

    def log_write(self, message):
        """Ghi log vào Text widget một cách an toàn."""
        self.log_widget.config(state="normal")
        self.log_widget.insert("end", message + "\n")
        self.log_widget.config(state="disabled")
        self.log_widget.see("end") # Tự cuộn
        
    def save_settings(self):
        save_settings(self.settings_vars)
        
    def load_settings(self):
        load_settings(self.settings_vars, self)

    # --- CHỨC NĂNG CHÍNH (QUÉT VÀ CHẠY) ---

    def scan(self):
        self.log_widget.config(state="normal")
        self.log_widget.delete('1.0', "end")
        self.log_write("Đang quét thư mục...")
        self.log_widget.config(state="disabled")
        self.lbl_status.config(text="Đang quét thư mục... Vui lòng chờ...")
        self.update_idletasks() # Cập nhật GUI ngay

        # 1. Thu thập cài đặt
        try:
            # Lấy giá trị thô
            raw_settings = {key: var.get() for key, var in self.settings_vars.items()}
            
            # --- SỬA LỖI ---
            # Ánh xạ (map) sang các key mà hàm process_image() mong đợi
            # thay vì dùng trực tiếp raw_settings
            settings = {
                'max_width': int(raw_settings['-MAX_WIDTH-']),
                'quality_jpeg': int(raw_settings['-QUALITY_JPEG-']),
                'quality_webp': int(raw_settings['-QUALITY_WEBP-']),
                'create_jpeg': bool(raw_settings['-OUT_JPG-']),
                'create_webp': bool(raw_settings['-OUT_WEBP-']),
                'prefix': str(raw_settings['-PREFIX-']),
                'suffix': str(raw_settings['-SUFFIX-']),
                'keep_exif': bool(raw_settings['-KEEP_EXIF-']),
                'use_watermark': bool(raw_settings['-USE_WATERMARK-']),
                'watermark_path': str(raw_settings['-WATERMARK_PATH-']),
                'watermark_pos': str(raw_settings['-WATERMARK_POS-']),
                'watermark_scale': float(raw_settings['-WATERMARK_SCALE-']),
                'watermark_opacity': float(raw_settings['-WATERMARK_OPACITY-'])
            }
            # --- KẾT THÚC SỬA LỖI ---

        except (tk.TclError, ValueError): # Bắt cả lỗi Tcl (nếu rỗng) và ValueError (nếu sai)
            messagebox.showerror("Lỗi Cài đặt", "Cài đặt (rộng, chất lượng, watermark) phải là số hợp lệ!")
            self.lbl_status.config(text="Lỗi: Cài đặt không phải là số.")
            return

        input_dir = raw_settings['-INPUT_DIR-'] # Dùng raw_settings ở đây
        is_in_place = raw_settings['-SAVE_IN_PLACE-']
        output_dir = input_dir if is_in_place else raw_settings['-OUTPUT_DIR-']
        
        # 2. Kiểm tra
        if not input_dir or not os.path.isdir(input_dir):
            messagebox.showerror('Lỗi', 'Vui lòng chọn thư mục Nguồn hợp lệ!')
            self.lbl_status.config(text='Lỗi: Thư mục nguồn không hợp lệ.')
            return
        if not is_in_place and (not output_dir or not os.path.isdir(output_dir)):
            messagebox.showerror('Lỗi', 'Vui lòng chọn thư mục Đích hợp lệ (hoặc chọn "Lưu tại chỗ")!')
            self.lbl_status.config(text='Lỗi: Thư mục đích không hợp lệ.')
            return
        
        allowed_extensions = []
        # --- SỬA LỖI ---
        # Đọc từ raw_settings (chứa key '-IN_JPG-') thay vì settings (chứa key 'max_width')
        if raw_settings['-IN_JPG-']: allowed_extensions.extend(['.jpg', '.jpeg'])
        if raw_settings['-IN_PNG-']: allowed_extensions.append('.png')
        if raw_settings['-IN_GIF-']: allowed_extensions.append('.gif')
        if raw_settings['-IN_BMP-']: allowed_extensions.append('.bmp')
        if raw_settings['-IN_TIFF-']: allowed_extensions.append('.tiff')
        # --- KẾT THÚC SỬA LỖI ---
        
        if not settings['create_jpeg'] and not settings['create_webp'] and allowed_extensions:
            messagebox.showerror('Lỗi', 'Bạn đã chọn lọc file ảnh, nhưng không chọn loại file đầu ra (Tạo JPEG hoặc Tạo WebP)!')
            return

        # 3. Quét file
        image_files, other_files = scan_files(input_dir, allowed_extensions)
        if image_files is None:
            self.lbl_status.config(text='Lỗi quét file. Vui lòng thử lại.')
            return

        self.lbl_status.config(text=f'Đã quét xong. Tìm thấy {len(image_files)} ảnh và {len(other_files)} file khác.')
        if not image_files and not other_files:
            messagebox.showinfo("Thông báo", "Không tìm thấy file nào (cả ảnh và file khác) trong thư mục nguồn.")
            return
        
        # 4. Cửa sổ xác nhận
        confirmed_images = self.show_confirmation_window(image_files, other_files)
        if confirmed_images is None: # Người dùng hủy
            self.lbl_status.config(text='Đã hủy bỏ quét.')
            return

        # 5. Chuẩn bị Tác vụ
        self.tasks_to_run.clear()
        create_subdirs = raw_settings['-CREATE_SUBDIRS-'] # Dùng raw_settings
        copy_unchecked = raw_settings['-COPY_UNCHECKED_IMAGES-'] # Dùng raw_settings
        copy_other_files = raw_settings['-COPY_OTHERS-'] # Dùng raw_settings
        
        for rel_path in image_files:
            full_input_path = os.path.join(input_dir, rel_path)
            full_output_dir = os.path.join(output_dir, os.path.dirname(rel_path)) if create_subdirs else output_dir
            if rel_path in confirmed_images:
                self.tasks_to_run.append(('process', process_image, (full_input_path, full_output_dir, settings)))
            elif copy_unchecked:
                self.tasks_to_run.append(('copy', copy_file, (full_input_path, full_output_dir)))
            else:
                self.tasks_to_run.append(('skip', None, (rel_path,)))
        
        if copy_other_files:
            for rel_path in other_files:
                full_input_path = os.path.join(input_dir, rel_path)
                full_output_dir = os.path.join(output_dir, os.path.dirname(rel_path)) if create_subdirs else output_dir
                self.tasks_to_run.append(('copy', copy_file, (full_input_path, full_output_dir)))
        
        if not self.tasks_to_run:
            self.lbl_status.config(text='Không có tác vụ nào được chọn.')
            messagebox.showinfo("Thông báo", "Không có tác vụ nào được chọn (không chọn ảnh, không sao chép file khác).")
            return

        self.lbl_status.config(text=f'Sẵn sàng thực hiện {len(self.tasks_to_run)} tác vụ. Nhấn "THỰC HIỆN".')
        self.btn_run.config(state="normal")
        self.btn_scan.config(state="disabled")

    def show_confirmation_window(self, image_files, other_files):
        """Hiển thị cửa sổ Toplevel để xác nhận file."""
        if not image_files:
            messagebox.showinfo("Thông báo", f'Không tìm thấy file ảnh nào khớp bộ lọc.\nTìm thấy {len(other_files)} file khác.')
            return {} # Trả về dict rỗng

        dialog = tk.Toplevel(self.master)
        dialog.title("Xác nhận danh sách file ảnh")
        dialog.geometry("600x400")
        dialog.transient(self.master)
        dialog.grab_set()

        ttk.Label(dialog, text=f'Tìm thấy {len(image_files)} file ảnh. Bỏ chọn những file KHÔNG muốn xử lý:', padding=10).pack(anchor="w")
        
        # --- Tạo khu vực cuộn ---
        canvas_frame = ttk.Frame(dialog)
        canvas = tk.Canvas(canvas_frame, width=580)
        scrollbar = ttk.Scrollbar(canvas_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas, padding=10)
        
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        canvas_frame.pack(fill="both", expand=True, padx=10)
        # --- Kết thúc khu vực cuộn ---

        vars_dict = {}
        for rel_path in image_files:
            var = tk.BooleanVar(value=True)
            vars_dict[rel_path] = var
            ttk.Checkbutton(scrollable_frame, text=rel_path, variable=var).pack(anchor="w")

        result = [None] # Dùng list để truyền tham chiếu
        
        def on_confirm():
            result[0] = {rel_path for rel_path, var in vars_dict.items() if var.get()}
            dialog.destroy()
            
        def on_cancel():
            result[0] = None
            dialog.destroy()

        btn_frame = ttk.Frame(dialog, padding=10)
        ttk.Button(btn_frame, text="Xác nhận danh sách", command=on_confirm).pack(side="left", padx=10)
        ttk.Button(btn_frame, text="Hủy bỏ", command=on_cancel).pack(side="right", padx=10)
        btn_frame.pack(fill="x")
        
        dialog.protocol("WM_DELETE_WINDOW", on_cancel)
        self.master.wait_window(dialog) # Chờ cho đến khi dialog đóng
        return result[0]

    def run(self):
        if not self.tasks_to_run:
            messagebox.showerror('Lỗi', 'Không có tác vụ nào để chạy. Vui lòng "Quét" lại.')
            return

        # Vô hiệu hóa nút
        self.btn_scan.config(state="disabled")
        self.btn_run.config(state="disabled")

        num_threads = self.settings_vars['-NUM_THREADS-'].get()
        total_tasks = len(self.tasks_to_run)
        
        self.log_write(f"Bắt đầu thực hiện {total_tasks} tác vụ với {num_threads} luồng...")

        # Tải watermark một lần (trong luồng chính)
        if self.settings_vars['-USE_WATERMARK-'].get():
            settings = {key: var.get() for key, var in self.settings_vars.items()}
            success, msg = load_watermark(settings)
            if not success:
                self.log_write(f"Cảnh báo: {msg}. Sẽ tiếp tục mà không có watermark.")
            else:
                self.log_write(msg)

        self.progress_bar["value"] = 0
        self.progress_bar["maximum"] = total_tasks

        # Tạo và khởi chạy luồng xử lý
        self.processing_thread = threading.Thread(
            target=self.run_tasks_in_thread, 
            args=(self.tasks_to_run.copy(), num_threads),
            daemon=True
        )
        self.processing_thread.start()

        # Bắt đầu kiểm tra queue kết quả
        self.master.after(100, self.check_result_queue)

    def run_tasks_in_thread(self, tasks, num_threads):
        """Hàm này chạy trong một luồng riêng (worker thread)."""
        stats = {'processed_count': 0, 'total_original_size': 0, 'total_new_size': 0}

        try:
            with ThreadPoolExecutor(max_workers=num_threads) as executor:
                futures = []
                for task_type, func, args in tasks:
                    if task_type == 'process' or task_type == 'copy':
                        futures.append(executor.submit(func, *args))
                    elif task_type == 'skip':
                        rel_path = args[0]
                        futures.append(executor.submit(
                            lambda p=rel_path: (True, f"Bỏ qua (bỏ chọn): {os.path.basename(p)}", 0, 0)
                        ))

                for future in as_completed(futures):
                    try:
                        success, message, original_size, new_size = future.result()
                        stats['processed_count'] += 1
                        stats['total_original_size'] += original_size
                        stats['total_new_size'] += new_size
                        
                        # Đưa kết quả vào queue cho luồng GUI
                        self.result_queue.put(('update', (stats['processed_count'], message)))
                    except Exception as e:
                        self.result_queue.put(('update', (stats['processed_count'], f"LỖI NGHIÊM TRỌNG: {e}")))
        except Exception as e:
            self.result_queue.put(('error', str(e)))
        
        # Khi hoàn tất, đưa thống kê cuối cùng vào queue
        self.result_queue.put(('complete', stats))

    def check_result_queue(self):
        """Hàm này chạy trong luồng GUI chính, kiểm tra queue."""
        try:
            while not self.result_queue.empty():
                msg_type, data = self.result_queue.get_nowait()
                
                if msg_type == 'update':
                    count, message = data
                    self.progress_bar["value"] = count
                    self.log_write(f"[{count}/{self.progress_bar['maximum']}] - {message}")
                    self.lbl_status.config(text=f'[{count}/{self.progress_bar["maximum"]}] - Đang xử lý...')

                elif msg_type == 'complete':
                    self.on_processing_complete(data)
                    return # Dừng kiểm tra
                
                elif msg_type == 'error':
                    messagebox.showerror("Lỗi Luồng", f"Một lỗi nghiêm trọng đã xảy ra trong luồng xử lý:\n{data}")
                    self.on_processing_complete({}) # Hoàn tất với lỗi
                    return # Dừng kiểm tra

        except queue.Empty:
            pass # Không có gì trong queue, tiếp tục

        # Lên lịch kiểm tra tiếp
        self.master.after(100, self.check_result_queue)

    def on_processing_complete(self, stats):
        """Xử lý khi tất cả các luồng hoàn tất."""
        self.log_write("----- HOÀN THÀNH (Tất cả tác vụ) -----")
        
        saved_size = stats.get('total_original_size', 0) - stats.get('total_new_size', 0)
        saved_mb = saved_size / (1024 * 1024)
        original_mb = stats.get('total_original_size', 0) / (1024 * 1024)
        
        summary_message = f"Đã xử lý {stats.get('processed_count', 0)} tác vụ.\n"
        summary_message += f"Dung lượng gốc: {original_mb:.2f} MB\n"
        if saved_size > 0:
            summary_message += f"Đã tiết kiệm: {saved_mb:.2f} MB"
            if stats.get('total_original_size', 0) > 0:
                percent_saved = (saved_size / stats['total_original_size']) * 100
                summary_message += f" (Giảm {percent_saved:.1f}%)"
        else:
             summary_message += f"Không tiết kiệm được dung lượng."
        
        self.log_write(summary_message)
        messagebox.showinfo('Hoàn thành!', summary_message)
        
        # Kích hoạt lại các nút
        self.btn_scan.config(state="normal")
        self.btn_run.config(state="disabled") # Yêu cầu quét lại
        self.lbl_status.config(text=f'Hoàn thành! Đã xử lý {stats.get("processed_count", 0)} tác vụ.')
        
        self.tasks_to_run.clear()
        self.progress_bar["value"] = 0


# -----------------------------------------------------------------
# PHẦN 4: KHỞI CHẠY ỨNG DỤNG
# -----------------------------------------------------------------
if __name__ == '__main__':
    root = tk.Tk()
    app = Application(master=root)
    app.mainloop()
