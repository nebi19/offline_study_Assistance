# Textbooks

Put the textbook PDFs here. They are **not** in the git repository because
they are copyrighted; this folder is git-ignored except for this file.

`books.json` (in the project root) says which file belongs to which grade and
where each unit and section starts. The demo uses:

| File name expected here | Book | Where to get it |
| --- | --- | --- |
| `grade7-mathematics-new-curriculum.pdf` | Mathematics Student Textbook, Grade 7 (new curriculum, Addis Ababa City Administration Education Bureau) | [kehulum.com](https://kehulum.com/student-textbook/new/grade-7/mathematics) |
| `grade8-mathematics-cleaned.pdf` | Mathematics Student Textbook, Grade 8 (Ministry of Education, GEQIP edition, old curriculum; units 1–7) | [kehulum.com](https://kehulum.com/student-textbook/old/grade-8/mathematics), then cleaned (see below) |

Download them with:

```bash
curl -L -o textbooks/grade7-mathematics-new-curriculum.pdf \
  "https://kehulum.com/books_asset/books_89/collection/grade-7-mathematics-new-curriculum--student-textbook-kehulumcom1753014402b995.pdf"
curl -L -o textbooks/grade8-mathematics-old-curriculum.pdf \
  "https://kehulum.com/bfile_asset/books_105/collection/grade-8-mathematics-old-curriculum--student-textbook-kehulumcom17544857783070.pdf"
```

The Grade 8 download has 32 pages of a civics textbook in the middle (PDF
pages 136–167). Remove them, so that PDF pages match the printed pages:

```bash
uv run python -c '
import pymupdf
doc = pymupdf.open("textbooks/grade8-mathematics-old-curriculum.pdf")
doc.delete_pages(135, 166)  # counted from 0
doc.save("textbooks/grade8-mathematics-cleaned.pdf", garbage=3, deflate=True)
'
```

To add another book, put its PDF here and add an entry to `books.json` with
its units, sections and printed start pages (from the book's table of
contents), and `page_offset` = PDF page number − printed page number.
Then run `scripts/setup.sh` again.
