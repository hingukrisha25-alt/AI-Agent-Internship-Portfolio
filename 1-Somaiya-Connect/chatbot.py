"""
chatbot.py
The "brain" of KJSIT Guideline. It does not use any AI service.

How a question is answered:
1. Greetings and thanks get a fixed friendly reply.
2. The important words are picked out of the question.
3. A section of a PDF is accepted only if it supports EVERY important word
   (directly or through a known synonym).
4. Extra safety checks stop wrong answers: a question about money needs an
   amount, "when" needs a date, and "what is / how" needs a real explanation.
5. Accepted sections are ranked with TF-IDF and shown word for word, with the
   PDF name and page number. Nothing is ever written or guessed by the bot.
"""

import re
from dataclasses import dataclass, field
from difflib import get_close_matches

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from pdf_reader import EMAIL, PHONE, PINCODE

NOT_FOUND = "Sorry, I don't have this information in my college documents."

# Words that do not tell us what the student is asking about.
IGNORED_WORDS = set("""
a an the is are am was were be been of in on at to for and or if me my i we us you your
our their its it this that these those there here with from by as so not no
what which who whom whose when where why how can could would should will shall may might
do does did done has have had get got see find found tell show give list share send
please pls kindly want wants need needs know like looking look check view provide provided
provides offer offers offered offering available availability information info detail details
about regarding related any some all many much more most number total count kind type types
name names named different various also new current currently latest
kjsit somaiya kj k j college institute campus technology student students study studying
join taken run
mean means meaning define definition explain explanation calculate calculated calculation
long id
""".split())

# word in the question  ->  words in a document that count as support for it
SYNONYMS = {
    "course": "course programme program degree btech mtech",
    "programme": "course programme program degree btech mtech",
    "program": "course programme program degree btech mtech",
    "degree": "degree programme btech mtech",
    "branch": "programme btech",
    "stream": "programme btech",
    "engineering": "engineering btech",
    "undergraduate": "undergraduate btech",
    "ug": "undergraduate btech",
    "btech": "btech",
    "postgraduate": "postgraduate mtech",
    "pg": "postgraduate mtech",
    "master": "postgraduate mtech",
    "mtech": "mtech",
    "phd": "phd doctor",
    "doctorate": "phd doctor",
    "doctoral": "phd doctor",
    "computer": "computer comp",
    "comp": "computer comp",
    "cs": "computer comp",
    "infotech": "infotech",
    "ai": "ai artificial",
    "aids": "aids artificial",
    "extc": "extc telecommunication",
    "electronic": "electronic extc",
    "telecom": "telecommunication extc",
    "telecommunication": "telecommunication extc",
    "intake": "intake seat",
    "seat": "intake seat",
    "capacity": "intake seat",
    "duration": "year duration",
    "year": "year",
    "admission": "admission",
    "exam": "exam examination atkt sgpi cgpi result",
    "examination": "exam examination atkt sgpi cgpi result",
    "result": "result passing",
    "assessment": "assessment evaluation",
    "evaluation": "assessment evaluation",
    "grade": "grade grading",
    "grading": "grade grading",
    "placement": "placement placed",
    "placed": "placement placed",
    "recruitment": "placement placed recruitment",
    "job": "placement placed job",
    "library": "library",
    "book": "book volume title",
    "journal": "journal ejournal",
    "newspaper": "newspaper",
    "facility": "facility library",
    "amenity": "facility amenity library",
    "infrastructure": "facility infrastructure library",
    "contact": "contact contacttag",
    "reach": "contact contacttag",
    "phone": "phonetag",
    "telephone": "phonetag",
    "mobile": "phonetag",
    "call": "phonetag",
    "email": "emailtag",
    "mail": "emailtag",
    "address": "addresstag",
    "location": "addresstag",
    "located": "addresstag",
    "situated": "addresstag",
    "history": "vision founder foundation",
    "vision": "vision",
    "founder": "founder",
    "founded": "founder founded foundation",
    "established": "founded foundation established",
    "started": "founded foundation started",
    "notice": "notice circular",
    "circular": "notice circular",
    "announcement": "notice circular announcement",
    "timetable": "timetable",
    "event": "event",
    "activity": "activity",
    "committee": "committee",
    "council": "council",
    "faculty": "faculty",
    "research": "research",
    "project": "project",
    "fee": "fee",
    "cost": "fee cost",
    "price": "fee price",
}

