import io
import os
import streamlit as st
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
import tkinter as tk
from tkinter import filedialog
from datetime import datetime


# Configuration de la page
st.set_page_config(page_title="Portail d'Outils", layout="wide")

if 'page' not in st.session_state:
    st.session_state.page = "Accueil"


# Ouvrir une fenêtre Windows pour choisir un dossier
def select_folder():
    root = tk.Tk()
    root.withdraw()
    root.wm_attributes('-topmost', 1)
    folder_path = filedialog.askdirectory(master=root)
    root.destroy()
    return folder_path


# Ajouter les numéros des pages
def create_page_number_pdf(number, width, height):
    packet = io.BytesIO()
    c = canvas.Canvas(packet, pagesize=(width, height))
    c.setFont("Helvetica", 9)
    c.drawRightString(width - 50, 30, f"Page {number}")
    c.save()
    packet.seek(0)
    return packet


# Création de la page de garde
def create_style_page(title, subtitle=None, template_file=None):
    packet = io.BytesIO()

    width, height = A4

    if template_file:
        template_file.seek(0)
        temp_reader = PdfReader(template_file)
        page = temp_reader.pages[0]
        width = float(page.mediabox.width)
        height = float(page.mediabox.height)
    c = canvas.Canvas(packet, pagesize=(width, height))

    # Design de la page de garde
    c.setFont("Helvetica-Bold", 24)
    c.drawCentredString(width/2, height/2 +
                        (20 if subtitle else 0), title.upper())

    if subtitle:
        c.setFont("Helvetica", 14)
        c.drawCentredString(width / 2, height / 2 - 20, subtitle)

    c.save()
    packet.seek(0)

    overlay_pdf = PdfReader(packet)
    overlay_page = overlay_pdf.pages[0]

    if template_file:
        template_file.seek(0)
        base_pdf = PdfReader(template_file)
        base_page = base_pdf.pages[0]
        base_page.merge_page(overlay_page)
        return base_page
    else:
        return overlay_page


# Générer le sommaire
def create_toc_pdf(toc_entries):
    packet = io.BytesIO()
    c = canvas.Canvas(packet, pagesize=A4)
    width, height = A4

    c.setFont("Helvetica", 18)
    c.drawString(70, height - 70, "Sommaire")

    y = height - 110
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
            text_width = c.stringWidth(text)
            c.line(70 + indent + text_width + 5, y, width - 100, y)
            c.setDash()

        y -= 22
        if y < 50:
            c.showPage()
            y = height - 50

    c.save()
    packet.seek(0)
    return packet


# Barre de navigation
def navigation_bar():
    st.markdown("""
        <style>
            .nav-container {
            display : flex; 
            background-color: #f0F2F6
            padding: 10px;
            border-radius: 10px;
            margin-bottom: 25px
            }
        <style>
    """, unsafe_allow_html=True)

    cols = st.columns([1, 2, 8])
    with cols[0]:
        if st.button("Accueil"):
            st.session_state.page = "Accueil"
            st.rerun()
    with cols[1]:
        if st.button("Concaténateur PDF"):
            st.session_state.page = "PDF"
            st.rerun()
    st.divider()


# Page accueil
def show_home():
    st.title("Portail Outils")
    st.markdown("---")
    col1, col2, col3 = st.columns(3)

    with col1:
        st.subheader("Concaténateur PDF")
        if st.button("Ouvrir"):
            st.session_state.page = "PDF"
            st.rerun()

    with col2:
        st.subheader("Regroupement des plans")

    with col3:
        st.subheader("autre")


# Interface de la page concaténateur PDF
def show_pdf_tool():
    col1, col2 = st.columns(2)

    with col1:
        st.title("Concaténateur de PDFs")
        st.write("Sélectionnez un dossier")

        if 'folder_path' not in st.session_state:
            st.session_state.folder_path = ""

        if st.button("Sélectionnez le dossier"):
            st.session_state.folder_path = select_folder()

    with col2:
        cover_template = st.file_uploader(
            "Glissez un template PDF ici", type="pdf")

    # Logique de la fonction
    if st.session_state.folder_path:
        # st.success(f"Dossier sélectionné : {st.session_state.folder_path}")
        st.info(f"Dossier : {st.session_state.folder_path}")

        default_name = "Document_PDF_final"
        final_name = st.text_input("Nom du fichier final", default_name)

        if st.button("Générer le PDF"):
            with st.spinner('Traitement en cours'):
                writer = PdfWriter()
                all_entries = []
                pages_to_add = []
                current_page_num = 3

                for root, dirs, files in os.walk(st.session_state.folder_path):
                    dirs.sort()
                    files.sort()

                    rel_path = os.path.relpath(
                        root, st.session_state.folder_path)
                    level = 0 if rel_path == "." else rel_path.count(
                        os.sep) + 1

                    # S'il s'agit d'un chapitre, on ajoute une page de garde
                    if rel_path != ".":
                        folder_name = os.path.basename(root)
                        all_entries.append({
                            'type': 'folder', 'level': level - 1,
                            'name': folder_name.upper(),
                            'page': current_page_num
                        })
                        pages_to_add.append(
                            ('intercalaire', folder_name.upper(), None))
                        current_page_num += 1

                    # Ajout des fichiers du dossier
                    for file in files:
                        if file.lower().endswith(".pdf"):
                            path = os.path.join(root, file)
                            reader = PdfReader(path)
                            num_p = len(reader.pages)
                            all_entries.append({
                                'type': 'file',
                                'level': level,
                                'name': file,
                                'page': current_page_num
                            })
                            pages_to_add.append(('pdf', file, path))
                            current_page_num += num_p

                # Construction PDF
                # Ajout de la page de garde
                date_str = datetime.now().strftime("%d/%m/%Y")
                writer.add_page(create_style_page(
                    final_name, f"{date_str}", cover_template))

                # Ajout sommaire
                writer.append(create_toc_pdf(all_entries))

                # Ajout page de transition
                global_idx = 3
                for p_type, p_title, p_path in pages_to_add:
                    if p_type == 'intercalaire':
                        inter_page = create_style_page(
                            (p_title), None, cover_template)
                        stamp = create_page_number_pdf(global_idx, float(
                            inter_page.mediabox.width), float(inter_page.mediabox.height))
                        inter_page.merge_page(PdfReader(stamp).pages[0])
                        writer.add_page(inter_page)
                        writer.add_outline_item("{p_title}", global_idx - 1)
                        global_idx += 1
                    else:
                        reader = PdfReader(p_path)
                        writer.add_outline_item(p_title, global_idx - 1)
                        for page in reader.pages:
                            pw, ph = float(page.mediabox.width), float(
                                page.mediabox.height)
                            stamp = create_page_number_pdf(global_idx, pw, ph)
                            page.merge_page(PdfReader(stamp).pages[0])
                            writer.add_page(page)
                            global_idx += 1

                # Téléchargement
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
                    mime="application/pdf")


# Logique d'affichage
navigation_bar()

if st.session_state.page == "Accueil":
    show_home()
elif st.session_state.page == "PDF":
    show_pdf_tool()
