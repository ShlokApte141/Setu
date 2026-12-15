from text_preprocessor import clean_token,count_scripts

HINDI_MARKERS = {"है", "हैं", "और", "नहीं", "क्या", "की", "के", "था", "थी", "कैसे", "आप"}
MARATHI_MARKERS = {"आहे", "आहेत", "आणि", "नाही", "काय", "मी", "होता", "होती", "कसे", "तुम्ही"}


ROMAN_WORDS = {
    "hi": {"hai", "hain", "nahi", "nahin", "kal", "aaj", "bahut", "kya", "mera", "meri",
           "mujhe", "tum", "aap", "hum", "tha", "thi", "kaise", "kyun", "acha", "accha",
           "theek", "yaar", "bhai", "milte", "karna", "raha", "rahi", "aur", "lekin",
           "abhi", "chalo", "tu","abhi", "chalo", "tu", "hoon", "ek"},
    "gu": {"hu", "tame", "tamne", "mane", "mara", "maro", "mari", "kale", "aaje", "nathi",
           "che", "chhe", "chu", "chhu", "cho", "kem", "shu", "saru", "saras", "avi",
           "avu", "javu", "jaish", "saku", "ame", "ane", "bahu", "nahi","avu", "javu", "jaish", "saku", "ame", "ane", "bahu", "nahi", "ek"},
    "mr": {"mi", "tumhi", "aahe", "ahe", "aahet", "ahet", "nahi", "kay", "kaay", "kuthe",
           "kasa", "kashi", "aaj", "udya", "majha", "majhi", "mala", "tula", "ani",
           "kiti", "khup", "tu", "zala","kiti", "khup", "tu", "zala", "ek"},
}

ENGLISH_WORDS = {
    "i", "you", "he", "she", "we", "they", "am", "is", "are", "was", "were", "be", "the",
    "a", "an", "and", "or", "but", "because", "not", "no", "yes", "to", "of", "in", "on",
    "at", "for", "with", "from", "my", "your", "it", "this", "that", "do", "does", "did",
    "have", "has", "had", "will", "can", "cannot", "please", "hello", "thanks", "thank",
    "today", "tomorrow", "yesterday", "office", "day", "work", "good", "bad", "very",
    "feeling", "well", "meet", "come", "go", "going", "where", "what", "when", "how",
    "why", "who", "hectic", "busy", "time", "now", "so", "if", "me", "us", "send",
    "report", "evening", "weather", "nice", "bye", "ok", "okay", "sorry", "friend",
}


def languages_of_roman_word(word):
    return [lang for lang,words in ROMAN_WORDS.items() if word in words]

def detect_language(text):
    counts= count_scripts(text)
    if sum(counts.values())==0:
        return {"language":"unknown","script":"none","is_romanized":False,
                "confidence":"low","method":"no letters found"}

    script=max(counts,key=counts.get)
    tokens=[clean_token(token) for token in text.split()]


    if script=="gujarati":
        return {"language":"gu","script":script,"is_romanized":False,
                "confidence":"high","method":"script"}

    if script=="devanagari":
        hindi_score=sum(token in HINDI_MARKERS for token in tokens)
        marathi_score=sum(token in MARATHI_MARKERS for token in tokens)
        if hindi_score==marathi_score:
            return {"language":"hi","script":script,"is_romanized":False,
                    "confidence":"low","method":"script only (Hindi/Marathi unclear)"}
        language="hi" if hindi_score>marathi_score else "mr"
        gap=abs(hindi_score-marathi_score)
        return {"language":language,"script":script,"is_romanized":False,
                "confidence":"high" if gap >=2 else "medium","method":"marker words"}
    
    english_hits = sum(token in ENGLISH_WORDS for token in tokens)
    roman_scores = {"hi": 0, "gu": 0, "mr": 0}
    for token in tokens:
        for lang in languages_of_roman_word(token):
            roman_scores[lang] += 1
    best_lang = max(roman_scores, key=roman_scores.get)
    best_score = roman_scores[best_lang]

    if best_score > english_hits:
        margin = best_score - english_hits
        return {"language": best_lang, "script": "latin", "is_romanized": True,
                "confidence": "high" if margin >= 3 else "medium", "method": "word lists"}
    confidence = "medium" if english_hits > 0 else "low"
    return {"language": "en", "script": "latin", "is_romanized": False,
            "confidence": confidence, "method": "word lists" if english_hits else "default"}



def label_token(token):
    counts=count_scripts(token)

    if counts["gujarati"]>0:
        return "gu"
    if counts["devanagari"]>0:
        if token in HINDI_MARKERS:
            return "hi"
        if token in MARATHI_MARKERS:
            return "mr"
        return "indic"
    langs=languages_of_roman_word(token)
    if len(langs)==1:
        return langs[0]
    if len(langs)>1:
        return "indic"
    if token in ENGLISH_WORDS:
        return "en"
    return "unknown"


def detect_code_mixing(text):
    token_labels=[]
    for raw_token in text.split():
        token=clean_token(raw_token)
        if token:
            token_labels.append((token,label_token(token)))

    labels={label for _,label in token_labels}
    has_english="en" in labels
    has_indian=bool(labels & {"hi","gu","mr","indic"})
    languages_found=sorted(labels & {"en","hi","gu","mr"})
    return {
        "is_code_mixed": has_english and has_indian,
        "languages_found":languages_found,
        "token_labels":token_labels,
        "method":"word-list baseline",
    }