# Typing short forms and phrases in one standard way.
PHRASES = [
    (r"\bb\.?\s?tech\b\.?", "btech"), (r"\bm\.?\s?tech\b\.?", "mtech"),
    (r"\bph\.?\s?d\b\.?", "phd"), (r"\bunder[\s-]?graduate\b", "undergraduate"),
    (r"\bpost[\s-]?graduat\w*", "postgraduate"), (r"\be[\s-]mail\b", "email"),
    (r"\be[\s-]journals?\b", "ejournal"), (r"\btime[\s-]?table\b", "timetable"),
    (r"\bai[\s-]?(&|and)?[\s-]?ds\b", "aids"), (r"\binformation technology\b", "infotech"),
    (r"\bcontact (number|no)\b", "phone"),
]

MONEY = re.compile(r"(₹|\brs\.?\s*\d|\binr\s*\d|\d\s*/-|\d\s*rupees)", re.I)
FULL_DATE = re.compile(
    r"\b\d{1,2}(st|nd|rd|th)?\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b"
    r"|\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b", re.I)
YEAR = re.compile(r"\b(19|20)\d\d\b")

GREETING = re.compile(r"^(hi+|hii+|hello+|hey+|namaste|good (morning|afternoon|evening))"
                      r"( there| bot| everyone)?$")
THANKS = re.compile(r"^(ok |okay )?(thanks|thank you|thankyou|thx)( so much| a lot| very much)?$")
GOODBYE = re.compile(r"^(bye|goodbye|bye bye|see you)( bye)?$")
HELP = re.compile(r"^(help|who are you|what are you|what can you do|how can you help( me)?)$")


@dataclass
class Section:
    heading: str                 # the part of the question being answered
    found: bool
    message: str
    passages: list = field(default_factory=list)   # list of text blocks
    sources: list = field(default_factory=list)    # list of (file, page)


@dataclass
class Answer:
    sections: list

    @property
    def found(self):
        return any(s.found for s in self.sections)

    @property
    def sources(self):
        return list(dict.fromkeys(src for s in self.sections for src in s.sources))

    @property
    def text(self):
        return "\n\n".join("\n".join([s.message] + s.passages) for s in self.sections)


