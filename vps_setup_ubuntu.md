# Hướng dẫn Deploy Code JobScraper lên VPS Ubuntu 22.04 LTS

Để có thể host Script cào dữ liệu của bạn và biến nó thành 1 API Server chạy liên tục gọi từ n8n, bạn cần hoàn thiện môi trường chạy Python và cài đặt trình duyệt ngầm trên Ubuntu.

## 1. Đẩy mã nguồn lên VPS
Bạn cần zip (nén) toàn bộ thư mục `JobScraper` dưới máy lên VPS (dùng MobaXterm, FileZilla hoặc tải qua `scp`/`git`). Thư mục trên VPS nên bao gồm các file cốt lõi:
- `JobScraper.py`
- `api.py`
- `requirements.txt`
- (Có thể bỏ qua các file md, csv hoặc credentials chưa cần thiết)

## 2. Cài đặt các gói hệ thống và thư viện cơ bản
Đăng nhập vào VPS của bạn thông qua SSH và gõ các lệnh sau. Những lệnh này nhằm Cài đặt Python và Chrome chạy ngầm (Headless) do trình Chrome giả lập của bạn yêu cầu.

```bash
# 1. Cập nhật hệ điều hành
sudo apt update && sudo apt upgrade -y

# 2. Cài đặt Python3 và pip
sudo apt install python3 python3-pip python3-venv -y

# 3. Cài đặt Google Chrome lên VPS Ubuntu (Bắt buộc cho Selenium)
wget https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
sudo apt install ./google-chrome-stable_current_amd64.deb -y
```

## 3. Tạo môi trường ảo (Khuyên dùng) và cài thư viện python
Môi trường ảo (virtual environment) giúp tách biệt thư viện. Di chuyển vào bên trong thư mục code JobScraper của bạn trên VPS:

```bash
cd /duong/dan/toi/thu/muc/JobScraper/

# Tạo môi trường ảo tên là venv
python3 -m venv venv

# Kích hoạt môi trường ảo
source venv/bin/activate

# Cài đặt file requirements.txt
pip install -r requirements.txt
```
> Khi cài đặt `flair`, quá trình có thể mất một chút thời gian (do gói PyTorch khá nặng).

## 4. Chạy và giữ API luôn bật bằng PM2 hoặc Screen
Nếu bạn đã test lệnh `python api.py` và API hoạt động, nhưng khi bạn tắt cửa sổ SSH thì app sẽ chết theo. Do đó, bạn cần tool giữ tiến trình chạy ngầm. Ở đây tôi khuyên dùng **screen** (hoặc **pm2** nếu VPS của bạn đã có cài Node/npm theo n8n).

### Dùng Screen (Mặc định trong Ubuntu)
```bash
# Mở một cửa sổ ngầm mới tên là scraper
screen -S scraper

# Nhớ chạy lại lệnh kích hoạt môi trường ở cửa sổ mới 
source venv/bin/activate

# Bật API
python api.py
```
*(Sau đó bạn có thể ấn tổ hợp phím `Ctrl + A` rồi ấn `D` để ẩn màn hình này đi. Server API vẫn tiếp tục chạy ngầm. Để mở lại gọi lệnh `screen -r scraper`)*


## 5. Kiểm tra kết nối từ n8n
Bây giờ, Node HTTP Request trên n8n trong con VPS của bạn đang setup URL là `http://localhost:8000/scrape?keyword=Data+Analyst&location=Vietnam` sẽ gọi thẳng vào con server FastAPI ngầm cực mượt mà và trả JSON về ngon lành!
