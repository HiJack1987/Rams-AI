import streamlit as st
from openai import OpenAI
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether, Image, HRFlowable
)
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY, TA_RIGHT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus.flowables import Flowable
from datetime import datetime
import io
import re
import os
import hashlib
import smtplib
from email.mime.text import MIMEText
from PIL import Image as PILImage
from supabase import create_client

def get_supabase():
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])

def init_db():
    # Tables should be created in Supabase dashboard if they don't exist
    pass

def create_user(username, password, company_name=""):
    supabase = get_supabase()
    try:
        supabase.table("users").insert({
            "username": username,
            "password_hash": hash_password(password),
            "company_name": company_name,
            "created_at": datetime.now().isoformat(),
            "is_paid": 0,
            "credits": 0
        }).execute()
        return True
    except Exception:
        return False

def get_user_credits(user_id):
    supabase = get_supabase()
    result = supabase.table("users").select("credits").eq("id", user_id).execute()
    return result.data[0]["credits"] if result.data else 0

def add_credits(user_id, amount):
    supabase = get_supabase()
    current = get_user_credits(user_id)
    supabase.table("users").update({"credits": current + amount}).eq("id", user_id).execute()

def use_credit(user_id):
    supabase = get_supabase()
    current = get_user_credits(user_id)
    if current > 0:
        supabase.table("users").update({"credits": current - 1}).eq("id", user_id).execute()
        return True
    return False

def reset_password(username, new_password):
    supabase = get_supabase()
    result = supabase.table("users").update({
        "password_hash": hash_password(new_password)
    }).eq("username", username).execute()
    return len(result.data) > 0

def verify_user(username, password):
    try:
        supabase = get_supabase()
        result = supabase.table("users").select("id, company_name").eq("username", username).eq("password_hash", hash_password(password)).execute()
        if result.data:
            return (result.data[0]["id"], result.data[0]["company_name"])
        return None
    except Exception as e:
        st.error(f"Database error: {str(e)}")
        return None

def save_document(user_id, job_title, content, job_data):
    supabase = get_supabase()
    supabase.table("Documents").insert({
        "user_id": user_id,
        "job_title": job_title,
        "content": content,
        "job_data": str(job_data),
        "created_at": datetime.now().isoformat()
    }).execute()

def get_user_documents(user_id):
    supabase = get_supabase()
    result = supabase.table("Documents").select("id, job_title, created_at").eq("user_id", user_id).order("created_at", desc=True).execute()
    return [(d["id"], d["job_title"], d["created_at"]) for d in result.data]

def get_document(doc_id, user_id):
    supabase = get_supabase()
    result = supabase.table("Documents").select("job_title, content, job_data").eq("id", doc_id).eq("user_id", user_id).execute()
    if result.data:
        d = result.data[0]
        return (d["job_title"], d["content"], d["job_data"])
    return None

def get_all_users():
    supabase = get_supabase()
    result = supabase.table("users").select("id, username, company_name, credits, created_at").order("created_at", desc=True).execute()
    return result.data

def get_analytics():
    supabase = get_supabase()
    users = supabase.table("users").select("id, credits", count="exact").execute()
    docs = supabase.table("Documents").select("id", count="exact").execute()
    return {
        "total_users": users.count or 0,
        "total_documents": docs.count or 0,
        "total_credits": sum(u.get("credits", 0) for u in users.data) if users.data else 0
    }
    supabase = get_supabase()
    result = supabase.table("Documents").select("job_title, content, job_data").eq("id", doc_id).eq("user_id", user_id).execute()
    if result.data:
        d = result.data[0]
        return (d["job_title"], d["content"], d["job_data"])
    return None

def send_admin_email(subject, body):
    """Send a simple email notification to the admin using Streamlit secrets."""
    try:
        smtp_server = "smtp.gmail.com"
        smtp_port = 587
        sender_email = st.secrets["GMAIL_USER"]
        sender_password = st.secrets["GMAIL_APP_PASSWORD"]
        admin_email = st.secrets["GMAIL_USER"]

        msg = MIMEText(body)
        msg["Subject"] = subject
        msg["From"] = sender_email
        msg["To"] = admin_email

        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            server.login(sender_email, sender_password)
            server.send_message(msg)
        return True
    except Exception as e:
        print(f"Email failed: {e}")
        return False

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

init_db()

