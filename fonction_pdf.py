import os
from pypdf import PdfWriter, PdfReader
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4


def create_toc_pages(output_path, titles_and_pages):
    c = canvas.Canvas(output_path, pagesize=A4)
    width, height = A4

    c.setFont("Helvetica-Bold", 20)
    c.drawString(100, height - 100, "Sommaire")

    c.setFont("Helvetica", 12)
    y_position = height - 150

    for title, page_num in titles_and_pages:
        text = f"{title} ...................... page {page_num}"
        c.drawString(100, y_position, text)
        y_position -= 30

    c.save()


def merge_pdfs_with_toc(folder_path, output_filename):
    merger = PdfWriter()
    pdf_files = [f for f in os.listdir(folder_path) if f.endswith('.pdf')]

    if not pdf_files:
        print("Aucun fichier PDF trouvé")
        return

    titles_and_pages = []
    current_page = 2

    temp_merger = PdfWriter()
    for filename in pdf_files:
        path = os.path.join(folder_path, filename)
        reader = PdfReader(path)
        num_pages = len(reader.pages)

        title = filename.replace(".pdf", "").replace("_", " ")
        titles_and_pages.append((title, current_page))

        current_page += num_pages

    toc_filename = "temp_toc.pdf"
    create_toc_pages(toc_filename, titles_and_pages)

    merger.append(toc_filename)

    for filename, (title, page_num) in zip(pdf_files, titles_and_pages):
        path = os.path.join(folder_path, filename)
        merger.append(path, outline_item=title)

    with open(output_filename, "wb") as output_pdf:
        merger.write(output_pdf)

    os.remove(toc_filename)
    print(f"Le fichier a été généré")


merge_pdfs_with_toc("./pdfs", "document_final.pdf")
