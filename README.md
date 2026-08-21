# 🧾 Tally Prime - AI Invoice & Inventory Scanner

An end-to-end AI application built with **Streamlit** and **Google Gemini AI** that automatically extracts itemized billing data, HSN codes, and GST taxes from invoice images/PDFs and pushes them directly into **Tally Prime** via XML HTTP API.

## ✨ Key Features
* **Multi-Format Support:** Accepts JPG, PNG, WEBP, and PDF invoices.
* **Itemized Extraction:** AI extracts product names, quantities, unit prices, HSN codes, and GST (CGST/SGST/IGST).
* **Automated Tally Integration:** Generates native Tally XML payloads and pushes purchase vouchers in real-time.
* **Rate-Limit Resilience:** Built-in auto-retry logic with exponential backoff for uninterrupted processing.
* **Data Export:** View interactive summary tables and export batch processing history to CSV.

## 🚀 Tech Stack
* **Frontend:** Streamlit
* **AI Vision Engine:** Google Gemini 1.5 Flash
* **Data Processing:** Pandas, Pillow, PyPDFium2
* **Backend Integration:** Tally Prime XML HTTP Interface

## 🛠️ Quick Setup
1. Clone repository: `git clone https://github.com/nijxtech/tally-ai-invoice-scanner.git`
2. Install dependencies: `pip install -r requirements.txt`
3. Run Mock Tally Server: `python3 mock_tally.py`
4. Start Web UI: `python3 -m streamlit run web_app.py`
