import requests
import os
import sys
from pypdf import PdfWriter, PdfReader
import io

# ============================================================
# CẤU HÌNH: 6 file PDF từ Google Drive
# ============================================================
FILES = [
    {"name": "Bai1_May_tinh_Thiet_bi_ngoai_vi",       "id": "1XEalfXWp0TMgOXXd5vfa1UztPhP9kOmH"},
    {"name": "Bai2_Khai_thac_du_lieu_Thong_tin",       "id": "1dE0gJpSHB3EG78J8kmg1GYTjajQJtLa9"},
    {"name": "Bai3_Tong_quan_Tri_tue_Nhan_tao",        "id": "1A87-vdSkXIMDKw07FbZRRUE1DNy4xQch"},
    {"name": "Bai4_Giao_tiep_Hop_tac_Moi_truong_So",  "id": "1xlfRYNlIvYsx7tQmOTfsNoadzqTBFJES"},
    {"name": "Bai5_Sang_tao_Noi_dung_So",              "id": "1m7SYzxPN5AjCsjZnVwVQTKhaoQThpfQc"},
    {"name": "Bai6_An_toan_Liem_chinh_Hoc_thuat",     "id": "1KMs4By7gnId5IIrIKwHNSoZIYNZphChy"},
]

OUTPUT_FILE = "Portfolio_TranTuanDiep_TatCaBai.pdf"
DOWNLOAD_DIR = "pdf_downloads"

# ============================================================
# HÀM TẢI FILE TỪ GOOGLE DRIVE
# ============================================================
def download_gdrive(file_id, dest_path, label):
    session = requests.Session()
    
    # Thử URL trực tiếp trước
    url = f"https://drive.google.com/uc?export=download&id={file_id}"
    
    print(f"  ⬇  Đang tải: {label} ...", end="", flush=True)
    
    response = session.get(url, stream=True)
    
    # Kiểm tra nếu có trang xác nhận (file lớn)
    if "text/html" in response.headers.get("Content-Type", ""):
        # Lấy confirm token
        confirm_token = None
        for key, value in response.cookies.items():
            if key.startswith("download_warning"):
                confirm_token = value
                break
        
        # Thử tìm trong nội dung HTML
        if not confirm_token:
            content = response.text
            import re
            match = re.search(r'confirm=([0-9A-Za-z_\-]+)', content)
            if match:
                confirm_token = match.group(1)
        
        if confirm_token:
            url = f"https://drive.google.com/uc?export=download&id={file_id}&confirm={confirm_token}"
            response = session.get(url, stream=True)
        else:
            # Thử URL dạng khác
            url = f"https://drive.google.com/uc?id={file_id}&export=download"
            response = session.get(url, stream=True)
    
    if response.status_code != 200:
        print(f" ✗ Lỗi HTTP {response.status_code}")
        return False
    
    # Kiểm tra content-type có phải PDF
    content_type = response.headers.get("Content-Type", "")
    if "html" in content_type and response.status_code == 200:
        print(f" ⚠ File có thể cần đăng nhập Google")
        return False
    
    with open(dest_path, "wb") as f:
        total = 0
        for chunk in response.iter_content(chunk_size=32768):
            if chunk:
                f.write(chunk)
                total += len(chunk)
    
    size_kb = total / 1024
    print(f" ✓ ({size_kb:.0f} KB)")
    return True


# ============================================================
# MAIN
# ============================================================
def main():
    print("=" * 60)
    print("  GỘPC PDF - Portfolio Trần Tuấn Điệp")
    print("=" * 60)
    
    # Tạo thư mục tải về
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    
    pdf_paths = []
    failed = []
    
    # Tải từng file
    print("\n📥 Đang tải các file PDF...\n")
    for i, item in enumerate(FILES, 1):
        dest = os.path.join(DOWNLOAD_DIR, f"{i:02d}_{item['name']}.pdf")
        
        if os.path.exists(dest) and os.path.getsize(dest) > 1000:
            print(f"  ✓ File đã có: {os.path.basename(dest)}")
            pdf_paths.append(dest)
            continue
        
        ok = download_gdrive(item["id"], dest, f"Bài {i}")
        
        if ok and os.path.exists(dest) and os.path.getsize(dest) > 500:
            # Kiểm tra file thực sự là PDF
            with open(dest, "rb") as f:
                header = f.read(5)
            if header == b"%PDF-":
                pdf_paths.append(dest)
            else:
                print(f"    ⚠ File tải về không phải PDF hợp lệ (bỏ qua)")
                os.remove(dest)
                failed.append(i)
        else:
            failed.append(i)
    
    print(f"\n✅ Tải thành công: {len(pdf_paths)}/6 file")
    
    if failed:
        print(f"❌ Thất bại: Bài {', '.join(map(str, failed))}")
    
    if not pdf_paths:
        print("\n❌ Không có file nào để gộp. Kiểm tra quyền truy cập Google Drive.")
        sys.exit(1)
    
    # Gộp PDF
    print(f"\n📄 Đang gộp {len(pdf_paths)} file PDF...")
    writer = PdfWriter()
    
    for path in pdf_paths:
        try:
            reader = PdfReader(path)
            pages_count = len(reader.pages)
            label = os.path.basename(path)
            print(f"  + {label} ({pages_count} trang)")
            for page in reader.pages:
                writer.add_page(page)
        except Exception as e:
            print(f"  ⚠ Lỗi khi đọc {os.path.basename(path)}: {e}")
    
    total_pages = len(writer.pages)
    
    # Lưu file gộp
    with open(OUTPUT_FILE, "wb") as f:
        writer.write(f)
    
    size_mb = os.path.getsize(OUTPUT_FILE) / (1024 * 1024)
    
    print(f"\n{'=' * 60}")
    print(f"  ✅ HOÀN TẤT!")
    print(f"  📄 File: {OUTPUT_FILE}")
    print(f"  📑 Tổng số trang: {total_pages}")
    print(f"  💾 Kích thước: {size_mb:.2f} MB")
    print(f"  📂 Vị trí: {os.path.abspath(OUTPUT_FILE)}")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
