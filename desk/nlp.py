"""Local, explainable rules and corpus-weighted cosine similarity."""
import math
import re
import unicodedata
from collections import Counter
from functools import lru_cache
import spacy
from nltk.tokenize import RegexpTokenizer
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

VOCAB = {
    "Electrical":"switchboard|electrical|power outage|electricity|socket|wire|wiring|spark|light bulb|power cut|fan",
    "Internet and IT":"wifi|wi fi|internet|network|router|computer|printer|login|server",
    "Cleanliness":"dirty|garbage|trash|unclean|cleaning|litter|dustbin|smell|hygiene",
    "Infrastructure":"leak|ceiling|broken chair|door|desk|furniture|crack|plumbing|tap|window|pothole",
    "Academic":"lecture|class schedule|syllabus|exam|teacher|faculty|assignment|timetable",
    "Administration":"fee|certificate|scholarship|registration|refund|transcript|office",
    "Security":"theft|stolen|harassment|intruder|assault|security|threat|stalking"}
HAZARDS = "burning smell|fire|exposed wire|electric shock|gas leak|assault|smoke|sparking|live wire"
NEGATIONS = {"no","not","never","without"}
TOKENIZER = RegexpTokenizer(r"[a-z]+")
@lru_cache(maxsize=1)
def engines():
    lang = spacy.blank("en")
    lang.add_pipe("lemmatizer",config={"mode":"lookup"})
    import gzip, json
    from pathlib import Path
    from spacy.lookups import Lookups
    tables = Lookups()
    with gzip.open(Path(__file__).with_name("en_lemma_lookup.json.gz")) as source:
        tables.add_table("lemma_lookup",json.load(source))
    lang.get_pipe("lemmatizer").initialize(lookups=tables)
    return lang, SentimentIntensityAnalyzer()

def matches(text, phrases):
    return list(re.finditer(r"\b(?:" + phrases + r")\b", text))

def analyze(raw):
    lang, vader = engines()
    normalized = unicodedata.normalize("NFKC",raw).lower().replace("’","'").replace("n't"," not").replace("-"," ")
    words = TOKENIZER.tokenize(normalized)
    doc = lang(" ".join(words))
    tokens = [t.lemma_.lower() for t in doc if not t.is_stop or t.text in NEGATIONS]
    lemmas = " ".join(tokens)
    weights = {cat:sum(1+len(m.group().split()) for m in matches(lemmas,terms)) for cat,terms in VOCAB.items()}
    category = max(weights,key=weights.get) if any(weights.values()) else "Other"
    hazards = [m.group() for m in matches(normalized, HAZARDS) if not re.search(r"\b(no|not|never|without)(?:\s+(?:a|any|signs? of|active|currently|on)){0,3}\s*$", normalized[:m.start()])]
    score = vader.polarity_scores(raw)["compound"]
    sentiment = "Negative" if score <= -0.05 else "Positive" if score >= 0.05 else "Neutral"
    urgent = matches(normalized,"urgent|immediately|unusable|outage|not working|no electricity|cannot access")
    priority = "Critical" if hazards else "High" if category=="Security" or urgent or score < -0.65 else "Medium" if sentiment=="Negative" or category!="Other" else "Low"
    keywords = list(dict.fromkeys(hazards+[m.group() for m in matches(lemmas,VOCAB.get(category,r"(?!)"))]+[w for w in tokens if w in {"laboratory","hostel","library","classroom","corridor","canteen"}]+[t for t,_ in Counter(tokens).most_common() if t not in NEGATIONS]))[:8]
    return dict(category=category,priority=priority,sentiment=sentiment,score=score,keywords=keywords,tokens=tokens)

def closest(tokens, records):
    """Fit smoothed IDF on the query and saved documents, then compare sparse vectors."""
    docs = [(pk,Counter(words)) for pk,words in records]
    query = Counter(tokens)
    df = Counter(query.keys())
    for _, counts in docs:
        df.update(counts.keys())
    idf = {w:1+math.log((len(docs)+2)/(freq+1)) for w,freq in df.items()}
    def vector(counts):
        return {w:n*idf[w] for w,n in counts.items()}
    q = vector(query)
    norm = math.hypot(*q.values())
    best, percent = None, 0
    for pk, counts in docs:
        v = vector(counts)
        denominator = norm*math.hypot(*v.values())
        similarity = sum(val*v.get(w,0) for w,val in q.items())/denominator if denominator else 0
        if similarity > percent:
            best, percent = pk, similarity
    return (best, round(min(1,percent)*100,1)) if percent >= 0.65 else (None,0)


