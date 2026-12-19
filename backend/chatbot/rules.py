"""
Rules that run before the intent model.

The model sees character patterns, so "remove the guests" looks like "guests are
coming" and "is my cylinder empty" looks like "my cylinder is empty". Negation,
removal and questions are decided here with explicit words instead.

All patterns are matched against nlu.normalize() output: lower case, and
apostrophes become spaces ("won't" -> "won t").
"""
import re

GUEST = re.compile(r"guest|relative|visitor|\bfriends?\b|\bcousins?\b|\bin laws\b|mehm[a]+n|\bath?ith|\bnentaru|virundh?in|virundali|\bchuttalu|"
                   r"मेहमान|अतिथि|रिश्तेदार|ಅತಿಥಿ|ನೆಂಟರ|விருந்தின|விருந்தாளி|உறவினர|అతిథ|చుట్టా|బంధువు")
TRIP = re.compile(r"\btrip|vacation|travel|out of town|\baway\b|\btour\b|going out|yatra|safar|\bbahar (ja|nahi)|"
                  r"यात्रा|सफर|बाहर (जा|नहीं)|ಪ್ರವಾಸ|ಊರಿಗೆ|பயணம்|ஊருக்கு|ప్రయాణ|ఊరికి|ఊరెళ")
CALENDAR = re.compile(r"calend[ae]r|calandar|\bevents?\b|कैलेंडर|इवेंट|ಕ್ಯಾಲೆಂಡರ್|நாட்காட்டி|కాలెండర్|క్యాలెండర్")
CHECKIN = re.compile(r"check[ -]?ins?\b|चेक इन")
REMOVE = re.compile(r"\b(remove|delete|cancel|clear|erase|discard|take off|take out|get rid of)|"
                    r"\bhata|\bnikal|\btege|\btegi|\bneekk?u|\btolagin|\bteesey|\bteesiv|"
                    r"हटा|निकाल|रद्द|ತೆಗೆ|ತೆಗಿ|ರದ್ದು|ಅಳಿಸ|நீக்க|ரத்து|తొలగించ|తీసేయ|తీసివేయ|రద్దు")
# Present danger, even when the sentence also asks a question
LEAK_NOW = re.compile(r"\bi (can |am )?smell|^(?!why|what|does).*\bsmell(s|ing)? (of )?gas|^(?!why|what|does).*\bgas smell|\bthere (is|s) (a |some )?(gas )?leak|\b(is|gas|it s) leaking|\bleak(ing)? (now|badly)|\bmy \w+ (is )?leak")
NO_LEAK = re.compile(r"^(there is |there s )?no (gas )?(leak|leakage|smell)\b|\b(not|isn t) leaking\b")
VISITING = re.compile(r"\b(friends?|cousins?|people|persons|family members|parents|uncle|aunt|grandparents|in laws)\b.*\b(coming|visiting|staying|arriving)\b")
NOT_HAPPENING = re.compile(
    r"\b(not|no longer|aren t|arent|isn t|isnt|won t|wont|don t|dont|didn t|didnt|never)\b.*"
    r"\b(com(e|ing)|visit|arriv|going|travel|there|here|turn)|"
    r"\bno (more )?(guests?|visitors?|relatives?|trip)\b|anymore|postponed|called off|"
    r"nahi+n? (aa|a |ja)|barthilla|barolla|baralla|barutt?illa|"
    r"\bvarala\b|varavillai|varamaatt|raa?vatledu|\braaru\b|ravadam ledu|"
    r"नहीं (आ|जा)|ಬರುತ್ತಿಲ್ಲ|ಬರಲ್ಲ|ಬರುವುದಿಲ್ಲ|வரவில்லை|வரல|வரமாட்ட|రావడం లేదు|రావట్లేదు|రారు")
LEFT = re.compile(r"\b(guests?|relatives?|visitors?)\b.*\b(left|gone|went (home|back))\b|"
                  r"(mehm[a]+n|मेहमान).*(chale ga|चले ग)|ಅತಿಥಿ.*ಹೋದ|விருந்தின.*போய்விட்ட|అతిథ.*వెళ్లిపోయ")
SHOW = re.compile(r"\b(show|list|view|see|display|which|any|when|upcoming|how many|dikhao|torisu|kaattu|chupinchu)\b|"
                  r"दिखा|ತೋರಿಸ|காட்டு|చూపించ")