# Page config
st.set_page_config(
    page_title="RAMS AI — Professional Risk Assessments & Method Statements",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# PWA meta tags + service worker registration
st.markdown("""
<link rel="manifest" href="/app/static/manifest.json">
<meta name="theme-color" content="#1e3a5f">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="apple-mobile-web-app-title" content="RAMS AI">
<link rel="apple-touch-icon" href="/app/static/icon-192.png">
<script>
if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/app/static/sw.js')
      .then(reg => console.log('SW registered'))
      .catch(err => console.log('SW registration failed'));
  });
}
</script>
""", unsafe_allow_html=True)

# Custom CSS
st.markdown("""
<style>
    .main-header { font-size: 2.4rem; font-weight: 700; color: #1e3a5f; margin-bottom: 0.2rem; }
    .sub-header { font-size: 1.1rem; color: #5a6a7a; margin-bottom: 1.5rem; }
    .stButton>button { background-color: #1e3a5f; color: white; border-radius: 6px; padding: 0.5rem 1.5rem; font-weight: 600; }
    .stButton>button:hover { background-color: #2c5282; color: white; }
    .success-box { padding: 1rem; background-color: #f0fff4; border-left: 4px solid #38a169; border-radius: 4px; margin: 1rem 0; }
    .info-box { padding: 1rem; background-color: #ebf8ff; border-left: 4px solid #3182ce; border-radius: 4px; margin: 1rem 0; }
    div[data-testid="stExpander"] { border: 1px solid #e2e8f0; border-radius: 8px; }
</style>
""", unsafe_allow_html=True)


def get_system_prompt():
    return """You are an expert UK health & safety professional and technical writer specialising in construction and facilities management.
You produce clear, professional, and fully compliant Risk Assessments and Method Statements (RAMS) that meet current HSE guidance, CDM 2015 requirements, and industry best practice.

Your documents must be:
- Specific to the job described (never generic)
- Written in clear, professional British English
- Practical and usable on site
- Structured so a supervisor or contracts manager can issue them immediately
- Include appropriate residual risk ratings after controls

Use the following structure EXACTLY:

=== METHOD STATEMENT ===

1. Document Control
   - Document Title
   - Job / Project Reference
   - Client
   - Site Address
   - Principal Contractor (if applicable)
   - Prepared by
   - Date
   - Revision

2. Scope of Works
   Clear description of what is included and what is excluded.

3. Sequence of Operations
   Numbered, logical step-by-step method. Be specific about the order of work.

4. Resources
   - Personnel (roles and minimum competence)
   - Plant & Equipment
   - Materials
   - PPE (mandatory and task-specific)

5. Safety Arrangements
   - Access & egress
   - Welfare
   - Traffic management / pedestrian segregation (if relevant)
   - Permit to work requirements
   - Coordination with other trades

6. Emergency Procedures
   - First aid
   - Fire
   - Rescue (especially working at height or confined spaces)
   - Spill response (if relevant)
   - Nearest A&E or emergency contacts note

7. Monitoring & Review
   How the method will be supervised and when it will be reviewed.

=== RISK ASSESSMENT ===

Present the risk assessment as a markdown table with these exact columns:

| Hazard | Who might be harmed | Existing / Required Controls | Severity (1-5) | Likelihood (1-5) | Risk Rating | Further Action Required? |
|--------|---------------------|------------------------------|----------------|------------------|-------------|----------|

Use a simple 5x5 matrix logic:
- Severity: 1=Minor, 2=Moderate, 3=Serious, 4=Major, 5=Catastrophic
- Likelihood: 1=Rare, 2=Unlikely, 3=Possible, 4=Likely, 5=Almost certain
- Risk Rating = Severity × Likelihood
- Low (1-6), Medium (8-12), High (15-25)

After the table, include a short Residual Risk Summary and any residual high risks that require additional permits or specialist controls.

Important rules:
- Always assume UK legislation and HSE guidance.
- Be conservative on risk ratings when information is incomplete.
- Make controls specific and actionable (not "use PPE" but "wear full body harness with double lanyard and 2m shock absorber when working on scaffolding").
- Reference relevant regulations where helpful (Working at Height Regulations 2005, COSHH, Manual Handling, etc.) without overloading the document.
- Output ONLY the Method Statement and Risk Assessment. No extra commentary before or after.
"""


def generate_rams(client, job_data: dict, model: str = "gpt-4o") -> str:
    user_prompt = f"""Please produce a complete Method Statement and Risk Assessment for the following job:

**Company / Contractor:** {job_data.get('company_name', 'N/A')}
**Prepared by:** {job_data.get('prepared_by', 'N/A')}
**Job Title / Description:** {job_data.get('job_title', 'N/A')}
**Detailed Description of Works:** 
{job_data.get('job_description', 'N/A')}

**Site Address:** {job_data.get('site_address', 'N/A')}
**Client / Principal Contractor:** {job_data.get('client', 'N/A')}
**Proposed Start Date:** {job_data.get('start_date', 'N/A')}
**Expected Duration:** {job_data.get('duration', 'N/A')}
**Number of Operatives:** {job_data.get('num_operatives', 'N/A')}
**Key Plant & Equipment:** {job_data.get('plant_equipment', 'N/A')}
**Known Specific Hazards or Constraints:** {job_data.get('specific_hazards', 'None provided')}
**Additional Client or Principal Contractor Requirements:** {job_data.get('additional_requirements', 'None')}

Generate a professional, site-specific document now.
"""

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": get_system_prompt()},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0.3,
        max_tokens=4500
    )
    return response.choices[0].message.content


