from s307_pdf6 import s307_pdf

file_path = 'Data/방정환-제일짧은동화.pdf'
pdf_parser = s307_pdf(file_path)

pdf_parser.get_header()
pdf_parser.get_startxref()
pdf_parser.get_xref()
pdf_parser.get_trailer()
# pdf_parser.find_obj(5, 0)
pdf_parser.find_obj(5, 0).decode(tounicode_obj_num=13).gui()