CAL_QUESTION = re.compile(r"\b(what|who|my|is|are|there)\b|कौन|क्या|ಯಾವ|ಏನು|எந்த|என்ன|ఏ |ఏమి")
ADDING = re.compile(r"\b(add|put|note|mark|include|jodo|serisu|serkk?a|cherchu)\b|जोड़|ಸೇರಿಸ|சேர்|చేర్చ")
HOW = re.compile(r"\b(how (do|to|can|does|should)|why|kaise|hege|eppadi)\b|कैसे|क्यों|ಹೇಗೆ|எப்படி|ఎలా")
ALL = re.compile(r"\b(all|every|everything|whole|entire|sab|sabhi|ella|anni|clear)\b|सभी|सब|ಎಲ್ಲಾ|அனைத்து|எல்லா|అన్ని")
BOOKING = re.compile(r"\b(booking|refill|cylinder|order|delivery)\b|बुकिंग|ಬುಕಿಂಗ್|புக்கிங்|బుకింగ్")
NEG = re.compile(r"\b(not|isn t|isnt|nahi|nahin|illa|illai|ledu|kaadu)\b|नहीं|ಇಲ್ಲ|இல்லை|లేదు|కాదు")
EMPTY = re.compile(r"\b(empty|finished|over|khali|khaali|khatam)\b|खाली|खत्म|ಖಾಲಿ|காலி|ఖాళీ")
GAS = re.compile(r"\bgas\b|cylinder|सिलेंडर|गैस|ಸಿಲಿಂಡರ್|ಗ್ಯಾಸ್|சிலிண்டர்|கேஸ்|సిలిండర్|గ్యాస్")
WHEN_EMPTY = re.compile(
    r"(\bwhen\b|\bkab\b|yaa?vaga|\beppo|eppudu|how long|how many days|कब|ಯಾವಾಗ|எப்போது|எப்போ|ఎప్పుడు).*"
    r"(\bempty|\bfinish|\bover\b|run out|\bend\b|\blast\b|khatam|khali|khaali|theer|mugi|ayipo|"
    r"खत्म|खाली|ಖಾಲಿ|ಮುಗಿ|தீர|முடி|అయిపో|ఖాళీ)")
USAGE = re.compile(
    r"\b(daily|per day|a day|each day|every day|weekly|monthly|so far|this month|this week)\b.*\b(use|usage|using|used|consum\w*)\b|"
    r"\b(use|usage|using|used|consum\w*|burn)\b.*\b(daily|per day|a day|each day|every day|weekly|monthly|so far|this month)\b|"
    r"\b(burn|consumption) rate\b|how much .*\b(have i|did i|did we|have we) used?")
FESTIVAL = re.compile(
    r"festival|christmas|xmas|new year|diwali|deepavali|\beid\b|ramadan|ramzan|bakrid|\bholi\b|ugadi|gudi padwa|"
    r"\bonam\b|ganesh|navratri|dasara|dussehra|pongal|sankranti|त्योहार|दिवाली|ಹಬ್ಬ|ದೀಪಾವಳಿ|பண்டிகை|தீபாவளி|పండుగ|దీపావళి")
FESTIVAL_KEYS = (
    ("christmas", "christmas"), ("xmas", "christmas"), ("new year", "christmas"), ("diwali", "diwali"),
    ("deepavali", "diwali"), ("दिवाली", "diwali"), ("ದೀಪಾವಳಿ", "diwali"), ("தீபாவளி", "diwali"), ("దీపావళి", "diwali"),
    ("bakrid", "eid_ul_adha"), ("eid ul adha", "eid_ul_adha"), ("eid", "eid_ul_fitr"), ("ramadan", "ramadan"),
    ("ramzan", "ramadan"), ("holi", "holi"), ("ugadi", "ugadi"), ("gudi padwa", "ugadi"), ("onam", "onam"),
    ("ganesh", "ganesh_chaturthi"), ("navratri", "navratri"), ("dasara", "navratri"), ("dussehra", "navratri"),
    ("pongal", "sankranti"), ("sankranti", "sankranti"))
WHEN = re.compile(r"\b(when|which|what|next|upcoming|coming|list|show|date|kab)\b|कब|ಯಾವಾಗ|எப்போது|ఎప్పుడు")

# Fixed questions -> knowledge-base or app-help entry
KB_RULES = tuple((re.compile(rx), kb) for rx, kb in (
    (r"\b(change|reschedule|postpone|shift|move)\b.*\b(delivery|booking)\b", "reschedule_delivery"),
    (r"\b(forgot|reset|change|wrong|update)\b.*\bpassword|\bpassword\b.*\b(forgot|reset|change|wrong|working|update)\b|"
     r"\b(can ?t|cannot|unable to) log ?in\b", "password_help"),
    (r"\b(change|switch|which|what|select|set|support\w*)\b.*\blanguages?\b|"
     r"\b(speak|talk|reply)\b.*\b(hindi|kannada|tamil|telugu|english)\b", "change_language"),
    (r"^(?!.*(kyc|aadhaar|connection)).*\b(change|update|edit|correct|modify)\b.*"
     r"\b(name|address|phone|mobile|email|family|profile|details|members|meals|tare)\b", "update_profile"),
    (r"\b(sensors?|iot|hardware|load cell|hx711|esp32)\b", "no_sensor"),
    (r"\b(algorithms?|random forest|machine learning|ml model|which model|what model|dataset|training data|trained)\b", "algorithm"),
    (r"\bwho\b.*\b(made|created|built|developed|designed|make)\b|\b(developer|creator)s?\b", "about_team"),
    (r"\b(what is|about|explain|what s)\b.*\b(smart ?lpg|this (app|project|website))\b|\bwhat does (this|the) (app|project) do\b", "about_app"),
    (r"\b(how|what)\b.*\bcalendar\b", "calendar_help"),
    (r"\bhow\b.*\b(check|detect|test|find|know)\b.*\bleak", "leak_check"),
    (r"^(there is |there s )?no (gas )?(leak|leakage|smell)\b|\b(not|isn t) leaking\b", "leak_check"),
    (r"\bcommercial\b", "cylinder_sizes"),
    (r"\bhow\b.*\b(connect|change|replace|fix|fit|attach|install)\b.*\b(regulator|(new )?cylinder)\b", "carry_cylinder"),
))

