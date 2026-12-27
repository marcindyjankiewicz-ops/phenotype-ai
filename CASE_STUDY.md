
Clinical Background & Origin of Phenotype AI (Fenotyp)

Author: Marcin Dyjankiewicz (Independent Researcher, Bournemouth, UK)
Date: December 27, 2026
Project Scope: Non-Commercial Research Prototype, Local-First Clinical Research & Primary Care Administrative Assistant

1. Executive Summary

Phenotype AI (Fenotyp) is a lightweight, privacy-first (Local-First) Python research and workflow assistant born out of a thirty-five-year diagnostic journey. Rather than relying on cloud-based data sharing, the software enables clinicians, independent researchers, and General Practice (GP) administrative teams to synthesize fragmented longitudinal records locally.
The tool emerged directly from resolving two overlapping, decades-long somatic conditions that had remained disconnected across standard primary and secondary care pathways:
1. A large, 5-centimeter Zenker’s diverticulum (successfully resolved via open transcervical diverticulectomy on November 25, 2026).
2. A 35-year history of refractory Chronic Spontaneous Urticaria (CSU) and systemic vascular-metabolic dysfunction linked to an occult Citrobacter braakii infection.

2. The Diagnostic Challenge: Fragmented Records Across Specialties

For over three decades, routine serological and skin-prick allergy tests failed to identify the underlying trigger of persistent CSU. Simultaneously, progressive mechanical swallowing symptoms and vasovagal episodes caused by a developing pharyngeal pouch (Zenker’s diverticulum) were managed across separate clinical silos—frequently misclassified as simple acid reflux or isolated upper digestive complaints.
In late 2025, an acute drug-induced hypersensitivity reaction (consistent with DRESS syndrome) required emergency admission to the Accident & Emergency (A&E) department in Bournemouth. This event highlighted a critical vulnerability in modern healthcare delivery: when a patient’s medical timeline spans decades and multiple specialties, crucial cross-disciplinary patterns are easily lost in administrative fragmentation.

3. Turning Point: Human–AI Analytical Synthesis

During 2026, while preparing for definitive surgical repair of the 5-centimeter Zenker’s diverticulum, large language models (LLMs) were utilized as a structured analytical sounding board to cross-reference decades of clinical letters, laboratory panels, and symptom timelines.
When a targeted microbiological swab isolated Citrobacter braakii, structured Human–AI synthesis connected this Gram-negative pathogen to several previously unexplained systemic findings:
• Chronic Spontaneous Urticaria (CSU): Driven by persistent bacterial endotoxemia (LPS) and continuous histamine/mast-cell activation.
• Subclinical Vascular Dysregulation: Long-standing, painless non-ischemic (high-flow) priapism symptoms and transient neuro-optical spatial disorientation (dysmetria) linked to chronic endothelial inflammation.
• Hematological & Metabolic Depletion: Concurrent depletion of vitamin B12 (requiring intramuscular hydroxocobalamin therapy) and ferritin (consistent with chronic intestinal mucosal inflammation and hepcidin-mediated iron restriction), alongside atypical vitamin D metabolite patterns.

Post-Eradication Outcomes

Following targeted antibiotic eradication of Citrobacter braakii and definitive surgical excision of the Zenker’s diverticulum in November 2026:
• Dermatological & Vascular Reset: Complete resolution of chronic urticarial flares, non-ischemic vascular symptoms, and neuro-optical lens adaptation issues (verified during real-world testing on November 5, 2026).
• Laboratory Monitoring: Follow-up NHS urine microscopy (December 11, 2026) confirmed the absence of active urinary tract inflammation or infection (white cell count at 1 × 10⁶/L). Formal stool and urine bacterial cultures are scheduled for January 2027 to provide definitive microbiological confirmation of clearance.

4. From Case Study to Non-Commercial Research Prototype Software: Dual-Mode Architecture

Experiencing firsthand how easily critical diagnostic letters, test results, and specialist referrals can become disorganized within busy primary care environments led to the development of Phenotype AI (Fenotyp).
Built in Python using local language and vision models (such as Bielik 11B, Llama 3, and MiniCPM-V) alongside optional API integration, Fenotyp is designed strictly as a Non-Commercial Research Prototype support tool operating under a dual-profile architecture:
1. Clinical Research & PPI Mode (start_research.py): Assists medical researchers, clinicians, and Patient and Public Involvement (PPI) groups in mapping longitudinal symptom timelines, identifying cross-specialty literature links, and structuring case hypotheses locally without exposing patient data to external servers.
2. GP Surgery Administrative Mode (start_admin.py): Helps primary care administrative staff and medical secretaries organize incoming hospital correspondence, flag discrepancies in patient records, and structure clear, chronological referral summaries.

5. Disclaimer

Phenotype AI (Fenotyp) is an independent, non-commercial software project created for educational, research, and administrative workflow support. It is not a certified medical device and does not replace professional clinical judgment, laboratory diagnostics, or specialist medical care.