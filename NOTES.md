# Setu project notes

## Environment
- Local: Windows, Python 3.11.9 (venv311). Python 3.14 was tried first, then dropped because ML packages
  support it poorly.
- The heavy model runs in Google Colab (T4 GPU, Python 3.13), not on my PC. Reasons:
  - Windows Application Control blocked compiled packages (IndicTransToolkit build failed).
  - Very little free disk space on C: (about 52 MB at one point).
- Local tests use a fake model, so they run without PyTorch.

## Model
- Model: facebook/nllb-200-distilled-600M (Meta AI), licence CC-BY-NC 4.0.
- Licence meaning: research / non-commercial use only. The model card calls it a research model,
  not for production, and not for certified translations. Setu is a non-commercial portfolio project.
- Pinned revision: f8d333a098d19b4fd9a8b18f94170487ad3f821d
- Date pinned: 2026-12-14 (verified in Colab, en -> gu translation worked).
- Weights: pickle-based .bin only (no safetensors file in the repo). Accepted risk, reduced by pinning
  the revision. Loading uses SETU_REQUIRE_SAFETENSORS=false for this model.

## Decisions
- IndicTrans2 was the original plan. Not used: I could not access it (authentication was required),
  and IndicTransToolkit has no Windows build. NLLB-200 loads with plain transformers, no trust_remote_code.
- IndicXlit (AI4Bharat transliteration) was not used: fairseq 0.12.1 failed to build on Colab (Python 3.13).
  Replaced with a rule-based transliterator: indic-transliteration 2.3.117 (MIT) + a small hand-written
  dictionary. It is weaker than IndicXlit.
- No LLM was added. NLLB cannot follow instructions, so prompt injection is not a risk for translation.
  An LLM (for example Sarvam-Translate, GPL-3.0, built on Gemma) is only worth adding if it wins a measured comparison.
- Styles (natural / formal / literal) are plain rules on the source text. The model has no formality control.

## Package versions that worked
- Colab (Python 3.13): transformers 4.57.6, sentencepiece 0.2.3, torch 2.14.1+cu130, indic-transliteration 2.3.117
- Local (Python 3.11): indic-transliteration 2.3.117 (newer versions need Python 3.12+)

## Translation issues found (for Stage 7)
- en -> gu: all 5 "how are you" variants came out as "કેવી રીતે છો" (literal). Natural Gujarati is "કેમ છો".
  Fixed with a narrow rule in natural/formal style (context_analyzer.polish_output).
- en -> hi: "I will meet you tomorrow." gave "मैं तुम्हें कल मिलेंगे." (verb agreement error). Not fixed.
- en -> hi: formality inconsistent ("How are you?" gave informal "तुम", "Hello, how are you?" gave formal "आप"). Not fixable by rules.
- en -> mr: "I will meet you tomorrow." gave "उद्या भेटू" (pronouns dropped, "I" became "we"). Not fixed.
- Input "you ?" kept the space before "?" in the output. Fixed in normalize_text.
- gu -> en: "તમે કેમ છો" (from "tame kem cho") gave "Why Are You?". Model error, "કેમ" read as "why". OPEN.

## Pipeline experiment (Colab, NLLB-200 600M)
- Hinglish and Gujarati-English mixes: pipeline route (detect, transliterate, translate from the Indian language)
  gave correct English. Forcing English as source gave phonetic garbage in Gujarati script.
- "shlok,aur main ..." failed at first: no space after comma broke tokenizing, and "hoon"/"ek" were missing
  from the word lists. Fixed.
- "main" (Hindi "I") is also an English word. First it was read as "mainly" ("મુખ્યત્વે").
  Fixed with a context rule: "main" becomes "मैं" only when the sentence already has 2+ clear Hindi words.
  Result: "and I'm a data scientist" / "અને હું ડેટા સાયન્ટિસ્ટ છું" (correct).
- This is a narrow rule for one word. Other words that are both English and Hindi are not handled.

## Known limitations
- Language detection and code-mixing use small word lists, so unknown words are missed.
- Transliteration is weak on casual spelling: "majama" gives "મજમ" (should be "મજામાં"), ch/chh is not distinguished.
- Gender is a model limit: Hindi verbs depend on the speaker's gender, English does not say it.
- Only a handful of sentences tested so far. These are examples, not a measurement.
- Human review so far is by one person (me, as a native speaker of Gujarati and Hindi).

## Still to do
- Test NLLB 1.3B on greetings and the Hindi verb sentence (not run yet; check its licence first).
- Greeting table, only if 1.3B does not fix "tame kem cho".
- Stage 4: API, SQLite history and feedback, connect Streamlit to the pipeline.
- Stage 7: test dataset, chrF/BLEU, human rating sheet.