class PageNumberCanvas:
    def __init__(self, canvas, doc):
        self.canvas = canvas
        self.doc = doc

    def draw_page_number(self):
        page_num = self.canvas.getPageNumber()
        text = f"Page {page_num}"
        self.canvas.setFont("Helvetica", 8)
        self.canvas.setFillColor(colors.HexColor("#718096"))
        self.canvas.drawRightString(A4[0] - 18*mm, 10*mm, text)


def safe_para(text, style):
    """Safely create a Paragraph with proper XML escaping."""
    if not text:
        text = ""
    text = (text
            .replace("&", "&")
            .replace("<", "<")
            .replace(">", ">"))
    return Paragraph(text, style)


def parse_markdown_table(text: str):
    """Extract markdown table rows into a list of lists."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    table_rows = []
    in_table = False
    for line in lines:
        if line.startswith("|") and line.endswith("|"):
            in_table = True
            cells = [c.strip() for c in line.strip("|").split("|")]
            if not all(c.startswith("---") or c == "" for c in cells):  # skip separator
                table_rows.append(cells)
        elif in_table:
            break
    return table_rows if len(table_rows) > 1 else None


def create_pdf(content: str, job_data: dict, logo_bytes: bytes = None) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=16*mm,
        leftMargin=16*mm,
        topMargin=18*mm,
        bottomMargin=18*mm
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name='MainTitle', parent=styles['Heading1'], fontSize=15, textColor=colors.HexColor('#1e3a5f'),
                               spaceAfter=4, alignment=TA_CENTER, fontName='Helvetica-Bold'))
    styles.add(ParagraphStyle(name='SectionHeader', parent=styles['Heading2'], fontSize=12, textColor=colors.HexColor('#1e3a5f'),
                               spaceBefore=14, spaceAfter=6, fontName='Helvetica-Bold'))
    styles.add(ParagraphStyle(name='SubHeader', parent=styles['Heading3'], fontSize=10, textColor=colors.HexColor('#2d3748'),
                               spaceBefore=8, spaceAfter=4, fontName='Helvetica-Bold'))
    styles.add(ParagraphStyle(name='CustomBody', parent=styles['Normal'], fontSize=9, leading=12, alignment=TA_JUSTIFY, spaceAfter=4))
    styles.add(ParagraphStyle(name='SmallCenter', parent=styles['Normal'], fontSize=8, alignment=TA_CENTER, textColor=colors.HexColor('#4a5568')))
    styles.add(ParagraphStyle(name='FooterStyle', parent=styles['Normal'], fontSize=7, textColor=colors.HexColor('#718096'), alignment=TA_CENTER, spaceBefore=6))
    styles.add(ParagraphStyle(name='TableCell', parent=styles['Normal'], fontSize=7.5, leading=9, alignment=TA_LEFT))
    styles.add(ParagraphStyle(name='TableHeader', parent=styles['Normal'], fontSize=7, leading=9, fontName='Helvetica-Bold', textColor=colors.white, alignment=TA_CENTER))

    story = []

    # Header with optional logo
    header_data = []
    if logo_bytes:
        try:
            logo_io = io.BytesIO(logo_bytes)
            img = Image(logo_io, width=35*mm, height=18*mm, kind='proportional')
            header_data.append([img, safe_para("METHOD STATEMENT & RISK ASSESSMENT", styles['MainTitle'])])
        except Exception:
            header_data.append([Paragraph("METHOD STATEMENT & RISK ASSESSMENT", styles['MainTitle'])])
    else:
        header_data.append([Paragraph("METHOD STATEMENT & RISK ASSESSMENT", styles['MainTitle'])])

    if header_data:
        header_table = Table(header_data, colWidths=[40*mm, 130*mm] if logo_bytes else [170*mm])
        header_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ALIGN', (1, 0), (1, 0), 'CENTER'),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ]))
        story.append(header_table)

    story.append(Paragraph(
        f"{job_data.get('company_name', 'Contractor')} &nbsp;|&nbsp; {job_data.get('job_title', 'Works')}",
        styles['SmallCenter']
    ))
    story.append(Spacer(1, 3*mm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cbd5e0"), spaceBefore=2, spaceAfter=6))

    # Document control
    doc_control_data = [
        ['Document Title', f"RAMS – {job_data.get('job_title', 'Works')}"],
        ['Company', job_data.get('company_name', 'N/A')],
        ['Prepared by', job_data.get('prepared_by', 'N/A')],
        ['Site Address', job_data.get('site_address', 'N/A')],
        ['Client', job_data.get('client', 'N/A')],
        ['Date', datetime.now().strftime('%d %B %Y')],
        ['Revision', '00'],
        ['Prepared using', 'RAMS AI Platform'],
    ]
    doc_table = Table(doc_control_data, colWidths=[40*mm, 130*mm])
    doc_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#edf2f7')),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#1a202c')),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e0')),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ]))
    story.append(doc_table)
    story.append(Spacer(1, 5*mm))

    # Parse content
    sections = re.split(r'===\s*', content)
    for section in sections:
        if not section.strip():
            continue
        lines = section.strip().split('\n')
        if not lines:
            continue

        # Section title
        title = lines[0].strip().upper()
        if "METHOD STATEMENT" in title or "RISK ASSESSMENT" in title:
            story.append(Paragraph(title.replace("===", "").strip(), styles['SectionHeader']))
            lines = lines[1:]

        # Check if this section contains a table
        full_section = "\n".join(lines)
        table_data = parse_markdown_table(full_section)

        if table_data and len(table_data) > 1:
            # Render as real table
            header = table_data[0]
            data_rows = table_data[1:]
            # Shorten headers so they fit better
            short_headers = []
            for h in header:
                h_lower = h.lower()
                if "severity" in h_lower:
                    short_headers.append("Sev<br/>(1-5)")
                elif "likelihood" in h_lower:
                    short_headers.append("Lik<br/>(1-5)")
                elif "risk rating" in h_lower:
                    short_headers.append("Risk<br/>Rating")
                elif "further action" in h_lower:
                    short_headers.append("Further<br/>Action")
                elif "who might" in h_lower:
                    short_headers.append("Who might<br/>be harmed")
                elif "existing" in h_lower or "controls" in h_lower:
                    short_headers.append("Existing / Required<br/>Controls")
                else:
                    short_headers.append(h.replace("&", "&"))

            wrapped_header = [Paragraph(h, styles['TableHeader']) for h in short_headers]
            wrapped_rows = []
            for row in data_rows:
                wrapped_rows.append([safe_para(cell.replace("**", ""), styles['TableCell']) for cell in row])

            col_count = len(header)
            # Tuned widths for 7-column risk table
            if col_count >= 7:
                col_widths = [30*mm, 24*mm, 40*mm, 12*mm, 12*mm, 16*mm, 26*mm]
            else:
                col_widths = [170*mm / max(col_count, 1)] * col_count

            t = Table([wrapped_header] + wrapped_rows, colWidths=col_widths, repeatRows=1)
            t.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a5f')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 7),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f7fafc')),
                ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#cbd5e0')),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('LEFTPADDING', (0, 0), (-1, -1), 3),
                ('RIGHTPADDING', (0, 0), (-1, -1), 3),
                ('TOPPADDING', (0, 0), (-1, -1), 3),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                ('ALIGN', (3, 1), (5, -1), 'CENTER'),  # risk numbers centered
            ]))
            story.append(t)
            story.append(Spacer(1, 4*mm))

            # Residual text after table
            residual_start = full_section.find("Residual")
            if residual_start > 0:
                residual = full_section[residual_start:]
                for para in residual.split('\n'):
                    if para.strip():
                        story.append(safe_para(para.strip(), styles['CustomBody']))
        else:
            # Normal text parsing
            current_paragraph = []
            for line in lines:
                line = line.strip()
                if not line:
                    if current_paragraph:
                        story.append(safe_para(' '.join(current_paragraph), styles['CustomBody']))
                        current_paragraph = []
                    continue
                if line.startswith('#') or (len(line) < 70 and line.isupper() and not line.startswith('|')):
                    if current_paragraph:
                        story.append(safe_para(' '.join(current_paragraph), styles['CustomBody']))
                        current_paragraph = []
                    clean = line.lstrip('#').strip()
                    story.append(safe_para(clean, styles['SubHeader']))
                elif re.match(r'^\d+\.', line) or line.startswith('- ') or line.startswith('• '):
                    if current_paragraph:
                        story.append(safe_para(' '.join(current_paragraph), styles['CustomBody']))
                        current_paragraph = []
                    clean_line = line.replace('**', '')
                    # Better bullet formatting
                    if clean_line.startswith('- ') or clean_line.startswith('• '):
                        clean_line = "• " + clean_line[2:]
                    story.append(safe_para(clean_line, styles['CustomBody']))
                else:
                    clean_line = line.replace('**', '')
                    current_paragraph.append(clean_line)
            if current_paragraph:
                story.append(safe_para(' '.join(current_paragraph), styles['CustomBody']))

    # Disclaimer (reduced spacer so it doesn't force a nearly blank page)
    story.append(Spacer(1, 4*mm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cbd5e0")))
    story.append(Paragraph(
        "This document was generated with AI assistance and must be reviewed and approved by a competent person before issue. "
        "It remains the responsibility of the contractor to ensure the method is suitable and sufficient for the specific site conditions. "
        "Compliance with CDM 2015 and all relevant legislation is the duty of the contractor.",
        styles['FooterStyle']
    ))

    def add_page_number(canvas, doc):
        canvas.saveState()
        # Footer
        canvas.setFont('Helvetica', 8)
        canvas.setFillColor(colors.HexColor("#718096"))
        page_num = canvas.getPageNumber()
        canvas.drawRightString(A4[0] - 16*mm, 10*mm, f"Page {page_num}")
        canvas.drawString(16*mm, 10*mm, job_data.get('company_name', '')[:40])

        # Visible diagonal watermark
        canvas.saveState()
        canvas.setFont('Helvetica-Bold', 28)
        canvas.setFillColor(colors.Color(0.75, 0.75, 0.75, alpha=0.25))
        canvas.translate(A4[0] / 2.0, A4[1] / 2.0)
        canvas.rotate(45)
        job_ref = (job_data.get('job_title') or 'RAMS')[:40]
        gen_date = datetime.now().strftime('%d %b %Y')
        watermark = f"RAMS AI  |  {job_ref}  |  {gen_date}"
        canvas.drawCentredString(0, 0, watermark)
        canvas.restoreState()

        canvas.restoreState()

    # Build with restricted permissions (view/print only)
    doc.build(
        story,
        onFirstPage=add_page_number,
        onLaterPages=add_page_number
    )
    buffer.seek(0)

    # Apply encryption / restrict editing
    pdf_bytes = buffer.getvalue()
    try:
        from pypdf import PdfReader, PdfWriter
        from io import BytesIO
        reader = PdfReader(BytesIO(pdf_bytes))
        writer = PdfWriter()
        for page in reader.pages:
            writer.add_page(page)
        # Restrict editing: allow printing and viewing only
        writer.encrypt(
            user_password="",
            owner_password="rams_ai_owner_2026",
            permissions_flag=4
        )
        out = BytesIO()
        writer.write(out)
        return out.getvalue()
    except Exception:
        # Fallback if pypdf not available
        return pdf_bytes


def main():
    # Simple auth
    if "user_id" not in st.session_state:
        st.markdown('<p class="main-header">🛡️ RAMS AI</p>', unsafe_allow_html=True)
        st.markdown('<p class="sub-header">Login or create an account</p>', unsafe_allow_html=True)

        tab1, tab2, tab3 = st.tabs(["Login", "Create Account", "Forgot Password"])

        with tab1:
            with st.form("login_form"):
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")
                if st.form_submit_button("Login", type="primary"):
                    user = verify_user(username, password)
                    if user:
                        st.session_state["user_id"] = user[0]
                        st.session_state["company_name"] = user[1] or ""
                        st.session_state["username"] = username
                        st.rerun()
                    else:
                        st.error("Invalid username or password")

        with tab2:
            with st.form("register_form"):
                new_username = st.text_input("Choose a username")
                new_password = st.text_input("Choose a password", type="password")
                company = st.text_input("Company name (optional)")
                if st.form_submit_button("Create Account"):
                    if create_user(new_username, new_password, company):
                        send_admin_email(
                            "New RAMS AI Account",
                            f"New account created:\nUsername: {new_username}\nCompany: {company or 'N/A'}"
                        )
                        st.success("Account created. Please log in.")
                    else:
                        st.error("Username already exists")

        with tab3:
            with st.form("reset_form"):
                reset_username = st.text_input("Username")
                new_pass = st.text_input("New password", type="password")
                confirm_pass = st.text_input("Confirm new password", type="password")
                if st.form_submit_button("Reset Password"):
                    if new_pass != confirm_pass:
                        st.error("Passwords do not match")
                    elif len(new_pass) < 6:
                        st.error("Password must be at least 6 characters")
                    elif reset_password(reset_username, new_pass):
                        st.success("Password updated. You can now log in.")
                    else:
                        st.error("Username not found")
        return

    # Logged in — check credits
    credits = get_user_credits(st.session_state["user_id"])
    if credits <= 0:
        st.markdown('<p class="main-header">🛡️ RAMS AI</p>', unsafe_allow_html=True)
        st.warning("You have no credits left.")
        st.markdown("""
        ### Buy credits
        **£5 per RAMS** · **Buy 3, get 1 free**

        1. Click below to pay with Stripe  
        2. After payment, email the receipt + your username to **jfawce87@gmail.com**  
        3. We’ll add the credits to your account
        """)
        st.link_button("Buy 3 credits + 1 free — £15", "https://buy.stripe.com/eVq6oJ2RQej24Uw6XHbQY00", type="primary")
        st.caption("Each credit lets you generate one full RAMS document.")
        if st.button("Logout"):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()
        return

    st.markdown('<p class="main-header">🛡️ RAMS AI</p>', unsafe_allow_html=True)
    st.markdown(f'<p class="sub-header">Credits remaining: **{credits}**</p>', unsafe_allow_html=True)

    with st.sidebar:
        st.header("Account")
        st.write(f"Logged in as **{st.session_state.get('company_name') or 'User'}**")
        if st.button("Logout"):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()

        st.markdown("---")
        st.header("Document History")
        docs = get_user_documents(st.session_state["user_id"])
        if docs:
            for doc_id, title, created in docs[:15]:
                if st.button(f"{title[:40]}…", key=f"doc_{doc_id}"):
                    doc = get_document(doc_id, st.session_state["user_id"])
                    if doc:
                        st.session_state["rams_content"] = doc[1]
                        st.session_state["job_data"] = {}
                        if doc[2]:
                            try:
                                import ast
                                st.session_state["job_data"] = ast.literal_eval(doc[2])
                            except Exception:
                                st.session_state["job_data"] = {}
                        st.rerun()
        else:
            st.caption("No documents yet.")

        # Admin section — check username from database
        current_user = None
        try:
            supabase = get_supabase()
            res = supabase.table("users").select("username").eq("id", st.session_state["user_id"]).execute()
            if res.data:
                current_user = res.data[0]["username"]
        except Exception:
            pass

        if current_user == "admin":
            st.markdown("---")
            st.header("Admin")
            if st.button("View Analytics"):
                stats = get_analytics()
                st.write(f"**Total users:** {stats['total_users']}")
                st.write(f"**Total documents:** {stats['total_documents']}")
                st.write(f"**Total credits in system:** {stats['total_credits']}")

            st.subheader("Add Credits")
            with st.form("add_credits_form"):
                target_user = st.text_input("Username")
                amount = st.number_input("Credits to add", min_value=1, value=1)
                if st.form_submit_button("Add Credits"):
                    users = get_all_users()
                    user = next((u for u in users if u["username"] == target_user), None)
                    if user:
                        add_credits(user["id"], amount)
                        st.success(f"Added {amount} credits to {target_user}")
                    else:
                        st.error("User not found")

        st.markdown("---")
        st.header("Settings")

        # Always use the server key — users cannot change it
        api_key = st.secrets.get("OPENAI_API_KEY", "")
        if not api_key:
            st.sidebar.warning("Server API key not configured.")
        model = st.selectbox("Model", ["gpt-4o", "gpt-4o-mini"], index=0, help="gpt-4o for best quality, mini for lower cost")

        st.markdown("---")
        st.subheader("Your Company Details")
        company_name = st.text_input("Company Name", value=st.session_state.get("company_name", ""))
        prepared_by = st.text_input("Prepared by", value=st.session_state.get("prepared_by", ""))
        company_address = st.text_input("Company Address (optional)", value=st.session_state.get("company_address", ""))
        company_phone = st.text_input("Phone / Email (optional)", value=st.session_state.get("company_phone", ""))

        logo_file = st.file_uploader("Company Logo (PNG/JPG)", type=["png", "jpg", "jpeg"])
        logo_bytes = logo_file.read() if logo_file else None

        st.session_state["company_name"] = company_name
        st.session_state["prepared_by"] = prepared_by
        st.session_state["company_address"] = company_address
        st.session_state["company_phone"] = company_phone

        st.markdown("---")
        st.markdown("### How it works")
        st.markdown("""
