import streamlit as st
import google.generativeai as genai
from PIL import Image
import json
import requests
import pandas as pd
import time
import pypdfium2 as pdfium

# Page Setup
st.set_page_config(page_title="Tally AI Invoice Scanner - Itemwise", page_icon="🧾", layout="wide")

st.title("🧾 Tally Prime - AI Invoice Scanner (Item-wise GST)")
st.write("Scan bills with complete product details, HSN codes, and auto-push inventory to Tally!")

# Sidebar Settings
with st.sidebar:
    st.header("⚙️ Configuration")
    api_key = st.text_input("Gemini API Key", type="password")
    tally_url = st.text_input("Tally URL", value="http://localhost:9000")
    st.markdown("---")
    st.info("💡 **Tip:** Make sure Mock Tally Server or Real Tally is running.")

# Helper to clean currency string to float
def clean_amount(val):
    if not val:
        return 0.0
    try:
        clean_str = str(val).replace(',', '').replace('₹', '').replace('$', '').strip()
        return float(clean_str)
    except Exception:
        return 0.0

# File Upload Section (Includes PDF support now)
uploaded_files = st.file_uploader("Upload Invoice Images or PDFs", type=['jpg', 'jpeg', 'png', 'webp', 'pdf'], accept_multiple_files=True)

