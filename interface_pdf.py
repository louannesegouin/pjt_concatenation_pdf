import streamlit as st
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
import io


def create_toc_pdf(titles_and_pages):
    packet = io.BytesIO()
    c = canvas.Canvas(packet, pagesize=A4)
    width, height = A4

    c.setFont("Helvetica-Bold", 20)
    c.drawString(70, height - 80, "Sommaire")

    c.setFont("Helvetica", 12)
    y = height - 130

    for title, page_num in titles_and_pages:
        c.drawString(70, y, f"{title}")
        c.drawRightString(width - 70, y, f"Page {page_num}")
        y -= 25
        if y < 50:
            c.showPage()
            y = height - 50

    c.save()
    packet.seek(0)
    return packet


def create_page_number_pdf(number):
    packet = io.BytesIO()
    c = canvas.Canvas(packet, pagesize=A4)
    width, _ = A4
    c.setFont("Helvetica", 10)
    c.drawRightString(width - 50, 30, f"Page {number}")
    c.save()
    packet.seek(0)
    return packet


st.set_page_config(page_title="PDF Merger Local", layout="centered")

st.title("Concaténation de PDFs")
st.write("Sélectionnez vos fichiers")

uploaded_files = st.file_uploader(
    "Glissez vos PDFs ici",
    type="pdf",
    accept_multiple_files=True
)

if uploaded_files:
    files_to_process = sorted(uploaded_files, key=lambda x: x.name)
    # st.write(f"{len(uploaded_files)} fichiers sélectionnés.")

    if st.button("Générer le document"):
        with st.spinner('Traitement en cours'):

            titles_and_pages = []
            current_page_num = 2

            for f in files_to_process:
                reader = PdfReader(f)
                num_pages = len(reader.pages)
                title = f.name.replace(
                    ".pdf", "").replace("_", " ")
                titles_and_pages.append((title, current_page_num))
                current_page_num += num_pages

            writer = PdfWriter()

            toc_pdf = create_toc_pdf(titles_and_pages)
            toc_reader = PdfReader(toc_pdf)
            toc_page = toc_reader.pages[0]

            num_overlay = create_page_number_pdf(1)
            toc_page.merge_page(PdfReader(num_overlay).pages[0])
            writer.add_page(toc_page)

            global_page_counter = 2

            for f in files_to_process:
                f.seek(0)
                reader = PdfReader(f)

                title = f.name.replace(".pdf", "")
                writer.add_outline_item(title, global_page_counter - 1)

                for page in reader.pages:
                    overlay_pdf = create_page_number_pdf(global_page_counter)
                    overlay_reader = PdfReader(overlay_pdf)

                    page.merge_page(overlay_reader.pages[0])

                    writer.add_page(page)
                    global_page_counter += 1

            output_stream = io.BytesIO()
            writer.write(output_stream)
            output_stream.seek(0)

            st.success("Terminé")
            st.download_button(
                label="Télécharger le PDF",
                data=output_stream,
                file_name="document_fusionne.pdf",
                mime="application/pdf"
            )