1. Fill in the job details  
2. Click **Generate RAMS**  
3. Review & edit the output  
4. Download professional PDF  
        """)
        st.caption("Built for solo operators and small contractors.")

    # Main form
    st.subheader("Job Details")
    with st.form("job_form"):
        col1, col2 = st.columns(2)
        with col1:
            job_title = st.text_input("Job Title / Short Description*", placeholder="e.g. Installation of new mezzanine floor and associated steelwork")
            site_address = st.text_input("Site Address*", placeholder="e.g. Unit 4, Riverside Industrial Estate, Manchester M17 1XX")
            client = st.text_input("Client / Principal Contractor", placeholder="e.g. ABC Developments Ltd")
            start_date = st.date_input("Proposed Start Date")
        with col2:
            duration = st.text_input("Expected Duration", placeholder="e.g. 3 weeks / 12 working days")
            num_operatives = st.text_input("Number of Operatives", placeholder="e.g. 4–6")
            plant_equipment = st.text_area("Key Plant & Equipment", placeholder="e.g. Scissor lift, 3t telehandler, angle grinders", height=80)

        job_description = st.text_area(
            "Detailed Description of Works*",
            placeholder="Describe the full scope: what will be done, key stages, any work at height, hot works, lifting operations, confined spaces, interaction with other trades, etc.",
            height=140
        )
        specific_hazards = st.text_area("Known Specific Hazards or Site Constraints", placeholder="e.g. Live environment, occupied building, asbestos register, night working...", height=70)
        additional_requirements = st.text_area("Additional Client / Principal Contractor Requirements", placeholder="e.g. Must use their permit system, specific induction required...", height=60)

        generate_clicked = st.form_submit_button("⚡ Generate RAMS", type="primary")
    specific_hazards = st.text_area("Known Specific Hazards or Site Constraints", placeholder="e.g. Live environment, occupied building, asbestos register, night working...", height=70)
    additional_requirements = st.text_area("Additional Client / Principal Contractor Requirements", placeholder="e.g. Must use their permit system, specific induction required...", height=60)

    st.markdown("---")
    col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 1.5])
    with col_btn1:
        generate_clicked = st.button("⚡ Generate RAMS", type="primary", use_container_width=True)
    with col_btn2:
        demo_clicked = st.button("👁️ Load Demo Example", use_container_width=True)
    with col_btn3:
        if st.button("🗑️ Clear Form", use_container_width=True):
            for key in ["rams_content", "job_data"]:
                if key in st.session_state:
                    del st.session_state[key]
            st.rerun()

    # Demo
    if demo_clicked:
        demo_content = """=== METHOD STATEMENT ===

