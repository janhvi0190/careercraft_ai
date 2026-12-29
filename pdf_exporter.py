import re
from fpdf import FPDF

def clean_text_for_pdf(text: str) -> str:
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    text = re.sub(r"#{1,6}\s*", "", text)
    return text.encode("latin-1", "replace").decode("latin-1")

def export_plan_to_pdf(user_email: str, dream_job: str, full_plan: str) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 10, "CareerCraft AI - Your Career Roadmap", ln=True, align="C")
    pdf.ln(3)

    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 7, f"Student Account: {clean_text_for_pdf(user_email)}", ln=True)
    pdf.cell(0, 7, f"Target Dream Role: {clean_text_for_pdf(dream_job)}", ln=True)
    pdf.ln(5)

    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 6, clean_text_for_pdf(full_plan))

    return bytes(pdf.output())
