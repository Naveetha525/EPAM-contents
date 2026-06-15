"""
Generate a sample Stage 1 presentation for SmartPark Chatbot.
"""

from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt


OUT_PATH = Path(__file__).parent.parent / "docs" / "Stage1_SmartPark_Sample.pptx"


def add_title_slide(prs: Presentation, title: str, subtitle: str):
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = title
    slide.placeholders[1].text = subtitle


def add_bullets_slide(prs: Presentation, title: str, bullets: list[str]):
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = title
    tf = slide.shapes.placeholders[1].text_frame
    tf.clear()
    for i, item in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = item
        p.level = 0
        p.font.size = Pt(22)


def add_two_column_slide(prs: Presentation, title: str, left: list[str], right: list[str]):
    slide = prs.slides.add_slide(prs.slide_layouts[5])
    slide.shapes.title.text = title

    left_box = slide.shapes.add_textbox(Inches(0.6), Inches(1.5), Inches(6.0), Inches(5.2))
    right_box = slide.shapes.add_textbox(Inches(6.8), Inches(1.5), Inches(6.0), Inches(5.2))

    left_tf = left_box.text_frame
    right_tf = right_box.text_frame

    for i, item in enumerate(left):
        p = left_tf.paragraphs[0] if i == 0 else left_tf.add_paragraph()
        p.text = item
        p.level = 0
        p.font.size = Pt(20)

    for i, item in enumerate(right):
        p = right_tf.paragraphs[0] if i == 0 else right_tf.add_paragraph()
        p.text = item
        p.level = 0
        p.font.size = Pt(20)


def main():
    prs = Presentation()

    add_title_slide(
        prs,
        "SmartPark Chatbot - Stage 1",
        "RAG-based parking assistant | May 18, 2026 to Jun 1, 2026",
    )

    add_bullets_slide(
        prs,
        "Problem and Objectives",
        [
            "Answer user parking questions accurately",
            "Support reservation workflows end-to-end",
            "Protect sensitive information with guardrails",
            "Measure retrieval quality and response performance",
        ],
    )

    add_bullets_slide(
        prs,
        "Architecture Overview",
        [
            "Streamlit UI for customer and admin interactions",
            "LangChain LCEL RAG pipeline for contextual answers",
            "ChromaDB vector store for parking knowledge base",
            "Local Ollama models for chat and embeddings",
        ],
    )

    add_two_column_slide(
        prs,
        "Stage 1 Requirements Coverage",
        [
            "RAG architecture implemented",
            "Vector DB integration completed",
            "Interactive reservation forms implemented",
            "Guardrails and PII redaction enabled",
        ],
        [
            "Evaluation: Precision@K and Recall@K",
            "Latency measurement included",
            "Automated tests via pytest",
            "Admin status workflow enabled",
        ],
    )

    add_bullets_slide(
        prs,
        "Security and Guardrails",
        [
            "Input validation and blocked-topic filtering",
            "Prompt-injection style phrase checks",
            "PII pattern detection and output sanitization",
            "Harmful-content keyword blocking",
        ],
    )

    add_bullets_slide(
        prs,
        "Reservation Features",
        [
            "Create, modify, and cancel reservation flows",
            "Zone and exact parking slot selection",
            "Duplicate slot and duplicate vehicle identity alerts",
            "Admin actions: approve, reject, cancel",
        ],
    )

    add_bullets_slide(
        prs,
        "Evaluation Snapshot",
        [
            "Metrics: Precision@K, Recall@K, retrieval latency",
            "Evaluation dataset includes key parking queries",
            "Automated report generated from script",
            "Use report for model/chunking retriever tuning",
        ],
    )

    add_bullets_slide(
        prs,
        "Testing and Quality",
        [
            "Pytest coverage across modules",
            "Storage integrity and conflict rules tested",
            "Guardrails behavior validated",
            "RAG evaluation logic unit tested",
        ],
    )

    add_bullets_slide(
        prs,
        "Next Steps",
        [
            "Add CI pipeline for tests and lint checks",
            "Add per-query evaluation export to CSV",
            "Optionally separate dynamic data into SQL",
            "Prepare final demo screenshots and repository link",
        ],
    )

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT_PATH)
    print(f"Created: {OUT_PATH}")


if __name__ == "__main__":
    main()