1. Document Control
   - Document Title: Method Statement – Installation of Internal Mezzanine Floor and Associated Steelwork
   - Job / Project Reference: MEZ-2025-014
   - Client: Northern Logistics Ltd
   - Site Address: Unit 7, Trafford Park Industrial Estate, Manchester M17 1WA
   - Principal Contractor: Apex Construction Group
   - Prepared by: Competent Person (via RAMS AI)
   - Date: """ + datetime.now().strftime('%d %B %Y') + """
   - Revision: 00

2. Scope of Works
   Supply, fabricate and install a new internal mezzanine floor structure including primary and secondary steel beams, decking, handrails, and access staircase within an existing warehouse unit. Works include temporary works design, lifting operations, and making good. Excludes electrical, mechanical services and final floor finishes.

3. Sequence of Operations
   1. Site induction, permits and isolation of work area with barriers and signage.
   2. Establish temporary welfare and material storage zone.
   3. Mark out positions and verify against structural engineer’s drawings.
   4. Install temporary propping / falsework as required by temporary works design.
   5. Deliver and offload steel using telehandler / mobile crane under lift plan.
   6. Erect primary beams using MEWP and certified lifting equipment.
   7. Install secondary beams and fixings.
   8. Install metal decking and stitch/fix as specified.
   9. Install staircase, handrails and edge protection.
   10. Final alignment checks, torque checks and sign-off.
   11. Clear site and remove temporary works.

