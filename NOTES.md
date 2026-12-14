# Setu project notes

## Model
- Model: facebook/nllb-200-distilled-600M (Meta AI), licence CC-BY-NC 4.0
- Pinned revision: f8d333a098d19b4fd9a8b18f94170487ad3f821d
- Date pinned: <today's date>
- Weights: pickle-based .bin only (no safetensors available), so the revision is pinned.

## Package versions that worked in Colab (Python 3.13)
- transformers 4.57.6
- sentencepiece 0.2.3
- torch 2.14.1+cu130

## Translation issues found (for Stage 7)
- en -> gu: all 5 "how are you" variants came out as "કેવી રીતે છો" (literal). Natural Gujarati is "કેમ છો".
- en -> hi: "I will meet you tomorrow." gave "मैं तुम्हें कल मिलेंगे." (verb agreement error).
- en -> hi: formality inconsistent ("How are you?" gave informal "तुम", "Hello, how are you?" gave formal "आप").
- en -> mr: "I will meet you tomorrow." gave "उद्या भेटू" (pronouns dropped, "I" became "we").
- Input "you ?" kept the space before "?" in the output (fixed in normalize_text).