import json

from rag.chunking import chunk_documents, split_text
from rag.ingestion import classify, corpus_fingerprint, extract_zip, load_documents
from rag.retriever import Retriever


def test_corpus_classification(settings):
    docs = load_documents(settings.paths.corpus)
    keys = {d.meta["key"] for d in docs}
    assert keys == {"wade2015", "peter2018", "elia2024"}
    ex = list(settings.paths.examples.glob("*.pdf"))[0]
    assert classify(ex)[0] == "business_input"       # Bikeshop is input, not knowledge


def test_chunking_keeps_metadata_and_size():
    chunks = split_text("Para one. " * 200 + "\n\n" + "Para two is here. " * 100, 900, 150)
    assert chunks and all(len(c) <= 1200 for c in chunks)


def test_chunk_documents_metadata(settings):
    ch = chunk_documents(load_documents(settings.paths.corpus), 900, 150)
    assert len(ch) > 50 and all(c.citation and c.page > 0 and c.file.endswith(".pdf") for c in ch)


def test_index_persistence_built_once(settings):
    r1 = Retriever(settings)
    assert r1.ensure_index() == "built"
    assert (settings.paths.vector_db / "manifest.json").exists()
    r2 = Retriever(settings)
    assert r2.ensure_index() == "loaded"              # not rebuilt
    assert r2.loaded_from_disk and r2.last_build_seconds is None
    assert r2.search("seven action fields of the canvas", 3)[0]["score"] > 0


def test_rebuild_forced_and_on_corpus_change(settings):
    r = Retriever(settings); r.ensure_index()
    assert Retriever(settings).ensure_index(force_rebuild=True) == "built"
    m = json.loads((settings.paths.vector_db / "manifest.json").read_text())
    m["corpus_fingerprint"] = "changed"
    (settings.paths.vector_db / "manifest.json").write_text(json.dumps(m))
    assert Retriever(settings).ensure_index() == "built"


def test_retrieval_relevance_and_source(settings):
    r = Retriever(settings); r.ensure_index()
    hits = r.search("Customer Centricity Cloud and Data Process Engineering action fields", 5)
    assert any(h["source_key"] == "peter2018" for h in hits)
    hits = r.search("protection privacy pitfalls purpose process people platform partners", 5)
    assert any(h["source_key"] == "elia2024" for h in hits)
    assert all({"citation", "page", "file", "score", "text"} <= set(h) for h in hits)


def test_context_budget_and_retrieval_cache(settings):
    r = Retriever(settings); r.ensure_index()
    hits = r.search("why transform", 10)
    assert len(r.build_context(hits, 1000)) <= 1000
    r.search("why transform", 10)
    assert r.retrieval_cache_hits == 1


def test_zip_extraction_blocks_path_traversal(tmp_path):
    import zipfile
    z = tmp_path / "bad.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("../evil.pdf", b"x")
    import pytest
    with pytest.raises(ValueError):
        extract_zip(z, tmp_path / "out")


def test_zip_extraction_ok(tmp_path, settings):
    import zipfile
    z = tmp_path / "ok.zip"
    pdf = next(settings.paths.corpus.glob("*.pdf"))
    with zipfile.ZipFile(z, "w") as f:
        f.write(pdf, "corpus/a.pdf")
    assert len(extract_zip(z, tmp_path / "out")) == 1
