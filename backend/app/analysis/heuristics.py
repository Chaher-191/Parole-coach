"""Détecteurs locaux, déterministes et transparents.

Ils fonctionnent sans IA et ne produisent que des constats vérifiables dans le
texte (un mot revient N fois, un mot vague est employé, une phrase dépasse N
mots). Ils ne proposent pas de reformulation : cela demande de comprendre le
sens, ce qui relève de l'analyse IA.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field

from ..models import ObservationType

WORD_RE = re.compile(r"[a-zàâäçéèêëîïôöûùüÿœæ]+(?:-[a-zàâäçéèêëîïôöûùüÿœæ]+)*", re.IGNORECASE)
SENTENCE_RE = re.compile(r"[^.!?…]+[.!?…]*")

STOPWORDS = set(
    """
    a à ai aie aient aies ait alors as au aucun aucune aujourd aussi autre autres aux avais avait
    avant avec avez aviez avions avoir avons ayant bah beaucoup bien bon c ça car ce ceci cela celle
    celles celui cependant certain certaine certains ces cet cette ceux chaque chez ci comme comment
    d dans de des deux devrait dire dit dois doit donc dont du elle elles en encore enfin entre es
    est et été étaient était étant êtes être eu eux fait faire fais faut fois font hors ici il ils
    j je jusqu l la là le les leur leurs lui m ma mais me même mêmes mes moi moins mon n ne ni non
    nos notre nous on ont ou où par parce pas peu peut peuvent plus pour pourquoi qu quand que quel
    quelle quelles quels qui quoi s sa sans se ses si sien soi soit son sont sous suis sur t ta te
    tes toi ton tous tout toute toutes très tu un une va vais vas veux vers voilà vos votre vous vu
    y oui ok euh ben après avant déjà vraiment juste ainsi celle-ci celui-ci cela chose choses
    peux pense crois trouve dirais serait sera être avoir aller vont allait faisait
    """.split()
)

# Expressions vagues courantes à l'oral. La valeur explique pourquoi elles sont floues.
VAGUE_EXPRESSIONS: dict[str, str] = {
    "truc": "« truc » remplace un mot précis : le nommer rend l'idée plus claire pour l'auditeur.",
    "trucs": "« trucs » regroupe des éléments sans les nommer : citer un ou deux exemples concrets aide.",
    "machin": "« machin » laisse l'auditeur deviner de quoi il s'agit.",
    "bidule": "« bidule » laisse l'auditeur deviner de quoi il s'agit.",
    "en gros": "« en gros » annonce un résumé approximatif : formuler directement l'idée essentielle est plus convaincant.",
    "genre": "Employé comme mot de remplissage, « genre » affaiblit la précision ; un exemple explicite (« par exemple… ») est plus clair.",
    "plein de": "« plein de » reste imprécis sur la quantité ou la nature : préciser (« plusieurs études », « la plupart des… ») renforce le propos.",
    "des choses comme ça": "« des choses comme ça » clôt une énumération sans la préciser.",
    "un peu tout": "« un peu tout » ne dit pas ce qui est visé : choisir un ou deux éléments représentatifs aide.",
}

FILLERS = {"en fait": 3, "du coup": 3, "voilà": 3}

LONG_SENTENCE_WORDS = 40
REPETITION_THRESHOLD = 4


@dataclass
class HeuristicFinding:
    type: ObservationType
    excerpt: str
    explanation: str


@dataclass
class TextStats:
    user_messages: int = 0
    total_words: int = 0
    avg_words_per_message: float = 0.0
    lexical_variety: float | None = None  # mots pleins distincts / mots pleins
    dictated_messages: int = 0
    notes: list[str] = field(default_factory=list)


def _norm(text: str) -> str:
    return unicodedata.normalize("NFC", text).lower()


def words(text: str) -> list[str]:
    return [w.lower() for w in WORD_RE.findall(_norm(text).replace("’", "'"))]


def sentences(text: str) -> list[str]:
    return [s.strip() for s in SENTENCE_RE.findall(text) if s.strip()]


def _sentence_with(texts: list[str], needle: str) -> str | None:
    pattern = re.compile(r"(?<![\wà-ÿ])" + re.escape(needle) + r"(?![\wà-ÿ])", re.IGNORECASE)
    for text in texts:
        for sentence in sentences(text):
            if pattern.search(_norm(sentence)):
                return sentence
    return None


def _count_phrase(text: str, phrase: str) -> int:
    return len(re.findall(r"(?<![\wà-ÿ])" + re.escape(phrase) + r"(?![\wà-ÿ])", _norm(text)))


def analyze_messages(
    messages: list[tuple[str, bool]], topic_title: str = ""
) -> tuple[list[HeuristicFinding], TextStats]:
    """``messages`` : liste de (texte, dicté ?) des interventions de l'utilisateur."""
    texts = [m for m, _ in messages]
    stats = TextStats(user_messages=len(texts), dictated_messages=sum(1 for _, d in messages if d))
    if not texts:
        return [], stats

    all_text = "\n".join(texts)
    tokens = words(all_text)
    stats.total_words = len(tokens)
    stats.avg_words_per_message = round(len(tokens) / len(texts), 1)
    content = [w for w in tokens if w not in STOPWORDS and len(w) >= 4]
    if len(content) >= 30:
        stats.lexical_variety = round(len(set(content)) / len(content), 2)
    else:
        stats.notes.append("Trop peu de texte pour estimer la variété du vocabulaire.")

    findings: list[HeuristicFinding] = []

    # 1. Répétitions : un mot plein qui revient souvent, dans plusieurs messages,
    #    hors mots du sujet (les reprendre est naturel).
    topic_words = set(words(topic_title))
    per_message = [set(words(t)) for t in texts]
    for word, count in Counter(content).most_common(5):
        if count < REPETITION_THRESHOLD or word in topic_words:
            continue
        if sum(1 for s in per_message if word in s) < 2:
            continue
        excerpt = _sentence_with(texts, word)
        if excerpt:
            findings.append(HeuristicFinding(
                ObservationType.repetition,
                excerpt,
                f"Le mot « {word} » revient {count} fois dans vos interventions. Certaines "
                "reprises sont naturelles à l'oral ; ici, varier ou préciser le terme pourrait "
                "rendre le propos plus riche.",
            ))

    # 2. Mots de remplissage fréquents.
    for filler, threshold in FILLERS.items():
        count = _count_phrase(all_text, filler)
        if count >= threshold:
            excerpt = _sentence_with(texts, filler)
            if excerpt:
                findings.append(HeuristicFinding(
                    ObservationType.repetition,
                    excerpt,
                    f"« {filler} » apparaît {count} fois. À petite dose c'est naturel à l'oral ; "
                    "très fréquent, il peut diluer vos idées.",
                ))

    # 3. Formulations vagues.
    for expr, explanation in VAGUE_EXPRESSIONS.items():
        if _count_phrase(all_text, expr):
            excerpt = _sentence_with(texts, expr)
            if excerpt:
                findings.append(HeuristicFinding(ObservationType.vague, excerpt, explanation))

    # 4. Phrases très longues — uniquement pour les messages tapés : une dictée
    #    transcrite n'a pas une ponctuation fiable.
    for text, dictated in messages:
        if dictated:
            continue
        for sentence in sentences(text):
            n = len(words(sentence))
            if n > LONG_SENTENCE_WORDS:
                findings.append(HeuristicFinding(
                    ObservationType.long_sentence,
                    sentence,
                    f"Cette phrase compte {n} mots. À l'oral, l'auditeur risque de perdre le fil : "
                    "la découper en deux ou trois phrases mettrait chaque idée en valeur.",
                ))
                break
    if stats.dictated_messages:
        stats.notes.append(
            "La longueur des phrases n'est pas évaluée pour les messages dictés "
            "(ponctuation de la transcription peu fiable)."
        )
    return findings, stats