# Words too common to prove that a question is about a knowledge-base topic
STOP = set("""a an the is are am was were be been do does did can could should would will shall may might must have has had
i me my mine we us our you your he she it its they them their this that these those there here who whom whose what which when where why how
to of in on at by for from with without about into over under and or but if then than as so not no yes any some all more most much many
tell give show say know want need get got make made please help use used using work working works change changed update new good best
today tomorrow now time day days name thing things way app question answer explain mean means take like just also really""".split())
# Generic LPG words that appear in almost every entry
WEAK = {"gas", "lpg", "cylinder", "cylinders"}


def rule_intent(low):
    """Returns (name, argument) or None."""
    guest, trip, cal = GUEST.search(low), TRIP.search(low), CALENDAR.search(low)
    target = "guests" if guest else "family_away" if trip else "any" if cal else None
    how, remove = HOW.search(low), REMOVE.search(low)

    if re.fullmatch(r"(please )?(undo|revert|(undo|remove|delete) (that|it|this|last|last one))( please)?", low):
        return "undo", None
    if remove and CHECKIN.search(low):
        return "remove_checkin", None
    if remove and FESTIVAL.search(low) and not guest:
        return "festival_settings", None
    if target and how and (remove or ADDING.search(low)):
        return "kb", "calendar_help"
    if target and not how:
        if LEFT.search(low):
            return "guests_left", None
        # "cancel my booking before the trip" is about the booking
        about_booking = BOOKING.search(low) and not guest and not cal
        if (remove and not about_booking) or NOT_HAPPENING.search(low):
            return "remove_event", target
        if not ADDING.search(low) and (SHOW.search(low) or (cal and CAL_QUESTION.search(low))) and (cal or guest):
            return "list_events", target
    if VISITING.search(low) and not how:
        return "add_guests", None
    if re.search(r"\bwho (is|s|all|are)\b.*\b(coming|visiting)\b", low):
        return "list_events", "guests"

    for rx, kb in KB_RULES:
        if rx.search(low):
            return "kb", kb
    if WHEN_EMPTY.search(low) and (GAS.search(low) or re.search(r"\bit\b", low)):
        return "gas_left", None
    if re.search(r"\bgas\b.*\benough\b|\benough\b.*\bgas\b|\bwill\b.*\b(gas|cylinder)\b.*\blast\b", low):
        return "gas_left", None
    if EMPTY.search(low) and GAS.search(low) and (NEG.search(low) or re.match(r"(is|will|has|did|kya|क्या)\b", low)):
        return "gas_left", None
    if FESTIVAL.search(low) and not guest and not trip and not ADDING.search(low):
        if re.search(r"affect|effect|impact|increase|extra|more gas|consider", low):
            return "kb", "festivals_feature"
        if WHEN.search(low):
            return "festival_dates", None
    if USAGE.search(low) and not re.search(r"\b(save|reduce|lower|less|cook(ed)?)\b", low):
        return "usage_rate", None
    if re.fullmatch(r"(ok|okay|k|fine|cool|great|nice|good|alright|hmm+|super|awesome)( (ok|good))?", low):
        return "ack", None
    return None


def festival_key(low):
    return next((k for w, k in FESTIVAL_KEYS if w in low), None)


def on_topic(low, kb_texts):
    """For questions in English letters: at least half of the meaningful words must also occur in the matched entry."""
    if re.search(r"[^\x00-\x7f]", low):
        return True
    strong = [w for w in re.findall(r"[a-z0-9]{3,}", low) if w not in STOP and w not in WEAK]
    if not strong:
        return False
    vocab = {w for t in kb_texts for w in re.findall(r"[a-z0-9]{3,}", t)}

    def known(w):
        return any(v[:5] == w[:5] if min(len(v), len(w)) >= 5 else v.rstrip("s") == w.rstrip("s") for v in vocab)
    return sum(map(known, strong)) * 2 >= len(strong)
