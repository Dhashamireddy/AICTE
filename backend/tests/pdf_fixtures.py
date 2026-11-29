"""Builds a small FAKE handbook PDF for tests. Nothing here is real AICTE content."""
import pymupdf

HEADER = "Test Handbook 2030"


def make_test_pdf(path: str) -> str:
    doc = pymupdf.open()

    def add_page(paragraphs, footer=None, header=True, sideways=False):
        page = doc.new_page(width=595, height=842)
        if header:
            page.insert_text((50, 40), HEADER, fontsize=10)
        y = 120
        for text in paragraphs:
            if sideways:
                page.insert_text((300, 700 - (y - 120)), text, fontsize=10, rotate=90)
            else:
                page.insert_text((50, y), text, fontsize=10)
            y += 40
        if footer:
            page.insert_text((290, 815), footer, fontsize=10)

    add_page(["Test Handbook cover page"], header=False)                       # PDF 1: cover, no number
    add_page(["Preface text that is not part of any chapter."], footer="i")    # PDF 2: roman number
    add_page(                                                                  # PDF 3: printed "1"
        ["CHAPTER-I Grant of Approval for New Institution", "1.1 Introduction",
         "The institution shall provide classrooms as described.",
         "The institution shall provide laboratories as described."],
        footer="1",
    )
    add_page(["1.2 Timeline", "Applications are invited through a public notice."], footer="2")  # PDF 4
    add_page(["Sideways table 0.05 0.15 Nil 0.25 0.50 and more numbers"], footer="3", sideways=True)  # PDF 5
    add_page(["1.3 Documents", "Documents must be uploaded online."])         # PDF 6: number missing
    add_page(["ANNEXURE-1 Documents to be uploaded", "List of documents to submit."], footer="5")  # PDF 7
    doc.save(path)
    doc.close()
    return path