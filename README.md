# RAMS AI Platform

**Professional Method Statements & Risk Assessments for UK Contractors — powered by AI**

A solo-operator ready web application that turns a short job brief into a high-quality, site-specific Method Statement and Risk Assessment (RAMS) in under a minute.

Built for the exact business model discussed: expensive recurring pain (compliance documentation) in a boring industry (construction & facilities), sold to people who will pay (contractors who need to win work and stay insured).

---

## Features (v2 – upgraded)

- Clean, professional web interface
- Detailed job intake form tailored to real contractor workflows
- High-quality generation using GPT-4o or GPT-4o-mini
- **Company logo upload** (appears on the PDF)
- **Proper risk assessment tables** rendered in the PDF (not plain text)
- Editable output before download
- Professional PDF with page numbers, document control block, and clear disclaimer
- Company details saved in session
- Demo mode that works without an API key

---

## Quick Start

### 1. Install dependencies

```bash
cd rams_platform
pip install -r requirements.txt
```

### 2. Run the app

```bash
streamlit run app.py
```

The app will open in your browser (usually http://localhost:8501).

### 3. Add your OpenAI API key

Paste your key in the sidebar. It is only used for the current session and never stored.

---

## How to use it for your business

1. **Generate high-quality examples** using real job descriptions from tender sites or past projects.
2. Use those examples in outreach (LinkedIn, trade groups, direct messages).
3. Offer the first document free or heavily discounted in exchange for feedback + testimonial.
4. Convert users to a monthly subscription (£197–£297/month is realistic for unlimited or high-volume use).
5. As volume grows, add a lightweight review step (you or a VA) and eventually productise further.

---

## Customisation ideas (next steps)

- Add user accounts + document history (Supabase / Firebase is easy)
- Train / few-shot on the client’s previous approved RAMS for better consistency
- Brand the PDF further (colours, footer contact details)
- Add a simple credit / subscription system (Stripe)
- Multi-language or additional document types (COSHH assessments, lifting plans, etc.)
- Simple login + saved company profiles

---

## Legal note

This tool assists competent persons in producing documents. The final document must still be reviewed and approved by someone competent for the work. Always include your standard disclaimer.

---

Built as a practical MVP for a £100k+/year solo AI business in a boring but high-value niche.
