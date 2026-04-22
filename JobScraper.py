# linkedin_scraper.py
import torch
import functools
# Fix for PyTorch 2.6+ weights_only issue with Flair
torch.load = functools.partial(torch.load, weights_only=False)

import pandas as pd
import numpy as np
import requests
import time
import random
import re
import gradio as gr
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from flair.models import SequenceTagger
from flair.data import Sentence

# 10:06 – AI Magic: Loading Flair NLP Model
tagger = SequenceTagger.load("flair/ner-english")

# 20:33 – Building the Scraper Manager Class
class ScraperManager:
    def __init__(self):
        options = webdriver.ChromeOptions()
        options.add_argument('--headless') # Chạy ngầm không cần giao diện
        options.add_argument('--no-sandbox') # Bắt buộc trên VPS Linux
        options.add_argument('--disable-dev-shm-usage') # Tránh lỗi hết bộ nhớ trên container/VPS
        self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

    # 31:43 – Creating a Function to Extract Job Details
    def get_job_details(self, job_url, position_keyword=""):
        self.driver.get(job_url)
        # Thêm delay ngẫu nhiên từ 2-5 giây để giả lập người thật, tránh bị chặn
        time.sleep(random.uniform(2.0, 5.0)) 
        soup = BeautifulSoup(self.driver.page_source, "html.parser")
        
        # 1. Title
        title_tag = soup.find("h1")
        title = title_tag.text.strip() if title_tag else "N/A"
        
        # 2. Description
        desc_div = soup.find("div", class_="description") or soup.find("div", class_="show-more-less-html__markup")
        description = desc_div.text.strip() if desc_div else "N/A"
        
        # 3. Company
        company_tag = soup.find("a", class_="topcard__org-name-link") or soup.find("span", class_="topcard__flavor")
        company = company_tag.text.strip() if company_tag else "N/A"
        
        # 4. Location
        location_tag = soup.find("span", class_="topcard__flavor--bullet") or soup.find("span", class_="job-search-card__location")
        location = location_tag.text.strip() if location_tag else "N/A"
        
        # 5. Date
        date_tag = soup.find("span", class_="posted-time-ago__text")
        date_val = date_tag.text.strip() if date_tag else "N/A"
        
        # 6. Work type & Level
        work_type = "N/A"
        level = "N/A"
        criteria_items = soup.find_all("li", class_="description__job-criteria-item")
        for item in criteria_items:
            h3 = item.find("h3")
            span_val = item.find("span")
            if h3 and span_val:
                header = h3.text.strip().lower()
                value = span_val.text.strip()
                if "employment type" in header or "loại hình" in header:
                    work_type = value
                elif "seniority level" in header or "cấp bậc" in header:
                    level = value

        return {
            "Position": title,  # Gán Position tương đương với Title (hoặc từ khoá User nhập)
            "Date": date_val,
            "Work type": work_type,
            "Level": level,
            "Title": title,
            "Company": company,
            "Location": location,
            "Link": job_url,
            "Description": description
        }

    # 59:57 – Writing the Function to Scrape Job Listings
    def scrape_jobs(self, keyword, location, limit=20):
        search_url = f"https://www.linkedin.com/jobs/search?keywords={keyword}&location={location}"
        self.driver.get(search_url)
        # Thêm delay từ 3-5 giây chờ danh sách công việc tải xong
        time.sleep(random.uniform(3.0, 5.0)) 
        soup = BeautifulSoup(self.driver.page_source, "html.parser")
        jobs = []
        
        # Khởi tạo bộ nhớ tạm để lọc các job đã cào
        history_file = "scraped_history.txt"
        scraped_links = set()
        try:
            with open(history_file, "r") as f:
                scraped_links = set(f.read().splitlines())
        except FileNotFoundError:
            pass

        for card in soup.find_all("div", class_="base-card"):
            if len(jobs) >= limit:
                break
                
            link_tag = card.find("a")
            if link_tag and "href" in link_tag.attrs:
                link = link_tag["href"]
                
                # Cắt bỏ phần chuỗi tham số (query) đằng sau dấu '?' để lấy URL gốc
                base_link = link.split("?")[0]
                
                if base_link in scraped_links:
                    continue # Bỏ qua không quét job này nếu đã có trong lịch sử
                    
                # Rút trích thông tin
                jobs.append(self.get_job_details(link, keyword))
                
                # Lưu lại lịch sử chặn lặp cho vĩnh viễn về sau
                with open(history_file, "a") as f:
                    f.write(base_link + "\n")
                scraped_links.add(base_link)
                
        return jobs

# Hàm phân tích kỹ năng bằng Flair NLP
def extract_skills(text):
    sentence = Sentence(text)
    tagger.predict(sentence)
    skills = [entity.text for entity in sentence.get_spans('ner')]
    return skills

# 1:31:12 – Building the Web App Interface
def job_scraper_ui(keyword, location):
    manager = ScraperManager()
    jobs = manager.scrape_jobs(keyword, location)
    for job in jobs:
        job["Skill"] = extract_skills(job["Description"])
    return jobs

iface = gr.Interface(fn=job_scraper_ui,
                     inputs=["text", "text"],
                     outputs="json")

# 1:51:02 – Final Demo: Scraping Jobs in Action + Export CSV
def export_jobs(keyword, location, filename="jobs.csv"):
    manager = ScraperManager()
    jobs = manager.scrape_jobs(keyword, location)
    for job in jobs:
        job["Skill"] = extract_skills(job["Description"])
        
    # Chỉ định các cột yêu cầu
    columns_order = ["Position", "Date", "Work type", "Level", "Title", "Company", "Location", "Link", "Description", "Skill"]
    
    if len(jobs) > 0:
        df = pd.DataFrame(jobs)
        # Bảm bảo tồn tại đủ cột và sắp xếp thứ tự
        for col in columns_order:
            if col not in df.columns:
                df[col] = "N/A"
        
        df = df[columns_order]
        df.to_csv(filename, index=False)
    else:
        # Xuất file rỗng có tiêu đề nếu không cào được
        df = pd.DataFrame(columns=columns_order)
        df.to_csv(filename, index=False)
        
    return f"Saved {len(jobs)} jobs to {filename}"

if __name__ == "__main__":
    # Ví dụ chạy thử (Tạm ẩn để chạy Web App)
    # print(export_jobs("Data Analyst", "Vietnam"))
    
    # Mở giao diện web (Web App Interface)
    iface.launch(server_name="0.0.0.0", server_port=7860)
