![tag:innovationlab](https://img.shields.io/badge/innovationlab-3D8BD3)
![tag:hackathon](https://img.shields.io/badge/hackathon-5F43F1)

# TrustLayer Truth Checker: AI fact checking and hallucination detection

### 1. Summary

Truth Checker checks every sentence of an AI answer against evidence and marks it Supported, Contradicted or Unverified, with the exact quote and source. It's the fact-checking specialist in the TrustLayer multi-agent system. **To use it, chat with @trustlayer**, which calls Truth Checker for you.

### 2. Key features

- Hallucination detection, sentence by sentence.
- Evidence from your own source (text or a link), live weather data from Open-Meteo, web search, or Wikipedia.
- Proof instead of confidence scores: a sentence is supported only if the quote really exists in the source, the numbers and dates match, and a second, independent AI check agrees.
- Every verdict names its source, so you can verify it yourself.
- Tested on 30 sentences with the real ASI:One model: 0 of 15 false sentences marked supported, 15 of 15 true sentences supported.

### 3. Usage instructions

Chat with **@trustlayer**, for example:

```
Answer: San José State University was founded in 1901.
Source: https://www.sjsu.edu/about/
```

**Output:** "Needs fixing: 0 of 1 claims supported", with the 1901 sentence Contradicted by the quote "Founded in 1857…". Click **Fix answer** for a corrected, verified answer.

### 4. Use cases

- Verify facts in an AI answer before you use it.
- Check claims from other agents or chatbots.
- Fact-check dates, numbers and names in summaries.

### 5. Limitations

Opinions and predictions can't be verified. Results depend on the sources found. Only TrustLayer's own agents use Truth Checker's message format.

### 6. Metadata and credits

Part of TrustLayer by Anshita Shah, SJSU Fetch-a-thon 2026. Code: https://github.com/Anshi-12/trustlayer
