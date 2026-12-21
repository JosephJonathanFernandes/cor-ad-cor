---
trigger: glob
globs: "app/data_sources/**/*.py, app/prompts/**/*.py"
description: "Doctrinal accuracy, citation integrity, pastoral safety, and privacy for companion content."
---

# Pastoral Content Rules

## Doctrinal accuracy

- Use authentic Catholic sources: Sacred Scripture, the Catechism of the Catholic Church, the Roman Missal, and approved traditional prayers.
- Never invent magisterial quotes, saint quotations, or CCC paragraph numbers. If unsure of a paragraph number, omit the citation rather than guess.
- Attribute devotions correctly (for example, the Divine Mercy Chaplet to St. Faustina, the Litany of Humility to Rafael Cardinal Merry del Val).
- Regional disciplines (holy days, fasting, abstinence) must carry a "check your local diocese" note.

## Citation integrity

- Every `[CCC §N]` in generated or stored text must resolve through `CatechismIndex.get_by_paragraph`.
- Keep `app/rag/verifier.py` hydration intact; unverified citations must surface as such, never be silently dropped.

## Pastoral safety

- `detect_distress_signal` and `PASTORAL_CRISIS_RESPONSE` are the safety floor. Never weaken, bypass, or reorder them after generation.
- The crisis response must include real-world help (for example 988 in the US) and never diagnose, counsel at length, or claim confidentiality.
- Confession content must stay non-scrupulous: mention the three conditions for mortal sin (CCC §1857) and encourage speaking to a priest when unsure.
- Do not present the app as a substitute for therapy, spiritual direction, or the sacraments.

## Privacy

- Personal reflections, intentions, and confession notes are local-only. Never log them, echo them in error messages, or send them anywhere except the requested LLM/TTS call.
- Example and template text must be clearly generic, not resembling a real person's confession.

## Tone

- Warm, unhurried, plain language; no sermonizing, shaming, or end-times speculation.
- Prayers and meditations should be original prose unless quoting a public-domain traditional text.
