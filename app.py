import streamlit as st
import pandas as pd
from io import BytesIO

st.set_page_config(page_title="AP Invoice Validator", page_icon="??", layout="wide")

st.title("AP Invoice Validator")
st.markdown("Upload your AP Tracker and invoice file to detect discrepancies automatically.")

col1, col2 = st.columns(2)
with col1:
    tracker_file = st.file_uploader("AP Tracker (Excel)", type=["xlsx"])
with col2:
    invoices_file = st.file_uploader("Invoices (CSV)", type=["csv"])

if tracker_file and invoices_file:
    tracker = pd.read_excel(tracker_file)
    invoices = pd.read_csv(invoices_file)
    tracker.columns = tracker.columns.str.strip().str.upper()
    invoices.columns = invoices.columns.str.strip().str.upper()

    tracker["INVOICE_DATE"] = pd.to_datetime(tracker["INVOICE_DATE"], dayfirst=True, errors="coerce").dt.date
    invoices["INVOICE_DATE"] = pd.to_datetime(invoices["INVOICE_DATE"], errors="coerce").dt.date

    st.subheader("Data loaded")
    c1, c2 = st.columns(2)
    c1.metric("Tracker rows", len(tracker))
    c2.metric("Invoice rows", len(invoices))

    merged = invoices.merge(tracker, on="INVOICE_NUMBER", how="left", suffixes=("_INV", "_TRK"))

    errors = []
    for _, row in merged.iterrows():
        inv_num = row["INVOICE_NUMBER"]
        vendor = row.get("VENDOR_NAME_INV", row.get("VENDOR_NAME", ""))

        sc_inv = str(row.get("SUPPLIER_CODE_INV", "")).strip()
        sc_trk = str(row.get("SUPPLIER_CODE_TRK", "")).strip()
        if sc_inv and sc_trk and sc_inv != sc_trk:
            errors.append({"Invoice": inv_num, "Vendor": vendor, "Check": "Supplier Code", "Invoice Value": sc_inv, "Tracker Value": sc_trk, "Risk": "High"})

        iva_inv = round(float(row.get("IVA_AMOUNT_INV", 0) or 0), 2)
        iva_trk = round(float(row.get("IVA_AMOUNT_TRK", 0) or 0), 2)
        if iva_inv != iva_trk:
            errors.append({"Invoice": inv_num, "Vendor": vendor, "Check": "IVA Amount", "Invoice Value": iva_inv, "Tracker Value": iva_trk, "Risk": "High"})

        base_inv = round(float(row.get("BASE_AMOUNT_INV", 0) or 0), 2)
        base_trk = round(float(row.get("BASE_AMOUNT_TRK", 0) or 0), 2)
        if base_inv != base_trk:
            errors.append({"Invoice": inv_num, "Vendor": vendor, "Check": "Base Amount", "Invoice Value": base_inv, "Tracker Value": base_trk, "Risk": "Medium"})

        date_inv = row.get("INVOICE_DATE_INV")
        date_trk = row.get("INVOICE_DATE_TRK")
        if date_inv and date_trk and date_inv != date_trk:
            errors.append({"Invoice": inv_num, "Vendor": vendor, "Check": "Invoice Date", "Invoice Value": str(date_inv), "Tracker Value": str(date_trk), "Risk": "Low"})

    st.subheader("Validation Results")
    if errors:
        df_errors = pd.DataFrame(errors)
        st.error(f"{len(errors)} discrepancies found")
        st.dataframe(df_errors, use_container_width=True)
        output = BytesIO()
        df_errors.to_excel(output, index=False)
        st.download_button("Download Error Report", data=output.getvalue(), file_name="ap_validation_report.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    else:
        st.success("No discrepancies found. All invoices match the tracker.")