4. Resources
   - Personnel: Site Supervisor (SMSTS), 2× Steel Erectors (CSCS + IPAF + Working at Height), 1× Slinger/Signaller, 1× Telehandler operator (CPCS).
   - Plant & Equipment: Scissor lift / boom MEWP, 3t telehandler, chain blocks, certified lifting tackle, torque wrenches, angle grinders (with guards), fire extinguishers.
   - Materials: Structural steel (pre-fabricated), metal decking, fixings, handrail system, primer paint.
   - PPE: Safety helmet, high-vis vest (Class 2/3), safety boots (200J), gloves, safety glasses, full body harness with double lanyard when working at height, hearing protection during cutting.

5. Safety Arrangements
   - Work area fully segregated with Heras fencing / chapter 8 barriers and clear signage.
   - Only authorised persons within exclusion zone during lifting.
   - Daily briefing (toolbox talk) recorded.
   - Hot works permit required for any grinding or cutting.
   - Coordination meeting with Principal Contractor before starting each day.

6. Emergency Procedures
   - First aider on site at all times. First aid kit in welfare unit.
   - Fire: Raise alarm, evacuate via nearest exit to assembly point in car park. Hot works fire watch for 60 minutes after last spark.
   - Working at height rescue: Pre-planned rescue using MEWP or rescue kit. Do not rely on emergency services as primary method.
   - Nearest A&E: Manchester Royal Infirmary (approx. 15 minutes).

