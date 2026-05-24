"""
Generate sample documents (as .txt files) for testing the pipeline.
Run: python generate_samples.py
Creates 12 files in the documents/ folder:
  4 Invoices, 4 Resumes, 3 Utility Bills, 1 Other
"""

from pathlib import Path

DOCS = {
    "invoice_1.txt": """\
ACME Corporation
123 Business Ave, New York, NY 10001
Tel: +1-212-555-0100 | billing@acme.com

INVOICE

Invoice No.: INV-2025-001
Invoice Date: January 5, 2025
Due Date: February 5, 2025

Bill To:
Tech Solutions Ltd.
456 Client Street, San Francisco, CA 94102

Payment Terms: Net 30

Item                     Qty    Unit Price    Total
--------------------------------------------------
Software License          2      $500.00     $1,000.00
Annual Support Plan       1      $250.00       $250.00
Setup & Configuration     1      $100.00       $100.00
--------------------------------------------------
Subtotal                                    $1,350.00
Tax (10%)                                     $135.00
--------------------------------------------------
Total Amount                                $1,485.00

Bank Transfer: First National Bank | Account: 9876543210 | Routing: 021000021
""",

    "invoice_2.txt": """\
Blue Sky Services Inc.
789 Commerce Blvd, Chicago, IL 60601

Invoice Number: INV-8842
Date: March 12, 2025

From: Blue Sky Services Inc.
To: Green Valley Retail Co.

Description                  Amount
---------------------------------
Consulting Services (20 hrs)  $3,000.00
Travel Expenses                 $450.00
Materials & Supplies            $220.50
---------------------------------
Subtotal                      $3,670.50
VAT (8%)                        $293.64
Grand Total                   $3,964.14

Payment due within 30 days of invoice date.
Please reference invoice number INV-8842 when remitting payment.
""",

    "invoice_3.txt": """\
NOVA Digital Agency
Suite 400, 55 Tech Park, Austin, TX 78701
nova@digitalagency.com

TAX INVOICE

Invoice #: ND-20250318
Date: 18 March 2025
Due: 17 April 2025

Purchase Order: PO-1122

Billed To:
StartUp Ventures LLC
900 Innovation Drive, Austin, TX 78702

Services Rendered:
  - Website Redesign Package    $2,500.00
  - SEO Optimization (3 months) $1,200.00
  - Social Media Campaign         $800.00

Subtotal: $4,500.00
Discount (5%): -$225.00
Tax (8.25%): $350.44
Total Amount Due: $4,625.44

Terms: Payment within 30 days. Late fee 1.5% per month.
""",

    "invoice_4.txt": """\
Global Supply Co.
P.O. Box 2200, Houston, TX 77002

INVOICE

Invoice Number: GS-20250422
Company: Global Supply Co.
Date: April 22, 2025
Payment Terms: Net 15

Ship To: Desert Bloom Landscaping
4321 Garden Way, Phoenix, AZ 85001

Products:
  Irrigation Pipes (100m)    $800.00
  Sprinkler Heads (50 units) $350.00
  Fertilizer Mix (20kg)      $240.00

Subtotal:    $1,390.00
Shipping:      $85.00
Total Amount: $1,475.00

Please remit payment to: globalsuply@finance.com
""",

    "resume_john_doe.txt": """\
John Doe
john.doe@email.com | 212-555-0198 | LinkedIn: linkedin.com/in/johndoe
New York, NY

OBJECTIVE
Experienced software engineer seeking senior engineering roles in fintech.

EDUCATION
B.Sc. Computer Science — Columbia University, 2014

WORK EXPERIENCE

Senior Software Engineer — Goldman Sachs, New York
2019 – Present
  - Led migration of legacy trading platform to microservices architecture.
  - Reduced system latency by 40% through caching optimization.

Software Engineer — JP Morgan Chase, New York
2016 – 2019
  - Built RESTful APIs for retail banking portal serving 2M+ users.
  - Collaborated with QA on automated testing pipelines.

Junior Developer — CodeCraft Inc., New York
2014 – 2016
  - Developed internal tools in Python and JavaScript.

SKILLS
Python, Java, Go, Kubernetes, Docker, PostgreSQL, Redis, AWS

CERTIFICATIONS
AWS Certified Solutions Architect (2022)
""",

    "resume_sara_khan.txt": """\
Sara Khan
sara.khan@gmail.com | +1-415-555-0772 | GitHub: github.com/sarakhan
San Francisco, CA

SUMMARY
Data scientist with 7 years of experience in machine learning and NLP.
Passionate about turning data into actionable business insights.

EDUCATION
M.Sc. Data Science — Stanford University, 2017
B.Sc. Mathematics — UC Berkeley, 2015

EXPERIENCE

Lead Data Scientist — DataTech AI, San Francisco
2020 – Present
  - Built recommendation engine increasing engagement by 35%.
  - Deployed NLP models for customer support automation.

Data Scientist — Analytics Corp, Palo Alto
2017 – 2020
  - Developed churn prediction models with 92% accuracy.
  - Created A/B testing framework for product teams.

SKILLS
Python, R, TensorFlow, PyTorch, Scikit-learn, SQL, Spark, Tableau

REFERENCES
Available upon request.
""",

    "resume_ali_hassan.txt": """\
Ali Hassan
ali.hassan@outlook.com | 0300-1234567 | Lahore, Pakistan

CURRICULUM VITAE

PROFILE
Mechanical engineer with 4 years of experience in manufacturing and quality control.

EDUCATION
B.Eng. Mechanical Engineering — University of Engineering & Technology, Lahore, 2019

EMPLOYMENT HISTORY

Quality Control Engineer — National Motors Ltd., Lahore
2021 – Present
  - Supervised QC processes for assembly line of 500+ units/day.
  - Reduced defect rate by 18% through Six Sigma methodology.

Junior Engineer — AutoTech Pakistan, Karachi
2019 – 2021
  - Assisted in design and prototype testing of automotive components.
  - Prepared technical documentation for ISO certification.

SKILLS
AutoCAD, SolidWorks, MATLAB, Six Sigma (Green Belt), MS Office

CERTIFICATIONS
ISO 9001 Internal Auditor (2022)
""",

    "resume_emily_clark.txt": """\
Emily Clark
emily.clark@protonmail.com | (617) 555-0321
Boston, MA | linkedin.com/in/emilyclark

PROFESSIONAL EXPERIENCE

Marketing Manager — BrightBrand Agency, Boston
2018 – Present
  - Managed $2M annual marketing budget across digital channels.
  - Grew organic traffic by 120% in 18 months via SEO and content strategy.

Marketing Specialist — MediaPulse Inc., Cambridge
2015 – 2018
  - Executed email marketing campaigns with 28% average open rate.
  - Coordinated events for 500+ attendees.

EDUCATION
B.A. Communications — Boston University, 2015

SKILLS
Google Analytics, HubSpot, Salesforce, Adobe Creative Suite, SEO, Copywriting

REFERENCES
Available on request.
""",

    "utility_bill_1.txt": """\
PowerGrid Energy Solutions
Customer Service: 1-800-555-POWER | powergrid.com

ELECTRICITY BILL

Account Number: PG-447-2210-09
Service Address: 22 Maple Street, Denver, CO 80203
Billing Period: January 1, 2025 – January 31, 2025
Bill Date: February 2, 2025

Meter Reading:
  Previous Reading: 14,320 kWh
  Current Reading:  14,720 kWh
  Usage:              400 kWh

Charges:
  Energy Charge (400 kWh × $0.12)   $48.00
  Distribution Fee                   $8.50
  Taxes & Regulatory Fees            $4.20

Amount Due: $60.70
Due Date: February 20, 2025

Pay online at powergrid.com or call 1-800-555-POWER.
""",

    "utility_bill_2.txt": """\
ClearWater Municipal Utility District
P.O. Box 5500, Seattle, WA 98101

WATER & SEWER BILL

Account No.: CW-00881-44
Customer: Robert & Linda Thompson
Service Address: 5 Pine Avenue, Seattle, WA 98102
Billing Period: Dec 1, 2024 – Dec 31, 2024
Statement Date: January 3, 2025

Usage:
  Water Consumed: 8,200 gallons
  Sewer (estimated): 7,800 gallons

Current Charges:
  Water Service               $32.50
  Sewer Service               $28.00
  Stormwater Fee               $5.75
  Previous Balance             $0.00

Amount Due: $66.25
Due Date: January 24, 2025

Assistance programs available. Visit clearwater.gov/assist.
""",

    "utility_bill_3.txt": """\
SunState Gas & Electric
1000 Energy Blvd, Phoenix, AZ 85004

COMBINED UTILITY BILL

Account Number: SS-88112-C
Name: Maria Gonzalez
Address: 78 Desert Rose Lane, Scottsdale, AZ 85251
Service Period: February 1, 2025 – February 28, 2025

Electricity:
  Usage: 620 kWh
  Charge: $74.40

Natural Gas:
  Usage: 32 therms
  Charge: $38.40

Fixed Charges:
  Meter Rental            $3.00
  Environmental Fee       $2.10
  State Tax               $5.79

Amount Due: $123.69
Due Date: March 18, 2025

Paperless billing available at sunstateenergy.com
""",

    "other_contract.txt": """\
SERVICE AGREEMENT

This Service Agreement ("Agreement") is entered into as of March 1, 2025,
between Horizon Consulting Group ("Service Provider") and Pinnacle Corp ("Client").

1. SCOPE OF SERVICES
The Service Provider agrees to deliver strategic business consulting services
including market analysis, process optimization, and executive advisory.

2. TERM
This Agreement commences on March 1, 2025 and continues for 12 months unless
terminated earlier per Section 6.

3. FEES
The Client agrees to pay a monthly retainer of $5,000, invoiced on the first of each month.

4. CONFIDENTIALITY
Both parties agree to maintain strict confidentiality regarding all proprietary
business information disclosed during the term of this Agreement.

5. INTELLECTUAL PROPERTY
All deliverables produced under this Agreement shall be the sole property of the Client.

6. TERMINATION
Either party may terminate this Agreement with 30 days written notice.

7. GOVERNING LAW
This Agreement shall be governed by the laws of the State of Delaware.

IN WITNESS WHEREOF, the parties have executed this Agreement as of the date first written above.

Horizon Consulting Group                Pinnacle Corp
_____________________                   _____________________
Signature                               Signature
""",
}


def main():
    out_dir = Path("documents")
    out_dir.mkdir(exist_ok=True)
    for filename, content in DOCS.items():
        (out_dir / filename).write_text(content, encoding="utf-8")
        print(f"  Created: {filename}")
    print(f"\n✓ {len(DOCS)} sample documents written to '{out_dir}/'")


if __name__ == "__main__":
    main()
