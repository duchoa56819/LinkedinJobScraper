from fastapi import FastAPI
from JobScraper import ScraperManager, extract_skills
import uvicorn

app = FastAPI()

@app.get("/scrape")
def scrape_linkedin(keyword: str, location: str, limit: int = 5):
    """
    API nhận yêu cầu từ n8n, gọi trình duyệt ngầm để cào dữ liệu và phân tích skills
    """
    manager = ScraperManager()
    
    try:
        # Giảm limit xuống mặc định là 5 để test mượt hơn và tránh bị timeout
        jobs = manager.scrape_jobs(keyword, location, limit)
        for job in jobs:
            job["Skill"] = extract_skills(job["Description"])
            
    finally:
        # Lưu ý: Bắt buộc phải tắt driver để không làm tràn RAM của máy khách/VPS
        manager.driver.quit() 

    return {"status": "success", "data": jobs}

if __name__ == "__main__":
    # Lệnh này sẽ chạy server API trên port 8000
    print("Khởi động FastAPI server tại http://0.0.0.0:8000...")
    uvicorn.run(app, host="0.0.0.0", port=8000)
