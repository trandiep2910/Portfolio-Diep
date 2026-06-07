import requests
import os
import re
import sys
from pypdf import PdfWriter, PdfReader

FILE_ID = "1fcL_q-x61gVJYHk7bVVEu7gtI18b-0Vh"
EXISTING_PDF = "Portfolio_TranTuanDiep_TatCaBai.pdf"
DOWNLOAD_DIR = "pdf_downloads"

def get_gdrive_filename(file_id):
    """Lấy tên file từ trang Google Drive."""
    try:
        url = f"https://drive.google.com/file/d/{file_id}/view"
        r = requests.get(url, timeout=15)
        # Tìm tên file trong thẻ <title>
        match = re.search(r'<title>([^<]+)</title>', r.text)
        if match:
            title = match.group(1).strip()
            # Google Drive title thường là "filename - Google Drive"
            title = re.sub(r'\s*-\s*Google Drive\s*$', '', title).strip()
            if title and title != "Google Drive":
                return title
    except Exception as e:
        print(f"  Không lấy được tên file: {e}")
    return None

def download_gdrive(file_id, dest_path, label):
    session = requests.Session()
    url = f"https://drive.google.com/uc?export=download&id={file_id}"
    print(f"  Dang tai: {label} ...", end="", flush=True)
    
    response = session.get(url, stream=True)
    
    # Kiểm tra nếu có trang xác nhận
    content_type = response.headers.get("Content-Type", "")
    if "text/html" in content_type:
        confirm_token = None
        for key, value in response.cookies.items():
            if key.startswith("download_warning"):
                confirm_token = value
                break
        if not confirm_token:
            match = re.search(r'confirm=([0-9A-Za-z_\-]+)', response.text)
            if match:
                confirm_token = match.group(1)
        if confirm_token:
            url = f"https://drive.google.com/uc?export=download&id={file_id}&confirm={confirm_token}"
            response = session.get(url, stream=True)
    
    if response.status_code != 200:
        print(f" LOI HTTP {response.status_code}")
        return False
    
    # Lấy tên file từ header Content-Disposition
    filename_from_header = None
    cd = response.headers.get("Content-Disposition", "")
    if cd:
        m = re.search(r'filename\*?=["\']?(?:UTF-8\'\')?([^"\';\r\n]+)', cd)
        if m:
            filename_from_header = m.group(1).strip().strip('"')
    
    with open(dest_path, "wb") as f:
        total = 0
        for chunk in response.iter_content(chunk_size=32768):
            if chunk:
                f.write(chunk)
                total += len(chunk)
    
    size_kb = total / 1024
    print(f" OK ({size_kb:.0f} KB)")
    return filename_from_header

def main():
    print("=" * 60)
    print("  GOP PDF - Them file moi vao truoc")
    print("=" * 60)
    
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    
    # Bước 1: Lấy tên file mới
    print("\nDang lay ten file tu Google Drive...")
    filename = get_gdrive_filename(FILE_ID)
    
    # Bước 2: Tải file mới
    temp_path = os.path.join(DOWNLOAD_DIR, "new_front_file.pdf")
    header_name = download_gdrive(FILE_ID, temp_path, "File moi")
    
    # Xác định tên file đầu ra
    if header_name and header_name.lower().endswith(".pdf"):
        output_name = header_name
    elif filename:
        # Đảm bảo có đuôi .pdf
        if not filename.lower().endswith(".pdf"):
            filename += ".pdf"
        output_name = filename
    else:
        output_name = f"Portfolio_GopFile_{FILE_ID[:8]}.pdf"
    
    print(f"\n  Ten file dau ra: {output_name}")
    
    # Kiểm tra file đã tải có hợp lệ không
    if not os.path.exists(temp_path) or os.path.getsize(temp_path) < 500:
        print("LOI: File tai ve qua nho hoac khong ton tai!")
        sys.exit(1)
    
    with open(temp_path, "rb") as f:
        header = f.read(5)
    if header != b"%PDF-":
        print(f"LOI: File tai ve khong phai PDF hop le (header: {header})")
        sys.exit(1)
    
    # Kiểm tra file cũ tồn tại
    if not os.path.exists(EXISTING_PDF):
        print(f"LOI: Khong tim thay file {EXISTING_PDF}")
        sys.exit(1)
    
    # Bước 3: Gộp PDF (file mới trước, file cũ sau)
    print(f"\nDang ghep PDF...")
    writer = PdfWriter()
    
    # Thêm file mới trước
    try:
        reader1 = PdfReader(temp_path)
        pages1 = len(reader1.pages)
        print(f"  + [File moi] ({pages1} trang)")
        for page in reader1.pages:
            writer.add_page(page)
    except Exception as e:
        print(f"  LOI doc file moi: {e}")
        sys.exit(1)
    
    # Thêm file cũ sau
    try:
        reader2 = PdfReader(EXISTING_PDF)
        pages2 = len(reader2.pages)
        print(f"  + [Portfolio 6 bai] ({pages2} trang)")
        for page in reader2.pages:
            writer.add_page(page)
    except Exception as e:
        print(f"  LOI doc file cu: {e}")
        sys.exit(1)
    
    total_pages = len(writer.pages)
    
    # Lưu file gộp
    with open(output_name, "wb") as f:
        writer.write(f)
    
    size_mb = os.path.getsize(output_name) / (1024 * 1024)
    
    print(f"\n{'=' * 60}")
    print(f"  HOAN TAT!")
    print(f"  File: {output_name}")
    print(f"  Tong so trang: {total_pages}")
    print(f"  Kich thuoc: {size_mb:.2f} MB")
    print(f"  Vi tri: {os.path.abspath(output_name)}")
    print(f"{'=' * 60}")

if __name__ == "__main__":
    main()