def stem(word):
    """Very small plural remover: 'courses' -> 'course'."""
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith(("sses", "ches")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def normalise(text):
    text = text.lower()
    for pattern, replacement in PHRASES:
        text = re.sub(pattern, replacement, text)
    return text


def words(text):
    return [stem(w) for w in re.findall(r"[a-z0-9]+", normalise(text))]


IGNORED = IGNORED_WORDS | {stem(w) for w in IGNORED_WORDS}
EVIDENCE = {stem(k): {stem(v) for v in vs.split()} for k, vs in SYNONYMS.items()}


def chunk_words(chunk):
    """All words of a chunk, plus hidden tags such as 'phonetag'."""
    text = chunk.text.replace("\n", " ")
    found = words(text)
    if re.search(r"information\s+technology|\(IT\)", chunk.text, re.I):
        found.append("infotech")
    if re.search(r"under\s+graduate", text, re.I):
        found.append("undergraduate")
    if re.search(r"post\s+graduate", text, re.I):
        found.append("postgraduate")
    if PHONE.search(text):
        found += ["phonetag", "contacttag"]
    if EMAIL.search(text):
        found += ["emailtag", "contacttag"]
    if PINCODE.search(text) and re.search(r"complex|road|marg|nagar|mumbai", text, re.I):
        found += ["addresstag", "contacttag"]
    return found


def is_topic_list(chunk):
    """True when a chunk is only headings or titles, with no explaining sentences."""
    return not any(len(line.split()) >= 12 for line in chunk.lines)


class CollegeChatbot:
    def __init__(self, chunks):
        self.chunks = list(chunks)
        self.chunk_words = [chunk_words(c) for c in self.chunks]
        self.word_sets = [set(w) for w in self.chunk_words]
        self.vocabulary = set().union(*self.word_sets) if self.chunks else set()
        if self.chunks:
            self.vectorizer = TfidfVectorizer(analyzer=lambda tokens: tokens, sublinear_tf=True)
            self.matrix = self.vectorizer.fit_transform(self.chunk_words)

    # ---------------------------------------------------------- public method
    def ask(self, question):
        question = (question or "").strip()[:500]
        if not question:
            return self._reply("Please type a question about KJSIT.")
        small_talk = self._small_talk(question)
        if small_talk:
            return small_talk
        if not self.chunks:
            return self._reply("I can't search yet because no readable PDF is loaded. "
                               "Please add your college PDFs to the 'documents' folder.")
        parts = self._split_topics(question)
        sections = [self._answer_one(part) for part in parts]
        # If two parts lead to exactly the same text, show it only once.
        unique, seen = [], {}
        for section in sections:
            key = (section.found, tuple(section.passages)) if section.found else (section.heading,)
            if key in seen:
                seen[key].heading += " + " + section.heading
            else:
                seen[key] = section
                unique.append(section)
        if len(unique) == 1:
            unique[0].heading = ""
        return Answer(unique)

    # ---------------------------------------------------------------- helpers
    @staticmethod
    def _reply(message):
        return Answer([Section("", False, message)])

    def _small_talk(self, question):
        text = re.sub(r"[^a-z ]", "", question.lower()).strip()
        if GREETING.match(text):
            return self._reply("Hello! I'm KJSIT Guideline. Ask me about courses, examinations, "
                               "admission, the library or contact details.")
        if THANKS.match(text):
            return self._reply("You're welcome! Ask me anything else about the college documents.")
        if GOODBYE.match(text):
            return self._reply("Goodbye, and all the best with your studies!")
        if text == "how are you":
            return self._reply("I'm ready to help! What would you like to know about KJSIT?")
        if HELP.match(text):
            return self._reply("I search the KJSIT PDF documents and show you the matching text "
                               "with its file name and page number. If it is not in the "
                               "documents, I will tell you.")
        return None

    def key_terms(self, question):
        text = question
        if re.search(r"\bIT\b", text) and not text.isupper():   # "IT" = the department
            text = re.sub(r"\bIT\b", "information technology", text)
        terms = []
        for word in words(text):
            if len(word) < 2 or word in IGNORED:
                continue
            # Correct small spelling mistakes such as "libary" or "admision".
            if word not in EVIDENCE and word not in self.vocabulary and len(word) >= 5:
                close = get_close_matches(word, EVIDENCE.keys(), n=1, cutoff=0.84)
                word = close[0] if close else word
            terms.append(word)
        terms = list(dict.fromkeys(terms))
        low = question.lower()
        if "where" in low.split() and re.search(r"\b(college|kjsit|institute|campus)\b\W*(located|situated)?\W*$", low) and not terms:
            terms = ["address"]
        if not terms and re.search(r"\babout\b.*\b(kjsit|college|institute)\b"
                                   r"|^what is (kjsit|k j somaiya institute of technology)\W*$", low):
            terms = ["vision"]
        # "contact number" or "email address": keep only the more exact word.
        if {"phone", "email"} & set(terms):
            terms = [t for t in terms if t not in ("contact", "address")]
        if "fee" in terms:
            terms = [t for t in terms if t not in ("structure",)]
        return terms

    def _split_topics(self, question):
        """Splits 'courses and library?' into two questions, but keeps
        names such as 'Electronics and Telecommunication' together."""
        pieces = re.split(r"\?|;|\band also\b|\bas well as\b|\balso\b|\band\b|,|&",
                          question, flags=re.I)
        pieces = [p.strip(" .") for p in pieces if p.strip(" .?")]
        if len(pieces) < 2:
            return [question]
        # Words that are topics on their own (not just part of a course name).
        topics = {stem(w) for w in """course programme admission exam examination result placement
                  library facility contact phone email address notice event research fee hostel
                  canteen attendance scholarship timetable founder history intake""".split()}
        with_topic = [p for p in pieces if topics & set(self.key_terms(p))]
        if len(with_topic) < 2:
            return [question]
        merged = []
        for piece in pieces:
            if topics & set(self.key_terms(piece)) or not merged:
                merged.append(piece)
            else:
                merged[-1] += " and " + piece
        return merged[:4]

    def _supports(self, index, term):
        return bool(EVIDENCE.get(term, {term}) & self.word_sets[index])

    def _passes_checks(self, index, question):
        """Rejects chunks that mention the topic but cannot answer the question."""
        chunk, low = self.chunks[index], normalise(question)
        text = chunk.text
        if re.search(r"\b(fees?|cost|price|charges?|how much)\b", low) and not MONEY.search(text):
            return False
        if re.search(r"\bwhen\b|\bdates?\b|\bdeadline\b", low):
            historic = re.search(r"found|establish|start|set up", low)
            if not (FULL_DATE.search(text) or (historic and YEAR.search(text))):
                return False
        needs_explanation = re.search(
            r"\bmean(s|ing)?\b|\bdefine\b|\bexplain\b|\bcalculat\w*|\brules?\b|\bcriteria\b"
            r"|\bprocess\b|\bprocedure\b|\beligib\w*|^how (is|are|does)\b"
            r"|^what (is|are) (an? )?(atkt|sgpi|cgpi|grading|modes?)\b", low)
        if needs_explanation and is_topic_list(chunk):
            return False
        if re.search(r"\bhow (many|much)\b", low) and not re.search(r"\d", text):
            return False
        return True

    def _answer_one(self, question):
        terms = self.key_terms(question)
        if not terms:
            return Section(question, False, NOT_FOUND + " Try asking about a specific topic, "
                           "such as courses, examinations or the library.")

        covered = [i for i in range(len(self.chunks))
                   if all(self._supports(i, t) for t in terms)]
        accepted = [i for i in covered if self._passes_checks(i, question)]

        if covered and all(self.chunks[i].has_chart for i in covered):
            return Section(
                question, False,
                NOT_FOUND + "\n\nThe page below shows this topic in a chart, and I can't read "
                "the chart's figures reliably, so I won't quote any numbers.",
                [], self._sources(covered[:1]))

        if not accepted:
            message, sources = NOT_FOUND, []
            if not any(self._supports(i, t) for t in terms for i in range(len(self.chunks))):
                message += " I can only answer questions that these KJSIT documents cover."
            if covered:   # the topic is mentioned, but the answer itself is missing
                sources = self._sources(covered[:3])
                message += ("\n\nThe topic is mentioned on the page(s) below, but the answer "
                            "to your question is not written there.")
            return Section(question, False, message, [], sources)

        query = [w for t in terms for w in EVIDENCE.get(t, {t})] + terms
        similarity = cosine_similarity(self.vectorizer.transform([query]), self.matrix)[0]

        def score(i):
            # How often the supporting words appear, so the main section wins.
            hits = sum(sum(w in EVIDENCE.get(t, {t}) for w in self.chunk_words[i]) for t in terms)
            exact = sum(t in self.word_sets[i] for t in terms)
            return similarity[i] + 0.08 * min(hits, 8) + 0.1 * exact

        # Prefer real text over chart labels.
        accepted = [i for i in accepted if not self.chunks[i].has_chart] or accepted
        ranked = sorted(accepted, key=score, reverse=True)
        best = ranked[0]

        chosen, duplicates = [best], []
        for i in ranked[1:]:
            overlap = len(self.word_sets[i] & self.word_sets[best]) / len(self.word_sets[i] | self.word_sets[best])
            if overlap > 0.7:
                duplicates.append(i)          # same text on another page
            elif len(chosen) < 2 and score(i) >= 0.5 * score(best):
                chosen.append(i)

        intro = "Here is what the college documents say:"
        if all(is_topic_list(self.chunks[i]) for i in chosen) and \
                not any("tag" in w for t in terms for w in EVIDENCE.get(t, ())):
            intro = ("The documents only list headings or titles for this (no further "
                     "explanation):")
        return Section(question, True, intro, [self.chunks[i].text for i in chosen],
                       self._sources(chosen + duplicates))

    def _sources(self, indexes):
        return list(dict.fromkeys((self.chunks[i].source, self.chunks[i].page) for i in indexes))
