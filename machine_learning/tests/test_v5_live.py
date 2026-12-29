import os, pytest


@pytest.mark.skipif(not os.getenv("V5_LIVE"), reason="opt-in integration")
def test_live():
    from src.v5.service import Chat, chat

    r = chat(Chat(message="Find registered technology companies in Phnom Penh"))
    assert r["provider"] == "ollama"
    assert r["tools"] == ["search_moc_companies"]
    assert r["answer"].startswith(str(r["data"]["total"]) + " registered companies")
    assert any(x["source"] == "datasets/v4/directory.sqlite" for x in r["citations"])
    # An unrelated retrieved passage can be declined. The count always needs its SQL source.
    if r["citation"] is not None:
        assert r["citation"] in {x["id"] for x in r["citations"] if "scores" in x}
