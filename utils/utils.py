# import spacy
# from langdetect import detect

# # 为不同语言准备合适的管线
# nlp_map = {
#     "en": spacy.load("en_core_web_sm"),  # 有 parser，句边界更智能
#     "de": spacy.load("de_core_news_sm"),
#     "fr": spacy.load("fr_core_news_sm"),
#     "es": spacy.load("es_core_news_sm"),
# }

# # 对 CJK 用 blank + sentencizer
# def make_sentencizer(lang_code):
#     nlp = spacy.blank(lang_code)
#     nlp.add_pipe("sentencizer", config={
#         "punct_chars": ["。", "！", "？", ".", "!", "?", "；", ";"]
#     })
#     return nlp

# for code in ["zh", "ja", "ko"]:
#     nlp_map[code] = make_sentencizer(code)

# def segment_sentences(text):
#     try:
#         lang = detect(text)  # 返回如 "en"/"fr"/"zh-cn" 等
#         lang = lang.split("-")[0]
#     except:
#         lang = "xx"

#     nlp = nlp_map.get(lang)
#     if nlp is None:
#         # 兜底：多语言 sentencizer
#         nlp = spacy.blank("xx")
#         nlp.add_pipe("sentencizer")
#     doc = nlp(text)
#     return [s.text for s in doc.sents], lang

# samples = [
#     "This is a test. He said: “Go.”",
#     "今天天气不错；下午开会！",
#     "Bonjour. Ça va? Très bien!",
#     "今日は晴れ。散歩しよう！"
# ]
# for t in samples:
#     sents, lang = segment_sentences(t)
#     print(lang, sents)

import spacy


def segment_sentences(text):
    """Segment text into sentences using a multilingual sentencizer."""
    doc = nlp(text)
    return [s.text for s in doc.sents]


nlp = spacy.blank("xx")
nlp.add_pipe("sentencizer", config={
    "punct_chars": ["。", "！", "？", ".", "!", "?", "；", ";", "።", "।", "؟", "٫"]
})

# texts = [
#     "今天天气很好。我想去公园！",
#     "Bonjour! Comment ça va? Très bien.",
#     "This is fine. Dr. Smith arrived at 5 p.m. He spoke.",
#     "今日は雨？いいえ。やみました。"
# ]

# for t in texts:
#     doc = nlp(t)
#     print([s.text for s in doc.sents])

text = "Hello! This is a test. Dr. Smith arrived at 5 p.m. He spoke."
doc = nlp(text)
print([s.text for s in doc.sents])  # ['Hello!', 'This is