if uploaded_files:
    if st.button("🚀 Process All Bills & Push Inventory to Tally"):
        if not api_key:
            st.error("⚠️ Please enter your Gemini API Key in the sidebar!")
        else:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel('gemini-3.6-flash')

            results = []
            progress_bar = st.progress(0)
            
            for idx, uploaded_file in enumerate(uploaded_files):
                st.markdown(f"### 📄 [{idx+1}/{len(uploaded_files)}] {uploaded_file.name}")
                col1, col2 = st.columns([1, 2])
                
                # Handling both Images and PDFs
                if uploaded_file.name.lower().endswith('.pdf'):
                    pdf = pdfium.PdfDocument(uploaded_file)
                    image = pdf[0].render(scale=2).to_pil()
                else:
                    image = Image.open(uploaded_file)
                
                with col1:
                    st.image(image, caption=uploaded_file.name, use_container_width=True)
                
                with col2:
                    status_placeholder = st.empty()
                    status_placeholder.info("🤖 AI is extracting item-wise bill details...")
                    
                    response = None
                    max_retries = 3
                    
                    for attempt in range(max_retries):
                        try:
                            prompt = """
                            Extract itemized data from this bill into strict JSON with keys:
                            - party_name (String)
                            - invoice_number (String)
                            - invoice_date (YYYYMMDD format)
                            - total_amount (Number)
                            - cgst_amount (Number)
                            - sgst_amount (Number)
                            - igst_amount (Number)
                            - items (Array of objects, each containing:
                                - item_name (String)
                                - hsn_code (String)
                                - quantity (Number)
                                - rate (Number)
                                - amount (Number)
                            )
                            Return ONLY raw JSON, no markdown formatting.
                            """
                            
                            response = model.generate_content([image, prompt])
                            break
                            
                        except Exception as err:
                            if "429" in str(err) or "Quota exceeded" in str(err):
                                status_placeholder.warning(f"⚠️ Rate limit hit. Waiting 25 seconds... (Retry {attempt+1}/{max_retries})")
                                time.sleep(25)
                            else:
                                st.error(f"❌ Error: {err}")
                                break

                    if response and response.text:
                        try:
                            clean_json = response.text.replace("```json", "").replace("```", "").strip()
                            data = json.loads(clean_json)

                            total_amt = clean_amount(data.get('total_amount'))
                            cgst_amt = clean_amount(data.get('cgst_amount'))
                            sgst_amt = clean_amount(data.get('sgst_amount'))
                            igst_amt = clean_amount(data.get('igst_amount'))
                            items_list = data.get('items', [])

                            status_placeholder.success("✅ Item Extraction Complete!")
                            
                            # Show Extracted Items in expandable view
                            with st.expander("📦 View Extracted Items & Taxes", expanded=True):
                                if items_list:
                                    st.dataframe(pd.DataFrame(items_list), use_container_width=True)
                                else:
                                    st.write("No itemized details found.")
                                
                                st.write(f"**Taxes:** CGST: ₹{cgst_amt} | SGST: ₹{sgst_amt} | IGST: ₹{igst_amt}")

                            # Construct Item-wise Tally XML Payload
                            inventory_xml = ""
                            for item in items_list:
                                item_name = item.get('item_name', 'General Item')
                                qty = clean_amount(item.get('quantity')) or 1.0
                                rate = clean_amount(item.get('rate')) or clean_amount(item.get('amount'))
                                amt = clean_amount(item.get('amount'))

                                inventory_xml += f"""
      <ALLINVENTORYENTRIES.LIST>
       <STOCKITEMNAME>{item_name}</STOCKITEMNAME>
       <ISDEEMEDPOSITIVE>Yes</ISDEEMEDPOSITIVE>
       <RATE>{rate}/Pcs</RATE>
       <AMOUNT>-{amt}</AMOUNT>
       <ACTUALQTY>{qty} Pcs</ACTUALQTY>
       <BILLEDQTY>{qty} Pcs</BILLEDQTY>
       <ACCOUNTINGALLOCATIONS.LIST>
        <LEDGERNAME>Purchase Accounts</LEDGERNAME>
        <ISDEEMEDPOSITIVE>Yes</ISDEEMEDPOSITIVE>
        <AMOUNT>-{amt}</AMOUNT>
       </ACCOUNTINGALLOCATIONS.LIST>
      </ALLINVENTORYENTRIES.LIST>"""

                            # Tax Ledgers XML
                            tax_xml = ""
                            if cgst_amt > 0:
                                tax_xml += f"""
      <ALLLEDGERENTRIES.LIST>
       <LEDGERNAME>Input CGST</LEDGERNAME>
       <ISDEEMEDPOSITIVE>Yes</ISDEEMEDPOSITIVE>
       <AMOUNT>-{cgst_amt}</AMOUNT>
      </ALLLEDGERENTRIES.LIST>"""
                            if sgst_amt > 0:
                                tax_xml += f"""
      <ALLLEDGERENTRIES.LIST>
       <LEDGERNAME>Input SGST</LEDGERNAME>
       <ISDEEMEDPOSITIVE>Yes</ISDEEMEDPOSITIVE>
       <AMOUNT>-{sgst_amt}</AMOUNT>
      </ALLLEDGERENTRIES.LIST>"""
                            if igst_amt > 0:
                                tax_xml += f"""
      <ALLLEDGERENTRIES.LIST>
       <LEDGERNAME>Input IGST</LEDGERNAME>
       <ISDEEMEDPOSITIVE>Yes</ISDEEMEDPOSITIVE>
       <AMOUNT>-{igst_amt}</AMOUNT>
      </ALLLEDGERENTRIES.LIST>"""

                            xml_payload = f"""<ENVELOPE>
 <HEADER>
  <TALLYREQUEST>Import Data</TALLYREQUEST>
 </HEADER>
 <BODY>
  <IMPORTDATA>
   <REQUESTDESC>
    <REPORTNAME>Vouchers</REPORTNAME>
   </REQUESTDESC>
   <REQUESTDATA>
    <TALLYMESSAGE xmlns:UDF="TallyUDF">
     <VOUCHER VCHTYPE="Purchase" ACTION="Create">
      <DATE>{data.get('invoice_date', '')}</DATE>
      <VOUCHERTYPENAME>Purchase</VOUCHERTYPENAME>
      <VOUCHERNUMBER>{data.get('invoice_number', '')}</VOUCHERNUMBER>
      <PARTYLEDGERNAME>{data.get('party_name', '')}</PARTYLEDGERNAME>

      <ALLLEDGERENTRIES.LIST>
       <LEDGERNAME>{data.get('party_name', '')}</LEDGERNAME>
       <ISPARTYLEDGER>Yes</ISPARTYLEDGER>
       <AMOUNT>{total_amt}</AMOUNT>
      </ALLLEDGERENTRIES.LIST>
      {inventory_xml}
      {tax_xml}
     </VOUCHER>
    </TALLYMESSAGE>
   </REQUESTDATA>
  </IMPORTDATA>
 </BODY>
</ENVELOPE>"""

                            # Push to Tally
                            headers = {'Content-Type': 'text/xml'}
                            resp = requests.post(tally_url, data=xml_payload, headers=headers)

                            if "<CREATED>1</CREATED>" in resp.text:
                                tally_status = "SUCCESS 🚀"
                                st.success("🚀 Tally Inventory Entry: SUCCESS")
                            else:
                                tally_status = "FAILED ❌"
                                st.error(f"⚠️ Tally Error: {resp.text}")

                            results.append({
                                "File Name": uploaded_file.name,
                                "Party Name": data.get('party_name', 'N/A'),
                                "Invoice No": data.get('invoice_number', 'N/A'),
                                "Invoice Date": data.get('invoice_date', 'N/A'),
                                "Items Count": len(items_list),
                                "Total Amount": total_amt,
                                "Tally Status": tally_status
                            })

                        except Exception as e:
                            st.error(f"❌ Error processing JSON/Tally: {e}")

                progress_bar.progress((idx + 1) / len(uploaded_files))
                time.sleep(5)

            if results:
                st.markdown("---")
                st.subheader("📊 Processing Summary")
                df = pd.DataFrame(results)
                st.dataframe(df, use_container_width=True)

                csv_data = df.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="📥 Download Detailed CSV Summary",
                    data=csv_data,
                    file_name="tally_inventory_bills_summary.csv",
                    mime="text/csv"
                )