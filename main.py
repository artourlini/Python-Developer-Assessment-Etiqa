import fitz
import pytesseract
import cv2
import numpy as np
import pandas as pd
import os
import re

# set path of pytessaract
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

INPUT_FOLDER = "receipts"
OUTPUT_FILE = "output.xlsx"


def pdf_to_images(pdf_path):
    doc = fitz.open(pdf_path)
    images = []
    for page_no in range(len(doc)):
        page = doc.load_page(page_no)
        pix = page.get_pixmap(dpi=300)
        img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
        if pix.n == 4:
            img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
        images.append((page_no + 1, img))

    return images

def preprocess(img):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5,5), 0)
    thresh = cv2.adaptiveThreshold(blur,255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,31,2)

    return thresh

def extract_text(image):
    text = pytesseract.image_to_string(image, config="--oem 3 --psm 6")

    return text


def extract_fields(text):
    data = {}
    # searches for the pattern of target fields based from the pdf file
    receipt = re.search(r"(?:OR|Receipt)\s*No\.?\s*([A-Za-z0-9\-]+)", text, re.I)
    doctor = re.search(r"(Dr\.?\s+[A-Za-z\s\.]+)", text, re.I)
    prc = re.search(r"PRC.*?(\d+)", text, re.I)
    hospital = re.search(r"([A-Za-z\s]+Hospital)", text, re.I)
    date = re.search(r"\d{1,2}/\d{1,2}/\d{2,4}", text)
    patient = re.search(r"Patient\s*Name[:\-]?\s*([A-Za-z\s]+)", text, re.I)
    amount = re.search(r"(?:PHP|Total).*?([0-9,]+\.\d{2})", text, re.I)

    print(f"receipt: {receipt}")
    print(f"doctor: {doctor}")
    print(f"prc: {prc}")
    print(f"hospital: {hospital}")
    print(f"date: {date}")
    print(f"patient: {patient}")
    print(f"amount: {amount}")

    # new value of each key if there's a matching element is found from the pdf otherwise value will be blank
    data["Receipt No"] = receipt.group(1) if receipt else ""
    data["Doctor Name"] = doctor.group(1) if doctor else ""
    data["PRC License"] = prc.group(1) if prc else ""
    data["Hospital"] = hospital.group(1) if hospital else ""
    data["Date"] = date.group(0) if date else ""
    data["Patient Name"] = patient.group(1) if patient else ""
    data["Total Amount (PHP)"] = amount.group(1) if amount else ""

    return data

def process_pdf(pdf_path):
    rows = []
    images = pdf_to_images(pdf_path)
    for page_num, img in images:
        processed = preprocess(img)
        text = extract_text(processed)
        # for debug purposes, prints what OCR reads from the pdf file
        print("\nOCR preview:")
        print(text[:300])
        fields = extract_fields(text)
        fields["Page"] = page_num
        rows.append(fields)

    return rows


all_rows = []
for file in os.listdir(INPUT_FOLDER):
    if file.lower().endswith(".pdf"):
        path = os.path.join(INPUT_FOLDER, file)
        print("\nProcessing:", file)
        rows = process_pdf(path)
        all_rows.extend(rows)

df = pd.DataFrame(all_rows)

df = df[
    [
        "Page",
        "Receipt No",
        "Doctor Name",
        "PRC License",
        "Hospital",
        "Date",
        "Patient Name",
        "Total Amount (PHP)"
    ]
]
df.to_excel(OUTPUT_FILE, index=False)
print("\nExtraction finished →", OUTPUT_FILE)