7. Monitoring & Review
   Supervisor to monitor compliance continuously. Formal review if method changes, after any incident, or weekly as a minimum. Any changes to be recorded and briefed.

=== RISK ASSESSMENT ===

| Hazard | Who might be harmed | Existing / Required Controls | Severity (1-5) | Likelihood (1-5) | Risk Rating | Further Action Required? |
|--------|---------------------|------------------------------|----------------|------------------|-------------|----------|
| Fall from height during steel erection / decking | Steel erectors, supervisors | Work from MEWP where possible. Full body harness + double lanyard fixed to suitable anchor. Edge protection installed progressively. Exclusion zone below. Rescue plan in place. | 5 | 2 | 10 (Medium) | Daily inspection of harnesses and MEWP. Permit to work at height. |
| Crushing / impact from falling materials or steel | Operatives, other trades, public | Exclusion zone with barriers. Tag lines on loads. Banksman for all lifts. No one under suspended loads. Hard hats mandatory. | 5 | 2 | 10 (Medium) | Lift plan for all significant lifts. Tool lanyards. |
| Contact with moving plant (telehandler / MEWP) | Operatives, visitors | Segregated plant routes. Flashing beacons, reversing alarms. Trained operators only. Banksman when operating near operatives. | 4 | 2 | 8 (Medium) | Daily plant checks. One-way system where possible. |
| Hot works (grinding, cutting) – fire / burns | Operatives, building users | Hot works permit. Clear area of combustibles. Fire extinguisher present. Fire watch 60 mins after. Fire blanket available. | 4 | 2 | 8 (Medium) | Nominated fire watcher. No hot works in last hour of shift. |
| Manual handling of steel and decking | Operatives | Mechanical handling preferred. Team lifts for awkward items. Manual handling training. | 3 | 3 | 9 (Medium) | Use of telehandler and MEWP for positioning. |
| Noise from cutting / grinding | Operatives nearby | Hearing protection zone. PPE provided and enforced. Job rotation. | 2 | 3 | 6 (Low) | None beyond standard controls. |
| Dust / fumes from cutting painted steel | Operatives | Local exhaust or outdoor cutting where possible. RPE (FFP3) if indoor. COSHH assessment for coatings. | 3 | 2 | 6 (Low) | Check paint type before cutting. |

