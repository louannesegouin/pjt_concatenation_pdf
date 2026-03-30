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


st.set_page_config(page_title="PDF Merger Local", layout="centered")

st.title("Concaténation de PDFs")
st.write("Sélectionnez vos fichiers")

uploaded_files = st.file_uploader(
    "Glissez vos PDFs ici",
    type="pdf",
    accept_multiple_files=True
)

if uploaded_files:
    st.write(f"{len(uploaded_files)} fichiers sélectionnés.")

    if st.button("Générer le document"):
        with st.spinner('Traitement en cours'):
            merger = PdfWriter()
            titles_and_pages = []
            current_page = 2

            for uploaded_file in uploaded_files:
                reader = PdfReader(uploaded_file)
                num_pages = len(reader.pages)

                title = uploaded_file.name.replace(
                    ".pdf", "").replace("_", " ")
                titles_and_pages.append((title, current_page))
                current_page += num_pages

            toc_pdf_stream = create_toc_pdf(titles_and_pages)

            merger.append(toc_pdf_stream)

            for uploaded_file, (title, _) in zip(uploaded_files, titles_and_pages):
                uploaded_file.seek(0)
                merger.append(uploaded_file, outline_item=title)

            output_stream = io.BytesIO()
            merger.write(output_stream)
            output_stream.seek(0)

            st.success("Terminé")

            st.download_button(
                label="Télécharger le PDF",
                data=output_stream,
                file_name="document_fusionne.pdf",
                mime="application/pdf"
            )
