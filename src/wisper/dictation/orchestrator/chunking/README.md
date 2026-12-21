# dictation/orchestrator/chunking — cutting captured audio into chunks

Cutting the captured audio into chunks that are decoded once.

- `_completed_phrase.py` — finds a pause even if speech resumed during the last decode.
- `_quietest_split.py` — sample index of the lowest-energy window in the middle.
- `_sentence_cut.py` — cut after the last settled sentence end.
- `_settle.py` — at release, keeps the words the last preview was sure of.
- `_tick_partial.py` — one partial pass: close a chunk or refresh the preview.
- `_tick_sentences.py` — preview and commit up to the last sentence the model ended.
- `_word_gap_cut.py` — cut in the widest silence when no sentence ends.
