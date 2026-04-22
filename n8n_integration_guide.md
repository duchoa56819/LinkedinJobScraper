# Hướng dẫn Triển khai Code JobScraper trên n8n

Triển khai một kịch bản Python có sử dụng **Selenium** (cần trình duyệt thật) và **Flair** (cần tải model AI) lên n8n không đơn giản như việc chạy các lệnh API thông thường. n8n chủ yếu xử lý luồng dữ liệu (workflow) và gọi API, và môi trường mặc định của n8n không có sẵn Python, Chrome, hay ChromeDriver.

Dưới đây là **3 phương pháp** khả thi tuỳ thuộc vào điều kiện hạ tầng của bạn:

---

## Phương pháp 1: Chuyển script thành API (Khuyên dùng - Ổn định nhất)

Thay vì cố gắng nhồi nhét Python và Chrome vào bên trong n8n, bạn hãy biến file `JobScraper.py` thành một API độc lập và dùng n8n để gọi API đó. 

**Cách thực hiện:**
1. Cài đặt thêm thư viện web framework: `pip install fastapi uvicorn`
2. Tạo một file `api.py` bọc code của bạn lại thành một endpoint:
   ```python
   from fastapi import FastAPI
   from JobScraper import ScraperManager, extract_skills

   app = FastAPI()

   @app.get("/scrape")
   def scrape_linkedin(keyword: str, location: str, limit: int = 20):
       manager = ScraperManager()
       jobs = manager.scrape_jobs(keyword, location, limit)
       for job in jobs:
           job["skills"] = extract_skills(job["description"])
       
       manager.driver.quit() # Nhớ đóng trình duyệt
       return {"status": "success", "data": jobs}
   ```
3. Chạy Server này trên máy chủ của bạn: `uvicorn api:app --host 0.0.0.0 --port 8000`
4. **Trên n8n:** 
   - Kéo node **HTTP Request**.
   - Cấu hình Method: `GET`.
   - URL: `http://<IP_hoặc_Domain>:8000/scrape?keyword=Data+Analyst&location=Vietnam`.
   - Lấy kết quả JSON trả về để tiếp tục xử lý (Ví dụ: Đẩy vào Google Sheets, gửi qua Telegram, ...).

---

## Phương pháp 2: Dùng node "Execute Command" (Áp dụng nếu bạn tự host n8n)

Nếu bạn dùng n8n cài trên máy tính cá nhân (Desktop app, npm) hoặc dùng n8n qua pm2/docker nhưng máy chủ đó ĐÃ cài sẵn thư viện Python, Chrome, bạn có thể gọi thẳng lệnh Python từ n8n.

**Cách thực hiện:**
1. Chỉnh sửa một chút file `JobScraper.py` để nó có thể nhận tham số từ terminal (dùng `sys.argv` hoặc thư viện `argparse`), và *in ra màn hình định dạng JSON (`print(json.dumps(jobs))`)* để n8n có thể đọc.
2. **Trên n8n:**
   - Kéo node **Execute Command**.
   - Ở mục *Command*, nhập: `python /path/to/your/JobScraper.py "Data Analyst" "Vietnam"`.
   - Kết quả xuất ra (stdout) sẽ là chuỗi JSON.
3. Kéo node **JSON Parse** trong n8n để biến kết quả đầu ra thành Data JSON cho các node tiếp theo.

> **Lưu ý:** Phương pháp này sẽ gây nặng máy chủ (khi gọi n8n sẽ mở Chrome ngầm), đồng thời bạn phải set biến môi trường hệ thống cho n8n để n8n thấy được lệnh `python`. Thường áp dụng nếu bạn chạy n8n qua npm cục bộ.

---

## Phương pháp 3: Custom Docker Image cho n8n (Dành cho người dùng n8n Docker nâng cao)

Nếu n8n của bạn đang chạy bằng Docker, image gốc `n8nio/n8n` không có Python và Chrome. Bạn phải tự "build" lại một phiên bản n8n riêng rẽ có chứa chúng.

**Cách thực hiện:**
1. Tạo một `Dockerfile` custom:
   ```dockerfile
   FROM n8nio/n8n:latest

   USER root
   # Cài đặt Python và Pip
   RUN apk add --update python3 py3-pip

   # Cài đặt Chromium thay thế cho Google Chrome
   RUN apk add --no-cache chromium chromium-chromedriver

   # Cài thư viện Python của bạn
   # Lưu ý là cài Pytorch/Flair trong Alpine Linux có thể phức tạp.
   RUN pip3 install selenium beautifulsoup4 flair pandas webdriver-manager 

   USER node
   ```
2. Build image này và chạy. 
3. Sau đó, làm tương tự như **Phương pháp 2**, dùng node **Execute Command** để kích hoạt file `JobScraper.py`.

---

## Tổng kết đề xuất

- Do dự án của bạn sử dụng **Selenium** (yêu cầu trình duyệt) và **Flair** (yêu cầu model Pytorch NLP rất lớn), việc chèn chúng vào Docker của n8n ở *Phương pháp 3* là cực kỳ nặng nề và dễ phát sinh lỗi môi trường.
- **Giải pháp tối ưu nhất là Phương pháp 1:** Host Scraper của bạn như một microservice riêng bằng FastAPI hoặc Flask, sau đó trên n8n chỉ cần dùng một node **HTTP Request** kéo dữ liệu về cực kỳ nhẹ nhàng và chuẩn chỉ.

---

## Mở rộng: Đưa dữ liệu JSON vào Google Sheets trên n8n

Khi bạn đã nhận được mảng dữ liệu JSON (danh sách công việc) từ HTTP Request hoặc Command node, để đẩy vào Google Sheets cực kỳ đơn giản vì trên n8n đã tích hợp sẵn tính năng này (không cần code tay rườm rà như trong Python).

1. **Chuẩn bị Item (Item Lists Node - Tùy chọn)**: 
   - HTTP Request API ở *Phương pháp 1* thường trả về một mảng JSON như `{"status": "success", "data": [{...}, {...}]}`. 
   - Trên n8n, bạn kéo Node **Item Lists** -> Chọn `Split Out Items` -> Gõ vào mục Field To Split Out là `data`. Node này sẽ bóc tách mảng JSON lớn thành từng item riêng biệt để Google Sheet có thể insert thành từng dòng dọc xuống.
   
2. **Kéo Node Google Sheets**:
   - Chọn thao tác: **Append or Update** (Thêm hoặc Cập nhật) hoặc **Append Row**.
   - **Xác thực (Credential)**: Trong n8n, bạn tạo thông tin đăng nhập Google Sheets (dạng OAuth2 - Cấp quyền trực tiếp trên web bằng nút Sign in with Google, cực kỳ thân thiện và không cần tạo file `credentials.json` phức tạp).
   - **Document ID / Sheet Name**: Trỏ đến file Google Sheet có sẵn của bạn.
   - **Dữ liệu cột (Columns)**: Cấu trúc JSON tự động được n8n nhận diện (ví dụ JSON có field `title`, `description`, `skills`). Bạn chỉ việc Match (ghép đôi) đúng tên field JSON đó với các cột bạn đã tạo ở hàng 1 của file Google Sheet (VD: Cột A là Title, Cột B là Description, Cột C là Skills).
   
3. **Run Workflow**: n8n sẽ xử lý tự động đẩy hết toàn bộ dữ liệu cào được thành các dòng mới vào Google Sheet của bạn một cách mượt mà và trực quan!
