import gspread
from oauth2client.service_account import ServiceAccountCredentials
import json

def export_json_to_gsheets(json_data, sheet_url, credentials_path="credentials.json"):
    """
    Hàm này nhận dữ liệu JSON (danh sách các job) và đẩy thẳng lên một File Google Sheets.
    
    Yêu cầu:
    1. Cài đặt thư viện: `pip install gspread oauth2client`
    2. Tạo Google Service Account, tải file credentials.json về thư mục này.
    3. Mở Google Sheet của bạn, Share (Chia sẻ) cấp quyền Editor (Người chỉnh sửa) cho địa chỉ email của Service Account (có trong file credentials.json).
    """
    
    # Định nghĩa phạm vi truy cập (scope)
    scope = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive.file",
        "https://www.googleapis.com/auth/drive"
    ]

    # Đọc thông tin xác thực từ file credentials.json
    try:
        creds = ServiceAccountCredentials.from_json_keyfile_name(credentials_path, scope)
        client = gspread.authorize(creds)
    except Exception as e:
        print(f"Lỗi xác thực Google: {e}\nVui lòng kiểm tra lại file {credentials_path}.")
        return

    # Mở Google Sheet thông qua URL
    try:
        sheet = client.open_by_url(sheet_url).sheet1
    except Exception as e:
        print(f"Không thể mở Google Sheet: {e}\nHãy chắc chắn bạn đã Share quyền Edit cho email của Service Account.")
        return

    # Nếu Sheet chưa có tiêu đề, ta ghi dòng tiêu đề
    if not sheet.row_values(1):
        sheet.append_row(["Title", "Description", "Skills"])

    # Ghi dữ liệu vào file
    rows_to_insert = []
    for job in json_data:
        # Xử lý list skills thành string để ghi vào ô Excel
        skills_str = ", ".join(job.get("skills", []))
        
        row = [
            job.get("title", "N/A"),
            job.get("description", "N/A"),
            skills_str
        ]
        rows_to_insert.append(row)
        
    # Đẩy tất cả dữ liệu lên cùng lúc
    if rows_to_insert:
        sheet.append_rows(rows_to_insert)
        print(f"Success! Added {len(rows_to_insert)} rows to Google Sheets.")
    else:
        print("No data to insert.")

# ----------------------------
# Ví dụ cách gọi hàm
# ----------------------------
if __name__ == "__main__":
    # Giả sử đây là dữ liệu JSON bạn nhận được từ scraper
    sample_json = [
        {
            "title": "Data Analyst",
            "description": "Analyze data and build dashboard",
            "skills": ["SQL", "Python", "Tableau"]
        }
    ]
    
    # Điền URL file Google Sheet của bạn vào đây
    YOUR_SHEET_URL = "https://docs.google.com/spreadsheets/d/1MpBl4aFDui5dTyc3RAl_1u6XAi6XmC_0-4URPyLbAXU"
    
    export_json_to_gsheets(sample_json, YOUR_SHEET_URL)
