from backend.app.rag.vectorstore import add_documents, list_documents


def test_vectorstore_helpers():
    documents = [
        {"id": "doc-1", "content": "Leave policy says employees get 15 days of vacation.", "metadata": {"source": "policy.pdf"}},
        {"id": "doc-2", "content": "The office hours are 9 AM to 5 PM.", "metadata": {"source": "hrs.txt"}},
    ]

    add_documents(documents)
    stored = list_documents(limit=5)

    assert len(stored) >= 2
    assert any("vacation" in item["content"].lower() for item in stored)
