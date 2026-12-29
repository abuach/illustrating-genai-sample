"""Build the online project sample of Illustrating Generative AI.

Copies the preface and Chapter 1 out of the book's repository, adapts them for
the web, and writes the finished site to docs/ for GitHub Pages. The book itself
is only read. Run it with the book's environment, from this folder:

    ../illustrating-genai/.venv/bin/python build.py
"""
import argparse, base64, json, os, re, shutil, subprocess, sys
from pathlib import Path
from urllib.parse import urlparse

import yaml

SAMPLE = Path(__file__).resolve().parent
BOOK = SAMPLE.parent / "illustrating-genai/books/igai"
OUT, DOCS = SAMPLE / "chapters", SAMPLE / "docs"
CHAPTERS = ["front", "intro"]
SITE_URL = "https://abuach.github.io/illustrating-genai-sample"
BOOKS_URL = "https://books.google.com/books?vid=ISBN9783032368874"
END_NOTE = f"""```{{important}} This is the end of the project sample
The next chapter, Prompting, is in the full book, which will be [available online soon]({BOOKS_URL}). For more information about the book, email me at [abuahchu@gmail.com](mailto:abuahchu@gmail.com).
```"""


def unlink_missing(text):
    """Turn links to chapters the sample doesn't have into plain text."""
    return re.sub(
        r"\[([^\]]+)\]\(#chap:(\w+)\)",
        lambda m: m[0] if m[2] in CHAPTERS else m[1], text)


def number_citations(text):
    """Bracketed numbers for single citations, as in the PDF. The multi-key
    ones in these two chapters are written to be read as names, so they stay."""
    return re.sub(r"\{cite\}(`[^`,]+`)", r"{cite:p}\1", text)


def markdown(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text}


def convert(name, alts):
    nb = json.loads((BOOK / f"chapters/{name}.ipynb").read_text())
    alts, cells = iter(alts), []
    for cell in nb["cells"]:
        text = "".join(cell["source"])
        if cell["cell_type"] == "markdown":
            # figures: copy the image over and give it its alt text
            for path in re.findall(r"```\{figure\} (\S+)\n", text):
                (OUT / path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(BOOK / "chapters" / path, OUT / path)
                text = text.replace(f"{{figure}} {path}\n",
                                    f"{{figure}} {path}\n:alt: {next(alts)}\n")
            text = text.replace("# The Prediction Machine\n", "# Chapter 1: The Prediction Machine\n", 1)
            cells.append(markdown(number_citations(unlink_missing(text))))
            continue
        # code: drop the PDF build's box marker, then move each picture out of
        # the output into a markdown image so it can carry alt text
        cell["source"] = re.sub(r"\A##(user|system|eval)\n", "", text)
        cell["metadata"] = {"tags": cell["metadata"].get("tags", [])}
        outputs, images = [], []
        for out in cell["outputs"]:
            png = out.get("data", {}).get("image/png")
            if not png:
                outputs.append(out)
                continue
            file = OUT / f"images/{name}-{len(cells):02}.png"
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(base64.b64decode("".join(png)))
            images.append(markdown(
                f"```{{image}} images/{file.name}\n:alt: {next(alts)}\n"
                ":align: center\n```"))
        cell["outputs"] = outputs
        cells += [cell, *images]
    leftover = list(alts)
    assert not leftover, f"{name}: {len(leftover)} alt texts had no image"
    if name == CHAPTERS[-1]:
        cells.append(markdown(END_NOTE))
    nb["cells"] = cells
    (OUT / f"{name}.ipynb").write_text(
        json.dumps(nb, ensure_ascii=False, indent=1) + "\n")


def clean_site(html, url):
    """Swap MyST's local paths and localhost address for the public ones."""
    for file in html.rglob("*"):
        if file.suffix in {".html", ".json", ".xml", ".txt", ".xsl"}:
            text = file.read_text()
            new = text.replace(f"{SAMPLE}/", "")
            new = re.sub(r"http://localhost:\d+", url, new)
            # link previews need the cover's full address
            new = re.sub(r'(property="og:image" content=")/[^/]+', rf"\g<1>{url}", new)
            if new != text:
                file.write_text(new)
    (html / ".nojekyll").touch()  # serve MyST's files as they are


def cited_references():
    """Only the bibliography entries these chapters cite, not the whole book's."""
    text = "".join(f.read_text() for f in OUT.glob("*.ipynb"))
    keys = {k.strip() for group in re.findall(r"\{cite[^}]*\}`([^`]+)`", text)
            for k in group.split(",")}
    entries = re.split(r"\n(?=@)", (BOOK / "references.bib").read_text())
    kept = [e.strip() for e in entries
            if (m := re.match(r"\s*@\w+\{([^,]+),", e)) and m[1].strip() in keys]
    assert len(kept) == len(keys), f"{len(keys)} works cited, {len(kept)} found"
    (SAMPLE / "references.bib").write_text("\n\n".join(kept) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--site-url", default=SITE_URL, help="address it will live at")
    args = ap.parse_args()
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    alts = yaml.safe_load((BOOK / "alt_texts.yml").read_text())
    for name in CHAPTERS:
        convert(name, [" ".join(a["alt"].split()) for a in alts[name]])
    cited_references()
    html = SAMPLE / "_build/html"
    for stale in [html, SAMPLE / "_build/site"]:
        shutil.rmtree(stale, ignore_errors=True)
    myst = Path(sys.executable).parent / "myst"
    base = urlparse(args.site_url).path.rstrip("/")
    subprocess.run([str(myst), "build", "--html"], cwd=SAMPLE,
                   env={**os.environ, "BASE_URL": base}, check=True)
    clean_site(html, args.site_url.rstrip("/"))
    shutil.rmtree(DOCS, ignore_errors=True)
    shutil.copytree(html, DOCS)


if __name__ == "__main__":
    main()
