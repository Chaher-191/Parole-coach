from app.analysis.engine import excerpt_is_grounded
from app.analysis.heuristics import analyze_messages
from app.models import ObservationType


def test_repetition_requires_several_messages_and_skips_topic_words():
    msgs = [
        ("Le travail est important. Le travail me plaît. Le travail change.", False),
        ("Le travail est partout, et la société évolue, la société bouge, la société change.", False),
        ("La société décide. Voilà.", False),
    ]
    findings, _ = analyze_messages(msgs, topic_title="Le télétravail et le travail")
    flagged = " ".join(f.explanation for f in findings if f.type == ObservationType.repetition)
    assert "société" in flagged
    assert "« travail »" not in flagged  # mot du sujet : répétition naturelle


def test_single_message_repetition_not_flagged():
    findings, _ = analyze_messages([("vraiment super super super super top", False)])
    assert not [f for f in findings if f.type == ObservationType.repetition]


def test_vague_expression_detected_with_real_excerpt():
    findings, _ = analyze_messages([("J'aime bien. Il y a plein de trucs à faire.", False)])
    vague = [f for f in findings if f.type == ObservationType.vague]
    assert vague and all(f.excerpt == "Il y a plein de trucs à faire." for f in vague)


def test_long_sentences_ignored_for_dictation():
    long = " ".join(["mot"] * 50) + "."
    typed, _ = analyze_messages([(long, False)])
    dictated, stats = analyze_messages([(long, True)])
    assert any(f.type == ObservationType.long_sentence for f in typed)
    assert not any(f.type == ObservationType.long_sentence for f in dictated)
    assert stats.notes


def test_grounding_tolerates_punctuation_and_quotes():
    texts = ["Bon, si tu n’apprends pas… tu vas ralentir !"]
    assert excerpt_is_grounded("si tu n'apprends pas, tu vas ralentir", texts)
    assert not excerpt_is_grounded("tu vas accélérer", texts)
