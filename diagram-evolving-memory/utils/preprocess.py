import re
import os
import json
import PyPDF2
import pdfplumber
import re
from pypinyin import lazy_pinyin
import hashlib

def extract_text_from_pdf(file_path):
    assert file_path.endswith('.pdf'), "Invalid file format. Please provide a PDF file."
    with pdfplumber.open(file_path) as pdf:
        text = ""
        for page in pdf.pages:
            text += page.extract_text()
        return text

def extract_text_from_pdf_of_batch_pages(file_path, page_count=3):
    assert file_path.endswith('.pdf'), "Invalid file format. Please provide a PDF file."
    with pdfplumber.open(file_path) as pdf:
        total_pages = len(pdf.pages)
        page_content_list = []
        for start_page in range(0, total_pages, page_count):
            end_page = min(start_page + page_count, total_pages)
            text = ""

            print(f"Extracting pages {start_page + 1} to {end_page}")
            for page_num in range(start_page, end_page):
                page = pdf.pages[page_num]
                text += page.extract_text()

            page_content_list.append(text)

    return page_content_list

def save_json(file_path, data):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    if not os.path.exists(base_dir):
        os.makedirs(base_dir)
    with open(file_path, 'w') as f:
        json.dump(data, f, indent=4)

def load_json(file_path):
    assert os.path.exists(file_path), "File not found."
    with open(file_path, 'r') as f:
        data = json.load(f)
        return data

def sanitize_collection_name(name):
    contains_chinese = bool(re.search(r'[\u4e00-\u9fff]', name))
    if contains_chinese:
        name = ''.join(lazy_pinyin(name))
    else:
        name = name


    sanitized_name = re.sub(r'[^A-Za-z0-9-_]', '_', name)
    sanitized_name = sanitized_name[:63]
    sanitized_name = sanitized_name.strip('_')
    if not sanitized_name[0].isalnum():
        sanitized_name = 'A' + sanitized_name[1:]
    if not sanitized_name[-1].isalnum():
        sanitized_name = sanitized_name[:-1] + 'Z'
    return sanitized_name
