import io
import os
import streamlit as st
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
import tkinter as tk
from tkinter import filedialog

st.set_page_config(page_title="Fusionner PDF", layout="wide")


# Ouvrir une fenêtre Windows pour choisir un dossier
def select_folder():
    root = tk.Tk()
    root.withdraw()
    root.wm_attributes('-topmost', 1)
    folder_path = filedialog.askdirectory(master=root)
    root.destroy()
    return folder_path


# Ajouter les numéros des pages
def create_page_number_pdf(number):
    packet = io.BytesIO()
    c = canvas.Canvas(packet, pagesize=A4)
    width, _ = A4
    c.setFont("Helvetica", 9)
    c.drawRightString(width - 50, 30, f"Page {number}")
    c.save()
    packet.seek(0)
    return packet


# Générer le sommaire
def create_toc_pdf(toc_entries):
    packet = io.BytesIO()
    c = canvas.Canvas(packet, pagesize=A4)
    width, height = A4

    c.setFont("Helvetica", 18)
    c.drawString(70, height - 70, "Sommaire")

    y = height - 110
    c.setFont("Helvetica", 11)

    for entry in toc_entries:
        indent = entry['level'] * 20
        if entry['type'] == 'folder':
            c.setFont("Helvetica-Bold", 11)
        else:
            c.setFont("Helvetica", 10)
            indent += 10

        # Affichage du titre
        text = f"{entry['name']}"
        c.drawString(70 + indent, y, text)

        # Numéro de page
        c.drawRightString(width - 70, y, f"{entry['page']}")

        if entry['type'] == 'file':
            c.setDash(1, 2)
            c.line(70 + indent + c.stringWidth(text) + 5, y, width - 100, y)
            c.setDash()

        y -= 22
        if y < 50:
            c.showPage()
            y = height - 50

    c.save()
    packet.seek(0)
    return packet


# Logique de la fonction
st.title("Concaténateur de PDFs")
st.write("Sélectionnez un dossier")

if 'folder_path' not in st.session_state:
    st.session_state.folder_path = ""

if st.button("Sélectionnez le dossier"):
    st.session_state.folder_path = select_folder()

if st.session_state.folder_path:
    # st.success(f"Dossier sélectionné : {st.session_state.folder_path}")
    st.info(f"Dossier : {st.session_state.folder_path}")

    default_name = "Document_PDF_final"
    final_name = st.text_input("Nom du fichier final", default_name)

    if st.button("Générer le PDF"):
        with st.spinner('Traitement en cours'):
            all_entries = []
            files_to_merge = []
            current_page = 2

            root_dir = st.session_state.folder_path

            for root, dirs, files in os.walk(root_dir):
                dirs.sort()
                files.sort()

                rel_path = os.path.relpath(root, root_dir)
                level = 0 if rel_path == "." else rel_path.count(os.sep) + 1

                if rel_path != ".":
                    folder_name = os.path.basename(root)
                    all_entries.append({
                        'type': 'folder',
                        'level': level - 1,
                        'name': folder_name.upper(),
                        'page': current_page
                    })

                # Ajouter les fichiers PDF de ce dossier
                for file in files:
                    if file.lower().endswith(".pdf"):
                        path = os.path.join(root, file)
                        reader = PdfReader(path)
                        num_pages = len(reader.pages)

                        all_entries.append({
                            'type': 'file',
                            'level': level,
                            'name': file,
                            'page': current_page
                        })

                        files_to_merge.append((path, file))
                        current_page += num_pages

            # Création du PDF final
            writer = PdfWriter()

            toc_stream = create_toc_pdf(all_entries)
            writer.append(toc_stream)

            page_count = 2
            for path, filename in files_to_merge:
                reader = PdfReader(path)
                writer.add_outline_item(filename, page_count - 1)

                for page in reader.pages:
                    stamp_stream = create_page_number_pdf(page_count)
                    stamp_reader = PdfReader(stamp_stream)
                    page.merge_page(stamp_reader.pages[0])

                    writer.add_page(page)
                    page_count += 1

            # Sortie finale
            output_stream = io.BytesIO()
            writer.write(output_stream)
            output_stream.seek(0)

            if not final_name.strip():
                final_name = default_name
            final_finalname = f"{final_name}.pdf"

            st.success("Terminé")
            st.download_button(
                label=f"Télécharger {final_finalname}",
                data=output_stream,
                file_name=final_finalname,
                mime="application/pdf"
            )
