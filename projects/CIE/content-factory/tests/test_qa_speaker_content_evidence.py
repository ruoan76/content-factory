"""qa_speaker_content: evidence heuristics for classical narration."""

from tools.content import qa_speaker_content as q


def test_has_evidence_book_title_pair():
    body = "这里只引用书名而不出现整理本等词，例如《庄子·齐物论》一句带过。"
    assert q._has_evidence(body) is True


def test_has_evidence_no_false_positive_empty_guillemet():
    body = "全段没有任何书名号锚点也没有数字与 oral 词。"
    assert q._has_evidence(body) is False