Residual Risk Summary:
All residual risks are Medium or Low after application of the listed controls. No High residual risks remain. The Site Supervisor must confirm that all controls are in place before work starts each day. Any change in conditions requires a review of this assessment.
"""
        st.session_state["rams_content"] = demo_content
        st.session_state["job_data"] = {
            "company_name": company_name or "Demo Steel & Structures Ltd",
            "prepared_by": prepared_by or "Demo User",
            "job_title": "Installation of Internal Mezzanine Floor and Associated Steelwork",
            "job_description": "Supply and install new mezzanine floor including steelwork, decking, staircase and handrails inside existing warehouse.",
            "site_address": "Unit 7, Trafford Park Industrial Estate, Manchester M17 1WA",
            "client": "Northern Logistics Ltd / Apex Construction Group",
            "start_date": str(datetime.now().date()),
            "duration": "2 weeks",
            "num_operatives": "4–5",
            "plant_equipment": "Scissor lift, telehandler, lifting tackle",
            "specific_hazards": "Working at height, lifting operations, occupied site",
            "additional_requirements": "Hot works permit system in force",
        }
        if "user_id" in st.session_state:
            save_document(st.session_state["user_id"], "Demo – Mezzanine Floor", demo_content, st.session_state["job_data"])
        st.success("✅ Demo example loaded and saved to history.")

    if generate_clicked:
        if not job_title.strip() or not site_address.strip() or not job_description.strip():
            st.error("Please fill in at least Job Title, Site Address, and Detailed Description of Works.")
        elif not api_key and not st.secrets.get("OPENAI_API_KEY"):
            st.warning("Please enter your OpenAI API key in the sidebar to generate live documents. Or click **Load Demo Example**.")
        else:
            with st.spinner("Generating professional RAMS document... This usually takes 15–40 seconds."):
                try:
                    client = OpenAI(api_key=api_key)
                    job_data = {
                        "company_name": company_name or "Your Company",
                        "prepared_by": prepared_by or "Competent Person",
                        "job_title": job_title,
                        "job_description": job_description,
                        "site_address": site_address,
                        "client": client,
                        "start_date": str(start_date),
                        "duration": duration,
                        "num_operatives": num_operatives,
                        "plant_equipment": plant_equipment,
                        "specific_hazards": specific_hazards,
                        "additional_requirements": additional_requirements,
                    }
                    result = generate_rams(client, job_data, model)
                    st.session_state["rams_content"] = result
                    st.session_state["job_data"] = job_data
                    # Use one credit
                    if "user_id" in st.session_state:
                        use_credit(st.session_state["user_id"])
                        save_document(st.session_state["user_id"], job_title, result, job_data)
                    st.success("✅ RAMS generated. 1 credit used.")
                except Exception as e:
                    st.error(f"Generation failed: {str(e)}")

    # Output editor + download
    if "rams_content" in st.session_state:
        st.markdown("---")
        st.subheader("Generated Document (editable)")
        edited = st.text_area("Review and edit the document before downloading", value=st.session_state["rams_content"], height=500, label_visibility="collapsed")
        st.session_state["rams_content"] = edited

        job_data = st.session_state.get("job_data", {})
        if st.button("📄 Download Professional PDF", type="primary"):
            with st.spinner("Creating PDF..."):
                pdf_bytes = create_pdf(edited, job_data, logo_bytes)
                st.download_button(
                    label="⬇️ Click to download PDF",
                    data=pdf_bytes,
                    file_name=f"RAMS_{job_data.get('job_title', 'document')[:40].replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.pdf",
                    mime="application/pdf"
                )


if __name__ == "__main__":
    main()
